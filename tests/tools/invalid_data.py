import datetime
import json
import os
import pathlib
import random
import time
import uuid

import allure
import pytest

from src.consts.project import INVALID_DIR
from src.consts.steps_definition import PREREQUISITE, CLEAN
from src.obj.email_info import MailBoxes
from src.obj.object_enum import ObjectsModel
from src.obj.object_query import QueryParams
from src.utils import response_util, datetime_util, random_util

pytestmark = [
    allure.parent_suite("Tools"),
    allure.suite("Invalid data")
]

object_types = ObjectsModel.trashes().dict
total_invalid_data = []


# ------ #
# WORKER #
# ------ #

# PT 184357766
# 2. Workers collect the links if the object does not exist/invalid executes every 24 hours.
# 3. Worker deletes invalid link collected above and runs every 5 minutes.


@pytest.fixture(scope="module", autouse=True)
def create_invalid_data_file(data, runtime_profile):
    yield
    env = data["env"]
    if runtime_profile["clean_data"]:
        for file in pathlib.Path(INVALID_DIR).glob(f"{env}_1_*.json"):
            os.remove(file)
    time.sleep(1)

    if total_invalid_data:
        datetime_now = datetime.datetime.now().strftime('%d%m%y_%H%M%S')
        path = INVALID_DIR / f"{env}_0_{data.username.split('.')[-1]}_{datetime_now}.json"
        if not pathlib.Path.is_dir(INVALID_DIR):
            pathlib.Path.mkdir(INVALID_DIR)
        with path.open("w+") as _f:
            _f.writelines(json.dumps(total_invalid_data))


def test_delete_object(logger, data, access_token, runtime_profile, delete_objects):
    env = data["env"]
    headers = None
    email = None
    # Opening JSON file
    for file in pathlib.Path(INVALID_DIR).glob(f"{env}*.json"):
        with open(file) as f:
            data_json = json.load(f)
        for item in data_json:
            user = item["email"]
            logger.info(f"{'-' * 5} Checking user: {user} {'-' * 5}")
            real_objects = "Real" if (item.get('real_objects', False) is True) else "Fake"
            logger.info(f"- Object {item['object_type']!r} with object_uid = '{item['object_uid']}' ({real_objects})")
            if item.get('real_objects', False):
                headers, email = access_token(user=user) if email != user else (headers, email)
                object_type = item['object_type']
                objects_data = item
                delete_objects(object_type, objects_data, user_headers=headers, username=email, not_trash=True)
            logger.info('-' * 30)


def rename_file(file):
    old_name = file.name
    new_name = INVALID_DIR / f"{old_name.split('_')[0]}_1_{'_'.join(old_name.split('_')[2:])}"
    os.rename(file, new_name)


def test_worker_verify(logger, data, access_token, runtime_profile, verify_deleted_items, verify_remain_items):
    env = data["env"]
    file_name = f"{env}*.json"
    headers = None
    email = None
    result = [True]

    # Opening JSON file
    for file in pathlib.Path(INVALID_DIR).glob(file_name):
        with open(file) as f:
            data_json = json.load(f)
        result_file = [True]
        query_params = QueryParams(1100, modified_gte=0, modified_lt=0)
        for item in data_json:
            # if item["email"] != "auto763e90_debug_01@flouat.net":
            #     continue
            user = item["email"]
            role = "member" if (item.get('is_member', False) is True) else "owner"
            logger.info(f"{'-' * 5} Checking user: {user} ({role}) {'-' * 5}")
            real_objects = "Real" if (item.get('real_objects', False) is True) else "Fake"
            valid_objects = "VALID" if (item.get('is_valid', False) is True) else "INVALID"
            logger.info(f"- [{real_objects}] {item['object_type']!r} with object_uid = '{item['object_uid']}'")
            logger.info(f"- Collection ID: {item.get('collection_id', 0)}")
            logger.info(f"- Data is {valid_objects}")
            logger.info(f"- Created by: {item.get('created_by', 'owner')}")
            logger.info(f"- Deleted by: {item.get('deleted_by', 'owner')}")
            logger.info(f"- From {item['start_time']} to {item['end_time']}")
            cronjob_data = (
                "- Data: {" + f'"email": "{user}", {str(item["object_uid"]).lstrip("{").rstrip("}")}' + "}"
                if item['object_type'] == 'EMAIL'
                else "- Data: {" + f'"email": "{user}", "object_uid": "{str(item["object_uid"])}"' + "}"
            )
            logger.info(cronjob_data)
            query_params.modified_gte = item["start_time"]
            query_params.modified_lt = item["end_time"]
            headers, email = access_token(user=user) if email != user else (headers, email)
            for api, values in item["related_data"].items():
                if not values or values == ['[~~missing-key-id~~]']:
                    continue
                check_params = dict(
                    api_url=f"{data.url.v4}/{api}",
                    user_headers=headers,
                    amount=len(values),
                    modified_gte=item["start_time"],
                    ids=values,
                    retries=1
                )
                deleted_result = (
                    verify_deleted_items(**check_params) if not item.get("is_valid", False)
                    else verify_remain_items(**check_params)
                )
                result_file.append(deleted_result)
            logger.info('-' * 30)
        result.append(all(result_file))
        if not result_file:
            rename_file(file)
    assert_value = "PASSED" if all(result) else "FAILED"
    response_util.check_data_equals(assert_value, "PASSED")


# ------------ #
# INVALID DATA #
# ------------ #

collection_object = None


