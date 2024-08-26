import random
import time

from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

api_name = "linked_collection_object_members"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.linked_collection_object_members,
        url_delete=ProjectInfo.data.url.linked_collection_object_members_delete,
        last_modified=ProjectInfo.data.last_modified.linked_collection_object_members
    ))


def required(collection_id=None, object_uid=None, object_type=None, **kwargs):
    object_type = object_type or ObjectsModel.pick_random_object_type(ObjectsModel.kanban_cards())
    object_data = ObjectsModel.random_objects_data(
        object_type=object_type,
        object_uid=object_uid,
        object_href=kwargs.pop("object_href", None)
    )
    payload = dict(
        collection_id=collection_id or random_util.random_int_by_len(15),
        **kwargs
    ) | object_data

    return payload


def full_params(**kwargs):
    payload = dict(
        is_trashed=random.choice((0, 1)),
        email_time=round(time.time(), ndigits=3)
    ) | required(**kwargs)

    return payload
