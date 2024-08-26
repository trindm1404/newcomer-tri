import random
import re
import time
import uuid

import pytest

from src.consts.steps_definition import _LOGIN, _OBSERVER, PREREQUISITE, VERIFY
from src.models.backend.real_time_model import ChannelType
from src.obj.email_info import EmailInfo
from src.obj.object_enum import ObjectsModel
from src.routes.base import ChimeServices, Services
from src.utils import (
    DotDict,
    datetime_util,
    dav_util,
    encrypt_util,
    random_util,
    response_util,
    string_util,
)
from src.utils.email_util import ImapServer, SmtpServer
from src.utils.response_util import XRequests


@pytest.fixture(scope="package")
def token_req_params(data, public_key, fake_user):
    def _handler(user="", password=""):
        return dict(
            username=user or fake_user(prefix=data.signup_prefix),
            password=encrypt_util.encrypt_rsa_base64(
                password or data["password"], public_key
            ),
            grant_type="password",
        )

    return _handler


@pytest.fixture(scope="package")
def post_token(data, path_url):
    def _handler(
            payload,
            headers="",
            /,
            *,
            device_uid="",
            app_id="",
            step=PREREQUISITE,
            check_code=200,
            schema="",
            live_in_3s=False,
    ):
        headers = headers or dict(
            device_uid=device_uid or data["device_uid"],
            app_id=data["app_ids"].get(app_id) or data["app_id"],
        )

        endpoint = (
            f"{data.url.oauth2_token3s}{path_url.token}"
            if live_in_3s
            else data.url.token
        )
        return XRequests.post(
            url=endpoint,
            headers=headers,
            json=payload,
            step=step,
            check_code=check_code,
            schema=schema,
        )

    return _handler


@pytest.fixture(scope="package")
def get_all_users(get_list_all_users, runtime_profile):
    user_prefix = runtime_profile["user_prefix"]
    return get_list_all_users(prefixes=[user_prefix])
    # return get_list_all_users(prefixes=["auto763e90_nl_161123"])
    # return get_list_all_users(prefixes=["auto763e90_test_23"])


@pytest.fixture
def verify_system_collections(logger, data, res_yaml):
    def _handler(headers=None):
        sc_default_list = res_yaml["initial_data"]["system_collections"]
        amount = len(sc_default_list)

        query_params = dict(page_size=1100, modified_gte=0)
        resp_data = []
        for _ in range(100):
            resp = XRequests.get(
                url=data.url.system_collections, headers=headers, params=query_params
            )

            resp_json_data = resp.json()["data"]

            if not resp_json_data:
                break

            resp_data.extend(resp_json_data)
            query_params["modified_gte"] = resp_json_data[-1]["updated_date"] + 0.0001

        default_cols = [item for item in resp_data if item["is_default"] == 1]

        generated_cols = [item["name"] for item in default_cols]
        missing_cols = [
            item["name"]
            for item in sc_default_list
            if item["name"] not in generated_cols
        ]

        if len(missing_cols) > 0:
            logger.critical(
                f"User has {amount - len(missing_cols)} system collections, "
                f"missing {missing_cols}"
            )
            return 0

        redundant_cols = [
            item["name"]
            for item in default_cols
            if item["name"] not in [k["name"] for k in sc_default_list]
        ]

        if len(redundant_cols) > 0:
            logger.critical(
                f"User has  {len(redundant_cols)} redundant system collections, "
                f"there are {redundant_cols}"
            )
            return 0

        # check_payload = response_util.check_payload_contains(resp_data, sc_default_list, log=False)
        # if not check_payload:
        #     logger.critical(
        #         "User has wrong default data of system collections"
        #     )
        #     return 0

        return 1

    return _handler


@pytest.fixture
def verify_system_kanbans(logger, data, res_yaml):
    def _handler(col_id, headers=None):
        k_default_list = res_yaml["initial_data"]["kanbans"]
        amount = len(k_default_list)

        query_params = dict(page_size=1100, collection_id=col_id, modified_gte=0)

        resp_data = []
        for _ in range(100):
            resp = XRequests.get(
                url=data.url.kanbans, headers=headers, params=query_params
            )

            resp_json_data = resp.json()["data"]

            if not resp_json_data:
                break

            resp_data.extend(resp_json_data)
            query_params["modified_gte"] = resp_json_data[-1]["updated_date"] + 0.0001

        system_kanbans = [
            item
            for item in resp_data
            if item["collection_id"] == col_id and item["kanban_type"] == 1
        ]

        generated_kanbans = [item["name"] for item in system_kanbans]
        missing_kanbans = [
            item["name"]
            for item in k_default_list
            if item["name"] not in generated_kanbans
        ]

        if len(missing_kanbans) > 0:
            logger.critical(
                f"collection_id='{col_id}' has {amount - len(missing_kanbans)} system kanbans, "
                f"missing {missing_kanbans}"
            )
            return 0

        redundant_kanbans = [
            item["name"]
            for item in system_kanbans
            if item["name"] not in [k["name"] for k in k_default_list]
        ]

        if len(redundant_kanbans) > 0:
            logger.critical(
                f"collection_id='{col_id}' has {len(redundant_kanbans)} redundant system kanbans, "
                f"there are {redundant_kanbans}"
            )
            return 0

        # check_payload = response_util.check_payload_contains(system_kanbans, k_default_list, log=False)
        # if not check_payload:
        #     logger.critical(
        #         f"collection_id='{col_id}' has wrong default data of system kanbans"
        #     )
        #     return 0

        return 1

    return _handler


