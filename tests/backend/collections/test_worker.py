import random

import allure
import pytest

from src.consts import suites
from src.consts.steps_definition import PREREQUISITE, VERIFY
from src.obj.object_enum import ObjectsModel
from src.routes.base import Services
from src.utils import datetime_util, dav_util, random_util, response_util, string_util

"""
Author: Quang Bui

Logic:
================
Worker: Delete Collection
After deleting collection, all related data will be deleted:
    - Child collections and related data of them
    - Kanban
    - Linked collection
    - Kanban card
    - Calendar instance
    - Trash collection item

================
Worker: Delete Objects
Pre-condition: The CalDav object is linked to 1 or more collections
After deleting the main collection (based on calendar_uri), the CalDav object will be moved to other calendar instance:
    - Link to 1 collection: Object will be moved to Omni calendar
    - Link to 2 collections: Object will be moved to the second collection
    - Link to 3 or more collections or more: Object will be moved to Omni calendar
"""

pytestmark = [
    allure.parent_suite(suites.SUT_WRK_DELETE_COLLECTION),
    allure.suite("POST /collections/delete"),
    pytest.mark.user2,
    pytest.mark.ft_collections_0,
    pytest.mark.worker,
]


@pytest.fixture
def verify_exist_caldav_object(logger, data, data_dav):
    def handler(
            user_email, calendar_uri, *, object_uid=None, message, check_code=404, retries_count=0, **kwargs
    ):
        dav = data_dav(username=user_email or data.user)
        object_uid = f"{object_uid}.ics" if object_uid else ""
        object_href = (
            f"{data.url.dir_calendarserver}{user_email}/{calendar_uri}/{object_uid}"
        )
        resp_obj = None  # Avoid, warning of PyCharm

        retries = kwargs.get("retries", data.retries)
        retries = max(2, retries - retries_count)
        sleep = kwargs.get("sleep", data.sleep)
        for i in range(retries):
            retries_count += 1
            resp_obj = dav_util.propfind_calendar(
                **dav,
                object_uid=object_uid,
                object_href=object_href,
                step=VERIFY,
                check_code=0,
            )
            if resp_obj.status_code == check_code and message in resp_obj.text:
                break
            datetime_util.wait_for_worker(
                sleep, i + 1, retries, "for worker 'delete objects'"
            )
        response_util.check_response(resp_obj, step=VERIFY, check_code=check_code)
        response_util.check_data_contains(resp_obj.text, message)

        return dict(data=resp_obj, retries_count=retries_count)

    return handler


@pytest.fixture
def verify_linked_collection_objects(logger, data, headers):
    def handler(item, linked_data_list, object_href, *, user_headers=headers, retries_count=0, **kwargs):
        retries = kwargs.get("retries", data.retries)
        retries = max(2, retries - retries_count)
        sleep = kwargs.get("sleep", data.sleep)
        linked_object_href = []

        for i in range(retries):
            retries_count += 1
            resp_get_linked = Services(user_headers).linked_collection_objects.get(
                dict(
                    page_size=1100,
                    ids=", ".join(
                        [
                            str(post_item["id"])
                            for post_item in linked_data_list["data"]
                            if post_item["object_uid"] == item["object_uid"]
                        ]
                    ),
                ),
                step=VERIFY,
                check_code=200,
            )
            linked_object_href = list(
                set(
                    linked_item["object_href"]
                    for linked_item in resp_get_linked["data"]
                )
            )

            if linked_object_href == [object_href]:
                break
            datetime_util.wait_for_worker(
                sleep, i + 1, retries, "for worker 'delete objects'"
            )

        response_util.check_data_equals(linked_object_href, [object_href])
        return dict(data=linked_object_href, retries_count=retries_count)

    return handler


# ------------------------ #
# WORKER DELETE COLLECTION #
# ------------------------ #

@pytest.mark.delete_collection
@pytest.mark.parametrize("amount", [0, 1, 10])
def test_positive_worker_kanbans_after_delete_collection(
        data, headers, get_system_kanbans, create_collections, delete_collections,
        verify_deleted_items, verify_last_modified,
        amount):
    col = create_collections()
    col_id = col["data"][0]["id"]
    col_updated_date = col["data"][0]["updated_date"]

    kanban_system_list = get_system_kanbans(col_id, col_updated_date)['data']

    if amount:
        Services().kanbans.create(amount=amount, collection_id=col_id)

    delete_collections(item_id=col_id)

    resp_get_deleted_col = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=col_updated_date,
        ids=col_id
    )["data_del"]

    last_post_updated_date = sorted([item["updated_date"] for item in resp_get_deleted_col])[-1]
    resp_get_deleted_data = verify_deleted_items(
        api_url=data.url.kanbans,
        amount=len(kanban_system_list) + amount,
        modified_gte=last_post_updated_date,
    )["data_del"]

    updated_date = sorted([item["updated_date"] for item in resp_get_deleted_data])[-1]

    verify_last_modified(
        user_headers=headers,
        api_name="kanban",
        updated_date=updated_date,
        step=VERIFY
    )


