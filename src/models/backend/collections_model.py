import random
import uuid
from dataclasses import dataclass

from src.models.backend.collection_histories_model import ColHisActions
from src.models.backend.collection_notifications_model import NotiOps
from src.models.dataclass_model import DataClassModel
from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util, datetime_util, logging_util, response_util
from src.utils.response_util import catch_result_failed

api_name = "collections"


def endpoint():
    return DotDict(
        dict(
            url=ProjectInfo.data.url.collections,
            url_delete=ProjectInfo.data.url.collections_delete,
            last_modified=ProjectInfo.data.last_modified.collections,
            url_badges=ProjectInfo.data.url.collections_badges,
            url_last_used=ProjectInfo.data.url.collections_last_used,
        )
    )


def required(name="", color="", **kwargs):
    payload = (
            dict(
                name=name or f"[FUNC] {random_util.random_fake_username()} "
                             f"{datetime_util.format_datetime_now("%-d%b%H%M%S")}",
                color=color or random.choice(ProjectInfo.data.collections_color),
            )
            | kwargs
    )
    return payload


def full_params(**kwargs):
    payload = dict(
        calendar_uri=str(uuid.uuid4()),
        parent_id=0,
        type=0,
        due_date=datetime_util.timestamp() + 604800,
        flag=random.choice((0, 1)),
        is_hide=random.choice((0, 1)),
        alerts=[
            dict(
                uid=str(uuid.uuid4()),
                action=ColOpts.Action().random_value(),
                trigger=dict(
                    past=random.choice((True, False)),
                    weeks=random_util.random_int_min_max(0, 4),
                    days=random_util.random_int_min_max(0, 30),
                    hours=random_util.random_int_min_max(0, 24),
                    minutes=random_util.random_int_min_max(0, 60),
                    seconds=random_util.random_int_min_max(0, 60),
                ),
                description=random_util.random_sentence(),
            )
        ],
        recent_time=datetime_util.timestamp(3),
        kanban_mode=random.choice((0, 1)),
        is_trashed=0,
        is_expand=random.choice((0, 1)),
        view_mode=random.choice((0, 1)),
    )
    return payload | required(**kwargs)


def last_used_required_params(collection_id, **kwargs):
    payload = dict(collection_id=collection_id) | kwargs

    return payload


def last_used_full_params(
        collection_id=None,
        object_type: list = None,
        action: list = None,
        assignment: list = None,
):
    object_list = ObjectsModel.share().list_val
    actions = ColHisActions.FILTER_ACTIONS
    assignments = NotiOps.FilterAssignment().list_value(
        except_value=[NotiOps.FilterAssignment.all]
    )

    payload = dict(
        collection_id=collection_id,
        object_type=object_type or random.sample(object_list, random.randint(1, len(object_list))),
        action=action or random.sample(actions, random.randint(1, len(actions))),
        assignment=assignment or random.sample(assignments, random.randint(1, len(assignments)))
    )

    return payload


@catch_result_failed
def check_collections_created_data(response, payload, is_get=False):
    logging_util.logger.info("--- Check created data ---")
    payload_default = dict(
        parent_id=0,
        type=0,
        due_date=0,
        flag=0,
        is_hide=0,
        alerts=None,
        recent_time=0,
        kanban_mode=0,
        is_trashed=0,
        is_expand=0,
        view_mode=0,
        icon="",  # New param
    )

    sort_by = "name"
    payload_data = payload.get("data", payload if isinstance(payload, list) else [payload])
    payload_data = [payload_default | item for item in payload_data]
    payload_data = sorted(payload_data, key=lambda k: k[sort_by])
    new_data = sorted(response["data"], key=lambda k: k[sort_by])

    if is_get:
        for i in range(len(payload_data)):
            payload_data[i].pop("ref", None)

    updated_date_actual = sorted((item["updated_date"] for item in new_data))
    updated_date_expected = sorted(
        (
            item["updated_date"] for item in new_data if item["updated_date"] == item["created_date"]
        ))

    result = [
        response_util.check_payload_contains(
            new_data, payload_data, api_info="payload"
        ),
        response_util.check_data_equals(
            updated_date_actual, updated_date_expected, api_info="updated_date"
        ),
        response_util.check_duplicate_data(
            new_data, ["created_date"]
        )
    ]
    # response_util.check_data_less_or_equals(
    #     abs(round(time.time(), ndigits=3) - data_updated_date_list[-1]), 5)

    return all(result)


@catch_result_failed
def check_collections_updated_data(response, payload, old_data):
    logging_util.logger.info("--- Check updated data ---")
    sort_by = "id"
    old_data = old_data.get("data", old_data) if isinstance(old_data, dict) else old_data
    old_data = old_data if isinstance(old_data, list) else [old_data]
    old_data = sorted(old_data, key=lambda k: k[sort_by])
    payload_data = payload.get("data", payload if isinstance(payload, list) else [payload])
    new_payload = sorted(payload_data, key=lambda k: k[sort_by])
    new_data = sorted(response["data"], key=lambda k: k[sort_by])

    for i in range(len(new_payload)):
        old_data[i].pop("updated_date", None)
        old_data[i].pop("realtime_channel", None)
        old_data[i].pop("ref", None)
        new_payload[i].pop("calendar_uri", None)
        new_payload[i] = old_data[i] | new_payload[i] | dict(type=old_data[i]["type"])

    updated_date_actual = sorted((item["updated_date"] for item in new_data))
    updated_date_expected = sorted(
        (
            item["updated_date"] for item in new_data if item["updated_date"] > item["created_date"]
        ))

    result = [
        response_util.check_payload_contains(
            new_data, new_payload, api_info="payload"
        ),
        response_util.check_data_equals(
            updated_date_actual, updated_date_expected, api_info="updated_date"
        ),
        response_util.check_duplicate_data(
            new_data, ["created_date", "updated_date"]
        )
    ]
    # response_util.check_data_less_or_equals(
    #     abs(round(time.time(), ndigits=3) - data_updated_date_list[-1]), 5)

    return all(result)


class ColOpts:
    @dataclass
    class Type(DataClassModel):
        user_defined: int = 0
        system_bookmark: int = 1
        user_bookmark: int = 2
        shared_collection: int = 3

    @dataclass
    class Action(DataClassModel):
        AUDIO: str = "AUDIO"
        DISPLAY: str = "DISPLAY"
        EMAIL: str = "EMAIL"
        PROCEDURE: str = "PROCEDURE"
