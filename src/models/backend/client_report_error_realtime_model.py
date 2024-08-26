from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util

api_name = "client_report_error_realtime"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.client_report_error_realtime
    ))


def full_params(error_code=None, error_message="", retries=5, **kwargs):
    payload = dict(
        error_code=error_code or random_util.random_int_by_len(5),
        error_message=error_message or f"Auto Test Report Error - {random_util.random_str_by_len(10)}",
        retries=retries
    ) | kwargs
    return payload