@pytest.fixture
def verify_system_kanbans_member(logger, data, res_yaml):
    def _handler(col_id, headers=None, *, is_member=True):
        k_default_list = (
            res_yaml["initial_data"]["kanbans_share_member"]
            if is_member
            else res_yaml["initial_data"]["kanbans_share_owner"]
        )
        amount = len(k_default_list)

        query_params = dict(page_size=1100, collection_id=col_id, modified_gte=0)
        resp_data = []
        for _ in range(100):
            resp = XRequests.get(
                url=data.url.kanbans, headers=headers, params=query_params
            )

            resp_json_data = resp.json()["data"]

            if not resp_json_data:
                break

            resp_data.extend(resp_json_data)
            query_params["modified_gte"] = resp_json_data[-1]["updated_date"] + 0.0001

        system_kanbans = [
            item
            for item in resp_data
            if item["collection_id"] == col_id and item["kanban_type"] == 1
        ]

        generated_kanbans = [item["name"] for item in system_kanbans]
        missing_kanbans = [
            item["name"]
            for item in k_default_list
            if item["name"] not in generated_kanbans
        ]

        if len(missing_kanbans) > 0:
            logger.critical(
                f"collection_id='{col_id}' has {amount - len(missing_kanbans)} system kanbans, "
                f"missing {missing_kanbans}"
            )
            return 0

        redundant_kanbans = [
            item["name"]
            for item in system_kanbans
            if item["name"] not in [k["name"] for k in k_default_list]
        ]

        if len(redundant_kanbans) > 0:
            logger.critical(
                f"collection_id='{col_id}' has {len(redundant_kanbans)} redundant system kanbans, "
                f"there are {redundant_kanbans}"
            )
            return 0

        # check_payload = response_util.check_payload_contains(system_kanbans, k_default_list, log=False)
        # if not check_payload:
        #     logger.critical(
        #         f"collection_id='{col_id}' has wrong default data of system kanbans member"
        #     )
        #     return 0

        return 1

    return _handler


@pytest.fixture
def verify_conference_uid(logger, data, headers_app, post_token, token_req_params):
    def _handler(conference):
        channel_id = conference["channel_id"]
        channel_uid = conference["uid"]
        participants = [
            user["email"]
            for user in conference["participants"]
            if user["email"] != conference["email"]
        ]
        for _user in participants:
            logger.info("... " * 2 + f"Checking user: {_user}")
            headers_user = headers_app()
            resp = post_token(
                dict(token_req_params(user=_user)), headers_user, step=_LOGIN
            )
            if resp["response"].status_code == 200:
                headers_user["authorization"] = (
                    f'{resp["data"]["token_type"]} {resp["data"]["access_token"]}'
                )

                resp_conference = get_conference_data(
                    "conference", headers_user, data, channel_id, channel_uid, logger
                )

                resp_linked_collections = get_conference_data(
                    "linked-collection-objects",
                    headers_user,
                    data,
                    channel_id,
                    channel_uid,
                    logger,
                )

                resp_linked_objects = get_conference_data(
                    "linked-objects",
                    headers_user,
                    data,
                    channel_id,
                    channel_uid,
                    logger,
                )

                result_user = all(
                    [resp_conference, resp_linked_collections, resp_linked_objects]
                )
                if not result_user:
                    return 0

        return 1

    return _handler


@pytest.fixture(scope="package")
def verify_channel_realtime_created(data, logger, get_all_data_api):
    def _handler(realtime_channel_data, normal_channel_data=None, channel_type=ChannelType.collection):
        result = True
        param = "id" if channel_type == ChannelType.collection else "channel_id"
        expected_channel_ids = sorted(f"{channel_type}_{item[param]}" for item in realtime_channel_data)
        actual_channel_ids = sorted([item["realtime_channel"] for item in realtime_channel_data])

        if expected_channel_ids:
            logger.info("-" * 15 + "Check VALID CHANNELS" + "-" * 15)
            logger.info(
                "... " * 2
                + f"Checking channel_realtime created for {len(expected_channel_ids)} channels"
            )

            result &= expected_channel_ids == actual_channel_ids

        # log info
        if not result:
            if missing_items := set(expected_channel_ids).difference(actual_channel_ids):
                logger.critical(
                    f" ✘ channel_realtime still not created for {len(missing_items)} channels"
                )
                response_util.check_data_equals(
                    missing_items, {}, api_info="Missing items"
                )

        if normal_channel_data:
            actual_realtime_channel = [item["realtime_channel"] for item in normal_channel_data]
            actual_invalid_channel = [item["id"] for item in normal_channel_data if item["realtime_channel"]]
            logger.info("-" * 15 + "Check INVALID CHANNELS" + "-" * 15)
            logger.info(
                "... " * 2
                + f"Checking channel_realtime SHOULD NOT created for {len(actual_realtime_channel)} channels"
            )
            result &= not all(actual_realtime_channel)

            if actual_invalid_channel:
                logger.info(
                    f" ✘ channel_realtime are still created for normal channel: {len(actual_invalid_channel)!r} !!!"
                )
                response_util.check_data_equals(actual_invalid_channel, [])

        return int(result)

    return _handler


