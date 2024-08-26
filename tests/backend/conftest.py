import contextlib
import functools
import json
import operator
import os
import pathlib
import random
import re
import shutil
import sqlite3
import ssl
import time
import uuid
from datetime import datetime
from typing import Any

import certifi
import pytest
from websockets.sync.client import connect

from src import consts
from src.consts.project import RESOURCES_SCHEMA_DIR
from src.consts.steps_definition import _OBSERVER, CLEAN, PREREQUISITE, TEST, VERIFY
from src.models.backend import devicetoken_model
from src.models.backend.conference_model import ConfStatusEnum
from src.models.backend.real_time_model import (
    ChannelType,
    MessageCode,
)
from src.models.backend.share_members_model import SharedStatusEnum, SharedAccessEnum
from src.models.chime.chatting_model import ChatChannelType
from src.obj.object_enum import ObjectsModel
from src.routes.base import Services, RolesModel
from src.test_helpers.real_time_helper import check_socket_event, wait_for_events, verify_channel_created
from src.utils import datetime_util, file_util, random_util, response_util, string_util, DotDict
from src.utils.real_time_util import RealTimeServer
from src.utils.response_util import XRequests, catch_result_failed

_WEBSOCKET_RECEIVE_TIMEOUT = 5


@pytest.fixture(scope="package")
def users_test(access_token, user_test, data) -> RolesModel.Actor:
    return RolesModel.Actor(
        owner=user_test,
        member=dict(access_token=access_token, user=f"{data.member_prefix}1", is_service=True),
        member_2=dict(access_token=access_token, user=f"{data.member_prefix}2", is_service=True),
    )


@pytest.fixture(scope="package")
def users_test_ipad(access_token, data) -> RolesModel.Actor:
    return RolesModel.Actor(
        owner=dict(access_token=access_token, user=f"{data.username}", app_id="ipad", is_service=True),
        member=dict(access_token=access_token, user=f"{data.member_prefix}1", app_id="ipad", is_service=True),
        member_2=dict(access_token=access_token, user=f"{data.member_prefix}2", app_id="ipad", is_service=True),
    )


@pytest.fixture(scope="package")
def users_test_encode(access_token, data, runtime_profile) -> RolesModel.Actor:
    return RolesModel.Actor(
        owner=dict(
            access_token=access_token,
            user=f"{data.username}",
            is_service=True,
            encoding=runtime_profile["encoding"]
        ),
        member=dict(
            access_token=access_token,
            user=f"{data.member_prefix}1",
            is_service=True,
            encoding=runtime_profile["encoding"]
        ),
    )


@pytest.fixture(scope="session")
def json_schema(logger, json_schema_load):
    def _handler(*, schema_dir=RESOURCES_SCHEMA_DIR / "backend", sub_schema_dir=""):
        return json_schema_load(schema_dir=schema_dir, sub_schema_dir=sub_schema_dir)

    return _handler


@pytest.fixture(scope="session")
def schema_be_general(json_schema) -> dict[str, Any]:
    """
    General schemas for Backend tests, specifically they are the `schema/backend/schema_general_*` files.
    """
    general_schema = json_schema()
    shortened_key_dict = {
        k.replace("schema_general_", ""): v for k, v in general_schema.items()
    }
    return shortened_key_dict


@pytest.fixture(scope="package")
def schema_chatting(schema_be_general, json_schema):
    return schema_be_general | json_schema(sub_schema_dir="chatting")


# ----------------- #
# VERIFY WORKER JOB #
# ----------------- #

@pytest.fixture(scope="package")
def get_system_kanbans(logger, data, user_test, res_yaml):
    def _handler(col_id, modified_gte, *, user_sv=None, retries=data.retries, sleep=data.sleep, step=PREREQUISITE):
        user_sv = user_sv or user_test
        k_default_list = res_yaml['initial_data']['kanbans']
        amount = len(k_default_list)
        system_kanbans = 0
        resp_data = None  # Avoid, warning of PyCharm
        for i in range(retries):
            query_params = dict(
                page_size=100, collection_id=col_id, modified_gte=modified_gte
            )
            resp_data = user_sv.kanbans.get(query_params, step=step)["data"]

            system_kanbans = [item for item in resp_data
                              if item["collection_id"] == col_id and item["kanban_type"] == 1]

            if len(system_kanbans) >= amount:
                break

            logger.info(f"- Created {len(system_kanbans)} items")
            datetime_util.wait_for_worker(sleep, i + 1, retries, "for worker 'kanban'")

        response_util.check_data_greater_or_equals(len(system_kanbans), amount)
        response_util.check_payload_contains(system_kanbans, k_default_list)

        # https://www.pivotaltracker.com/n/projects/2350530/stories/184377253
        if len(system_kanbans) > amount:
            response_util.check_payload_not_contains(
                system_kanbans,
                res_yaml['initial_data']['kanbans_share_owner'][1]
            )

        return dict(
            data=resp_data,
            default_list=k_default_list
        )

    return _handler


@pytest.fixture(scope="package")
def verify_last_modified(logger, data, headers, json_schema):
    schema = json_schema(sub_schema_dir="api_last_modified")["get_200"]

    def _handler(
            *,
            api_name="",
            updated_date,
            delta=0,
            user_headers=headers,
            step=TEST,
            retries_count=0,
            api_sv=None,
            user_sv=None,
            **kwargs
    ):
        resp = None  # Avoid, warning of PyCharm
        last_modified = 0
        if api_sv:
            api_name = api_name or api_sv.endpoint.last_modified
            user_sv = user_sv or Services(api_sv.headers)
        else:
            user_sv = user_sv or Services(user_headers)
        logger.info(f"- [{user_sv.username}] Verify last modified")

        kwargs_retries = kwargs.get("retries")
        retries = max(2, data.retries - retries_count) if not kwargs_retries else kwargs_retries
        sleep = kwargs.get("sleep", data.sleep)
        for i in range(retries):
            old_last_modified = last_modified
            resp = user_sv.api_last_modified.get(
                dict(api_name=api_name),
                step=step,
                check_code=200,
                schema=schema,
            )
            last_modified = (
                resp.json()["data"][0]["updated_date"] if resp.json()["data"] else 0
            )

            cond_1 = (
                    last_modified >= updated_date and last_modified - updated_date <= delta
            )
            cond_2 = last_modified == old_last_modified and i == 2
            if any((cond_1, cond_2)):
                break

            logger.info(f"- Last modified {api_name!r}: {last_modified} != {updated_date}")

            datetime_util.wait_for_worker(
                sleep, i + 1, retries, "for worker 'last modified'"
            )
        result = [
            response_util.check_data_equals(
                len(resp.json()["data"]), 1, api_info="data"
            ),
            response_util.check_data_equals(
                resp.json()["data"][0]["api_name"], api_name, api_info="api_name"
            ),
            response_util.check_data_equals(
                last_modified, updated_date, api_info="last_modified"
            ),
            # response_util.check_data_less_or_equals(
            #     round(last_modified - updated_date, ndigits=3), delta, api_info="delta"
            # ),
        ]
        return all(result)

    return _handler


