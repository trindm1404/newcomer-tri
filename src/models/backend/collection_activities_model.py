import uuid

from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

api_name = "collection_activities"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.collection_activities,
        last_modified=ProjectInfo.data.last_modified.collection_activities
    ))


def required(collection_activity_id=None, collection_id=None, object_uid="", **kwargs):
    payload = dict(
        collection_activity_id=collection_activity_id or random_util.random_int_by_len(6),
        collection_id=collection_id if collection_id == 0 else (collection_id or random_util.random_int_by_len(6)),
        object_uid=object_uid or str(uuid.uuid4()),
    ) | kwargs
    return payload