@pytest.fixture(scope="package")
def verify_channel_arn_created(data, logger, get_all_data_api):
    def _handler(valid_channel_ids, invalid_channel_ids, user_headers, internal_channel_type=1):

        result = True
        logger.info("... " * 2 + "Getting web socket")
        resp = ChimeServices(user_headers).chatting.get_websocket(
            step=VERIFY, check_code=0
        )

        # if error, return Failed!
        if resp["error"]:
            logger.warning(f"- Error getting web socket!! {resp['error']}")
            query_params = dict(
                modified_gte=0,
                fields="id, channel_id, created_date, updated_date",
                sort="+created_date"
            )
            resp_conf = get_all_data_api(
                query_params, paging_param="page_no", paging_step=1, paging_field="id",
                endpoint="conference", user_headers=user_headers,
            )["data"]

            if not resp_conf:
                return 1

            return 0

        # actual web-socket data
        actual_valid_list = sorted(
            item["internal_channel_id"]
            for item in resp["data"]["channels"]
            if item["internal_channel_type"] == internal_channel_type
        )

        if valid_channel_ids:
            logger.info("-" * 15 + "Check VALID CHANNELS" + "-" * 15)
            logger.info(
                "... " * 2
                + f"Checking channel_arn created for {len(valid_channel_ids)} channels"
            )

            # result &= response_util.check_data_equals(actual_valid_list, sorted(valid_channel_ids))
            result &= actual_valid_list == sorted(valid_channel_ids)

        # log info
        if not result:
            if missing_items := set(valid_channel_ids).difference(actual_valid_list):
                logger.critical(
                    f" ✘ channel_arn still not created for {len(missing_items)} channels"
                )
                response_util.check_data_equals(
                    missing_items, {}, api_info="Missing items"
                )

            if redundant_items := set(actual_valid_list).difference(valid_channel_ids):
                logger.critical(
                    f" ✘ channel_arn are created more than needed, {len(redundant_items)} channels !!!"
                )
                response_util.check_data_equals(
                    redundant_items, {}, api_info="Redundant items"
                )

        if invalid_channel_ids:
            actual_invalid_list = set(invalid_channel_ids) & set(actual_valid_list)  # should = []
            logger.info("-" * 15 + "Check INVALID CHANNELS" + "-" * 15)
            logger.info(
                "... " * 2
                + f"Checking channel_arn SHOULD NOT created for {len(invalid_channel_ids)} channels"
            )
            result &= not actual_invalid_list

            if actual_invalid_list:
                logger.info(
                    f" ✘ channel_arn are still created for invalid channel: {len(actual_invalid_list)!r} !!!"
                )
                response_util.check_data_equals(actual_invalid_list, [])

        # check duplicated_data
        result &= response_util.check_duplicate_data(
            resp["data"]["channels"], key="internal_channel_id"
        )

        return int(result)

    return _handler


def get_conference_data(api_name, headers_user, data, channel_id, channel_uid, logger):
    match api_name:
        case "conference":
            conf_query_params = dict(
                page_size=1100, modified_gte=0, channel_ids=channel_id
            )
            resp_json_data = XRequests.get(
                url=data.url.conference, headers=headers_user, params=conf_query_params
            )["data"]

            logger.info("... " * 3 + "Checking conference")
            cond = response_util.check_data_equals(
                resp_json_data[0]["uid"], channel_uid, log=False
            )
            cond or logger.critical(
                f"Conference uid is not migrated from {resp_json_data[0]['uid']!r} to {channel_uid!r}"
            )
            return cond
        case "linked-collection-objects" | "linked-objects":
            api_url = (
                data.url.linked_collection_objects
                if api_name == "linked-collection-objects"
                else data.url.linked_objects
            )
            resp_linked = []
            linked_query_params = dict(
                page_size=1100, modified_gte=0, channel_id=channel_id
            )
            for _ in range(100):
                resp = XRequests.get(
                    url=api_url, headers=headers_user, params=linked_query_params
                )

                resp_json_data = resp.json()["data"]

                if not resp_json_data:
                    break

                resp_linked.extend(resp_json_data)
                linked_query_params["modified_gte"] = (
                        resp_json_data[-1]["updated_date"] + 0.0001
                )

            actual_list = [item["object_uid"] for item in resp_linked]
            expected_list = [
                item["object_uid"]
                for item in resp_linked
                if item["object_uid"] == channel_uid
            ]

            logger.info("... " * 3 + f"Checking {len(actual_list)} {api_name}")
            cond = len(actual_list) == len(expected_list)
            cond or logger.critical(
                f"object_uid is not migrated from {actual_list[0]!r} to {channel_uid!r}"
            )
            return cond


# ------------ #
# INVALID DATA #
# ------------ #