@pytest.fixture(scope="package")
def verify_trashed_items_object_uid(logger, data, headers, json_schema):
    def _handler(trash_resp, object_uid):
        if not object_uid:
            return
        exp_object_uid = object_uid if isinstance(object_uid, list) else [object_uid]
        keys = ["object_uid", "source_object_uid", "destination_object_uid"]
        actual_object_uid = [
            v
            for item in trash_resp
            for k, v in item.items()
            if k in keys
        ]

        # Remove duplicate item
        act_object_uid = [
            i for n, i in enumerate(actual_object_uid)
            if i not in actual_object_uid[:n]
        ]

        # Sort before verify
        sorted_act = sorted(act_object_uid, key=str)
        sorted_exp = sorted(exp_object_uid, key=str)

        act_uid = [
            item for item in sorted_act
            if item in sorted_exp
        ]
        response_util.check_data_equals(
            len(act_uid), len(sorted_exp), api_info="object_uids_valid"
        )
        response_util.check_data_equals(act_uid, sorted_exp, api_info="object_uid")

    return _handler


@pytest.fixture(scope="package")
def verify_trashed_items(
        logger, data, headers, json_schema, verify_trashed_items_object_uid
):
    def _handler(
            *,
            api_url="",
            amount=None,
            modified_gte=0,
            ids=None,
            is_trashed=1,
            user_headers=headers,
            step=VERIFY,
            retries_count=0,
            api_sv=None,
            user_sv=None,
            **kwargs,
    ):
        # Handle api_sv to avoid impact old test cases
        endpoint = api_url.replace(data.url.v4 + "/", "").replace("-", "_")
        user_sv = user_sv or Services(user_headers)  # Don't remove, use for eval
        api_sv = api_sv or eval(f"user_sv.{endpoint}")
        _username = user_sv.username if not api_sv else Services(api_sv.headers).username
        logger.info(f"- [{_username}] Verify trashed items")

        full_data = []  # Avoid, warning of PyCharm
        trashed_items = None  # Avoid, warning of PyCharm

        ids = (ids if isinstance(ids, list) else [ids]) if ids else []
        amount = amount if amount is not None else len(ids)
        page_size = kwargs.get("page_size", 100)
        kwargs_retries = kwargs.get("retries")
        retries = max(2, data.retries - retries_count) if not kwargs_retries else kwargs_retries
        sleep = kwargs.get("sleep", data.sleep)
        for i in range(retries):
            resp = api_sv.get(
                dict(
                    page_size=page_size,
                    modified_gte=modified_gte,
                ),
                step=step,
                check_code=200,
            )
            full_data.extend(resp["data"])

            match api_url:
                case data.url.trackings:
                    trashed_items = (
                        [item for item in resp.json()["data"]]
                        if resp.json()["data"]
                        else []
                    )
                case _:
                    trashed_items = (
                        [
                            item
                            for item in resp.json()["data"]
                            if item["is_trashed"] == is_trashed
                        ]
                        if resp.json()["data"]
                        else []
                    )

            if ids:
                trashed_items = [item for item in trashed_items if item["id"] in ids]

            logger.info(
                f"- {'Trashed' if is_trashed else 'Recovered'} {len(trashed_items)} items"
            )
            cond_1 = (
                    trashed_items
                    and len(trashed_items) >= amount
                    and len(trashed_items) >= len(ids)
            )
            cond_2 = not trashed_items and i == 2

            if any((cond_1, cond_2)):
                break
            datetime_util.wait_for_worker(sleep, i + 1, retries, "for worker 'trash'")

        response_util.check_data_greater_or_equals(len(trashed_items), amount)
        verify_trashed_items_object_uid(trashed_items, kwargs.get("object_uid", []))
        trashed_ids = [item["id"] for item in trashed_items] if ids else []
        response_util.check_data_equals(
            sorted(trashed_ids), sorted(ids), api_info="trashed_ids"
        )
        return dict(data=full_data, data_trashed=trashed_items, retries_count=retries_count)
        # return trashed_items

    return _handler


@pytest.fixture(scope="package")
def verify_deleted_items(logger, data, headers, get_all_data_api):
    def _handler(
            *,
            api_url="",
            amount=None,
            modified_gte=0,
            ids=None,
            user_headers=headers,
            step=VERIFY,
            check_code=200,
            retries_count=0,
            api_sv=None,
            user_sv=None,
            **kwargs,
    ):
        # Handle api_sv to avoid impact old test cases
        endpoint = api_url.replace(data.url.v4 + "/", "").replace("-", "_")
        sub_api = ""
        if "/" in endpoint:
            sub_api = endpoint.split("/")[1]
            endpoint = endpoint.split("/")[0]
        user_sv = user_sv or Services(user_headers)  # Don't remove, use for eval
        api_sv = api_sv or eval(f"user_sv.{endpoint}")
        _username = user_sv.username if not api_sv else Services(api_sv.headers).username
        logger.info(f"- [{_username}] Verify deleted items")

        data_items = None  # Avoid, warning of PyCharm
        deleted_items = None  # Avoid, warning of PyCharm

        ids = (ids if isinstance(ids, list) else [ids]) if ids else []
        amount = amount if amount is not None else len(ids)
        item_type = kwargs.get("item_type", None)
        page_size = kwargs.get("page_size", 100)
        kwargs_retries = kwargs.get("retries")
        retries = max(2, data.retries - retries_count) if not kwargs_retries else kwargs_retries
        sleep = kwargs.get("sleep", data.sleep)
        query_params = dict(page_size=page_size, modified_gte=modified_gte, has_del=1)
        for i in range(retries):
            retries_count += 1
            old_data_items = data_items or []
            resp = get_all_data_api(
                query_params=query_params,
                api_sv=api_sv,
                sub_api=sub_api,
                step=step,
                check_code=check_code,
            )

            data_items = (
                [item for item in resp["data"] if item["id"] in ids]
                if ids and resp["data"]
                else []
            )

            deleted_items = (
                [item for item in resp["data_del"] if item["item_id"] in ids]
                if ids and resp["data_del"]
                else resp.get("data_del")
            )

            deleted_items = (
                [
                    item
                    for item in deleted_items
                    if item_type == item.get("item_type", None)
                ]
                if item_type
                else deleted_items
            )

            cond_1 = (
                    not data_items
                    and deleted_items
                    and len(deleted_items) >= amount
                    and len(deleted_items) >= len(ids)
            )
            cond_2 = amount == 0 and not data_items
            cond_3 = (
                             amount > 0
                             and not deleted_items
                             and len(old_data_items) == len(data_items)
                     ) and i == 2
            if any((cond_1, cond_2, cond_3)):
                break

            logger.info(f"- Deleted {len(deleted_items)} items")
            datetime_util.wait_for_worker(
                sleep, i + 1, retries, f"for worker delete item {endpoint!r}"
            )

        logger.info("- Verify all data items is deleted")
        response_util.check_data_equals(len(data_items), 0, api_info="data_amount")
        if amount != 0:
            logger.info("- Verify all data_del items is created")
            response_util.check_data_greater_or_equals(
                len(deleted_items), amount, api_info="data_del_amount"
            )
            deleted_ids = [item["item_id"] for item in deleted_items] if ids else []
            response_util.check_data_equals(
                sorted(deleted_ids), sorted(ids), api_info="deleted_ids"
            )
        return dict(data=data_items, data_del=deleted_items, retries_count=retries_count)

    return _handler


