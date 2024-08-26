import random

from src.consts.files import FILES
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util, datetime_util

api_name = "clouds"


def endpoint():
    return DotDict(
        dict(
            url=ProjectInfo.data.url.clouds,
            url_delete=ProjectInfo.data.url.clouds_delete,
            url_sort=ProjectInfo.data.url.clouds_sort,
            url_reset_order=ProjectInfo.data.url.clouds_reset_order,
            last_modified=ProjectInfo.data.last_modified.clouds,
        )
    )


def required(bookmark_data="", **kwargs):
    payload = (
        dict(
            bookmark_data=bookmark_data or random_util.random_base64_string(950),
        )
        | kwargs
    )
    return payload


def full_params(**kwargs):
    payload = dict(
        real_filename=f"[FUNC] Cloud {random_util.random_fake_username()}",
        ext=random.choice(list(FILES.keys())),
        device_uid=random_util.random_str_by_len(12),
        size=random_util.random_int_min_max(1, 999999),
    )
    return payload | required(**kwargs)


def put_sort_required(uid, order_number, /, **kwargs):
    payload = dict(
        uid=uid,
        order_number=order_number,
    ) | kwargs
    return payload


def put_sort_full_params(uid, order_number, /, **kwargs):
    payload = dict(
        order_update_time=datetime_util.timestamp(3) + 1,
    ) | put_sort_required(
        uid,
        order_number,
        **kwargs
    )
    return payload