list_object = list(
    set(ObjectsModel.trashes().dict.values())
    - set(ObjectsModel.collections().list_val)
    - {ObjectsModel.EMAIL}
)


@pytest.fixture
def create_invalid_linked_collection_objects(logger, users_data):
    def _handler(user_test, objects_data, linked_collection, amount, is_member=False):
        logger.info("- [Create] Linked collection objects")
        resp_col_2 = user_test.collections.create(amount=amount)
        linked_service = (
            user_test.linked_collection_objects
            if not is_member
            else user_test.linked_collection_object_members
        )
        payload_linked_col_01 = dict(
            data=[
                linked_service.model.required(
                    collection_id=item["id"],
                    object_uid=objects_data[0]["object_uid"],
                    object_type=objects_data[0]["object_type"],
                    object_href=objects_data[0].get("object_href", None),
                )
                for item in resp_col_2["data"]
            ]
        )
        linked_collection.extend(
            linked_service.post(payload_linked_col_01, step=PREREQUISITE)["data"]
        )

    return _handler


@pytest.fixture
def create_invalid_kanban_cards(logger):
    def _handler(user_test, objects_data, col_id, kanban_card, amount, is_member=False):
        logger.info("- [Create] Kanban cards")
        resp_kanban = user_test.kanbans.create(
            collection_id=col_id, amount=amount, is_member=is_member
        )
        payload_linked_col_01 = dict(
            data=[
                user_test.kanban_cards.required(
                    kanban_id=item["id"],
                    object_uid=objects_data[0]["object_uid"],
                    object_type=objects_data[0]["object_type"],
                    object_href=objects_data[0].get("object_href", None),
                )
                for item in resp_kanban["data"]
            ]
        )
        kanban_card.extend(
            user_test.kanban_cards.post(payload_linked_col_01, step=PREREQUISITE)[
                "data"
            ]
        )

    return _handler


@pytest.fixture
def create_invalid_linked_objects(
        logger, get_omni_calendar_uri, create_objects, create_objects_linked_collection
):
    def _handler(
            user_test, object_type, objects_data, linked_obj, amount, real_objects, **kwargs
    ):
        logger.info("- [Create] Linked objects")
        other_object_type = random.choice(list_object)
        logger.info(f"- Link {object_type!r} with {other_object_type!r}")
        omni_cal_uri = get_omni_calendar_uri(
            user_headers=kwargs.get("user_headers", None)
        )
        source_objects_data = create_objects(
            other_object_type,
            calendar_uri=omni_cal_uri,
            amount=amount,
            real_objects=real_objects,
            user_headers=kwargs.get("user_headers", None),
            username=kwargs.get("username", None),
        )["data"]

        logger.info(f"- Link {other_object_type!r} with {object_type!r}")
        resp_col_2 = user_test.collections.create()["data"]
        destination_objects_data = create_objects_linked_collection(
            other_object_type,
            collection_id=resp_col_2[0]["id"],
            calendar_uri=resp_col_2[0]["calendar_uri"],
            amount=amount,
            real_objects=real_objects,
            user_headers=kwargs.get("user_headers", None),
            username=kwargs.get("username", None),
        )["data"]

        linked_obj_01 = []
        linked_obj_02 = []
        for obj in objects_data:
            payload_linked_obj_01 = dict(
                data=[
                    user_test.linked_objects.model.required(
                        source_object_uid=obj["object_uid"],
                        source_object_type=obj["object_type"],
                        destination_object_uid=item["object_uid"],
                        destination_object_type=item["object_type"],
                        source_object_href=obj.get("object_href", None),
                        destination_object_href=item.get("object_href", None),
                    )
                    for item in destination_objects_data
                ]
            )
            linked_obj_01.extend(
                user_test.linked_objects.post(payload_linked_obj_01, step=PREREQUISITE)[
                    "data"
                ]
            )

            payload_linked_obj_02 = dict(
                data=[
                    user_test.linked_objects.model.required(
                        source_object_uid=item["object_uid"],
                        source_object_type=item["object_type"],
                        destination_object_uid=obj["object_uid"],
                        destination_object_type=obj["object_type"],
                        source_object_href=item.get("object_href", None),
                        destination_object_href=obj.get("object_href", None),
                    )
                    for item in source_objects_data
                ]
            )
            linked_obj_02.extend(
                user_test.linked_objects.post(payload_linked_obj_02, step=PREREQUISITE)[
                    "data"
                ]
            )
        linked_obj.extend(linked_obj_01 + linked_obj_02)

    return _handler


@pytest.fixture
def create_invalid_sort_todos(
        logger,
        generate_order_number,
        put_sort_todos,
        check_status_object_orders,
        get_order_todos,
):
    def _handler(user_headers, objects_data, sort_todos, amount, modified_gte):
        logger.info("- [Create] Sort todos")
        order_update_time = datetime_util.timestamp(3)
        payload_sort_todo_01 = dict(
            data=[
                dict(
                    uid=item["object_uid"],
                    order_number=generate_order_number(),
                    account_id=0,
                    object_href=item.get("object_href", None),
                    order_update_time=order_update_time,
                )
                for item in objects_data
            ]
        )
        resp_put_sort = put_sort_todos(
            payload_sort_todo_01, user_headers=user_headers, step=PREREQUISITE
        )
        # Check status prepare for check data
        check_status_object_orders(
            resp_put_sort["response_json"]["request_uid"], user_headers=user_headers
        )
        params = dict(page_size=amount, modified_gte=modified_gte)
        sort_todos.extend(
            get_order_todos(params, user_headers=user_headers, step=PREREQUISITE)[
                "data"
            ]
        )

    return _handler


