from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, datetime_util

api_name = "todos"


def endpoint():
    return DotDict(
        dict(
            url_order=ProjectInfo.data.url.todos_order,
            url_delete_order=ProjectInfo.data.url.todos_delete_order,
            url_sort=ProjectInfo.data.url.todos_sort,
            url_reset_order=ProjectInfo.data.url.todos_reset_order,
            last_modified=ProjectInfo.data.last_modified.todos_sort,
        ))


def put_sort_required(uid, order_number, /, **kwargs):
    payload = dict(
        uid=uid,
        order_number=order_number,
    ) | kwargs
    return payload


def put_sort_full_params(uid, order_number, /, **kwargs):
    payload = dict(
        account_id=0,
        object_href=ObjectsModel.object_href_string(ObjectsModel.TODO),
        order_update_time=datetime_util.timestamp(3) + 1,
    ) | put_sort_required(
        uid,
        order_number,
        **kwargs
    )
    return payload
