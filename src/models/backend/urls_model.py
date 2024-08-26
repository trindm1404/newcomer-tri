from src.obj.project_data import ProjectInfo
from src.utils import DotDict, datetime_util, random_util

api_name = "urls"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.urls,
        url_delete=ProjectInfo.data.url.urls_delete,
        url_sort=ProjectInfo.data.url.urls_sort,
        url_reset_order=ProjectInfo.data.url.urls_reset_order,
        last_modified=ProjectInfo.data.last_modified.urls
    ))


def required(url=None, **kwargs):
    payload = (
        dict(
            url=url or f"https://www.{random_util.random_fake_username()}.com/",
        )
        | kwargs
    )
    return payload


def full_params(url=None, **kwargs):
    payload = dict(
        title=f"[FUNC] Url {random_util.random_fake_username()}",
        recent_date=datetime_util.timestamp(3),
        is_trashed=0,
    ) | required(url, **kwargs)
    return payload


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
