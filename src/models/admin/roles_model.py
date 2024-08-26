from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

role_prefix = "[AUTO] Role"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url_admin.roles,
    ))


def default_roles():
    return dict(
        PO="PO",
        PM_TD="PM/TD",
        Others="Team Lead"
    )


def required(name="", **kwargs):
    payload = dict(
        name=name or f"{role_prefix} {random_util.random_str_by_len()}",
    ) | kwargs
    return payload
