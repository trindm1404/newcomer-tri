import random
import time

from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util

api_name = "linked_collection_objects"


def endpoint():
    return DotDict(
        dict(
            url=ProjectInfo.data.url.linked_collection_objects,
            url_delete=ProjectInfo.data.url.linked_collection_objects_delete,
            last_modified=ProjectInfo.data.last_modified.linked_collection_objects,
        )
    )


def required(collection_id=None, object_uid=None, object_type=None, **kwargs):
    object_type = object_type or random.choice(ObjectsModel.kanban_cards().list_val)
    object_data = ObjectsModel.random_objects_data(
        object_type=object_type,
        object_uid=object_uid,
        object_href=kwargs.pop("object_href", None),
    )
    payload = (
        dict(
            collection_id=collection_id or random_util.random_int_by_len(15),
            **kwargs if not kwargs.get("required_only", False) else dict()
        )
        | object_data
    )

    return payload


def full_params(collection_id=None, object_uid=None, object_type=None, **kwargs):
    payload = dict(
        account_id=0,
        is_trashed=random.choice((0, 1)),
        email_time=round(time.time(), ndigits=3),
    ) | required(collection_id, object_uid, object_type, **kwargs)

    return payload