@pytest.fixture
def create_invalid_trashes(logger):
    def _handler(user_test, objects_data, trashes, is_member=False):
        logger.info("- [Create] Trashes")
        trash_service = user_test.trashes if not is_member else user_test.trash_members
        payload_trashes = dict(
            data=[
                trash_service.required(
                    object_type=item.get("object_type", "FOLDER"),
                    object_id=item.get("id", None),
                    **(
                        dict(object_uid=item["object_uid"])
                        if item.get("object_uid", "")
                        else dict()
                    ),
                    object_href=item.get("object_href", ""),
                )
                for item in objects_data
            ]
        )
        resp_trashes_data = trash_service.post(payload_trashes, step=PREREQUISITE)[
            "data"
        ]
        resp_trashes_data = sorted(resp_trashes_data, key=lambda k: k["updated_date"])
        trashes.extend(resp_trashes_data)

    return _handler


@pytest.fixture
def generate_order_number():
    def _handler(numbers=1):
        """
        args (numbers): Will be generated order_number, default is 1
            0: min=-99999, max=0
            1: min=1, max=99999
            2: min=-99999, max=99999
            _: Will be checked
            if tuple is type numbers is tuple: min_, max_ = numbers
            else: min=-99999, max=99999
        """

        order_number = None

        while not order_number:
            match numbers:
                case 0:
                    args = (-99999, 0)
                case 1:
                    args = (1, 99999)
                case _:
                    if isinstance(numbers, tuple):
                        min_, max_ = numbers
                        args = (min_, max_)
                    else:
                        args = (-99999, 99999)

            random_order_number = random_util.random_int_min_max(*args)
            order_number = random_order_number

        return order_number

    return _handler


@pytest.fixture(scope="session")
def get_order_todos(data, headers):
    def _handler(
            params, /, *, user_headers=None, step=PREREQUISITE, check_code=200, schema=""
    ):
        return XRequests.get(
            url=data.url.todos_order,
            headers=user_headers or headers,
            params=params,
            step=step,
            check_code=check_code,
            schema=schema,
        )

    return _handler


@pytest.fixture(scope="session")
def put_sort_todos(data, headers):
    def _handler(
            payload, /, *, user_headers=None, step=PREREQUISITE, check_code=200, schema=""
    ):
        return XRequests.put(
            url=data.url.todos_sort,
            headers=user_headers or headers,
            json=payload,
            step=step,
            check_code=check_code,
            schema=schema,
        )

    return _handler


@pytest.fixture(scope="session")
def check_status_object_orders(data, headers, logger):
    def _handler(
            request_uid,
            /,
            *,
            user_headers=None,
            step=PREREQUISITE,
            check_code=200,
            schema="",
            **kwargs,
    ):
        logger.info(
            f"[Step] Checking status object orders {request_uid!r} changed to 'DONE'"
        )
        status = None

        # Retries default in 1 minute
        retries = kwargs.get("retries") or data.retries
        wait = kwargs.get("wait") or data.sleep
        for _retry in range(retries):
            resp = XRequests.get(
                url=data.url.object_orders_check_status,
                headers=user_headers or headers,
                params=dict(request_uid=request_uid),
                step=step,
                check_code=check_code,
                schema=schema,
            )

            json_data = resp.json()["data"]
            if json_data["status"] == "DONE":
                status = json_data["status"]
                break

            logger.info(f"- Current status: {json_data['status']!r}")
            if _retry != retries - 1:
                logger.info(
                    "- [Waiting] for worker 'sort objects' in "
                    f"{int(wait) if float(wait).is_integer() else wait}s ..... ({_retry + 1})"
                )
                time.sleep(wait)

        response_util.check_data_equals(status, "DONE")

    return _handler


@pytest.fixture(scope="module")
def user_send_mail(headers, data, access_token):
    return dict(
        receiver=(headers, data.user),
        user01=access_token(user=f"{data.user_prefixes.another}_01"),
    )


@pytest.fixture(scope="module")
def connect_imap_receiver(logger, data, mail_server, user_send_mail):
    """
    Connect IMAP before run test cases
    """
    user_email = user_send_mail["receiver"][1]
    imap_info = mail_server["imap_server"]
    with ImapServer(user_email, data.password, *imap_info) as _smtp:
        yield _smtp


@pytest.fixture(scope="module")
def connect_smtp_user01(logger, data, mail_server, user_send_mail):
    """
    Connect SMTP before run test case
    """
    user_email = user_send_mail["user01"][1]
    smtp_info = mail_server["smtp_server"]
    with SmtpServer(user_email, data.password, *smtp_info) as _smtp:
        yield _smtp


