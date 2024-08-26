import random
import time
from dataclasses import dataclass

from src.models.dataclass_model import DataClassModel
from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict, datetime_util, response_util, logging_util
from src.utils.response_util import catch_result_failed

api_name = "kanbans"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.kanbans,
        url_delete=ProjectInfo.data.url.kanbans_delete,
        url_sort=ProjectInfo.data.url.kanbans_sort,
        url_reset_order=ProjectInfo.data.url.kanbans_reset_order,
        url_member=ProjectInfo.data.url.kanbans_member,
        url_member_delete=ProjectInfo.data.url.kanbans_member_delete,
        url_member_sort=ProjectInfo.data.url.kanbans_member_sort,
        url_member_reset_order=ProjectInfo.data.url.kanbans_member_reset_order,
        last_modified=ProjectInfo.data.last_modified.kanbans,
        last_modified_member=ProjectInfo.data.last_modified.kanbans_member
    ))


def required(collection_id=None, name="", color="", **kwargs):
    return dict(
        collection_id=collection_id or random_util.random_int_by_len(15),
        name=name or f"[FUNC] Kanban {random_util.random_fake_username()}",
        color=color or random.choice(ProjectInfo.data.kanbans_color)
    ) | kwargs


def full_params(**kwargs):
    return dict(
        archive_status=random.choice((0, 1)),
        archived_time=random.choice((0, round(time.time(), ndigits=3))),
        show_done_todo=random.choice((0, 1)),
        add_new_obj_type=random.choice((0, 1, 2, 3)),
        sort_by_type=random.choice((0, 1, 2, 3)),
        is_trashed=0,
        kanban_type=0,
    ) | required(**kwargs)


def put_required(name="", **kwargs):
    return dict(
        name=name or f"[FUNC] Kanban {random_util.random_fake_username()}"
    ) | kwargs


def put_full_params(**kwargs):
    return dict(
        name=f"[FUNC] Kanban updated {random_util.random_fake_username()}",
        color=random.choice(ProjectInfo.data.kanbans_color),
        archive_status=random.choice((0, 1)),
        archived_time=random.choice((0, round(time.time(), ndigits=3))),
        show_done_todo=random.choice((0, 1)),
        add_new_obj_type=random.choice((0, 1, 2, 3)),
        sort_by_type=random.choice((0, 1, 2, 3)),
        is_trashed=0,
    ) | kwargs


def put_sort_required(uid, order_number, /, **kwargs):
    payload = dict(
        uid=uid,
        order_number=order_number,
    ) | kwargs
    return payload


def put_sort_full_params(uid, order_number, /, **kwargs):
    payload = dict(
        order_update_time=datetime_util.timestamp(3) + 1,
    ) | put_sort_required(
        uid,
        order_number,
        **kwargs
    )
    return payload


@catch_result_failed
def check_kanbans_created_data(response, payload, is_get=False, is_actor=True):
    logging_util.logger.info("--- Check updated data ---")
    payload_default = dict(
        archive_status=0,
        show_done_todo=0,
        add_new_obj_type=0,
        sort_by_type=0,
        archived_time=0,
        kanban_type=0,
        order_update_time=0.001,
        is_trashed=0,
    )
    sort_by = "name"
    payload_data = payload.get("data", payload if isinstance(payload, list) else [payload])
    payload_data = [payload_default | item for item in payload_data]
    payload_data = sorted(payload_data, key=lambda k: k[sort_by])
    new_data = sorted(response["data"], key=lambda k: k[sort_by])

    archived_time_actual = []
    for idx, item in enumerate(payload_data):
        if is_get:
            payload_data[idx].pop("ref", None)
        if not is_actor:
            payload_data[idx]["archive_status"] = 0
            payload_data[idx]["archived_time"] = 0

        """Logic check archived_time
        - Payload does not contains archived_status:
            response: archived_status = 0 and archived_time = 0
        - Payload contains archived_status only:
            archived_status = 0
             -> archived_time = 0
            archived_status = 1
             -> response: archived_time get time from server
        - Payload contains archived_status and archived_time:
            archived_status = 0
             -> archived_time = 0
            archived_status = 1
             -> response: archived_time = payload["archived_time"] or get time from server if payload["archived_time"] = 0
        """
        archived_condition_1 = [
            (
                payload_data[idx].get("archive_status") == 1
                and payload_data[idx].get("archived_time") == new_data[idx]["archived_time"]
            ),
            (
                payload_data[idx].get("archive_status") == 1
                and (
                    new_data[idx]["updated_date"] - new_data[idx]["archived_time"] <= 0.2
                )
            ),
            (
                payload_data[idx].get("archive_status", new_data[idx]["archive_status"]) == 0
                and new_data[idx]["archived_time"] == 0
            ),
            (
                payload_data[idx].get("archive_status") is None
                and new_data[idx]["archive_status"] == 1
                and new_data[idx]["archived_time"] > 0
            ),
        ]
        if not any(archived_condition_1):
            archived_time_actual.append(
                dict(
                    id=new_data[idx]["id"],
                    archive_status=new_data[idx]["archive_status"],
                    archived_time=new_data[idx]["archived_time"],
                    updated_date=new_data[idx]["updated_date"],
                )
            )
        payload_data[idx] = payload_default | payload_data[idx]
        archived_condition_2 = [
            (payload_data[idx].get("archive_status") == 0 and payload_data[idx].get("archived_time") != 0),
            (payload_data[idx].get("archive_status") == 1)
        ]
        if any(archived_condition_2):
            payload_data[idx].pop("archived_time", None)

    data_updated_date_list = (item["updated_date"] for item in new_data)
    updated_date_expected = (
        item["updated_date"] for item in new_data if item["updated_date"] == item["created_date"]
    )

    results = [
        response_util.check_payload_contains(new_data, payload_data),
        response_util.check_data_equals(sorted(data_updated_date_list), sorted(updated_date_expected)),
        response_util.check_data_equals(archived_time_actual, [])
    ]

    return all(results)