@pytest.fixture
def verify_quota(data, headers, logger):
    retries = data.retries
    sleep = data.sleep

    def _handler(storage_1, *, ops=operator.ge, user_headers=headers):
        storage_2 = None
        for i in range(retries):
            storage_2 = Services(user_headers).subscription.get(step=PREREQUISITE)[
                "data"
            ]["components"][0]["used"]
            cond_1 = ops(storage_2, storage_1)
            if any((cond_1,)):
                break

            datetime_util.wait_for_worker(
                sleep, i + 1, retries, "for worker 'report cache user'"
            )
            logger.info(f"- Storage used after is: {storage_2!r}")

        match ops:
            case operator.ge:
                response_util.check_data_greater_than(
                    storage_2, storage_1, api_info="storage_used"
                )
            case operator.eq:
                response_util.check_data_equals(
                    storage_2, storage_1, api_info="storage_used"
                )
            case operator.le:
                response_util.check_data_less_than(
                    storage_2, storage_1, api_info="storage_used"
                )
        return storage_2

    return _handler


@pytest.fixture
def check_deleted_data(logger):
    @catch_result_failed
    def _handler(response, payload, is_get=False):
        logger.info("--- Check deleted data ---")
        sort_by = "id"
        payload_data = (
            payload.get("data", payload if isinstance(payload, list) else [payload])
            if isinstance(payload, dict)
            else payload if isinstance(payload, list) else [payload]
        )
        new_payload = sorted(payload_data, key=lambda k: k[sort_by])
        response_data = response["data"]
        if is_get:
            response_data = response["data_del"]
            new_payload = [
                {
                    "item_id": item["id"],
                    "is_recovery": 0
                } for item in new_payload
            ]
        new_data = sorted(response_data, key=lambda k: k[sort_by])

        result = [
            response_util.check_payload_contains(
                new_data, new_payload, api_info="payload"
            ),
            response_util.check_duplicate_data(
                response.get("data_del", []), ["created_date", "updated_date"]
            )
        ]

        return all(result)

    return _handler


@pytest.fixture(scope="package")
def verify_added_to_shared_collection(data, logger):
    def _handler(
            collection_ids,
            service: Services,
            **kwargs,
    ):
        """
        This fixture is used to make sure the member has been added to the shared collection
        """
        col_id_list = (
            [collection_ids] if not isinstance(collection_ids, list) else collection_ids
        )

        retries = kwargs.get("retries", data.retries)
        sleep = kwargs.get("sleep", data.sleep)
        query_ids = dict(ids=", ".join(str(item) for item in col_id_list))

        time.sleep(0.5)  # Waiting for member added to shared collection first
        actual_col_ids = None
        query_params = dict(page_size=len(col_id_list)) | query_ids
        for i in range(retries):
            resp = service.collections_member.get(query_params, check_code=0)["data"]
            actual_col_ids = [item["id"] for item in resp]
            cond_1 = len(actual_col_ids) == len(col_id_list)
            if any((cond_1,)):
                break

            datetime_util.wait_for_worker(
                sleep, i + 1, retries, "for member to be added to shared collection"
            )

        response_util.check_data_equals(
            sorted(actual_col_ids),
            sorted(col_id_list),
            api_info="collection_id",
        )
        return actual_col_ids

    return _handler


@pytest.fixture(scope="package")
def handle_not_join_shared_collection(
        logger,
        users_test,
        verify_added_to_shared_collection,
):
    """
    Fixture: Handle different cases of shared_status.
    This method shortens the effort of test cases verifying ex-member's permission.
    """

    def _handler(
            shared_status,
            sharing_id: int = None,
            collection_id: int = None,
            owner_service: Services = None,
            member_service: Services = None,
            answer=False
    ):
        """
        Owner's action: sharing_id & owner_service.
        Member's action: collection_id & member_service

        :param shared_status: shared_status for member after this action.
         This is the required param and only takes possible values of (3, 4)

        :param sharing_id: Sharing ID (when owner sends invitation), used for the case of owner un-sharing.
        :param owner_service: Services object for owner performing `unshare` action.

        :param collection_id: Collection ID, used for member leaving collection.
        :param member_service: Services object for member performing `leave` action.
        :param answer: should be used ONLY when shared_status = leave or removed as a pre-condition
        """

        owner_service = owner_service or users_test.owner
        member_service = member_service or users_test.member

        if answer and shared_status in [SharedStatusEnum.leave, SharedStatusEnum.removed]:
            logger.info("- Member accepts to join shared collection")
            shared_data = member_service.share_members.answer(collection_id=collection_id)["data"]
            sharing_id = [item["id"] for item in shared_data]
            verify_added_to_shared_collection(collection_ids=collection_id, service=member_service)

        match shared_status:
            case SharedStatusEnum.pending:
                logger.info(f"- No actions needed as pending (shared_status={shared_status})")

            case SharedStatusEnum.decline:
                logger.info(f"- Member declines to join shared collection (shared_status={shared_status})")
                member_service.share_members.answer(collection_id=collection_id, shared_status=shared_status)

            case SharedStatusEnum.removed:
                logger.info(
                    f"- Owner removes member from shared collection (shared_status={shared_status})"
                )

                owner_service.share_members.put_un_share(share_id=sharing_id)
            case SharedStatusEnum.leave:
                logger.info(
                    f"- Member leaves shared collection (shared_status={shared_status})"
                )
                member_service.share_members.put_leave_share(collection_id=collection_id)

            case _:
                logger.warning(
                    f"- Invalid shared_status: {shared_status}"
                )

    return _handler


@pytest.fixture(scope="package")
def handle_conference_participant(
        logger, users_test,
        create_channel_realtime,
):
    """
    Fixture: Handle different cases of shared_status.
    This method shortens the effort of test cases verifying ex-member's permission.
    """

    def _handler(
            channel_id,
            member_id=None,
            owner_service: Services = None,
            member_service: Services = None,
            conf_status=None
    ):

        owner_service = owner_service or users_test.owner
        member_service = member_service or users_test.member
        conf_status = ConfStatusEnum().get_key(conf_status)

        match conf_status:
            case ConfStatusEnum.not_added:
                logger.info(f"- No actions needed as not_added (shared_status={conf_status})")

            case ConfStatusEnum.revoked | ConfStatusEnum.leave:
                if not member_id:
                    logger.info(f"- Add member: {member_service.username} into channel: {channel_id}")
                    member_id = owner_service.conference_members.create(email=member_service.email)["data"][0]["id"]
                    verify_channel_created(channel_ids=channel_id, user_headers=member_service.headers)

                if conf_status == ConfStatusEnum.revoked:
                    logger.info("- Owner revokes member out of the channel")
                    owner_service.conference_members.put_remove(item_id=member_id)

                else:
                    logger.info("- Member leaves the channel")
                    member_service.conference.post_delete(item_id=member_id)

            case _:
                logger.warning(
                    f"- Invalid shared_status: {conf_status}"
                )

        return dict(
            member_id=member_id,
        )

    return _handler


# ----------------- #
# CHATTING CHANNELS #
# ----------------- #