# @pytest.mark.parametrize("amount", (1, 10))
def test_negative_create_invalid_data_BOOKMARK(
        logger,
        data,
        user_test,
        get_default_folder,
        create_objects,
        create_objects_linked_collection,
        create_objects_kanban_card,
        delete_objects,
        runtime_profile,
        create_invalid_linked_collection_objects,
        create_invalid_kanban_cards,
        create_invalid_linked_objects,
        # amount
):
    object_type = object_types.BOOKMARK
    amount = runtime_profile["amount"]
    real_objects = runtime_profile["real_objects"]
    valid_objects = runtime_profile["valid_objects"]
    global collection_object
    collection_object = col_id, cal_uri = (
        get_default_folder()
        if not collection_object else collection_object
    )
    # Create linked collection and kanban_card
    objects_data = create_objects_kanban_card(
        object_type, collection_id=col_id, amount=1, real_objects=real_objects)["data"]

    linked_collection = [item["linked_collection"] for item in objects_data]
    kanban_card = [item["kanban_card"] for item in objects_data]

    # Create linked collection object
    create_invalid_linked_collection_objects(user_test, objects_data, linked_collection, amount)

    # Create kanban card
    create_invalid_kanban_cards(user_test, objects_data, col_id, kanban_card, amount)

    # Create linked object
    linked_obj = []
    create_invalid_linked_objects(
        user_test, object_type, objects_data, linked_obj, amount, real_objects
    )

    if not valid_objects:
        delete_objects(object_type, objects_data, not_trash=True)

    all_data = linked_collection + kanban_card + linked_obj

    invalid_data = {
        "email": data.user,
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "start_time": sorted([item["updated_date"] for item in all_data])[0],
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-objects": [item["id"] for item in linked_collection],
            "kanban-cards": [item["id"] for item in kanban_card],
            "linked-objects": [item["id"] for item in linked_obj]
        }
    }
    collect_invalid_data(logger, invalid_data)


# @pytest.mark.parametrize("amount", (1, 10))
def test_negative_create_invalid_data_CONTACT(
        logger,
        data,
        user_test,
        get_default_folder,
        create_objects,
        create_objects_linked_collection,
        create_objects_kanban_card,
        delete_objects,
        runtime_profile,
        create_invalid_linked_collection_objects,
        create_invalid_kanban_cards,
        create_invalid_linked_objects,
        create_invalid_trashes,
        # amount
):
    object_type = object_types.CONTACT
    amount = runtime_profile["amount"]
    real_objects = runtime_profile["real_objects"]
    valid_objects = runtime_profile["valid_objects"]
    global collection_object
    collection_object = col_id, cal_uri = (
        get_default_folder()
        if not collection_object else collection_object
    )
    # Create linked collection and kanban_card
    objects_data = create_objects_kanban_card(
        object_type, collection_id=col_id, amount=1, real_objects=real_objects)["data"]

    linked_collection = [item["linked_collection"] for item in objects_data]
    kanban_card = [item["kanban_card"] for item in objects_data]

    # Create linked collection object
    create_invalid_linked_collection_objects(user_test, objects_data, linked_collection, amount)

    # Create kanban card
    create_invalid_kanban_cards(user_test, objects_data, col_id, kanban_card, amount)

    # Create linked object
    linked_obj = []
    create_invalid_linked_objects(
        user_test, object_type, objects_data, linked_obj, amount, real_objects
    )

    # Trash object
    trash = []
    create_invalid_trashes(user_test, objects_data, trash)

    if real_objects and not valid_objects:
        delete_objects(object_type, objects_data, not_trash=True)

    all_data = linked_collection + kanban_card + linked_obj + trash

    invalid_data = {
        "email": data.user,
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "start_time": sorted([item["updated_date"] for item in all_data])[0],
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-objects": [item["id"] for item in linked_collection],
            "kanban-cards": [item["id"] for item in kanban_card],
            "linked-objects": [item["id"] for item in linked_obj],
            "trashes": [item["id"] for item in trash],
        }
    }
    collect_invalid_data(logger, invalid_data)


# @pytest.mark.parametrize("amount", (1, 10))
def test_negative_create_invalid_data_TODO(
        logger,
        data,
        user_test,
        get_default_folder,
        create_objects,
        create_objects_linked_collection,
        create_objects_kanban_card,
        delete_objects,
        generate_order_number,
        get_order_todos,
        put_sort_todos,
        check_status_object_orders,
        runtime_profile,
        create_invalid_linked_collection_objects,
        create_invalid_kanban_cards,
        create_invalid_linked_objects,
        create_invalid_sort_todos,
        create_invalid_trashes,
        # amount,
):
    object_type = object_types.TODO
    amount = runtime_profile["amount"]
    real_objects = runtime_profile["real_objects"]
    valid_objects = runtime_profile["valid_objects"]
    global collection_object
    collection_object = col_id, cal_uri = (
        get_default_folder()
        if not collection_object else collection_object
    )
    # Create linked collection and kanban_card
    objects_data = create_objects_kanban_card(
        object_type, collection_id=col_id, amount=1, real_objects=real_objects)["data"]

    linked_collection = [item["linked_collection"] for item in objects_data]
    kanban_card = [item["kanban_card"] for item in objects_data]

    # Create linked collection object
    create_invalid_linked_collection_objects(user_test, objects_data, linked_collection, amount)

    # Create kanban card
    create_invalid_kanban_cards(user_test, objects_data, col_id, kanban_card, amount)

    # Create linked object
    linked_obj = []
    create_invalid_linked_objects(
        user_test, object_type, objects_data, linked_obj, amount, real_objects
    )

    # Create sort object
    sort_todos = []
    create_invalid_sort_todos(None, objects_data, sort_todos, amount, linked_collection[0]["updated_date"])

    # Trash object
    trash = []
    create_invalid_trashes(user_test, objects_data, trash)

    if real_objects and not valid_objects:
        delete_objects(object_type, objects_data, not_trash=True)

    all_data = linked_collection + kanban_card + linked_obj + sort_todos + trash

    invalid_data = {
        "email": data.user,
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "start_time": sorted([item["updated_date"] for item in all_data])[0],
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-objects": [item["id"] for item in linked_collection],
            "kanban-cards": [item["id"] for item in kanban_card],
            "linked-objects": [item["id"] for item in linked_obj],
            "todos/order": [item["id"] for item in sort_todos],
            "trashes": [item["id"] for item in trash],
        }
    }
    collect_invalid_data(logger, invalid_data)


