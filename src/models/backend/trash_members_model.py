import random
import time

from src.models.backend import trashes_model
from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict

api_name = "trash_members"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.trash_members,
        last_modified=ProjectInfo.data.last_modified.trash_members
    ))


def required(object_type=None, object_uid=None, object_id=None, **kwargs):
    default_obj_type = (
        ObjectsModel.COLLECTION if object_id
        else random.choice(ObjectsModel.trash_members().list_val)
    )
    object_type = object_type or default_obj_type
    return trashes_model.required(object_type, object_uid, object_id, **kwargs)


def full_params(**kwargs):
    payload = dict(
        trash_time=round(time.time(), ndigits=3)
    ) | required(**kwargs)

    return payload
