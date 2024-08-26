from src.obj.project_data import ProjectInfo
from src.utils import DotDict

api_name = "object_orders"


def endpoint():
    return DotDict(
        dict(
            url_check_status=ProjectInfo.data.url.object_orders_check_status,
            url_reset_order_check_status=ProjectInfo.data.url.object_orders_reset_order_check_status,
        ))


def required(request_uid, /, **kwargs):
    payload = dict(
        request_uid=request_uid,
    ) | kwargs
    return payload
