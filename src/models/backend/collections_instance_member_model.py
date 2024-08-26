import random
import time

from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

api_name = "collections_instance_member"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.collections_instance_member,
        url_delete=ProjectInfo.data.url.collections_instance_member_delete,
        last_modified=ProjectInfo.data.last_modified.collections_instance_member
    ))


def required(collection_id=None, color=None, **kwargs):
    payload = dict(
        collection_id=collection_id or random_util.random_int_by_len(15),
        color=color or random_util.random_hex_color()
    ) | kwargs
    return payload


def full_params(collection_id=None, color=None, **kwargs):
    payload = dict(
        favorite=random.choice((0, 1)),
        is_hide=random.choice((0, 1)),
        recent_time=random.choice((0, round(time.time(), ndigits=3))),
    ) | required(collection_id, color, **kwargs)
    return payload