@pytest.fixture(scope="package")
def verify_channel_arn_created(headers, data, logger):
    def _handler(channel_ids, user_headers=headers, **kwargs):
        channel_id_list = (
            [channel_ids] if not isinstance(channel_ids, list) else channel_ids
        )
        retries = kwargs.get("retries", data.retries)
        sleep = kwargs.get("sleep", data.sleep)
        exp_channel_ids = None  # Avoid Pycharm warning

        time.sleep(1)  # Waiting for worker create 'channel_arn'
        resp = None
        for i in range(retries):
            resp = Services(user_headers).chatting.get_websocket(
                step=VERIFY, check_code=0
            )
            if resp["error"]:
                time.sleep(sleep)  # Waiting for worker
                continue

            exp_channel_ids = [
                item["internal_channel_id"]
                for item in resp["data"]["channels"]
                if item["internal_channel_id"] in channel_id_list
            ]
            cond_1 = sorted(exp_channel_ids) == sorted(channel_id_list)
            if any((cond_1,)):
                break

            datetime_util.wait_for_worker(
                sleep, i + 1, retries, "for worker creating 'channel_arn'"
            )
        response_util.check_data_equals(
            sorted(exp_channel_ids), sorted(channel_id_list)
        )

        if kwargs.get("get_channel_arn"):
            channel_arn = [
                item["channel_arn"]
                for item in resp["data"]["channels"]
                if item["internal_channel_id"] in channel_id_list
            ]

            return channel_arn[0] if not isinstance(channel_ids, list) else channel_arn

    return _handler


@pytest.fixture(scope="package")
def check_chatting_message_get_data():
    """
    Check chatting messages.
    Authors: Uyen Ho, Quang Bui
    """

    @catch_result_failed
    def _handler(resp_data, sent_msg_data, payload_message, sort_order="DESC"):
        sort_desc = sort_order == "DESC"
        sent_msg_data = (
            sent_msg_data.get("data", sent_msg_data)
            if isinstance(sent_msg_data, dict)
            else sent_msg_data
        )
        sent_msg_data = (
            sent_msg_data if isinstance(sent_msg_data, list) else [sent_msg_data]
        )
        payload_message = payload_message or []
        payload_message = (
            payload_message if isinstance(payload_message, list) else [payload_message]
        )
        actual_msg = [
            item
            for item in resp_data["data"]["ChannelMessages"]
            if item["MessageId"] in [msg["MessageId"] for msg in sent_msg_data]
        ]
        expected_msg = [
            (
                dict(MessageId=item["MessageId"], Status=item["Status"]) | dict()
                if not payload_message
                else dict(Content=payload_message[idx]["msg"])
            )
            for idx, item in enumerate(sent_msg_data)
        ]

        actual_channel_arn = [item["ChannelArn"] for item in sent_msg_data]

        result = [
            response_util.check_data_equals(
                {resp_data["data"]["ChannelArn"]}, set(actual_channel_arn)
            ),
            response_util.check_payload_contains(actual_msg, expected_msg),
        ]

        if len(resp_data["data"]["ChannelMessages"]) > 1:
            short_channel_messages = [
                {
                    "MessageId": item["MessageId"],
                    "Content": item["Content"],
                    "CreatedTimestamp": item["CreatedTimestamp"],
                }
                for item in resp_data["data"]["ChannelMessages"]
            ]
            actual_msgs = short_channel_messages
            expected_msgs = sorted(
                short_channel_messages,
                key=lambda x: x["CreatedTimestamp"],
                reverse=sort_desc,
            )
            result.append(
                response_util.check_payload_equals(actual_msgs, expected_msgs)
            )
        return all(result)

    return _handler


@pytest.fixture(scope="package")
def ssl_context():
    """
    Create SSL context.
    Authors: Uyen Ho, Quang Bui
    """
    # Define an SSL context that will connect to TLS 1.2+ servers
    _ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    _ssl_context.minimum_version = ssl.TLSVersion.TLSv1_2
    _ssl_context.maximum_version = ssl.TLSVersion.TLSv1_3

    # Load the certificates authorities via the certifi library
    _ssl_context.load_verify_locations(certifi.where())
    return _ssl_context


@pytest.fixture(scope="package")
def check_websocket_connection():
    """
    Check websocket connection.
    Authors: Uyen Ho, Quang Bui
    """

    def _handler(websocket):
        response = websocket.recv()
        response_util.check_data_equals(
            response,
            '{"Headers":{"x-amz-chime-event-type":"SESSION_ESTABLISHED","x-amz-chime-message-type":"SYSTEM"}}',
        )

    return _handler


@pytest.fixture(scope="package")
def check_chatting_websocket(logger, ssl_context, check_websocket_connection):
    """
    Check chatting messages by websocket.
    Authors: Uyen Ho, Quang Bui
    """

    def _handler(
            new_data, channel_ids: list, channel_type: int = ChatChannelType.CHAT_CONFERENCE
    ):
        channel_ids = (
            [channel_ids] if not isinstance(channel_ids, list) else channel_ids
        )

        logger.info("- Verify contains all created channels")
        _ = [
            response_util.check_data_contains(
                [item["internal_channel_id"] for item in new_data["data"]["channels"]],
                item,
            )
            for item in channel_ids
        ]
        resp_data = [
            item
            for item in new_data["data"]["channels"]
            if item["internal_channel_id"] in channel_ids
        ]

        logger.info("- Verify websocket internal_channel_type")
        internal_channel_type = set(item["internal_channel_type"] for item in resp_data)
        response_util.check_data_equals(internal_channel_type, {channel_type})

        logger.info("- Verify websocket session id")
        session_id = set([item["channel_arn"].split("/")[1] for item in resp_data])
        response_util.check_data_equals(
            len(session_id), 1, api_info="contains sessionId"
        )
        response_util.check_data_not_contains(
            new_data["data"]["websocketUrl"],
            f"sessionId={list(session_id)[0]}",
            api_info="new sessionId",
        )

        logger.info("- Verify websocket is Web Socket Protocol")
        response_util.check_data_contains(
            new_data["data"]["websocketUrl"], "wss://", api_info="socket protocol"
        )

        logger.info("- Verify websocket can be connected")
        with connect(
                new_data["data"]["websocketUrl"], ssl_context=ssl_context
        ) as websocket:
            check_websocket_connection(websocket)

    return _handler


@pytest.fixture(scope="package")
def verify_channel_arn_removed(data, logger):
    def _handler(channel_ids: list, actor_service: Services = None, **kwargs):
        retries = kwargs.get("retries", data.retries)
        sleep = kwargs.get("sleep", data.sleep)
        actual_channel_ids = list()

        actor_service = actor_service or Services()
        for i in range(retries):
            resp = actor_service.chatting.get_websocket(step=VERIFY, check_code=0)
            if resp["error"]:
                time.sleep(sleep)  # Waiting for worker
                continue

            actual_channel_ids = [
                item["internal_channel_id"]
                for item in resp["data"]["channels"]
                if item["internal_channel_id"] in channel_ids
            ]

            if all(item not in channel_ids for item in actual_channel_ids):
                break

            if i != retries - 1:
                logger.info(
                    "- [Waiting] for worker removing 'channel_arn' "
                    f"{int(sleep) if float(sleep).is_integer() else sleep}s ..... ({i + 1})"
                )
                time.sleep(sleep)  # Waiting for worker

        return response_util.check_data_not_contains(actual_channel_ids, channel_ids)

    return _handler


@pytest.fixture(scope="package")
def get_chatting_websocket(logger, data, schema_chatting, user_test):
    """
    Fixture: Get Channel ARN.
    (Moved from conferencing/conftest for common use)
    Authors: Quang Bui
    """

    def _handler(
            actor_service: Services = None,
            check_code=200,
            step=TEST,
            schema="",
            user_headers=user_test.headers,
    ):
        actor_service = actor_service or Services(user_headers)
        if step == _OBSERVER and not schema:
            schema = schema_chatting[f"get_{check_code}_websocket"]

        return actor_service.chatting.get_websocket(
            step=step, check_code=check_code, schema=schema
        )

    return _handler


