import random
import time

from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util, datetime_util, response_util, logging_util
from src.utils.response_util import catch_result_failed

api_name = "kanban_cards"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.kanban_cards,
        url_delete=ProjectInfo.data.url.kanban_cards_delete,
        url_sort=ProjectInfo.data.url.kanban_cards_sort,
        url_reset_order=ProjectInfo.data.url.kanban_cards_reset_order,
        url_member=ProjectInfo.data.url.kanban_cards_member,
        url_member_delete=ProjectInfo.data.url.kanban_cards_member_delete,
        url_member_sort=ProjectInfo.data.url.kanban_cards_member_sort,
        url_member_reset_order=ProjectInfo.data.url.kanban_cards_member_reset_order,
        last_modified=ProjectInfo.data.last_modified.kanban_cards,
        last_modified_member=ProjectInfo.data.last_modified.kanban_cards_member
    ))


def required(kanban_id=None, object_uid=None, object_type=None, **kwargs):
    object_type = object_type or ObjectsModel.pick_random_object_type(ObjectsModel.kanban_cards())
    object_data = ObjectsModel.random_objects_data(
        object_type=object_type,
        object_uid=object_uid,
        object_href=kwargs.pop("object_href", None)
    )
    payload = (
        dict(
            kanban_id=kanban_id or random_util.random_int_by_len(15),
            **kwargs if not kwargs.get("required_only", False) else dict()
        )
        | object_data
    )

    return payload


def full_params(**kwargs):
    payload = dict(
        account_id=0,
        is_trashed=random.choice((0, 1)),
        recent_date=round(time.time(), ndigits=3)
    ) | required(**kwargs)

    return payload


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
def check_kanban_cards_created_data(response, payload, is_get=False):
    logging_util.logger.info("--- Check created data ---")
    result = []
    payload_default = dict(
        account_id=0,
        is_trashed=0,
        item_card_order=0
    )
    sort_by = "object_type"
    payload_data = payload.get("data", payload if isinstance(payload, list) else [payload])
    payload_data = [payload_default | item for item in payload_data]
    payload_data = sorted(payload_data, key=lambda k: k[sort_by])
    new_data = sorted(response["data"], key=lambda k: k[sort_by])

    updated_date_actual = (item["updated_date"] for item in new_data)
    updated_date_expected = (
        item["updated_date"]
        for item in new_data
        if item["updated_date"] == item["created_date"]
    )

    if is_get:
        for i in range(len(payload_data)):
            payload_data[i].pop("ref", None)

    recent_date_actual = (item["recent_date"] for item in new_data)
    recent_date_expected = (
        payload_data[i]["recent_date"] if payload_data[i].get("recent_date")
        else new_data[i]["updated_date"]
        for i in range(len(new_data))
    )

    result += [
        response_util.check_payload_contains(new_data, payload_data, api_info="payload"),
        response_util.check_data_equals(
            sorted(updated_date_actual), sorted(updated_date_expected), api_info="updated_date"
        ),
        response_util.check_data_equals(
            sorted(recent_date_actual), sorted(recent_date_expected), api_info="recent_date"
        )
    ]

    return all(result)