@pytest.fixture(scope="function")
def send_email(logger, data, user_send_mail):
    def _handler(smtp_sv, *, subject, content, receiver_email=""):
        _, user_email = user_send_mail["receiver"]
        email_info = EmailInfo(
            smtp_sv.email, receiver_email or user_email, subject=subject, content=content
        )
        email_data = smtp_sv.send(email_info)
        logger.info(f"  - Content: {content!r}")
        return email_data

    return _handler


@pytest.fixture(scope="function")
def get_email_list(logger, data):
    def _handler(imap_sv, mail_box, amount=1, last_email=None, contains=True, **kwargs):
        email_list = None

        last_email = [last_email] if not isinstance(last_email, list) else last_email
        last_email_list = sorted(last_email, reverse=True)

        retries = kwargs.get("retries", data.retries)
        sleep = kwargs.get("sleep", 3)
        imap_sv.mailbox = mail_box

        compare = response_util.check_data_greater_or_equals
        cond_2 = False

        logger.info(f"- Opening mailbox {mail_box!r} ...")
        # Verify email in mailbox
        for i in range(retries):
            if i != retries - 1:
                logger.info(
                    "- [Waiting] for sending email process in "
                    f"{int(sleep) if float(sleep).is_integer() else sleep}s ..... ({i + 1})"
                )
                time.sleep(sleep)  # Wait until email is sent
            email_list = imap_sv.get_mail_list()[-amount:]
            subject_list = sorted(
                [item["subject"] for item in email_list], reverse=True
            )
            if contains:
                cond_1 = len(email_list) >= amount
                cond_2 = (
                    all([(email in subject_list) for email in last_email_list])
                    if last_email[0]
                    else True
                )
            else:
                compare = response_util.check_data_less_or_equals
                cond_1 = len(email_list) <= amount
                cond_2 = (
                    all([(email not in subject_list) for email in last_email_list])
                    if last_email[0]
                    else True
                )
            if all((cond_1, cond_2)):
                break

        compare(len(email_list), amount)
        response_util.check_data_equals(cond_2, True)

        return email_list

    return _handler


@pytest.fixture(scope="function")
def delete_email(data):
    def _handler(imap_sv, subjects):
        if not isinstance(subjects, list):
            subjects = [subjects]
        for subject in subjects:
            imap_sv.delete_email_by_subjects(subjects=subject)

    return _handler


@pytest.fixture(scope="package")
def verify_deleted_items(logger, data, headers):
    def _handler(
            *,
            api_url,
            amount,
            modified_gte,
            ids=None,
            user_headers=headers,
            step=VERIFY,
            **kwargs,
    ):
        data_items = None  # Avoid, warning of PyCharm
        deleted_items = None  # Avoid, warning of PyCharm
        api_name = api_url.split("/")[-1]

        ids = (ids if isinstance(ids, list) else [ids]) if ids else []
        item_type = kwargs.get("item_type", None)
        page_size = kwargs.get("page_size", 100)
        retries = kwargs.get("retries", data.retries)
        sleep = kwargs.get("sleep", data.sleep)
        for i in range(retries):
            resp = XRequests.get(
                url=api_url,
                headers=user_headers,
                params=(
                    dict(
                        page_size=page_size,
                        modified_gte=modified_gte,
                        has_del=1,
                    )
                    | dict(ids=",".join([str(i) for i in ids]))
                    if ids
                    else dict()
                ),
                step=step,
                check_code=200,
            )

            data_items = (
                [item for item in resp.json()["data"] if item["id"] in ids]
                if ids and resp.json()["data"]
                else []
            )

            deleted_items = (
                [item for item in resp.json()["data_del"] if item["item_id"] in ids]
                if ids and resp.json()["data_del"]
                else resp.json().get("data_del")
            )

            if item_type:
                deleted_items = [
                    item
                    for item in deleted_items
                    if item_type == item.get("item_type", None)
                ]

            cond_1 = not data_items
            cond_2 = deleted_items
            cond_3 = len(deleted_items) >= amount
            cond_4 = len(deleted_items) >= len(ids)

            if cond_1 and cond_2 and cond_3 and cond_4:
                break

            logger.info(f"- Deleted {len(deleted_items)} items")
            if i != retries - 1:
                logger.info(
                    f"- [Waiting] for worker delete item {api_name!r} in "
                    f"{int(sleep) if float(sleep).is_integer() else sleep}s ..... ({i + 1})"
                )
                time.sleep(sleep)  # Waiting for worker

        logger.info(f"- List items: {ids}")

        data_ids = (
            [item["id"] for item in data_items if item["id"] in ids] if ids else []
        )
        result_1 = data_ids == []
        log_result_1 = f"✘ {len(data_ids)} data items remains: {data_ids}"
        logger.critical(log_result_1) if not result_1 else None

        del_ids = (
            [item["item_id"] for item in deleted_items if item["item_id"] in ids]
            if ids
            else []
        )
        deleted_ids = sorted(set(ids) - set(del_ids))
        result_2 = deleted_ids == []
        log_result_2 = (
            f"✘ {len(deleted_ids)} data_del items is not created: {deleted_ids}"
        )
        logger.critical(log_result_2) if not result_2 else None

        return all([result_1, result_2])

    return _handler