@pytest.mark.delete_collection
@pytest.mark.parametrize("amount", (1, 10))
def test_positive_worker_related_data_after_deleting_collection(
        create_collections,
        create_objects_kanban_card,
        delete_collections,
        data,
        data_dav,
        headers,
        verify_deleted_items,
        verify_exist_caldav_object,
        amount,
):
    user_email = data.user
    resp_post = create_collections()
    col_id = resp_post["data"][0]["id"]
    calendar_uri = resp_post["data"][0]["calendar_uri"]

    # Create kanbans
    resp_kanban_data = Services(headers).kanbans.create(
        collection_id=col_id, amount=amount
    )["data"]
    kanban_ids = [item["id"] for item in resp_kanban_data]
    kanban_last_updated = sorted([item["updated_date"] for item in resp_kanban_data])[
        -1
    ]

    object_type_list = [value for value in ObjectsModel.kanban_cards().list_val]

    linked_collection_ids = []
    kanban_card_ids = []
    for _ in range(amount):
        object_type = random.choice(object_type_list)
        # Create kanban card
        objects_data = create_objects_kanban_card(
            object_type, collection_id=col_id, kanban_id=random.choice(kanban_ids)
        )
        linked_collection = objects_data["data"][0]["linked_collection"]
        linked_collection_ids.append(linked_collection["id"])
        kanban_card = objects_data["data"][0]["kanban_card"]
        kanban_card_ids.append(kanban_card["id"])

    # Delete collection
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id,
        retries_count=retries_count,
    )["retries_count"]

    # Verify linked collection
    retries_count = verify_deleted_items(
        api_url=data.url.linked_collection_objects,
        amount=amount,
        modified_gte=kanban_last_updated,
        ids=linked_collection_ids,
        retries_count=retries_count,
    )["retries_count"]

    # Verify kanban cards
    retries_count = verify_deleted_items(
        api_url=data.url.kanban_cards,
        amount=amount,
        modified_gte=kanban_last_updated,
        ids=kanban_card_ids,
        page_size=1100,
        retries_count=retries_count,
    )["retries_count"]

    # Verify kanbans
    retries_count = verify_deleted_items(
        api_url=data.url.kanbans,
        amount=amount,
        modified_gte=kanban_last_updated,
        ids=kanban_ids,
        page_size=1100,
        retries_count=retries_count,
    )["retries_count"]

    # Verify calendar object
    verify_exist_caldav_object(
        user_email=user_email,
        calendar_uri=calendar_uri,
        message=f"<s:message>Node with name '{calendar_uri}' could not be found</s:message>",
        check_code=404,
        retries_count=retries_count,
    )


@pytest.mark.delete_collection
@pytest.mark.parametrize("amount", [1, 5])
@allure.issue(url="https://floware.atlassian.net/browse/FB-2367", name="FB-2367")
def test_positive_worker_delete_collection_has_child_collection_linked_with_DAV_objects_FB_2367(
        data,
        create_collections,
        post_collections,
        delete_collections,
        logger,
        verify_deleted_items,
        create_objects_linked_collection,
        amount,
):
    object_type = random.choice([item for item in data.object_types.dav.values()])
    resp_post = create_collections()
    col_id = resp_post["data"][0]["id"]

    col_child_id = post_collections(
        dict(data=[Services().collections.model.required(parent_id=col_id)])
    )["data"][0]["id"]
    object_data = create_objects_linked_collection(
        object_type, collection_id=col_child_id, amount=amount
    )
    resp_linked_collection = object_data["data"][0]["linked_collection"]
    linked_ids = [item["linked_collection"]["id"] for item in object_data["data"]]

    logger.info(f"- Delete parent collection {col_id}")
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=2,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=[col_id, col_child_id],
        retries_count=retries_count
    )["retries_count"]

    # Verify linked collection
    verify_deleted_items(
        api_url=data.url.linked_collection_objects,
        amount=amount,
        modified_gte=resp_linked_collection["updated_date"],
        ids=linked_ids,
        retries_count=retries_count
    )


@pytest.mark.delete_collection
@pytest.mark.parametrize("amount", [1, 5])
@allure.issue(url="https://floware.atlassian.net/browse/FB-2367", name="FB-2367")
def test_positive_worker_delete_collection_has_child_collection_linked_with_API_objects_FB_2367(
        data,
        create_collections,
        post_collections,
        delete_collections,
        logger,
        runtime_profile,
        verify_deleted_items,
        create_objects_linked_collection,
        amount,
):
    object_type = ObjectsModel.pick_random_object_type(
        ObjectsModel.api(env=runtime_profile["env"])
    )
    resp_post = create_collections()
    col_id = resp_post["data"][0]["id"]

    col_child_id = post_collections(
        dict(data=[Services().collections.model.required(parent_id=col_id)])
    )["data"][0]["id"]
    object_data = create_objects_linked_collection(
        object_type, collection_id=col_child_id, amount=amount
    )
    resp_linked_collection = object_data["data"][0]["linked_collection"]
    linked_ids = [item["linked_collection"]["id"] for item in object_data["data"]]

    logger.info(f"- Delete parent collection {col_id}")
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=2,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=[col_id, col_child_id],
        retries_count=retries_count
    )["retries_count"]

    # Verify linked collection
    verify_deleted_items(
        api_url=data.url.linked_collection_objects,
        amount=amount,
        modified_gte=resp_linked_collection["updated_date"],
        ids=linked_ids,
        retries_count=retries_count
    )


@pytest.mark.delete_collection
def test_positive_worker_delete_trash_item_after_deleting_collection(
        create_collections,
        post_collections,
        delete_collections,
        data,
        headers,
        verify_deleted_items,
):
    amount = 1
    resp_post = create_collections(amount)
    list_col_id = [item["id"] for item in resp_post["data"]]

    # Trash collection
    payload = dict(
        data=[dict(object_id=item_id, object_type="FOLDER") for item_id in list_col_id]
    )
    resp_trash = Services(headers).trashes.post(
        payload,
        step=PREREQUISITE,
        check_code=201,
    )
    trash_last_updated = sorted(
        [item["updated_date"] for item in resp_trash.json()["data"]]
    )[-1]
    list_trash_id = [item["id"] for item in resp_trash.json()["data"]]

    # Delete collection
    payload_delete = dict(data=[dict(id=col_id) for col_id in list_col_id])
    delete_collections(payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=amount,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=list_col_id,
        retries_count=retries_count
    )["retries_count"]

    # Verify trashes
    verify_deleted_items(
        api_url=data.url.trashes,
        amount=amount,
        modified_gte=trash_last_updated,
        ids=list_trash_id,
        retries_count=retries_count
    )