@pytest.fixture
def get_channel_arn(get_chatting_websocket, user_test):
    """
    Fixture: Get Channel ARN.
    (Moved from conferencing/conftest for common use)
    Authors: Quang Bui
    """

    def _handler(channel_id, resp_socket=None, user_headers=user_test.headers):
        if not resp_socket:
            resp_socket = get_chatting_websocket(user_headers=user_headers)
        channel_arn = [
            item["channel_arn"]
            for item in resp_socket["data"]["channels"]
            if item["internal_channel_id"] == channel_id
        ]
        response_util.check_data_equals(len(channel_arn), 1, api_info="channel_arn")
        return channel_arn[0]

    return _handler


# ---- #
# FILE #
# ---- #


@pytest.fixture(scope="package")
def create_file(request, logger):
    def _handler(filename=None, *, size=1, real_image=False):
        if 2 <= size <= 100:
            list_large_files = [int(re.findall(r'\d+', item)[0]) for item in consts.files.LARGE_FILES]
            nearest_size = min(list_large_files, key=lambda x: abs(x - size))
            filepath = consts.files.LARGE_FILES[f"file{nearest_size}MB"]
            filename = file_util.get_file_name(filepath)
            logger.info(f"- Get file {filename!r} with size={nearest_size}MB")
            return filepath
        elif real_image:
            filename = filename or random.choice(
                [file_util.get_file_name(fp) for fp in consts.files.FILES.values() if "image" in str(fp)]
            )
            logger.info(f"- Get file {filename!r}")
            file_ext = file_util.get_file_ext(filename)
            path = consts.files.FILES[file_ext]
        else:
            filename = filename or random.choice(
                [file_util.get_file_name(fp) for fp in consts.files.FILES.values() if "image" not in str(fp)]
            )
            logger.info(f"- Create file {filename!r} with size={size}MB")
            path = f"{pathlib.Path().resolve()}/{filename}"
            os.system(f"dd if=/dev/zero of={filename} bs=1024 count={size * 1000}")

            request.addfinalizer(lambda: file_util.delete_file(path))
        return path

    return _handler


@pytest.fixture(scope="package")
def write_file(request, logger):
    def _handler(resp, filename):
        logger.info(f"- Write file {filename}")
        path = f"{pathlib.Path().resolve()}/{filename}"
        with open(path, 'wb') as f:
            f.write(resp.content)

        request.addfinalizer(lambda: os.system(f"rm -rf {path}"))
        return path

    return _handler


# ------------------- #
# DATABASE CONNECTION #
# ------------------- #


@pytest.fixture(scope="session")
def database_attributes(res_yaml):
    databases = res_yaml["databases"]
    return databases["name"], databases["attributes"]


@pytest.fixture(scope="session")
def create_table_database_connection(runtime_profile, database_attributes):
    path_archive_benchmark = consts.project.ROOT_DIR / ".benchmark"
    if not pathlib.Path.is_dir(path_archive_benchmark):
        pathlib.Path.mkdir(path_archive_benchmark)

    time_database = datetime.now().strftime("%d%m%H%M%S")
    name_database = f"{string_util.unique_uuid1()}-{time_database}"
    database = path_archive_benchmark / f"{name_database}.db"
    with contextlib.closing(sqlite3.connect(database)) as connection:
        table_name, table_attributes = database_attributes
        values = [f"{k} {v}" for k, v in table_attributes.items()]
        cursor = connection.cursor()
        cursor.execute(f"CREATE TABLE IF NOT EXISTS {table_name}({','.join(values)});")
        yield connection

    if not runtime_profile["benchmark"]:
        if pathlib.Path.is_dir(path_archive_benchmark):
            shutil.rmtree(path_archive_benchmark)


@pytest.fixture(scope="session", autouse=False, name=str(uuid.uuid1()).split("-")[0])
def save_response_time_to_database(
        runtime_profile, create_table_database_connection, database_attributes
):
    """Auto get response time to local database"""

    def patch(f):
        @functools.wraps(f)
        def wrapper(*args, **kwargs):
            custom_args = args
            result = f(*args, **kwargs)

            if not runtime_profile["benchmark"]:
                return result

            response, *_ = custom_args
            _method = response.request.method
            _uri, *_params = response.request.path_url.split("?")
            _query_params = "" if len(_params) < 1 else _params[0]
            _response_time = response.elapsed.total_seconds()
            _status_code = response.status_code
            _request_payload = ""
            with contextlib.suppress(Exception):
                _request_payload = response.request.body.decode("utf-8")

            table_name, table_attributes = database_attributes
            table_attributes = table_attributes.keys()
            values = ",".join("?" for _ in table_attributes)

            cursor = create_table_database_connection.cursor()
            cursor.execute(
                f"INSERT INTO {table_name}({', '.join(table_attributes)}) VALUES ({values});",
                (
                    _method,
                    _uri,
                    _response_time,
                    _status_code,
                    repr(_query_params),
                    repr(_request_payload),
                ),
            )
            create_table_database_connection.commit()

            return result

        return wrapper

    response_util.check_response = patch(response_util.check_response)


# ------------ #
# INITIAL DATA #
# ------------ #


@pytest.fixture(scope="session", autouse=True, name=string_util.unique_uuid1())
def create_devicetoken(data, logger, runtime_profile, headers):
    """
    Create data:
    Create device token for user if using flo_app as "ios" or "ipad"
    """
    if runtime_profile["flo_app"] in ["ios", "ipad"]:
        env = str(runtime_profile["env"])
        payload = devicetoken_model.devicetoken_list_for_apns()
        resp_post = XRequests.post(
            url=data.url.devicetoken,
            headers=headers,
            json=dict(
                data=(
                        dict(device_token=random_util.random_str_by_len(64))
                        | payload[env.replace("40", "")][runtime_profile["flo_app"]]
                )
            ),
            step=PREREQUISITE,
            check_code=201,
        )
        device_token_login_app = resp_post.json()["data"]["device_token"]
    yield
    if runtime_profile["flo_app"] in ["ios", "ipad"]:
        logger.info(f"Delete device token {device_token_login_app!r} after testing")
        payload_delete = dict(data=dict(device_token=device_token_login_app))
        XRequests.post(
            url=data.url.devicetoken_delete,
            headers=headers,
            json=payload_delete,
            step=CLEAN,
            check_code=200,
        )


# -------- #
# REALTIME #
# -------- #


@pytest.fixture(scope="module")
def alm_socket(headers, setup_socket_connection):
    """
    API last modified socket
    Connect socket before run framework
    """
    user_sv = Services(headers)
    with setup_socket_connection(user_sv) as user_sio:
        yield user_sio


@pytest.fixture(scope="package")
def setup_socket_connection(headers):
    def _handler(service: Services = None, user_headers=headers):
        service = service or Services(user_headers)
        # socket_data = service.real_time.get_socket(step=PREREQUISITE)["data"]
        # response_util.check_data_not_equals(socket_data, {})
        sio = RealTimeServer(service)

        return sio

    return _handler


@pytest.fixture(scope="module")
def contact_info_sio(users_test, setup_socket_connection):
    """
    Connect socket before run test case
    """
    owner_sv = users_test.owner
    member_sv = users_test.member
    with setup_socket_connection(owner_sv) as owner_sio, setup_socket_connection(member_sv) as member_sio:
        yield DotDict(
            owner_sio=owner_sio, member_sio=member_sio
        )