# @pytest.mark.parametrize("amount", (1, 10))
def test_negative_create_invalid_data_NOTE(
        logger,
        data,
        user_test,
        get_default_folder,
        create_objects,
        create_objects_linked_collection,
        create_objects_kanban_card,
        delete_objects,
        runtime_profile,
        create_invalid_linked_collection_objects,
        create_invalid_kanban_cards,
        create_invalid_linked_objects,
        create_invalid_trashes,
        # amount,
):
    object_type = object_types.NOTE
    amount = runtime_profile["amount"]
    real_objects = runtime_profile["real_objects"]
    valid_objects = runtime_profile["valid_objects"]
    global collection_object
    collection_object = col_id, cal_uri = (
        get_default_folder()
        if not collection_object else collection_object
    )
    # Create linked collection and kanban_card
    objects_data = create_objects_kanban_card(
        object_type, collection_id=col_id, amount=1, real_objects=real_objects)["data"]

    linked_collection = [item["linked_collection"] for item in objects_data]
    kanban_card = [item["kanban_card"] for item in objects_data]

    # Create linked collection object
    create_invalid_linked_collection_objects(user_test, objects_data, linked_collection, amount)

    # Create kanban card
    create_invalid_kanban_cards(user_test, objects_data, col_id, kanban_card, amount)

    # Create linked object
    linked_obj = []
    create_invalid_linked_objects(
        user_test, object_type, objects_data, linked_obj, amount, real_objects
    )

    # Trash object
    trash = []
    create_invalid_trashes(user_test, objects_data, trash)

    if real_objects and not valid_objects:
        delete_objects(object_type, objects_data, not_trash=True)

    all_data = linked_collection + kanban_card + linked_obj + trash

    invalid_data = {
        "email": data.user,
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "start_time": sorted([item["updated_date"] for item in all_data])[0],
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-objects": [item["id"] for item in linked_collection],
            "kanban-cards": [item["id"] for item in kanban_card],
            "linked-objects": [item["id"] for item in linked_obj],
            "trashes": [item["id"] for item in trash],
        }
    }
    collect_invalid_data(logger, invalid_data)


# @pytest.mark.parametrize("amount", (1, 10))
def test_negative_create_invalid_data_EVENT(
        logger,
        data,
        user_test,
        get_default_folder,
        create_objects,
        create_objects_linked_collection,
        create_objects_kanban_card,
        delete_objects,
        runtime_profile,
        create_invalid_linked_collection_objects,
        create_invalid_kanban_cards,
        create_invalid_linked_objects,
        create_invalid_trashes,
        # amount
):
    object_type = object_types.EVENT
    amount = runtime_profile["amount"]
    real_objects = runtime_profile["real_objects"]
    valid_objects = runtime_profile["valid_objects"]
    global collection_object
    collection_object = col_id, cal_uri = (
        get_default_folder()
        if not collection_object else collection_object
    )
    # Create linked collection and kanban_card
    objects_data = create_objects_kanban_card(
        object_type, collection_id=col_id, amount=1, real_objects=real_objects)["data"]

    linked_collection = [item["linked_collection"] for item in objects_data]
    kanban_card = [item["kanban_card"] for item in objects_data]

    # Create linked collection object
    create_invalid_linked_collection_objects(user_test, objects_data, linked_collection, amount)

    # Create kanban card
    create_invalid_kanban_cards(user_test, objects_data, col_id, kanban_card, amount)

    # Create linked object
    linked_obj = []
    create_invalid_linked_objects(
        user_test, object_type, objects_data, linked_obj, amount, real_objects
    )

    # Trash object
    trash = []
    create_invalid_trashes(user_test, objects_data, trash)

    if real_objects and not valid_objects:
        delete_objects(object_type, objects_data, not_trash=True)

    all_data = linked_collection + kanban_card + linked_obj + trash

    invalid_data = {
        "email": data.user,
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "start_time": sorted([item["updated_date"] for item in all_data])[0],
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-objects": [item["id"] for item in linked_collection],
            "kanban-cards": [item["id"] for item in kanban_card],
            "linked-objects": [item["id"] for item in linked_obj],
            "trashes": [item["id"] for item in trash],
        }
    }
    collect_invalid_data(logger, invalid_data)


