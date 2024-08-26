from dataclasses import dataclass
from datetime import datetime

from src.models.dataclass_model import DataClassModel
from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict


api_name = "admin_groups"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url_admin.groups,
        url_users=ProjectInfo.data.url_admin.groups_users
    ))


def required(name="", **kwargs):
    payload = dict(
        name=name or f"[AUTO] Group unused {random_util.random_fake_username()}",
    ) | kwargs
    return payload


def full_params(**kwargs):
    payload = dict(
        description=kwargs.get("description", f"{datetime.now().strftime('%d-%m-%Y')} {random_util.random_sentence()}"),
        group_type=kwargs.get("group_type", GroupOpts.Type.release),
    ) | required(**kwargs)
    return payload


def full_params_users(group_ids=None, type=0, emails=None, **kwargs):
    group_ids = group_ids or ProjectInfo.data["internal_user"]["auto"]["group"]
    group_ids = [group_ids] if not isinstance(group_ids, list) else group_ids
    emails = [emails] if not isinstance(emails, list) else emails
    payload = dict(
        group_ids=group_ids,
        type=type,
        emails=emails,
    ) | kwargs
    return payload


def virtual_groups():
    return ["FLM Updated", "Migrated", "Not migrated"]


class GroupOpts:
    @dataclass
    class Type(DataClassModel):
        external: int = "0"
        release: int = "1"  # Group for release
        internal: int = "2"
