import pytest

from src.obj.project_data import ProjectInfo
from src.utils import DotDict


def endpoint():
    return DotDict(dict(
        url_get_info_by_email=ProjectInfo.data.url_admin.admin_get_info_by_email,
        url_update_subscription=ProjectInfo.data.url_admin.admin_update_subscription,
        url_extend_expired_date=ProjectInfo.data.url_admin.admin_extend_expired_date,
        url_migrate_data=ProjectInfo.data.url_admin.admin_migrate_data,
        url_users=ProjectInfo.data.url_admin.admin_users,
    ))


def roles():
    role_dict = dict(
        PO=1,
        PM_TD=2,
        Team_Lead=3,
    )
    return role_dict


def required(emails=None, role=None, **kwargs):
    emails = [emails] if emails and not isinstance(emails, list) else emails
    payload = dict(
        data=[
            dict(email=mail) for mail in emails or [
                f"{ProjectInfo.data.user_prefixes.admin}_01{ProjectInfo.data.domain}"
            ]
        ],
        role=role or roles()["Team_Lead"],
    ) | kwargs
    return payload