# @pytest.mark.parametrize("amount", (1, 10))
def test_negative_create_invalid_data_EMAIL(
        logger,
        data,
        user_test,
        fake_user,
        get_default_folder,
        create_objects,
        create_objects_linked_collection,
        create_objects_kanban_card,
        delete_objects,
        runtime_profile,
        random_objects_data,
        user_send_mail,
        send_email,
        get_email_list,
        delete_email,
        clean_data_api,
        create_invalid_linked_collection_objects,
        create_invalid_kanban_cards,
        create_invalid_linked_objects,
        connect_imap_receiver,
        connect_smtp_user01
        # amount
):
    object_type = object_types.EMAIL
    amount = runtime_profile["amount"]
    real_objects = runtime_profile["real_objects"]
    valid_objects = runtime_profile["valid_objects"]
    object_uid = random_objects_data(object_type="EMAIL")["object_uid"]
    receiver_headers, receiver_email = user_send_mail["receiver"]
    _, sender_email_01 = user_send_mail["user01"]

    random_string = random_util.random_str_by_len()

    subject = f"Test manual rule on IMAP server {random_string}"
    content = f"Test content {random_string} ({datetime_util.format_datetime_now()})"

    if real_objects and not valid_objects:
        clean_data_api(endpoint="manual_rules", user_headers=receiver_headers)

        # Send email
        send_email(connect_smtp_user01, subject=subject, content=content)

        # Verify email in mailbox
        received_email = get_email_list(connect_imap_receiver, MailBoxes.INBOX)[-1]
        object_uid = received_email["object_uid"]

    global collection_object
    collection_object = col_id, cal_uri = (
        get_default_folder()
        if not collection_object else collection_object
    )

    # Create linked collection and kanban_card
    objects_data = create_objects_kanban_card(
        object_type,
        collection_id=col_id,
        amount=1,
        real_objects=True,
        object_uid=object_uid,
        payload=dict(data=[
            {
                'object_uid': object_uid,
                'object_type': object_type,
                'from': [{'email': sender_email_01}],
                'to': [{'email': receiver_email}],
                'snippet': subject
            }
        ])
    )["data"]

    metadata_email = [item for item in objects_data]
    linked_collection = [item["linked_collection"] for item in objects_data]
    kanban_card = [item["kanban_card"] for item in objects_data]

    # Create linked collection object
    create_invalid_linked_collection_objects(user_test, objects_data, linked_collection, amount)

    # Create kanban card
    create_invalid_kanban_cards(user_test, objects_data, col_id, kanban_card, amount)

    # Create linked object
    linked_obj = []
    create_invalid_linked_objects(
        user_test, object_type, objects_data, linked_obj, amount, real_objects
    )

    # Create contact history
    logger.info("- [Create] Contact history")
    payload_histories_01 = dict(data=[
        user_test.histories.model.required(
            destination_object_uid=obj["object_uid"],
            destination_object_type=obj["object_type"],
            destination_object_href=obj.get("object_href", None)
        ) for obj in objects_data
    ])
    histories_01 = user_test.histories.post(
        payload_histories_01, step=PREREQUISITE)["data"]

    # Create email tracking
    logger.info("- [Create] Email tracking")
    payload_tracking_01 = dict(data=[
        user_test.trackings.model.required(
            emails=[dict(email=fake_user())],
            object_uid=item["object_uid"],
            object_type=item["object_type"],
            message_id=str(uuid.uuid1())
        ) for item in objects_data
    ])
    tracking_01 = user_test.trackings.post(
        payload_tracking_01, step=PREREQUISITE)["data"]

    if real_objects and not valid_objects:
        # Clear email in mailbox
        delete_email(connect_imap_receiver, subject)

    all_data = (
            linked_collection + kanban_card + linked_obj + histories_01 + tracking_01 + metadata_email
    )

    invalid_data = {
        "email": data.user,
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "start_time": sorted([item["updated_date"] for item in all_data])[0],
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-objects": [item["id"] for item in linked_collection],
            "kanban-cards": [item["id"] for item in kanban_card],
            "linked-objects": [item["id"] for item in linked_obj],
            "histories": [item["id"] for item in histories_01],
            "trackings": [item["id"] for item in tracking_01],
            "metadata-emails": [item["id"] for item in metadata_email],
        }
    }
    collect_invalid_data(logger, invalid_data)


# @pytest.mark.parametrize("amount", (1, 10))
def test_negative_create_invalid_data_FILE(
        logger,
        data,
        user_test,
        get_default_folder,
        create_objects,
        create_objects_linked_collection,
        create_objects_kanban_card,
        delete_objects,
        runtime_profile,
        create_invalid_linked_collection_objects,
        create_invalid_kanban_cards,
        create_invalid_linked_objects,
        # amount
):
    object_type = object_types.FILE
    amount = runtime_profile["amount"]
    real_objects = runtime_profile["real_objects"]
    valid_objects = runtime_profile["valid_objects"]
    global collection_object
    collection_object = col_id, cal_uri = (
        get_default_folder()
        if not collection_object else collection_object
    )
    # Create linked collection and kanban_card
    objects_data = create_objects_kanban_card(
        object_type, collection_id=col_id, amount=1, real_objects=real_objects)["data"]

    linked_collection = [item["linked_collection"] for item in objects_data]
    kanban_card = [item["kanban_card"] for item in objects_data]

    # Create linked collection object
    create_invalid_linked_collection_objects(user_test, objects_data, linked_collection, amount)

    # Create kanban card
    create_invalid_kanban_cards(user_test, objects_data, col_id, kanban_card, amount)

    # Create linked object
    linked_obj = []
    create_invalid_linked_objects(
        user_test, object_type, objects_data, linked_obj, amount, real_objects
    )

    if not valid_objects:
        delete_objects(object_type, objects_data, not_trash=True)

    all_data = linked_collection + kanban_card + linked_obj

    invalid_data = {
        "email": data.user,
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "start_time": sorted([item["updated_date"] for item in all_data])[0],
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-objects": [item["id"] for item in linked_collection],
            "kanban-cards": [item["id"] for item in kanban_card],
            "linked-objects": [item["id"] for item in linked_obj],
        }
    }
    collect_invalid_data(logger, invalid_data)