# --------------------- #
# WORKER DELETE OBJECTS #
# --------------------- #

object_dav_list = ObjectsModel.caldav().list_key


@pytest.mark.v41
@pytest.mark.delete_objects
@allure.parent_suite(suites.SUT_WRK_DELETE_OBJECTS)
@pytest.mark.parametrize(
    # "obj_type, obj_amount",
    # [(item, 1) for item in object_dav_list] + [(item, 5) for item in object_dav_list],
    "obj_amount",
    (1, 5),
)
def test_positive_worker_objects_linked_1_collection_after_deleting_main_collection(
        logger,
        create_collections,
        create_objects_linked_collection,
        delete_collections,
        get_omni_calendar_uri,
        data,
        verify_deleted_items,
        verify_exist_caldav_object,
        # obj_type,
        obj_amount,
):
    obj_type = random.choice(object_dav_list)
    # obj_amount = 10
    user_email = data.user
    col_amount = 1
    resp_post = create_collections(col_amount)
    col_id = resp_post["data"][0]["id"]
    calendar_uri = resp_post["data"][0]["calendar_uri"]

    # Verify object
    omni_cal_uri = get_omni_calendar_uri()

    object_items = []
    for _ in range(obj_amount):
        # Create linked_collection
        object_type = data.object_types.dav[obj_type]
        objects_data = create_objects_linked_collection(
            object_type, collection_id=col_id, clean_data=False
        )
        object_items.append(objects_data["data"][0])

    # Delete collection
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id,
        retries_count=retries_count,
    )["retries_count"]

    for item in object_items:
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=calendar_uri,
            object_uid=item["object_uid"],
            message=f"<s:message>Node with name '{calendar_uri}' could not be found</s:message>",
            check_code=404,
            retries_count=retries_count,
        )["retries_count"]

        object_href_02 = f"{data.url.dir_calendarserver}{user_email}/{omni_cal_uri}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=omni_cal_uri,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_02}</d:href>",
            check_code=207,
            retries_count=retries_count,
        )["retries_count"]


@pytest.mark.v41
@pytest.mark.delete_objects
@allure.parent_suite(suites.SUT_WRK_DELETE_OBJECTS)
@pytest.mark.parametrize(
    # "obj_type, obj_amount",
    # [(item, 1) for item in object_dav_list] + [(item, 5) for item in object_dav_list],
    "obj_amount",
    (1, 5),
)
def test_positive_worker_objects_linked_2_collections_after_deleting_main_collection(
        logger,
        create_collections,
        create_objects_linked_collection,
        delete_collections,
        data,
        headers,
        verify_deleted_items,
        verify_exist_caldav_object,
        verify_linked_collection_objects,
        # obj_type,
        obj_amount,
):
    obj_type = random.choice(object_dav_list)
    # obj_amount = 10
    user_email = data.user
    col_amount = 2
    resp_post = create_collections(col_amount)
    col_id = resp_post["data"][0]["id"]
    cal_uri_01 = resp_post["data"][0]["calendar_uri"]
    col_id_02 = resp_post["data"][1]["id"]
    cal_uri_02 = resp_post["data"][1]["calendar_uri"]

    object_items = []
    for _ in range(obj_amount):
        # Create linked_collection
        object_type = data.object_types.dav[obj_type]
        objects_data = create_objects_linked_collection(
            object_type, collection_id=col_id, clean_data=False
        )
        object_items.append(objects_data["data"][0])

    # Create another linked collection
    resp_linked = Services(headers).linked_collection_objects.post(
        dict(
            data=[
                dict(
                    collection_id=col_id_02,
                    object_type=item["object_type"],
                    object_uid=item["object_uid"],
                    object_href=item.get("object_href", ""),
                )
                for item in object_items
            ]
        ),
        step=PREREQUISITE,
        check_code=201,
    )

    linked_data_list = resp_linked.json()

    # Delete collection
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id,
        retries_count=retries_count,
    )["retries_count"]

    for item in object_items:
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_01,
            object_uid=item["object_uid"],
            message=f"<s:message>Node with name '{cal_uri_01}' could not be found</s:message>",
            check_code=404,
            retries_count=retries_count
        )["retries_count"]

        object_href_02 = f"{data.url.dir_calendarserver}{user_email}/{cal_uri_02}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_02,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_02}</d:href>",
            check_code=207,
            retries_count=retries_count
        )["retries_count"]

        retries_count = verify_linked_collection_objects(
            item, linked_data_list, object_href_02, retries_count=retries_count
        )["retries_count"]


