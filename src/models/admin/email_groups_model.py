from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url_admin.email_group,
        url_items=ProjectInfo.data.url_admin.email_group_items
    ))


def required(group_name="", **kwargs):
    payload = dict(
        group_name=(
            group_name or f"{ProjectInfo.data.user_prefix}gr_{random_util.random_fake_username()}"
                          f"{ProjectInfo.data.domain}"
        )
    ) | kwargs
    return payload


def required_member(email="", **kwargs):
    payload = dict(
        email=email or ProjectInfo.data.user
    ) | kwargs
    return payload