# ------------------ #
# INVALID DATA SHARE #
# ------------------ #

share_object_types = ObjectsModel.collection_comments().dict
user_list = ("owner", "member")
user_role = [(create, delete) for create in user_list for delete in user_list]
shared_collection_object = None


@pytest.mark.parametrize("user", ("owner", "member"))
def test_negative_create_invalid_link_shared_collection_after_delete_collection(
        logger,
        users_data,
        users_share,
        share_collections_to_member,
        create_objects,
        runtime_profile,
        create_objects_kanban_card,
        create_invalid_linked_collection_objects,
        create_invalid_kanban_cards,
        create_invalid_linked_objects,
        create_invalid_trashes,
        delete_objects,
        user,
):
    object_type = random.choice(list(share_object_types.values()))
    amount = runtime_profile["amount"]
    real_objects = runtime_profile["real_objects"]
    valid_objects = runtime_profile["valid_objects"]

    # user = "member"
    is_member = user == "member"

    user_test = users_share[user]
    shared_collection = share_collections_to_member(real_objects=real_objects)

    user_headers = shared_collection[f"{user}_headers"]
    col_id = shared_collection["collection_id"]
    cal_uri = shared_collection[f"{user}_calendar_uri"]
    created_date = shared_collection["shared_collections"][0]["updated_date"]

    collections_instance_member = users_share.member.collections_instance_member.create(
        collection_id=col_id, step=PREREQUISITE
    )["data"]

    # Create linked collection and kanban_card
    objects_data = create_objects_kanban_card(
        object_type, collection_id=col_id, calendar_uri=cal_uri, is_member=is_member, amount=amount,
        user_headers=user_headers, real_objects=real_objects
    )["data"]

    # url_members = [item for item in objects_data] if object_type == object_types.BOOKMARK else []
    linked_collection = [item["linked_collection"] for item in objects_data]
    kanban_card = [item["kanban_card"] for item in objects_data]

    objects_data = ObjectsModel.object_href_replace(
        objects_data,
        owner_email=shared_collection["owner_email"],
        member_email=shared_collection["member_email"],
        owner_calendar_uri=shared_collection["owner_calendar_uri"],
        member_calendar_uri=shared_collection["member_calendar_uri"],
        is_member=is_member
    )

    # Create kanban card
    create_invalid_kanban_cards(user_test, objects_data, col_id, kanban_card, amount, is_member=is_member)

    all_data = linked_collection + kanban_card

    if not valid_objects:
        logger.info(f"- [Delete] Shared collection ({col_id})")
        users_share.owner.collections.post_delete(item_id=col_id, step=CLEAN)

    invalid_data_owner = {
        "email": shared_collection["owner_email"],
        "collection_id": col_id,
        "object_type": "FOLDER",
        "object_id": col_id,
        "object_uid": col_id,
        "object_href": None,
        "is_member": False,
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "created_by": user,
        "deleted_by": user,
        "start_time": created_date,
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-objects": [item["id"] for item in linked_collection],
            "kanbans": [item["kanban_id"] for item in kanban_card] if not is_member else [],
            "kanban-cards": [item["id"] for item in kanban_card] if not is_member else [],
        }
    }
    invalid_data_member = {
        "email": shared_collection["member_email"],
        "collection_id": col_id,
        "object_type": "FOLDER",
        "object_id": col_id,
        "object_uid": col_id,
        "object_href": None,
        "is_member": True,
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "start_time": created_date,
        "created_by": user,
        "deleted_by": user,
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "collections-instance-member": [item["id"] for item in collections_instance_member],
            "linked-collection-object-members": [item["id"] for item in linked_collection],
            "kanbans": [item["kanban_id"] for item in kanban_card] if is_member else [],
            "kanban-cards": [item["id"] for item in kanban_card] if is_member else [],
            # "url-members": [item["id"] for item in url_members] if real_objects else []
        }
    }
    collect_invalid_data(logger, [invalid_data_owner, invalid_data_member])