@pytest.mark.v41
@pytest.mark.delete_objects
@allure.parent_suite(suites.SUT_WRK_DELETE_OBJECTS)
@pytest.mark.parametrize(
    # "obj_type, obj_amount, col_amount",
    # [(item, 1, 3) for item in object_dav_list] + [(item, 5, 5) for item in object_dav_list],
    "obj_amount, col_amount",
    [(1, 3), (5, 5)],
)
def test_positive_worker_objects_linked_3_collections_or_more_after_deleting_main_collection(
        logger,
        create_collections,
        create_objects_linked_collection,
        delete_collections,
        get_omni_calendar_uri,
        data,
        headers,
        verify_deleted_items,
        verify_exist_caldav_object,
        verify_linked_collection_objects,
        # obj_type,
        obj_amount,
        col_amount,
):
    obj_type = random.choice(object_dav_list)
    # obj_amount = 10
    user_email = data.user
    resp_post = create_collections(col_amount)
    col_id = resp_post["data"][0]["id"]
    calendar_uri = resp_post["data"][0]["calendar_uri"]

    # Verify object
    omni_cal_uri = get_omni_calendar_uri()

    object_items = []
    for _ in range(obj_amount):
        # Create linked_collection
        object_type = data.object_types.dav[obj_type]
        objects_data = create_objects_linked_collection(
            object_type, collection_id=col_id, clean_data=False
        )
        object_items.append(objects_data["data"][0])

    # Create another linked collection
    item_list = [item for item in resp_post["data"][1:]]

    linked_post_list = [
        dict(
            collection_id=col["id"],
            object_type=item["object_type"],
            object_uid=item["object_uid"],
            object_href=item.get("object_href", ""),
        )
        for item in object_items
        for col in item_list
    ]

    get_items = len(linked_post_list)
    chunk_size = 50
    item_list_chunked = (
        linked_post_list[i: i + chunk_size] for i in range(0, get_items, chunk_size)
    )

    linked_data_list = dict(data=[])
    for linked_post in item_list_chunked:
        resp_linked = Services(headers).linked_collection_objects.post(
            dict(data=linked_post),
            step=PREREQUISITE,
            check_code=201,
        )
        linked_data_list["data"].extend(resp_linked.json()["data"])

    # Delete collection
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id,
        retries_count=retries_count
    )["retries_count"]

    for item in object_items:
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=calendar_uri,
            object_uid=item["object_uid"],
            message=f"<s:message>Node with name '{calendar_uri}' could not be found</s:message>",
            check_code=404,
            retries_count=retries_count,
        )["retries_count"]

        object_href_02 = f"{data.url.dir_calendarserver}{user_email}/{omni_cal_uri}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=omni_cal_uri,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_02}</d:href>",
            check_code=207,
            retries_count=retries_count,
        )["retries_count"]

        retries_count = verify_linked_collection_objects(
            item, linked_data_list, object_href_02, retries_count=retries_count
        )["retries_count"]


@pytest.mark.v41
@pytest.mark.delete_objects
@allure.parent_suite(suites.SUT_WRK_DELETE_OBJECTS)
def test_positive_worker_multi_objects_linked_1_collection_after_deleting_main_collection(
        logger,
        create_collections,
        create_objects_linked_collection,
        delete_collections,
        get_omni_calendar_uri,
        data,
        verify_deleted_items,
        verify_exist_caldav_object,
):
    obj_type = random.choice(object_dav_list)
    obj_amount = 10
    user_email = data.user
    col_amount = 1
    resp_post = create_collections(col_amount)
    col_id = resp_post["data"][0]["id"]
    calendar_uri = resp_post["data"][0]["calendar_uri"]

    # Verify object
    omni_cal_uri = get_omni_calendar_uri()

    object_items = []
    for _ in range(obj_amount):
        # Create linked_collection
        object_type = data.object_types.dav[obj_type]
        objects_data = create_objects_linked_collection(
            object_type, collection_id=col_id, clean_data=False
        )
        object_items.append(objects_data["data"][0])

    # Delete collection
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id,
        retries_count=retries_count
    )["retries_count"]

    for item in object_items:
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=calendar_uri,
            object_uid=item["object_uid"],
            message=f"<s:message>Node with name '{calendar_uri}' could not be found</s:message>",
            check_code=404,
            retries_count=retries_count
        )["retries_count"]

        object_href_02 = f"{data.url.dir_calendarserver}{user_email}/{omni_cal_uri}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=omni_cal_uri,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_02}</d:href>",
            check_code=207,
            retries_count=retries_count
        )["retries_count"]


@pytest.mark.v41
@pytest.mark.delete_objects
@allure.parent_suite(suites.SUT_WRK_DELETE_OBJECTS)
def test_positive_worker_multi_objects_linked_2_collections_after_deleting_main_collection(
        logger,
        create_collections,
        create_objects_linked_collection,
        delete_collections,
        data,
        headers,
        verify_deleted_items,
        verify_exist_caldav_object,
        verify_linked_collection_objects,
):
    obj_type = random.choice(object_dav_list)
    obj_amount = 10
    user_email = data.user
    col_amount = 2
    resp_post = create_collections(col_amount)
    col_id = resp_post["data"][0]["id"]
    cal_uri_01 = resp_post["data"][0]["calendar_uri"]
    col_id_02 = resp_post["data"][1]["id"]
    cal_uri_02 = resp_post["data"][1]["calendar_uri"]

    object_items = []
    for _ in range(obj_amount):
        # Create linked_collection
        object_type = data.object_types.dav[obj_type]
        objects_data = create_objects_linked_collection(
            object_type, collection_id=col_id, clean_data=False
        )
        object_items.append(objects_data["data"][0])

    # Create another linked collection
    resp_linked = Services(headers).linked_collection_objects.post(
        dict(
            data=[
                dict(
                    collection_id=col_id_02,
                    object_type=item["object_type"],
                    object_uid=item["object_uid"],
                    object_href=item.get("object_href", ""),
                )
                for item in object_items
            ]
        ),
        step=PREREQUISITE,
        check_code=201,
    )

    linked_data_list = resp_linked.json()

    # Delete collection
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id,
        retries_count=retries_count
    )["retries_count"]

    for item in object_items:
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_01,
            object_uid=item["object_uid"],
            message=f"<s:message>Node with name '{cal_uri_01}' could not be found</s:message>",
            check_code=404,
            retries_count=retries_count
        )["retries_count"]

        object_href_02 = f"{data.url.dir_calendarserver}{user_email}/{cal_uri_02}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_02,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_02}</d:href>",
            check_code=207,
            retries_count=retries_count
        )["retries_count"]

        retries_count = verify_linked_collection_objects(
            item, linked_data_list, object_href_02, retries_count=retries_count
        )["retries_count"]