@pytest.fixture(scope="package")
def create_channel_realtime(logger):
    def _handler(
            owner: Services,
            members: Services | list[Services],
            channel_type,
            title=None,
            channel_id=None,
            access=SharedAccessEnum.editor,
            answer=True,  # input this value for shared collection if needed
            wait_channel=True
    ):
        members_sv = members if isinstance(members, list) else [members]
        channel_type_key = ChannelType.get_key(channel_type)
        channel_type_val = ChannelType.get_value(channel_type)
        channel_title = title or "[FLOW] " + random_util.random_title()
        match channel_type:
            case ChannelType.collection:
                conf_data = owner.share_members.share_collection_to_members(
                    members_sv,
                    name=channel_title,
                    collection_id=channel_id,
                    access=access,
                    answer=answer
                )
                channel_id = conf_data['collection_id']
                channel_data = conf_data['shared_collections']
                channel_members = conf_data['shared_members']
            case _:
                conf_data = owner.conference_members.create_conf_with_members(
                    share_title=channel_title,
                    title=channel_title,
                    member_emails=[member_item.email for member_item in members_sv],
                    channel_id=channel_id
                )
                channel_id = conf_data['channel_id']
                channel_data = conf_data['conf_data']
                channel_title = channel_data[0]['title'] or channel_data[0]["share_title"]
                channel_members = conf_data['members_data']

        channel = f"{channel_type_key}_{channel_id}"
        logger.info(f"- Channel {channel}: {channel_title!r}")
        logger.info(f"  . Owner: {owner.email}")
        logger.info(f"  . Members: {', '.join([member.email for member in members_sv])}")

        if wait_channel:
            verify_channel_created(channel_id, channel_type, user_headers=members_sv[-1].headers, is_member=True)

        return dict(
            channel_data=channel_data,
            channel_members=channel_members,
            channel=channel,
            channel_id=channel_id,
            channel_title=channel_title,
            channel_type=channel_type_val,
        )

    return _handler


@pytest.fixture(scope="package")
def create_channel_realtime_sio(logger, create_channel_realtime):
    def _handler(
            owner: RealTimeServer,
            members: RealTimeServer | list[RealTimeServer],
            channel_type,
            title=None,
            channel_id=None,
    ):
        members_sio = members if isinstance(members, list) else [members]
        members_sv = [sio.services for sio in members_sio]
        channel_data = create_channel_realtime(
            owner.services, members_sv, channel_type,
            title=title, channel_id=channel_id, wait_channel=False
        )
        wait_for_events(
            sio_list=members_sio,
            message_code=[MessageCode.conference_add_participant, MessageCode.shared_collection_join],
            is_any=True
        )
        return channel_data

    return _handler


@pytest.fixture(scope="module")
def connect_socket(setup_socket_connection, users_test):
    owner_sv, member_sv_1, member_sv_2 = (
        users_test.owner,
        users_test.member,
        users_test.member_2,
    )

    with (
        setup_socket_connection(owner_sv) as owner_sio,
        setup_socket_connection(member_sv_1) as member_sio_1,
        setup_socket_connection(member_sv_2) as member_sio_2,
    ):
        yield DotDict(owner=owner_sio, member=member_sio_1, member_2=member_sio_2)


@pytest.fixture(scope="package")
def check_socket_chat_new_message(logger):
    """
    This fixture is used to check new socket CHAT or CHAT_EVENT: chat_user_message
    """

    def _handler(
            message_data, author_sv, channel_id, sio_list=None
    ):
        sio_list = sio_list if isinstance(sio_list, list) else [sio_list]
        channel_type = message_data.get("channel_type", ChannelType.conference_value)
        exp_metadata = {
                           k: v for k, v in message_data.get("metadata", {}).items()
                           if k in ["message_uid", "created_date", "title"]
                       } | {
                           "channel": f"{ChannelType.get_key(channel_type)}_{channel_id}",
                       }

        msg_code = MessageCode.chat_new_message
        msg_code.content = message_data.get("message_text", "")

        results = []
        for sio in sio_list:
            logger.info(
                f" - User {sio.username!r} receive {msg_code.message_code!r} {msg_code.event_type} !"
            )

            results += [check_socket_event(
                [item for item in sio.recv_msg_code if msg_code.message_code in str(item)],
                **msg_code,
                sender=author_sv.email,
                channel_type=channel_type,
                metadata=exp_metadata,
                expected_payload={"channel": f"user_{sio.email}"} | {
                    k: v
                    for k, v in message_data.items()
                    if k in [
                        "channel",
                        "fullname",
                        "has_avatar"
                    ]
                },
            )]

        return all(results)

    return _handler


@pytest.fixture(scope="package")
def check_socket_chat_user_message(logger):
    """
    This fixture is used to check new socket CHAT or CHAT_EVENT: chat_user_message
    """

    def _handler(
            message_data, author_sv, channel_id,
            channel_type=ChannelType.conference,
            sio_list=None,
            sv_list=None,  # for displaying username on logger
            edit=False,
            delete=False,
            ref=None
    ):
        sio_list = sio_list if isinstance(sio_list, list) else [sio_list]
        message_data = message_data if isinstance(message_data, list) else [message_data]

        results = []
        for msg_item in message_data:
            message_item = msg_item.get("data", msg_item)
            exp_metadata = {} if delete else message_item.get("metadata", {})

            msg_code = (
                MessageCode.chat_user_edited if edit
                else MessageCode.chat_user_deleted if delete
                else MessageCode.chat_user_message
            )
            msg_code.content = "" if delete else message_item.get("message_text", "")
            for sio in sio_list:
                logger.info(f" - User {sio.username!r} receive {msg_code.message_code!r} {msg_code.event_type} !")
                results += [check_socket_event(
                    [item for item in sio.recv_msg_code if msg_code.message_code in str(item)],
                    **msg_code,
                    sender=author_sv.email,
                    channel_type=channel_type,
                    metadata=exp_metadata,
                    # channel=channel_id,
                    expected_payload=(
                            dict(
                                channel_id=channel_id,
                                channel_type=ChannelType.get_value(channel_type),
                                parent_uid="",
                                content_marked="",
                                message_marked={},
                            )
                            | {
                                k: v
                                for k, v in message_item.items()
                                if k not in ["message_uid", "message_text", "email", "reply_number"]
                            }
                    ),
                    remove_fields=[
                        "time",
                        "message_uid",
                        "event_timestamp",
                    ],
                    chat_message_uid=(
                        None if not edit and not delete else message_item["message_uid"]
                    ),
                )]

        return all(results)

    return _handler


# @pytest.fixture(scope="package")
# def verify_last_modified_realtime(
#         logger, data, headers,
# ):
#     def _handler(
#             *,
#             alm_socket,
#             api_name,
#             updated_date,
#             event_type=EventType.event,
#             sender=data["user"],
#             **kwargs,
#     ):
#         alm_socket.recv(
#             timeout=api_last_modified_model.REALTIME_TIMEOUT,
#         )  # Wait for new event
#         # print(json.dumps(alm_socket.recv_data["EVENT"], indent=2))
#         receiver = kwargs.get("receiver", sender)
#         logger.info("---- Header ----")
#         result_1 = check_socket_header(
#             alm_socket.recv_data, event_type, sender=sender, receiver=receiver
#         )
#
#         logger.info("---- Payload ----")
#         message_code = MessageCode.api_last_modified
#
#         result_2 = check_socket_payload(
#             alm_socket.recv_data,
#             event_type,
#             message_code=message_code.message_code,
#             content=message_code.get_content(api_name),
#             metadata=dict(
#                 api_name=api_name,
#                 email=sender,
#                 updated_date=updated_date,
#                 event_timestamp=updated_date,
#             ),
#             channel=receiver,
#             remove_fields=["message_uid"],
#         )
#         result = [result_1, result_2]
#         if kwargs.get("clean_recv_data", True):
#             alm_socket.clean_recv_data()
#         return all(result)
#
#     return _handler