@pytest.mark.parametrize("user, user_delete", user_role)
def test_negative_create_invalid_link_shared_collection_after_delete_BOOKMARK(
        logger,
        users_data,
        users_share,
        share_collections_to_member,
        create_objects,
        runtime_profile,
        create_objects_kanban_card,
        create_invalid_linked_collection_objects,
        create_invalid_kanban_cards,
        create_invalid_linked_objects,
        create_invalid_trashes,
        delete_objects,
        user,
        user_delete
):
    object_type = share_object_types.BOOKMARK
    amount = runtime_profile["amount"]
    real_objects = runtime_profile["real_objects"]
    valid_objects = runtime_profile["valid_objects"]

    # user = "member"
    # user_delete = "owner"
    is_member = user == "member"
    is_member_delete = user_delete == "member"

    user_test = users_share[user]

    global shared_collection_object
    shared_collection_object = shared_collection = (
        share_collections_to_member(real_objects=real_objects)
        if not shared_collection_object else shared_collection_object
    )

    user_headers = shared_collection[f"{user}_headers"]
    user_email = shared_collection[f"{user}_email"]
    user_delete_email = shared_collection[f"{user_delete}_email"]
    col_id = shared_collection["collection_id"]
    cal_uri = shared_collection[f"{user}_calendar_uri"]
    created_date = shared_collection["shared_collections"][0]["updated_date"]

    # Create linked collection and kanban_card
    objects_data = create_objects_kanban_card(
        object_type, collection_id=col_id, calendar_uri=cal_uri, is_member=is_member, amount=1,
        user_headers=user_headers, real_objects=real_objects
    )["data"]

    # url_members = [item for item in objects_data] if object_type == object_types.BOOKMARK else []
    linked_collection = [item["linked_collection"] for item in objects_data]
    kanban_card = [item["kanban_card"] for item in objects_data]

    objects_data = ObjectsModel.object_href_replace(
        objects_data,
        owner_email=shared_collection["owner_email"],
        member_email=shared_collection["member_email"],
        owner_calendar_uri=shared_collection["owner_calendar_uri"],
        member_calendar_uri=shared_collection["member_calendar_uri"],
        is_member=is_member
    )

    # Create linked collection object
    linked_collection_private = []
    create_invalid_linked_collection_objects(user_test, objects_data, linked_collection_private, amount)

    # Create kanban card
    create_invalid_kanban_cards(user_test, objects_data, col_id, kanban_card, amount, is_member=is_member)

    # Create linked object
    linked_obj = []
    create_invalid_linked_objects(
        user_test, object_type, objects_data, linked_obj, amount, real_objects,
        user_headers=user_headers, username=user_email
    )

    all_data = linked_collection + linked_collection_private + kanban_card + linked_obj

    if real_objects and not valid_objects:
        delete_objects(
            object_type, objects_data, username=user_delete_email, not_trash=True, is_member=is_member_delete)

    linked_collection_owner = (linked_collection + linked_collection_private) if not is_member else linked_collection

    invalid_data_owner = {
        "email": shared_collection["owner_email"],
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "is_member": False,
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "created_by": user,
        "deleted_by": user_delete,
        "start_time": created_date,
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-objects": [item["id"] for item in linked_collection_owner],
            "kanban-cards": [item["id"] for item in kanban_card] if not is_member else [],
            "linked-objects": [item["id"] for item in linked_obj] if not is_member else [],
        }
    }
    invalid_data_member = {
        "email": shared_collection["member_email"],
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "is_member": True,
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "created_by": user,
        "deleted_by": user_delete,
        "start_time": created_date,
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-object-members": [item["id"] for item in linked_collection],
            "linked-collection-objects": [item["id"] for item in linked_collection_private] if is_member else [],
            "kanban-cards": [item["id"] for item in kanban_card] if is_member else [],
            "linked-objects": [item["id"] for item in linked_obj] if is_member else []
        }
    }
    collect_invalid_data(logger, [invalid_data_owner, invalid_data_member])


@pytest.mark.parametrize("user, user_delete", user_role)
def test_negative_create_invalid_link_shared_collection_after_delete_TODO(
        logger,
        users_data,
        users_share,
        share_collections_to_member,
        create_objects,
        runtime_profile,
        create_objects_kanban_card,
        create_invalid_linked_collection_objects,
        create_invalid_kanban_cards,
        create_invalid_linked_objects,
        create_invalid_sort_todos,
        create_invalid_trashes,
        delete_objects,
        user,
        user_delete
):
    object_type = share_object_types.TODO
    amount = runtime_profile["amount"]
    real_objects = runtime_profile["real_objects"]
    valid_objects = runtime_profile["valid_objects"]

    # user = "owner"
    # user_delete = "member"
    is_member = user == "member"
    is_member_delete = user_delete == "member"

    user_test = users_share[user]

    global shared_collection_object
    shared_collection_object = shared_collection = (
        share_collections_to_member(real_objects=real_objects)
        if not shared_collection_object else shared_collection_object
    )

    user_headers = shared_collection[f"{user}_headers"]
    user_email = shared_collection[f"{user}_email"]
    user_delete_email = shared_collection[f"{user_delete}_email"]
    col_id = shared_collection["collection_id"]
    cal_uri = shared_collection[f"{user}_calendar_uri"]
    created_date = shared_collection["shared_collections"][0]["updated_date"]

    # Create linked collection and kanban_card
    objects_data = create_objects_kanban_card(
        object_type, collection_id=col_id, calendar_uri=cal_uri, is_member=is_member, amount=1,
        user_headers=user_headers, real_objects=real_objects
    )["data"]

    linked_collection = [item["linked_collection"] for item in objects_data]
    kanban_card = [item["kanban_card"] for item in objects_data]

    objects_data = ObjectsModel.object_href_replace(
        objects_data,
        owner_email=shared_collection["owner_email"],
        member_email=shared_collection["member_email"],
        owner_calendar_uri=shared_collection["owner_calendar_uri"],
        member_calendar_uri=shared_collection["member_calendar_uri"],
        is_member=is_member
    )

    # Create linked collection object
    linked_collection_private = []
    create_invalid_linked_collection_objects(user_test, objects_data, linked_collection_private, amount)

    # Create kanban card
    create_invalid_kanban_cards(user_test, objects_data, col_id, kanban_card, amount, is_member=is_member)

    # Create linked object
    linked_obj = []
    create_invalid_linked_objects(
        user_test, object_type, objects_data, linked_obj, amount, real_objects,
        user_headers=user_headers, username=user_email
    )

    # Create sort object
    sort_todos = []
    create_invalid_sort_todos(user_headers, objects_data, sort_todos, amount, linked_collection[0]["updated_date"])

    # Trash object
    trash = []
    create_invalid_trashes(user_test, objects_data, trash, is_member=is_member)

    all_data = linked_collection + linked_collection_private + kanban_card + linked_obj + sort_todos + trash

    if real_objects and not valid_objects:
        delete_objects(
            object_type, objects_data, username=user_delete_email, calendar_uri=cal_uri, not_trash=True,
            is_member=is_member_delete
        )

    linked_collection_owner = (linked_collection + linked_collection_private) if not is_member else linked_collection

    invalid_data_owner = {
        "email": shared_collection["owner_email"],
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "is_member": False,
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "created_by": user,
        "deleted_by": user_delete,
        "start_time": created_date,
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-objects": [item["id"] for item in linked_collection_owner],
            "kanban-cards": [item["id"] for item in kanban_card] if not is_member else [],
            "linked-objects": [item["id"] for item in linked_obj] if not is_member else [],
            "todos/order": [item["id"] for item in sort_todos] if not is_member else [],
            "trashes": [item["id"] for item in trash],
        }
    }
    invalid_data_member = {
        "email": shared_collection["member_email"],
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "is_member": True,
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "created_by": user,
        "deleted_by": user_delete,
        "start_time": created_date,
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-object-members": [item["id"] for item in linked_collection],
            "linked-collection-objects": [item["id"] for item in linked_collection_private] if is_member else [],
            "kanban-cards": [item["id"] for item in kanban_card] if is_member else [],
            "linked-objects": [item["id"] for item in linked_obj] if is_member else [],
            "todos/order": [item["id"] for item in sort_todos] if is_member else [],
        }
    }
    collect_invalid_data(logger, [invalid_data_owner, invalid_data_member])