@pytest.mark.v41
@pytest.mark.delete_objects
@allure.parent_suite(suites.SUT_WRK_DELETE_OBJECTS)
@pytest.mark.parametrize("col_amount", [3, 5])
def test_positive_worker_multi_objects_linked_3_collections_or_more_after_deleting_main_collection(
        logger,
        create_collections,
        create_objects_linked_collection,
        delete_collections,
        get_omni_calendar_uri,
        data,
        headers,
        verify_deleted_items,
        verify_exist_caldav_object,
        verify_linked_collection_objects,
        col_amount,
):
    obj_type = random.choice(object_dav_list)
    obj_amount = 10
    user_email = data.user
    resp_post = create_collections(col_amount)
    col_id = resp_post["data"][0]["id"]
    calendar_uri = resp_post["data"][0]["calendar_uri"]

    # Verify object
    omni_cal_uri = get_omni_calendar_uri()

    object_items = []
    for _ in range(obj_amount):
        # Create linked_collection
        object_type = data.object_types.dav[obj_type]
        objects_data = create_objects_linked_collection(
            object_type, collection_id=col_id, clean_data=False
        )
        object_items.append(objects_data["data"][0])

    # Create another linked collection
    item_list = [item for item in resp_post["data"][1:]]

    linked_post_list = [
        dict(
            collection_id=col["id"],
            object_type=item["object_type"],
            object_uid=item["object_uid"],
            object_href=item.get("object_href", ""),
        )
        for item in object_items
        for col in item_list
    ]

    get_items = len(linked_post_list)
    chunk_size = 50
    item_list_chunked = (
        linked_post_list[i: i + chunk_size] for i in range(0, get_items, chunk_size)
    )

    linked_data_list = dict(data=[])
    for linked_post in item_list_chunked:
        resp_linked = Services(headers).linked_collection_objects.post(
            dict(data=linked_post),
            step=PREREQUISITE,
            check_code=201,
        )
        linked_data_list["data"].extend(resp_linked.json()["data"])

    # Delete collection
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id,
        retries_count=retries_count
    )["retries_count"]

    for item in object_items:
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=calendar_uri,
            object_uid=item["object_uid"],
            message=f"<s:message>Node with name '{calendar_uri}' could not be found</s:message>",
            check_code=404,
            retries_count=retries_count
        )["retries_count"]

        object_href_02 = f"{data.url.dir_calendarserver}{user_email}/{omni_cal_uri}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=omni_cal_uri,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_02}</d:href>",
            check_code=207,
            retries_count=retries_count
        )["retries_count"]

        retries_count = verify_linked_collection_objects(
            item, linked_data_list, object_href_02, retries_count=retries_count
        )["retries_count"]


@pytest.mark.v41
@pytest.mark.delete_objects
@allure.parent_suite(suites.SUT_WRK_DELETE_OBJECTS)
@pytest.mark.parametrize(
    # "obj_type, obj_amount",
    # [(item, 1) for item in object_dav_list] + [(item, 5) for item in object_dav_list],
    "obj_amount",
    (1, 5),
)
def test_positive_worker_objects_linked_3_collections_after_deleting_single_collection_leave_1_collection(
        logger,
        create_collections,
        create_objects_linked_collection,
        delete_collections,
        get_omni_calendar_uri,
        data,
        headers,
        verify_deleted_items,
        verify_exist_caldav_object,
        verify_linked_collection_objects,
        # obj_type,
        obj_amount,
):
    obj_type = random.choice(object_dav_list)
    # obj_amount = 1
    user_email = data.user
    col_amount = 3
    resp_post = create_collections(col_amount)
    col_id = resp_post["data"][0]["id"]
    col_id_2 = resp_post["data"][1]["id"]
    cal_uri_3 = resp_post["data"][2]["calendar_uri"]

    # Verify object
    omni_cal_uri = get_omni_calendar_uri()

    object_items = []
    for _ in range(obj_amount):
        # Create linked_collection
        object_type = data.object_types.dav[obj_type]
        objects_data = create_objects_linked_collection(
            object_type, collection_id=col_id, clean_data=False
        )
        object_items.append(objects_data["data"][0])

    # Create another linked collection
    item_list = [item for item in resp_post["data"][1:]]

    linked_post_list = [
        dict(
            collection_id=col["id"],
            object_type=item["object_type"],
            object_uid=item["object_uid"],
            object_href=item.get("object_href", ""),
        )
        for item in object_items
        for col in item_list
    ]

    get_items = len(linked_post_list)
    chunk_size = 50
    item_list_chunked = (
        linked_post_list[i: i + chunk_size] for i in range(0, get_items, chunk_size)
    )

    linked_data_list = dict(data=[])
    for linked_post in item_list_chunked:
        resp_linked = Services(headers).linked_collection_objects.post(
            dict(data=linked_post),
            step=PREREQUISITE,
            check_code=201,
        )
        linked_data_list["data"].extend(resp_linked.json()["data"])

    # Delete collection
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id,
        retries_count=retries_count,
    )["retries_count"]

    for item in object_items:
        object_href_02 = f"{data.url.dir_calendarserver}{user_email}/{omni_cal_uri}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=omni_cal_uri,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_02}</d:href>",
            check_code=207,
            retries_count=retries_count
        )["retries_count"]

        retries_count = verify_linked_collection_objects(
            item, linked_data_list, object_href_02, retries_count=retries_count
        )["retries_count"]

    # Delete collection

    payload_delete = dict(data=[dict(id=col_id_2)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id_2,
        retries_count=retries_count
    )["retries_count"]

    for item in object_items:
        object_href_03 = f"{data.url.dir_calendarserver}{user_email}/{cal_uri_3}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_3,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_03}</d:href>",
            check_code=207,
            retries_count=retries_count
        )["retries_count"]

        retries_count = verify_linked_collection_objects(
            item, linked_data_list, object_href_03, retries_count=retries_count
        )["retries_count"]