@catch_result_failed
def check_kanbans_updated_data(response, payload, old_data, is_actor=True):
    logging_util.logger.info("--- Check updated data ---")
    sort_by = "id"
    old_data = old_data.get("data", old_data) if isinstance(old_data, dict) else old_data
    old_data = old_data if isinstance(old_data, list) else [old_data]
    old_data = sorted(old_data, key=lambda k: k[sort_by])
    payload_data = payload.get("data", payload if isinstance(payload, list) else [payload])
    new_payload = sorted(payload_data, key=lambda k: k[sort_by])
    new_data = sorted(response["data"], key=lambda k: k[sort_by])

    archived_time_actual = []
    for idx in range(len(new_payload)):
        old_data[idx].pop("updated_date", None)
        old_data[idx].pop("ref", None)
        if not is_actor:
            new_payload[idx]["archive_status"] = old_data[idx].get("archive_status", 0)
            new_payload[idx]["archived_time"] = old_data[idx].get("archived_time", 0)

        """Logic check archived_time
        - Payload does not contains archived_status:
            response: archived_status and archived_time get from old_data
        - Payload contains archived_status only:
            archived_status = 0
             -> archived_time = 0
            archived_status = 1
             -> response: archived_time get time from server
        - Payload contains archived_status and archived_time:
            archived_status = 0
             -> archived_time = 0
            archived_status = 1
             -> response: archived_time = payload["archived_time"] or get time from server if payload["archived_time"] = 0
        """
        archived_condition_1 = [
            (
                new_payload[idx].get("archive_status") == 1
                and new_payload[idx].get("archived_time") == new_data[idx]["archived_time"]
            ),
            (
                new_payload[idx].get("archive_status") == 1
                and (
                    new_data[idx]["updated_date"] - new_data[idx]["archived_time"] <= 0.2
                )
            ),
            (
                new_payload[idx].get("archive_status", new_data[idx]["archive_status"]) == 0
                and new_data[idx]["archived_time"] == 0
            ),
            (
                new_payload[idx].get("archive_status") is None
                and new_data[idx]["archive_status"] == 1
                and new_data[idx]["archived_time"] > 0
            ),
        ]
        if not any(archived_condition_1):
            archived_time_actual.append(
                dict(
                    id=new_data[idx]["id"],
                    archive_status=new_data[idx]["archive_status"],
                    archived_time=new_data[idx]["archived_time"],
                    updated_date=new_data[idx]["updated_date"],
                )
            )
        new_payload[idx] = old_data[idx] | new_payload[idx]
        archived_condition_2 = [
            (new_payload[idx].get("archive_status") == 0 and new_payload[idx].get("archived_time") != 0),
            (new_payload[idx].get("archive_status") == 1)
        ]
        if any(archived_condition_2):
            new_payload[idx].pop("archived_time", None)

    data_updated_date_list = (item["updated_date"] for item in new_data)
    updated_date_expected = (
        item["updated_date"] for item in new_data if item["updated_date"] > item["created_date"]
    )

    results = [
        response_util.check_payload_contains(new_data, new_payload),
        response_util.check_data_equals(sorted(data_updated_date_list), sorted(updated_date_expected)),
        response_util.check_data_equals(archived_time_actual, [])
    ]

    return all(results)


class KanbansOpts:
    @dataclass
    class Type(DataClassModel):
        normal: int = 0
        system: int = 1
        shared: int = 3

        NOT_SYSTEM = [0, 3]