@pytest.mark.parametrize("user, user_delete", user_role)
def test_negative_create_invalid_link_shared_collection_after_delete_NOTE(
        logger,
        users_data,
        users_share,
        share_collections_to_member,
        create_objects,
        runtime_profile,
        create_objects_kanban_card,
        create_invalid_linked_collection_objects,
        create_invalid_kanban_cards,
        create_invalid_linked_objects,
        create_invalid_sort_todos,
        create_invalid_trashes,
        delete_objects,
        user,
        user_delete
):
    object_type = share_object_types.NOTE
    amount = runtime_profile["amount"]
    real_objects = runtime_profile["real_objects"]
    valid_objects = runtime_profile["valid_objects"]

    # user = "member"
    # user_delete = "owner"
    is_member = user == "member"
    is_member_delete = user_delete == "member"

    user_test = users_share[user]

    global shared_collection_object
    shared_collection_object = shared_collection = (
        share_collections_to_member(real_objects=real_objects)
        if not shared_collection_object else shared_collection_object
    )

    user_headers = shared_collection[f"{user}_headers"]
    user_email = shared_collection[f"{user}_email"]
    user_delete_email = shared_collection[f"{user_delete}_email"]
    col_id = shared_collection["collection_id"]
    cal_uri = shared_collection[f"{user}_calendar_uri"]
    created_date = shared_collection["shared_collections"][0]["updated_date"]

    # Create linked collection and kanban_card
    objects_data = create_objects_kanban_card(
        object_type, collection_id=col_id, calendar_uri=cal_uri, is_member=is_member, amount=1,
        user_headers=user_headers, real_objects=real_objects
    )["data"]

    linked_collection = [item["linked_collection"] for item in objects_data]
    kanban_card = [item["kanban_card"] for item in objects_data]

    objects_data = ObjectsModel.object_href_replace(
        objects_data,
        owner_email=shared_collection["owner_email"],
        member_email=shared_collection["member_email"],
        owner_calendar_uri=shared_collection["owner_calendar_uri"],
        member_calendar_uri=shared_collection["member_calendar_uri"],
        is_member=is_member
    )

    # Create linked collection object
    linked_collection_private = []
    create_invalid_linked_collection_objects(user_test, objects_data, linked_collection_private, amount)

    # Create kanban card
    create_invalid_kanban_cards(user_test, objects_data, col_id, kanban_card, amount, is_member=is_member)

    # Create linked object
    linked_obj = []
    create_invalid_linked_objects(
        user_test, object_type, objects_data, linked_obj, amount, real_objects,
        user_headers=user_headers, username=user_email
    )

    # Trash object
    trash = []
    create_invalid_trashes(user_test, objects_data, trash, is_member=is_member)

    all_data = linked_collection + linked_collection_private + kanban_card + linked_obj + trash

    if real_objects and not valid_objects:
        delete_objects(
            object_type, objects_data, username=user_delete_email, calendar_uri=cal_uri, not_trash=True,
            is_member=is_member_delete
        )

    linked_collection_owner = (linked_collection + linked_collection_private) if not is_member else linked_collection

    invalid_data_owner = {
        "email": shared_collection["owner_email"],
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "is_member": False,
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "created_by": user,
        "deleted_by": user_delete,
        "start_time": created_date,
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-objects": [item["id"] for item in linked_collection_owner],
            "kanban-cards": [item["id"] for item in kanban_card] if not is_member else [],
            "linked-objects": [item["id"] for item in linked_obj] if not is_member else [],
            "trashes": [item["id"] for item in trash],
        }
    }
    invalid_data_member = {
        "email": shared_collection["member_email"],
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "is_member": True,
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "created_by": user,
        "deleted_by": user_delete,
        "start_time": created_date,
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-object-members": [item["id"] for item in linked_collection],
            "linked-collection-objects": [item["id"] for item in linked_collection_private] if is_member else [],
            "kanban-cards": [item["id"] for item in kanban_card] if is_member else [],
            "linked-objects": [item["id"] for item in linked_obj] if is_member else [],
        }
    }
    collect_invalid_data(logger, [invalid_data_owner, invalid_data_member])


