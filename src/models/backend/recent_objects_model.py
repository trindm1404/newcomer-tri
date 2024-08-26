import time

from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict

api_name = "recent_objects"


def endpoint():
    return DotDict(
        dict(
            url=ProjectInfo.data.url.recent_objects,
            url_delete=ProjectInfo.data.url.recent_objects,
            last_modified=ProjectInfo.data.last_modified.recent_objects
        ))


def required(object_uid=None, object_type=None, **kwargs):
    object_type = object_type or ObjectsModel.pick_random_object_type(ObjectsModel.recent_objects())
    payload = ObjectsModel.random_objects_data(
        object_type=object_type,
        object_uid=object_uid,
        object_href=kwargs.get("object_href")
    ) | (kwargs if not kwargs.get("required_only", False) else dict())

    return payload


def full_params(object_uid=None, object_type=None, **kwargs):
    payload = dict(
        account_id=0,
        recent_date=round(time.time(), ndigits=3)
    ) | required(
        object_uid=object_uid,
        object_type=object_type,
        **kwargs
    )

    return payload