@pytest.mark.v41
@pytest.mark.delete_objects
@allure.parent_suite(suites.SUT_WRK_DELETE_OBJECTS)
def test_positive_worker_multi_objects_linked_3_collections_after_deleting_single_collection_leave_1_collection(
        logger,
        create_collections,
        create_objects_linked_collection,
        delete_collections,
        get_omni_calendar_uri,
        data,
        headers,
        verify_deleted_items,
        verify_exist_caldav_object,
        verify_linked_collection_objects,
):
    obj_type = random.choice(object_dav_list)
    obj_amount = 10
    user_email = data.user
    col_amount = 3
    resp_post = create_collections(col_amount)
    col_id = resp_post["data"][0]["id"]
    col_id_2 = resp_post["data"][1]["id"]
    cal_uri_3 = resp_post["data"][2]["calendar_uri"]

    # Verify object
    omni_cal_uri = get_omni_calendar_uri()

    object_items = []
    for _ in range(obj_amount):
        # Create linked_collection
        object_type = data.object_types.dav[obj_type]
        objects_data = create_objects_linked_collection(
            object_type, collection_id=col_id, clean_data=False
        )
        object_items.append(objects_data["data"][0])

    # Create another linked collection
    item_list = [item for item in resp_post["data"][1:]]

    linked_post_list = [
        dict(
            collection_id=col["id"],
            object_type=item["object_type"],
            object_uid=item["object_uid"],
            object_href=item.get("object_href", ""),
        )
        for item in object_items
        for col in item_list
    ]

    get_items = len(linked_post_list)
    chunk_size = 50
    item_list_chunked = (
        linked_post_list[i: i + chunk_size] for i in range(0, get_items, chunk_size)
    )

    linked_data_list = dict(data=[])
    for linked_post in item_list_chunked:
        resp_linked = Services(headers).linked_collection_objects.post(
            dict(data=linked_post),
            step=PREREQUISITE,
            check_code=201,
        )
        linked_data_list["data"].extend(resp_linked.json()["data"])

    # Delete collection
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id,
        retries_count=retries_count
    )["retries_count"]

    for item in object_items:
        object_href_02 = f"{data.url.dir_calendarserver}{user_email}/{omni_cal_uri}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=omni_cal_uri,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_02}</d:href>",
            check_code=207,
            retries_count=retries_count
        )["retries_count"]

        retries_count = verify_linked_collection_objects(
            item, linked_data_list, object_href_02, retries_count=retries_count
        )["retries_count"]

    # Delete collection

    payload_delete = dict(data=[dict(id=col_id_2)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id_2,
        retries_count=retries_count
    )["retries_count"]

    for item in object_items:
        object_href_03 = f"{data.url.dir_calendarserver}{user_email}/{cal_uri_3}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_3,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_03}</d:href>",
            check_code=207,
            retries_count=retries_count
        )["retries_count"]

        retries_count = verify_linked_collection_objects(
            item, linked_data_list, object_href_03, retries_count=retries_count
        )["retries_count"]


@pytest.mark.v41
@pytest.mark.delete_objects
@allure.parent_suite(suites.SUT_WRK_DELETE_OBJECTS)
@pytest.mark.parametrize(
    # "obj_type, obj_amount, col_amount",
    # [(item, 1, 3) for item in object_dav_list] + [(item, 5, 5) for item in object_dav_list],
    "obj_amount, col_amount",
    [(1, 3), (5, 5)],
)
def _test_positive_worker_objects_linked_many_collections_after_deleting_multi_collections_leave_1_collection(
        logger,
        create_collections,
        create_objects_linked_collection,
        delete_collections,
        data,
        headers,
        verify_deleted_items,
        verify_exist_caldav_object,
        verify_linked_collection_objects,
        # obj_type,
        obj_amount,
        col_amount,
):
    obj_type = random.choice(object_dav_list)
    # obj_amount = 1
    # col_amount = 3
    user_email = data.user
    resp_post = create_collections(col_amount)
    col_id = resp_post["data"][0]["id"]
    col_id_2 = resp_post["data"][1]["id"]
    cal_uri_3 = resp_post["data"][-1]["calendar_uri"]

    object_items = []
    for _ in range(obj_amount):
        # Create linked_collection
        object_type = data.object_types.dav[obj_type]
        objects_data = create_objects_linked_collection(
            object_type, collection_id=col_id, clean_data=False
        )
        object_items.append(objects_data["data"][0])

    # Create another linked collection
    item_list = [item for item in resp_post["data"][1:]]

    linked_post_list = [
        dict(
            collection_id=col["id"],
            object_type=item["object_type"],
            object_uid=item["object_uid"],
            object_href=item.get("object_href", ""),
        )
        for item in object_items
        for col in item_list
    ]

    get_items = len(linked_post_list)
    chunk_size = 50
    item_list_chunked = (
        linked_post_list[i: i + chunk_size] for i in range(0, get_items, chunk_size)
    )

    linked_data_list = dict(data=[])
    for linked_post in item_list_chunked:
        resp_linked = Services(headers).linked_collection_objects.post(
            json=dict(data=linked_post),
            step=PREREQUISITE,
            check_code=201,
        )
        linked_data_list["data"].extend(resp_linked.json()["data"])

    # Delete collection
    payload_delete = dict(
        data=[dict(id=item["id"]) for item in resp_post["data"][0:-1]]
    )
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=2,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=[col_id, col_id_2],
        retries_count=retries_count
    )["retries_count"]

    for item in object_items:
        object_href_03 = f"{data.url.dir_calendarserver}{user_email}/{cal_uri_3}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_3,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_03}</d:href>",
            check_code=207,
            retries_count=retries_count
        )["retries_count"]

        retries_count = verify_linked_collection_objects(
            item, linked_data_list, object_href_03, retries_count=retries_count
        )["retries_count"]