@pytest.mark.parametrize("user, user_delete", user_role)
def test_negative_create_invalid_link_shared_collection_after_delete_EVENT(
        logger,
        users_data,
        users_share,
        share_collections_to_member,
        create_objects,
        runtime_profile,
        create_objects_kanban_card,
        create_invalid_linked_collection_objects,
        create_invalid_kanban_cards,
        create_invalid_linked_objects,
        create_invalid_sort_todos,
        create_invalid_trashes,
        delete_objects,
        user,
        user_delete
):
    object_type = share_object_types.EVENT
    amount = runtime_profile["amount"]
    real_objects = runtime_profile["real_objects"]
    valid_objects = runtime_profile["valid_objects"]

    # user = "member"
    # user_delete = "owner"
    is_member = user == "member"
    is_member_delete = user_delete == "member"

    user_test = users_share[user]

    global shared_collection_object
    shared_collection_object = shared_collection = (
        share_collections_to_member(real_objects=real_objects)
        if not shared_collection_object else shared_collection_object
    )

    user_headers = shared_collection[f"{user}_headers"]
    user_email = shared_collection[f"{user}_email"]
    user_delete_email = shared_collection[f"{user_delete}_email"]
    col_id = shared_collection["collection_id"]
    cal_uri = shared_collection[f"{user}_calendar_uri"]
    created_date = shared_collection["shared_collections"][0]["updated_date"]

    # Create linked collection and kanban_card
    objects_data = create_objects_kanban_card(
        object_type, collection_id=col_id, calendar_uri=cal_uri, is_member=is_member, amount=1,
        user_headers=user_headers, real_objects=real_objects
    )["data"]

    linked_collection = [item["linked_collection"] for item in objects_data]
    kanban_card = [item["kanban_card"] for item in objects_data]

    objects_data = ObjectsModel.object_href_replace(
        objects_data,
        owner_email=shared_collection["owner_email"],
        member_email=shared_collection["member_email"],
        owner_calendar_uri=shared_collection["owner_calendar_uri"],
        member_calendar_uri=shared_collection["member_calendar_uri"],
        is_member=is_member
    )

    # Create linked collection object
    linked_collection_private = []
    create_invalid_linked_collection_objects(user_test, objects_data, linked_collection_private, amount)

    # Create kanban card
    create_invalid_kanban_cards(user_test, objects_data, col_id, kanban_card, amount, is_member=is_member)

    # Create linked object
    linked_obj = []
    create_invalid_linked_objects(
        user_test, object_type, objects_data, linked_obj, amount, real_objects,
        user_headers=user_headers, username=user_email
    )

    # Trash object
    trash = []
    create_invalid_trashes(user_test, objects_data, trash, is_member=is_member)

    all_data = linked_collection + linked_collection_private + kanban_card + linked_obj + trash

    if real_objects and not valid_objects:
        delete_objects(
            object_type, objects_data, username=user_delete_email, calendar_uri=cal_uri, not_trash=True,
            is_member=is_member_delete
        )

    linked_collection_owner = (linked_collection + linked_collection_private) if not is_member else linked_collection

    invalid_data_owner = {
        "email": shared_collection["owner_email"],
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "is_member": False,
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "created_by": user,
        "deleted_by": user_delete,
        "start_time": created_date,
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-objects": [item["id"] for item in linked_collection_owner],
            "kanban-cards": [item["id"] for item in kanban_card] if not is_member else [],
            "linked-objects": [item["id"] for item in linked_obj] if not is_member else [],
            "trashes": [item["id"] for item in trash],
        }
    }
    invalid_data_member = {
        "email": shared_collection["member_email"],
        "collection_id": col_id,
        "object_type": objects_data[0].get("object_type", "FOLDER"),
        "object_id": objects_data[0].get("id", None),
        "object_uid": objects_data[0].get("object_uid", None),
        "object_href": objects_data[0].get("object_href", None),
        "is_member": True,
        "real_objects": real_objects,
        "is_valid": valid_objects,
        "created_by": user,
        "deleted_by": user_delete,
        "start_time": created_date,
        "end_time": sorted([item["updated_date"] for item in all_data])[-1] + 0.001,
        "related_data": {
            "linked-collection-object-members": [item["id"] for item in linked_collection],
            "linked-collection-objects": [item["id"] for item in linked_collection_private] if is_member else [],
            "kanban-cards": [item["id"] for item in kanban_card] if is_member else [],
            "linked-objects": [item["id"] for item in linked_obj] if is_member else [],
        }
    }
    collect_invalid_data(logger, [invalid_data_owner, invalid_data_member])


def collect_invalid_data(_logger, _invalid_data):
    _invalid_data = [_invalid_data] if not isinstance(_invalid_data, list) else _invalid_data
    for item in _invalid_data:
        total_invalid_data.append(item)
        _logger.info("Data invalid: " + json.dumps(item, indent=2))
