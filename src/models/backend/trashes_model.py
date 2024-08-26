import random
import time

from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

api_name = "trashes"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.trashes,
        url_recover=ProjectInfo.data.url.trashes_recover,
        url_delete=ProjectInfo.data.url.trashes_delete,
        last_modified=ProjectInfo.data.last_modified.trashes
    ))


def required(object_type=None, object_uid=None, object_id=None, **kwargs):
    default_obj_type = (
        ObjectsModel.COLLECTION if object_id
        else random.choice(ObjectsModel.kanban_cards().list_val)
    )
    object_type = object_type or default_obj_type

    if object_type in ObjectsModel.api_object_id().list_val:
        kwargs.pop("object_href", None)
        object_data = dict(
            object_id=object_id or random_util.random_int_by_len(15),
            object_type=object_type,
        )
    else:
        object_data = ObjectsModel.random_objects_data(
            object_type=object_type,
            object_uid=object_uid,
            object_href=kwargs.pop("object_href", None) or ""
        )

    old_object_uid = dict()
    if object_type == "EMAIL":
        old_object_uid = dict(
            old_object_uid=(
                    kwargs.pop("old_object_uid", None)
                    or ObjectsModel.random_objects_data(object_type=object_type)["object_uid"]
            )
        )
    payload = object_data | old_object_uid | kwargs

    return payload


def full_params(**kwargs):
    payload = dict(
        trash_time=round(time.time(), ndigits=3)
    ) | required(**kwargs)

    return payload