@pytest.fixture(scope="package")
def verify_remain_items(logger, data, headers):
    def _handler(
            *,
            api_url,
            amount,
            modified_gte,
            ids=None,
            user_headers=headers,
            step=VERIFY,
            **kwargs,
    ):
        data_items = None  # Avoid, warning of PyCharm
        deleted_items = None  # Avoid, warning of PyCharm
        api_name = api_url.split("/")[-1]

        ids = (ids if isinstance(ids, list) else [ids]) if ids else []
        item_type = kwargs.get("item_type", None)
        page_size = kwargs.get("page_size", 100)
        retries = kwargs.get("retries", data.retries)
        sleep = kwargs.get("sleep", data.sleep)
        for i in range(retries):
            resp = XRequests.get(
                url=api_url,
                headers=user_headers,
                params=(
                    dict(
                        page_size=page_size,
                        modified_gte=modified_gte,
                        has_del=1,
                    )
                    | dict(ids=",".join([str(i) for i in ids]))
                    if ids
                    else dict()
                ),
                step=step,
                check_code=200,
            )

            data_items = (
                [item for item in resp.json()["data"] if item["id"] in ids]
                if ids and resp.json()["data"]
                else []
            )

            deleted_items = (
                [item for item in resp.json()["data_del"] if item["item_id"] in ids]
                if ids and resp.json()["data_del"]
                else resp.json().get("data_del")
            )

            if item_type:
                deleted_items = [
                    item
                    for item in deleted_items
                    if item_type == item.get("item_type", None)
                ]

            cond_1 = not deleted_items
            cond_2 = data_items
            cond_3 = len(data_items) >= amount
            cond_4 = len(data_items) >= len(ids)

            if cond_1 and cond_2 and cond_3 and cond_4:
                break

            logger.info(f"- Deleted {len(deleted_items)} items")
            if i != retries - 1:
                logger.info(
                    f"- [Waiting] for worker delete item {api_name!r} in "
                    f"{int(sleep) if float(sleep).is_integer() else sleep}s ..... ({i + 1})"
                )
                time.sleep(sleep)  # Waiting for worker

        logger.info(f"- List items: {ids}")

        data_ids = (
            [item["id"] for item in data_items if item["id"] in ids] if ids else []
        )
        remain_ids = sorted(set(ids) - set(data_ids))
        result_1 = remain_ids == []
        log_result_1 = f"✘ {len(remain_ids)} data items deleted: {remain_ids}"
        logger.critical(log_result_1) if not result_1 else None

        del_ids = (
            [item["item_id"] for item in deleted_items if item["item_id"] in ids]
            if ids
            else []
        )
        result_2 = del_ids == []
        log_result_2 = f"✘ {len(del_ids)} data_del items is created: {del_ids}"
        logger.critical(log_result_2) if not result_2 else None

        return all([result_1, result_2])

    return _handler


# ------------------ #
# INVALID DATA SHARE #
# ------------------ #


@pytest.fixture(scope="package")
def users_data(data, headers, logger, access_token):
    return dict(
        owner_user=(headers, data.user),
        member_user_1=access_token(user=f"{data.username_share}"),
    )


@pytest.fixture(scope="package")
def users_share(user_test, users_data):
    return DotDict(
        dict(owner=user_test, member=Services(users_data["member_user_1"][0]))
    )


@pytest.fixture(scope="package")
def share_collections_to_member(logger, users_data, users_share, create_share_calendar):
    owner_headers, owner_email = users_data["owner_user"]
    member_headers, member_email = users_data["member_user_1"]

    def _handler(
            *,
            share=True,
            access=2,
            shared_status=1,
            item_amount=1,
            collection_name_prefix="Invalid data",
            real_objects=False,
    ):
        logger.info("- Create new Collection")
        payload_post = dict(
            data=[
                users_share.owner.collections.model.required(
                    name=f"{collection_name_prefix} {random_util.random_fake_username()} {i + 1}",
                    type=3,
                )
                for i in range(item_amount)
            ]
        )
        shared_collections = users_share.owner.collections.post(
            payload_post, step=PREREQUISITE
        )["data"]
        collection_id_list = [item["id"] for item in shared_collections]
        calendar_uri_list = [str(uuid.uuid4()) for _ in shared_collections]
        if real_objects:
            shared_calendars = [
                create_share_calendar(owner_email, member_email, uri)
                for uri in calendar_uri_list
            ]
            calendar_uri_list = [
                item["member_calendar_uri"] for item in shared_calendars
            ]

        shared_members = None
        shared_members_answer = None
        if share:
            logger.info(
                f"- Share Collection to user {member_email!r} with access = {access!r}"
            )
            shared_members = users_share.owner.share_members.create(
                collection_id=collection_id_list,
                calendar_uri=calendar_uri_list,
                shared_email=member_email,
                access=access,
            )["data"]
            logger.info(
                f"- User {member_email!r} answer with shared_status = {shared_status!r}"
            )
            shared_members_answer = (
                users_share.member.share_members.answer(
                    collection_id=collection_id_list, shared_status=shared_status
                )["data"]
                if shared_status
                else shared_members_answer
            )

        return dict(
            owner_headers=owner_headers,
            owner_email=owner_email,
            member_headers=member_headers,
            member_email=member_email,
            collection_id=shared_collections[0]["id"],
            owner_calendar_uri=shared_collections[0]["calendar_uri"],
            member_calendar_uri=shared_members[0]["calendar_uri"],
            shared_collections=shared_collections,
            shared_members=shared_members,
            shared_members_answer=shared_members_answer,
        )

    return _handler


