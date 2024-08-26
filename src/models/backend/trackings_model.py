import random
import time
import uuid

from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

api_name = "trackings"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.trackings,
        url_delete=ProjectInfo.data.url.trackings_delete,
        last_modified=ProjectInfo.data.last_modified.trackings
    ))


def required(object_uid=None, object_type=None, **kwargs):
    domains = [ProjectInfo.data.domain, "@gmail.com", "@yahoo.com", "@outlook.com", "@icloud.com"]
    object_type = object_type or ObjectsModel.pick_random_object_type(ObjectsModel.trackings())
    object_uid = object_uid or (
        random_util.random_str_by_len(16) if object_type in (
            ObjectsModel.trackings().dict.GMAIL, ObjectsModel.trackings().dict.EMAIL365)
        else dict(
            uid=random_util.random_int_min_max(1, 9999999),
            path='Sent'
        ))
    payload = {
        'object_uid': object_uid,
        'object_type': object_type,
        'emails': [{'email': random_util.random_fake_username() + random.choice(domains)}],
        'message_id': str(uuid.uuid1())
    } | (kwargs if not kwargs.get("required_only", False) else dict())

    return payload


def full_params(object_uid=None, object_type=None, **kwargs):
    current_time = round(time.time(), ndigits=3)
    payload = dict(
        account_id=0,
        subject=random_util.random_title(),
        status=random.choice((0, 1, 2)),
        time_send=current_time,
        time_tracking=current_time + 10,
        replied_time=current_time + 20
    ) | required(object_uid, object_type, **kwargs)

    return payload
