from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict, datetime_util

api_name = "user_profile"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.user_profile,
        url_terminate=ProjectInfo.data.url.user_terminate,
    ))


def required(fullname="", **kwargs):
    payload = dict(
        fullname=fullname or f"[FUNC] User Profile {random_util.random_fake_username()}",
        description=random_util.random_sentence(),
        birthday=str(datetime_util.get_timestamp_sub_delta_from_now(weeks=560)),
        gender=random_util.random_int_min_max(0, 1)
    ) | kwargs
    return payload
