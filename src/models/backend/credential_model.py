from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

api_name = "credential"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.credential,
        url_delete=ProjectInfo.data.url.credential_delete,
        url_salt=ProjectInfo.data.url.credential_salt,
        last_modified=ProjectInfo.data.last_modified.credential,
    ))


def required(data_encrypted=None, **kwargs):
    payload = dict(
        data_encrypted=data_encrypted or random_util.random_base64_string(128)
    ) | kwargs
    return payload


def full_params(**kwargs):
    payload = dict(
        type=0
    )
    return payload | required(**kwargs)