# -------------------- #
# OBJECTS RELATED DATA #
# -------------------- #

@pytest.fixture(scope="package")
def create_objects_related_linked_collection(logger, create_objects):
    def _handler(objects_data, col_id, object_type=None, amount=1, account_id=0, user_sv: Services = None):
        user_sv = user_sv or Services()
        object_type = object_type or objects_data[0].get("object_type", None)
        if object_type not in ObjectsModel.linked_collection_objects().list_val + [ObjectsModel.COLLECTION]:
            return dict()
        # Create linked collection
        logger.info("+ Create linked collection objects")
        objects_data_col = objects_data
        if object_type in [ObjectsModel.COLLECTION]:
            list_object = list(
                set(ObjectsModel.trashes().list_val) - set(ObjectsModel.collections().list_val)
            ) + [ObjectsModel.CONFERENCING]
            _list_object = random.sample(list_object, amount)
            objects_data_col = []
            for object_type in _list_object:
                objects_data_col.extend(
                    create_objects(object_type, collection_id=col_id, amount=1)["data"]
                )
        if user_sv.is_member:
            return dict(
                linked_collection_object_members=user_sv.linked_collection_object_members.create_by_objects(
                    collection_id=col_id,
                    object_data=objects_data_col
                )["data"]
            )
        else:
            return dict(
                linked_collection_objects=user_sv.linked_collection_objects.create_by_objects(
                    collection_id=col_id,
                    object_data=objects_data_col,
                    account_id=account_id
                )["data"]
            )

    return _handler


@pytest.fixture
def create_objects_related_kanban_cards(logger):
    def _handler(objects_data, col_id, object_type=None, account_id=0, user_sv: Services = None):
        user_sv = user_sv or Services()
        object_type = object_type or objects_data[0].get("object_type", None)
        if object_type not in ObjectsModel.kanban_cards().list_val:
            return dict()
        # Create kanban cards
        logger.info("+ Create kanban cards")
        kanban_id = user_sv.kanbans.create(
            collection_id=col_id, is_member=(RolesModel.is_member_role(user_sv.role))
        )["data"][0]["id"]
        kanban_card = user_sv.kanban_cards.create_by_objects(
            kanban_id=kanban_id,
            object_data=objects_data,
            account_id=account_id
        )['data']

        return dict(
            kanban_cards=kanban_card
        )

    return _handler


@pytest.fixture
def create_objects_related_linked_objects(logger, create_objects):
    def _handler(objects_data, object_type=None, amount=1, account_id=0, user_sv: Services = None):
        user_sv = user_sv or Services()
        object_type = object_type or objects_data[0].get("object_type", None)
        if object_type not in ObjectsModel.linked_objects().list_val:
            return dict()

        # Create linked objects
        logger.info("+ Create linked objects")
        other_object_type = random.choice(
            list(set(ObjectsModel.linked_objects().list_val) - {ObjectsModel.CONFERENCE_HISTORY}))
        logger.info(f"- Link {object_type!r} with {other_object_type!r}")
        source_objects_data = create_objects(
            object_type=other_object_type, amount=amount,
            user_headers=user_sv.headers, username=user_sv.email
        )["data"]

        logger.info(f"- Link {other_object_type!r} with {object_type!r}")
        destination_objects_data = create_objects(
            object_type=other_object_type, amount=amount,
            user_headers=user_sv.headers, username=user_sv.email
        )["data"]

        linked_obj_01 = user_sv.linked_objects.create_by_objects(
            object_data_source=objects_data, object_data_destination=destination_objects_data,
            source_account_id=account_id,
        )["data"]
        linked_obj_02 = user_sv.linked_objects.create_by_objects(
            object_data_source=source_objects_data, object_data_destination=objects_data,
            destination_account_id=account_id,
        )["data"]

        return dict(
            linked_objects=linked_obj_01 + linked_obj_02
        )

    return _handler


@pytest.fixture
def create_objects_related_recent_objects(logger):
    def _handler(objects_data, object_type=None, account_id=0, user_sv: Services = None):
        user_sv = user_sv or Services()
        object_type = object_type or objects_data[0].get("object_type", None)
        if object_type not in ObjectsModel.recent_objects().list_val:
            return dict()
        # Create recent objects
        logger.info(f"+ Create recent objects {object_type!r}")
        recent_obj = user_sv.recent_objects.create_by_objects(
            object_data=objects_data,
            account_id=account_id
        )["data"]

        return dict(
            recent_objects=recent_obj
        )

    return _handler


@pytest.fixture
def create_objects_related_histories(logger):
    def _handler(objects_data, object_type=None, account_id=0, user_sv: Services = None):
        user_sv = user_sv or Services()
        object_type = object_type or objects_data[0].get("object_type", None)
        if object_type not in ObjectsModel.histories().destination.list_val + [ObjectsModel.CONTACT]:
            return dict()
        # Create contact history
        logger.info(f"+ Create contact history with {object_type!r}")
        if object_type in [ObjectsModel.CONTACT]:
            histories = user_sv.histories.create_by_objects(
                object_data_source=objects_data,
                source_account_id=account_id
            )["data"]
        else:
            histories = user_sv.histories.create_by_objects(
                object_data_destination=objects_data,
                destination_account_id=account_id
            )["data"]

        return dict(
            histories=histories
        )

    return _handler


@pytest.fixture
def create_objects_related_trackings(logger):
    def _handler(objects_data, object_type=None, account_id=0, user_sv: Services = None):
        user_sv = user_sv or Services()
        object_type = object_type or objects_data[0].get("object_type", None)
        if object_type not in ObjectsModel.trackings().list_val:
            return dict()
        # Create email tracking
        logger.info(f"+ Create email tracking with {object_type!r}")
        trackings = user_sv.trackings.create_by_objects(
            object_data=objects_data,
            account_id=account_id
        )["data"]

        return dict(
            trackings=trackings
        )

    return _handler