@pytest.mark.v41
@pytest.mark.delete_objects
@allure.parent_suite(suites.SUT_WRK_DELETE_OBJECTS)
@pytest.mark.parametrize("col_amount", [3, 5])
def _test_positive_worker_multi_objects_linked_many_collections_after_deleting_multi_collections_leave_1_collection(
        logger,
        create_collections,
        create_objects_linked_collection,
        delete_collections,
        data,
        headers,
        verify_deleted_items,
        verify_exist_caldav_object,
        verify_linked_collection_objects,
        col_amount,
):
    obj_type = random.choice(object_dav_list)
    obj_amount = 10
    user_email = data.user
    resp_post = create_collections(col_amount)
    col_id = resp_post["data"][0]["id"]
    col_id_2 = resp_post["data"][1]["id"]
    cal_uri_3 = resp_post["data"][-1]["calendar_uri"]

    object_items = []
    for _ in range(obj_amount):
        # Create linked_collection
        object_type = data.object_types.dav[obj_type]
        objects_data = create_objects_linked_collection(
            object_type, collection_id=col_id, clean_data=False
        )
        object_items.append(objects_data["data"][0])

    # Create another linked collection
    item_list = [item for item in resp_post["data"][1:]]

    linked_post_list = [
        dict(
            collection_id=col["id"],
            object_type=item["object_type"],
            object_uid=item["object_uid"],
            object_href=item.get("object_href", ""),
        )
        for item in object_items
        for col in item_list
    ]

    get_items = len(linked_post_list)
    chunk_size = 50
    item_list_chunked = (
        linked_post_list[i: i + chunk_size] for i in range(0, get_items, chunk_size)
    )

    linked_data_list = dict(data=[])
    for linked_post in item_list_chunked:
        resp_linked = Services(headers).linked_collection_objects.post(
            dict(data=linked_post),
            step=PREREQUISITE,
            check_code=201,
        )
        linked_data_list["data"].extend(resp_linked.json()["data"])

    # Delete collection
    payload_delete = dict(
        data=[dict(id=item["id"]) for item in resp_post["data"][0:-1]]
    )
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=2,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=[col_id, col_id_2],
        retries_count=retries_count
    )["retries_count"]

    for item in object_items:
        object_href_03 = f"{data.url.dir_calendarserver}{user_email}/{cal_uri_3}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_3,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_03}</d:href>",
            check_code=207,
            retries_count=retries_count
        )["retries_count"]

        retries_count = verify_linked_collection_objects(
            item, linked_data_list, object_href_03, retries_count=retries_count
        )["retries_count"]


@pytest.mark.v41
@pytest.mark.delete_objects
@allure.parent_suite(suites.SUT_WRK_DELETE_OBJECTS)
@pytest.mark.parametrize(
    # "obj_type, obj_amount",
    # [(item, 1) for item in object_dav_list] + [(item, 5) for item in object_dav_list],
    "obj_amount",
    (1, 5),
)
def _test_positive_worker_objects_linked_inside_collections_tree_after_deleting_parent_collection(
        logger,
        post_collections,
        create_objects_linked_collection,
        delete_collections,
        data,
        headers,
        get_omni_calendar_uri,
        verify_deleted_items,
        verify_exist_caldav_object,
        verify_linked_collection_objects,
        # obj_type,
        obj_amount,
        # col_amount
):
    # obj_type = "NOTE"
    obj_type = random.choice(object_dav_list)
    # obj_amount = 1
    user_email = data.user
    # Verify object
    omni_cal_uri = get_omni_calendar_uri()
    max_level = 7
    resp_post = dict(data=[])
    parent_id = 0
    for index in range(max_level):
        resp = post_collections(
            dict(data=[Services().collections.model.required(parent_id=parent_id)])
        )
        parent_id = resp["data"][0]["id"]
        resp_post["data"].append(resp["data"][0])

    parent_order = random_util.random_int_min_max(0, max_level - 2)
    child_order = random_util.random_int_min_max(parent_order, max_level - 1)

    parent_col = resp_post["data"][parent_order]
    child_col = resp_post["data"][child_order]

    col_id = parent_col["id"]
    cal_uri_01 = parent_col["calendar_uri"]
    col_id_02 = child_col["id"]

    object_items = []
    for _ in range(obj_amount):
        # Create linked_collection
        object_type = data.object_types.dav[obj_type]
        objects_data = create_objects_linked_collection(
            object_type,
            collection_id=col_id,
            clean_data=False,
            collection_name=parent_col["name"],
        )
        object_items.append(objects_data["data"][0])

    # Create another linked collection
    resp_linked = Services(headers).linked_collection_objects.post(
        dict(
            data=[
                dict(
                    collection_id=col_id_02,
                    object_type=item["object_type"],
                    object_uid=item["object_uid"],
                    object_href=item.get("object_href", ""),
                )
                for item in object_items
            ]
        ),
        step=PREREQUISITE,
        check_code=201,
    )

    linked_data_list = resp_linked.json()

    # Delete collection
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id,
        retries_count=retries_count
    )["retries_count"]

    for item in object_items:
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_01,
            object_uid=item["object_uid"],
            message=f"<s:message>Node with name '{cal_uri_01}' could not be found</s:message>",
            check_code=404,
            retries_count=retries_count
        )["retries_count"]

        object_href_02 = f"{data.url.dir_calendarserver}{user_email}/{omni_cal_uri}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=omni_cal_uri,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_02}</d:href>",
            check_code=207,
            retries_count=retries_count
        )["retries_count"]

        retries_count = verify_linked_collection_objects(
            item, linked_data_list, object_href_02, retries_count=retries_count
        )["retries_count"]


