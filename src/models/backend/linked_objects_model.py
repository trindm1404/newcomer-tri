import random

from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict

api_name = "linked_objects"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.linked_objects,
        url_delete=ProjectInfo.data.url.linked_objects_delete,
        last_modified=ProjectInfo.data.last_modified.linked_objects
    ))


def required(
        source_object_uid=None, source_object_type=None, destination_object_uid=None, destination_object_type=None,
        **kwargs
):
    source_object_type = source_object_type or random.choice(ObjectsModel.linked_objects().list_val)
    destination_object_type = destination_object_type or random.choice(ObjectsModel.linked_objects().list_val)

    source_object = ObjectsModel.random_objects_data(
        object_uid=source_object_uid,
        object_type=source_object_type,
        object_href=kwargs.get("source_object_href", None)
    )
    destination_object = ObjectsModel.random_objects_data(
        object_uid=destination_object_uid,
        object_type=destination_object_type,
        object_href=kwargs.get("destination_object_href", None)
    )
    payload = dict(
        source_object_uid=source_object["object_uid"],
        source_object_type=source_object["object_type"],
        source_object_href=source_object.get("object_href", None),
        destination_object_uid=destination_object["object_uid"],
        destination_object_type=destination_object["object_type"],
        destination_object_href=destination_object.get("object_href", None)
    ) | kwargs

    return payload


def full_params(**kwargs):
    payload = dict(
        source_account_id=0,
        destination_account_id=0,
        is_trashed=random.choice((0, 1))
    ) | required(**kwargs)

    return payload