@pytest.fixture
def create_objects_related_data(
        logger,
        create_objects_related_linked_collection,
        create_objects_related_kanban_cards,
        create_objects_related_linked_objects,
        create_objects_related_recent_objects,
        create_objects_related_histories,
        create_objects_related_trackings,
):
    def _handler(
            objects_data, col_id=None, object_type=None, *, amount=1, account_id=0, exclude_list=None,
            include_list=None,
            user_sv: Services = None
    ):
        user_sv = user_sv or Services()
        objects_data = objects_data.get("data", []) if isinstance(objects_data, dict) else objects_data
        objects_data = objects_data if isinstance(objects_data, list) else [objects_data]
        object_type = object_type or objects_data[0].get("object_type", None)
        if not col_id:
            col_item = Services().collections.create()["data"][0]
            col_id = col_item["id"]

        objects_dict = {}
        if object_type in [ObjectsModel.COLLECTION, ObjectsModel.BOOKMARK, ObjectsModel.FILE]:
            match object_type:
                case ObjectsModel.BOOKMARK:
                    object_endpoint = "urls" if user_sv.role == RolesModel.ROLE_OWNER else "url_members"
                case ObjectsModel.FILE:
                    object_endpoint = "clouds"
                case _:
                    object_endpoint = "collections"
            objects_dict = {
                object_endpoint: objects_data
            }

        exclude_list = exclude_list or []
        include_list = include_list or [
            "linked_collection_objects",
            "kanban_cards",
            "linked_objects",
            "recent_objects",
            "histories",
            "trackings"
        ]
        endpoints = [item for item in include_list if item not in exclude_list]

        for endpoint in endpoints:
            match endpoint:
                case "linked_collection_objects":
                    objects_dict |= create_objects_related_linked_collection(
                        objects_data, col_id, object_type, amount=amount, account_id=account_id,
                        user_sv=user_sv
                    )
                case "kanban_cards":
                    objects_dict |= create_objects_related_kanban_cards(
                        objects_data, col_id, object_type, account_id=account_id,
                        user_sv=user_sv
                    )
                case "linked_objects":
                    objects_dict |= create_objects_related_linked_objects(
                        objects_data, object_type, amount=amount, account_id=account_id,
                        user_sv=user_sv
                    )
                case "recent_objects":
                    objects_dict |= create_objects_related_recent_objects(
                        objects_data, object_type, account_id=account_id,
                        user_sv=user_sv
                    )
                case "histories":
                    objects_dict |= create_objects_related_histories(
                        objects_data, object_type, account_id=account_id,
                        user_sv=user_sv
                    )
                case "trackings":
                    objects_dict |= create_objects_related_trackings(
                        objects_data, object_type, account_id=account_id,
                        user_sv=user_sv
                    )

        logger.debug(f"🔗 Objects related data: {json.dumps(objects_dict, indent=2)}")
        return objects_dict

    return _handler


@pytest.fixture
def verify_objects_data_are_trashed(data, logger, headers, verify_trashed_items, verify_last_modified):
    def _handler(
            objects_data, related_data: dict, action_time, retries=0, is_trashed=1, page_size=None,
            check_last_modified=True, user_headers=headers
    ):
        objects_data = objects_data if isinstance(objects_data, list) else [objects_data]
        list_trash_uid = [item.get("object_uid", None) for item in objects_data if item.get("object_uid", None)]
        not_check_uid_list = ["collections", "collections_member", "urls", "url_members", "clouds"]
        for endpoint, list_data in related_data.items():
            if list_data and endpoint not in ["clouds", "recent_objects"]:
                logger.info(f"- Verify {endpoint!r} are " + ("trashed" if is_trashed else "recovered"))
                resp = verify_trashed_items(
                    api_url=data.url[endpoint],
                    page_size=page_size or len(list_data) + 1,
                    amount=len(list_data),
                    modified_gte=action_time,
                    ids=[(item["id"] if isinstance(item, dict) else item) for item in list_data],
                    is_trashed=is_trashed,
                    retries=retries,
                    object_uid=None if endpoint in not_check_uid_list else list_trash_uid,
                    user_headers=user_headers
                )
                retries = resp["retries_count"]
                if check_last_modified and resp["data"]:
                    logger.info(f"- Verify {endpoint!r} last modified")
                    verify_last_modified(
                        api_name=data["last_modified"][endpoint],
                        updated_date=sorted(item["updated_date"] for item in resp["data"])[-1],
                        user_headers=user_headers
                    )

    return _handler


@pytest.fixture
def verify_objects_data_are_deleted(data, logger, headers, verify_deleted_items, verify_last_modified):
    def _handler(
            related_data: dict, action_time, retries=0, page_size=None, check_last_modified=True,
            user_headers=headers
    ):
        for endpoint, list_data in related_data.items():
            if list_data and endpoint not in ["collections", "collections_member", "urls", "url_members", "clouds"]:
                logger.info(f"- Verify {endpoint!r} are deleted")
                resp = verify_deleted_items(
                    api_url=data.url[endpoint],
                    page_size=page_size or len(list_data) + 1,
                    amount=len(list_data),
                    modified_gte=action_time,
                    ids=[(item["id"] if isinstance(item, dict) else item) for item in list_data],
                    retries=retries,
                    user_headers=user_headers
                )
                retries = resp["retries_count"]
                if check_last_modified and resp["data_del"]:
                    logger.info(f"- Verify {endpoint!r} last modified")
                    verify_last_modified(
                        api_name=data["last_modified"][endpoint],
                        updated_date=sorted(item["updated_date"] for item in resp["data_del"])[-1],
                        user_headers=user_headers
                    )

    return _handler


@pytest.fixture(scope="package")
def create_shared_col_for_realtime(logger, users_test):
    """
    Create shared collection for real-time chat.
    (Moved from tests/backend/real_time/conftest.py)
    """

    def _handler(owner_sv=None, members_sv=None, collection_id=None, access=SharedAccessEnum.editor, answer=True):
        owner_sv = owner_sv or users_test.owner
        members_sv = members_sv or users_test.member
        members_sv = members_sv if isinstance(members_sv, list) else [members_sv]
        col_data = None

        if not collection_id:
            logger.info("[Precondition]: Create shared collection")
            col_data = owner_sv.collections.create(type=3)["data"][0]
            collection_id = col_data["id"]
            verify_channel_created(collection_id, user_headers=owner_sv.headers, channel_type=ChannelType.collection)

        logger.info(
            f"- [Precondition]: Add members: "
            f"{[item.username for item in members_sv]}"
        )
        owner_sv.share_members.create(
            collection_id=collection_id,
            shared_email=[sv.email for sv in members_sv],
            access=access
        )

        members_data = []

        if answer:
            for member_sv in members_sv:
                logger.info(
                    f"- [Precondition]: {string_util.get_username(member_sv.email)} "
                    f"accepts to join the shared collection"
                )
                members_data.append(
                    member_sv.share_members.answer(collection_id=collection_id)["data"][0]
                )
            verify_channel_created(
                collection_id, user_headers=members_sv[-1].headers, channel_type=ChannelType.collection, is_member=True
            )

        return collection_id, col_data, members_data

    return _handler


@pytest.fixture(scope="package")
def realtime_shared_col(create_shared_col_for_realtime):
    return create_shared_col_for_realtime()


@pytest.fixture(scope="package")
def multi_members_realtime_shared_col(users_test, create_shared_col_for_realtime):
    _, member_sv_1, member_sv_2 = users_test.owner, users_test.member, users_test.member_2
    return create_shared_col_for_realtime(members_sv=[member_sv_1, member_sv_2])


# -- Verify Realtime Event -- #

@pytest.fixture(scope="package")
def shared_col_multi_members(users_test, logger, create_shared_col_for_realtime):
    member_sv_1, member_sv_2 = users_test.member, users_test.member_2

    logger.info("- Precondition: Create shared collection & add members")
    shared_data = create_shared_col_for_realtime(members_sv=[member_sv_1, member_sv_2])

    return dict(
        shared_collection=shared_data[1],
        shared_members=shared_data[-1]
    )


# ---------- #
# CLEAN DATA #
# ---------- #


@pytest.fixture(scope="session", autouse=True, name=string_util.unique_uuid1())
def clean_data(data, clean_users):
    yield
    clean_users()