@pytest.fixture(scope="package")
def create_share_calendar(
        logger, data_dav, create_new_calendar, share_calendar, get_shared_calendar
):
    def _handler(username, shared_email, calendar_uri):
        calendar = create_new_calendar(username, calendar_uri)
        dav_data = calendar["dav_data"]
        owner_username = calendar["dav_data"]["username"]
        owner_calendar_uri = calendar["calendar_uri"]

        shared_email = (
            [shared_email] if not isinstance(shared_email, list) else shared_email
        )
        sharee_info = [
            dict(
                email=email,
                access="read-write",
                name=random.choice(list(string_util.string_sample().values())),
            )
            for email in shared_email
        ]

        share_calendar(dav_data, sharee_info)

        logger.info("- Get shared Calendar")
        sharee_info_list = get_shared_calendar(
            owner_username, owner_calendar_uri, sharee_info=sharee_info
        )

        member_username = sharee_info_list[0]["email"]
        member_calendar_uri = sharee_info_list[0]["calendar_uri"]
        dav_data_member = data_dav(username=member_username) | dict(
            calendar_uri=member_calendar_uri
        )

        return dict(
            owner_dav_data=dav_data,
            member_dav_data=dav_data_member,
            owner_calendar_uri=owner_calendar_uri,
            member_calendar_uri=member_calendar_uri,
        )

    return _handler


@pytest.fixture(scope="package")
def create_new_calendar(logger, data_dav):
    def _handler(username=None, calendar_uri=None, title=None, color=None):
        logger.info("- Create Calendar")
        dav_data = data_dav(username=username) | dict(calendar_uri=calendar_uri)
        title = title or f"SabreDAV ({datetime_util.format_datetime_now()})"
        color = color or random_util.random_hex_color()
        payload = dav_util.payload_calendar(title, color)
        resp_mkcal = dav_util.create_calendar(**dav_data, payload=payload)
        response_util.check_response(resp_mkcal, step=_OBSERVER, check_code=201)

        dav_data["calendar_uri"] = resp_mkcal["calendar_uri"]

        return dict(
            dav_data=dav_data,
            calendar_uri=resp_mkcal["calendar_uri"],
            calendar_resp=resp_mkcal,
            title=title,
            color=color,
        )

    return _handler


@pytest.fixture(scope="package")
def share_calendar(logger):
    def _handler(dav_data, sharee_info: list):
        payload_sharee = ""
        for item in sharee_info:
            logger.info(
                f"- Share Calendar to user {item['email']!r} with access = {item['access']!r}"
            )
            payload_sharee += dav_util.payload_sharee(**item)

        resp_share = dav_util.post_share_calendar(
            **dav_data, payload_sharee=payload_sharee
        )
        response_util.check_response(resp_share, step=_OBSERVER, check_code=200)

        return resp_share

    return _handler


@pytest.fixture(scope="package")
def get_shared_calendar(logger, data_dav):
    def _handler(username, calendar_uri, *, sharee_info: list = None):
        logger.info(f"- Verify user {username!r} is shared in Calendar")
        dav_data = dict(**data_dav(username=username), calendar_uri=calendar_uri)
        resp_prop = dav_util.propfind_share_calendar(**dav_data)
        response_util.check_response(resp_prop, step=_OBSERVER, check_code=207)

        sharee_regex = r"<d:sharee>(.*?)</d:sharee>"
        uri_regex = r"<d:uri>(.*?)</d:uri>"
        sharee_prop_list = re.findall(sharee_regex, resp_prop.text)

        for sharee_prop in sharee_prop_list:
            for sharee in sharee_info:
                if sharee["email"] in sharee_prop and sharee["access"] != "no-access":
                    sharee["calendar_uri"] = re.findall(uri_regex, sharee_prop)[0]
        return sharee_info

    return _handler


@pytest.fixture(scope="package")
def get_object_data_share(logger, data_dav):
    sharee_regex = r"<d:sharee>(.*?)</d:sharee>"
    uri_regex = r"<d:uri>(.*?)</d:uri>"
    dir_caldav = "/calendarserver.php/calendars/"

    def _handler(**kwargs):
        dav_data = dict(
            **data_dav(username=kwargs["owner_email"]),
            calendar_uri=kwargs["owner_calendar_uri"],
        )
        resp_prop = dav_util.propfind_share_calendar(**dav_data)
        sharee_prop = re.findall(sharee_regex, resp_prop.text)[1]
        shared_calendar_uri = re.findall(uri_regex, sharee_prop)[0]
        object_href = f"{dir_caldav}{kwargs['member_email']}/{shared_calendar_uri}/{kwargs['object_uid']}.ics"
        return dict(
            object_uid=kwargs["object_uid"],
            object_href=object_href,
            calendar_uri=shared_calendar_uri,
        )

    return _handler