@pytest.mark.v41
@pytest.mark.delete_objects
@allure.parent_suite(suites.SUT_WRK_DELETE_OBJECTS)
@pytest.mark.parametrize(
    # "obj_type, obj_amount",
    # [(item, 1) for item in object_dav_list] + [(item, 5) for item in object_dav_list],
    "obj_amount",
    (1, 5),
)
def _test_positive_worker_objects_linked_inside_collections_tree_after_deleting_child_collection(
        logger,
        post_collections,
        create_objects_linked_collection,
        delete_collections,
        data,
        headers,
        verify_deleted_items,
        verify_exist_caldav_object,
        verify_linked_collection_objects,
        # obj_type,
        obj_amount,
        # col_amount
):
    # obj_type = "NOTE"
    obj_type = random.choice(object_dav_list)
    # obj_amount = 1
    user_email = data.user
    max_level = 7
    resp_post = dict(data=[])
    parent_id = 0
    for index in range(max_level):
        resp = post_collections(
            dict(data=[Services().collections.model.required(parent_id=parent_id)])
        )
        parent_id = resp["data"][0]["id"]
        resp_post["data"].append(resp["data"][0])

    parent_order = random_util.random_int_min_max(0, max_level - 2)
    child_order = random_util.random_int_min_max(parent_order, max_level - 1)

    parent_col = resp_post["data"][parent_order]
    child_col = resp_post["data"][child_order]

    col_id = child_col["id"]
    cal_uri_01 = child_col["calendar_uri"]
    col_id_02 = parent_col["id"]
    cal_uri_02 = parent_col["calendar_uri"]

    object_items = []
    for _ in range(obj_amount):
        # Create linked_collection
        object_type = data.object_types.dav[obj_type]
        objects_data = create_objects_linked_collection(
            object_type,
            collection_id=col_id,
            clean_data=False,
            collection_name=child_col["name"],
        )
        object_items.append(objects_data["data"][0])

    # Create another linked collection
    resp_linked = Services(headers).linked_collection_objects.post(
        dict(
            data=[
                dict(
                    collection_id=col_id_02,
                    object_type=item["object_type"],
                    object_uid=item["object_uid"],
                    object_href=item.get("object_href", ""),
                )
                for item in object_items
            ]
        ),
        step=PREREQUISITE,
        check_code=201,
    )

    linked_data_list = resp_linked.json()

    # Delete collection
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id,
        retries_count=retries_count
    )["retries_count"]

    for item in object_items:
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_01,
            object_uid=item["object_uid"],
            message=f"<s:message>Node with name '{cal_uri_01}' could not be found</s:message>",
            check_code=404,
            retries_count=retries_count
        )["retries_count"]

        object_href_02 = f"{data.url.dir_calendarserver}{user_email}/{cal_uri_02}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_02,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_02}</d:href>",
            check_code=207,
            retries_count=retries_count
        )["retries_count"]

        retries_count = verify_linked_collection_objects(
            item, linked_data_list, object_href_02, retries_count=retries_count
        )["retries_count"]


@pytest.mark.v41
@pytest.mark.delete_objects
@allure.parent_suite(suites.SUT_WRK_DELETE_OBJECTS)
def _test_positive_worker_objects_linked_outside_collections_tree_after_deleting_outside_collection(
        logger,
        create_collections,
        post_collections,
        create_objects_linked_collection,
        delete_collections,
        data,
        headers,
        verify_deleted_items,
        verify_exist_caldav_object,
        verify_linked_collection_objects,
):
    obj_type = random.choice(object_dav_list)
    obj_amount = 1
    user_email = data.user
    max_level = 7
    resp_post = dict(data=[])
    parent_id = 0
    for index in range(max_level):
        resp = post_collections(
            dict(data=[Services().collections.model.required(parent_id=parent_id)])
        )
        parent_id = resp["data"][0]["id"]
        resp_post["data"].append(resp["data"][0])

    resp_post_outside = create_collections()
    outside_col = resp_post_outside["data"][0]
    col_id = outside_col["id"]
    cal_uri_01 = outside_col["calendar_uri"]

    child_order = random_util.random_int_min_max(1, max_level - 1)
    child_col = resp_post["data"][child_order]
    col_id_02 = child_col["id"]
    cal_uri_02 = child_col["calendar_uri"]

    object_items = []
    for _ in range(obj_amount):
        # Create linked_collection
        object_type = data.object_types.dav[obj_type]
        objects_data = create_objects_linked_collection(
            object_type,
            collection_id=col_id,
            clean_data=False,
            collection_name=child_col["name"],
        )
        object_items.append(objects_data["data"][0])

    # Create another linked collection
    resp_linked = Services(headers).linked_collection_objects.post(
        dict(
            data=[
                dict(
                    collection_id=col_id_02,
                    object_type=item["object_type"],
                    object_uid=item["object_uid"],
                    object_href=item.get("object_href", ""),
                )
                for item in object_items
            ]
        ),
        step=PREREQUISITE,
        check_code=201,
    )

    linked_data_list = resp_linked.json()

    # Delete collection
    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)
    retries_count = 0

    # Verify collection
    retries_count = verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id,
        retries_count=retries_count
    )["retries_count"]

    for item in object_items:
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_01,
            object_uid=item["object_uid"],
            message=f"<s:message>Node with name '{cal_uri_01}' could not be found</s:message>",
            check_code=404,
            retries_count=retries_count
        )["retries_count"]

        cal_href = f"{data.url.dir_calendarserver}{user_email}/{cal_uri_02}/"
        cal_obj = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_02,
            message=f"<d:href>{cal_href}</d:href>",
            check_code=207,
            retries_count=retries_count
        )
        retries_count = cal_obj["retries_count"]

        expected_cal_name = "/".join(
            [
                item["name"]
                for idx, item in enumerate(resp_post["data"])
                if idx <= child_order
            ]
        )
        cal_name = string_util.get_content_from_xml(
            cal_obj["data"]["resp"].content, "{DAV:}displayname"
        )[0]
        response_util.check_data_equals(cal_name, expected_cal_name)

        object_href_02 = f"{data.url.dir_calendarserver}{user_email}/{cal_uri_02}/{item['object_uid']}.ics"
        retries_count = verify_exist_caldav_object(
            user_email=user_email,
            calendar_uri=cal_uri_02,
            object_uid=item["object_uid"],
            message=f"<d:href>{object_href_02}</d:href>",
            check_code=207,
            retries_count=retries_count
        )["retries_count"]

        retries_count = verify_linked_collection_objects(
            item, linked_data_list, object_href_02, retries_count=retries_count
        )["retries_count"]
