from dataclasses import dataclass
import uuid

from src.models.dataclass_model import DataClassModel
from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util

api_name = "share_members"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.share_members,
        url_status=ProjectInfo.data.url.share_members_status,
        url_un_share=ProjectInfo.data.url.share_members_un_share,
        url_leave_share=ProjectInfo.data.url.collections_member_leave_share,
        url_member=ProjectInfo.data.url.share_members_member,
        last_modified=ProjectInfo.data.last_modified.share_members
    ))


def required(collection_id=None, calendar_uri=None, shared_email=None, access=2, **kwargs):
    payload = dict(
        collection_id=collection_id or random_util.random_int_by_len(15),
        calendar_uri=calendar_uri or str(uuid.uuid1()),
        access=access or random_util.random_int_min_max(1, 2),
        shared_email=shared_email or f"{ProjectInfo.data.username_share}{ProjectInfo.data.domain}",
    ) | kwargs
    return payload


def full_params(**kwargs):
    contact_uid = str(uuid.uuid4())
    payload = dict(
        contact_uid=contact_uid,
        contact_href=ObjectsModel.object_href_string(
            ObjectsModel().CONTACT,
            email=f"{ProjectInfo.data.username_share}{ProjectInfo.data.domain}",
            object_uid=contact_uid
        ),
        account_id=0,
    )
    return payload | required(**kwargs)


@dataclass
class SharedAccessEnum(DataClassModel):
    owner: int = 0
    viewer: int = 1
    editor: int = 2

    NOT_EDITOR_LIST = [0, 1]


@dataclass
class SharedStatusEnum(DataClassModel):
    pending: int = 0
    accept: int = 1
    decline: int = 2
    removed: int = 3
    leave: int = 4

    NOT_JOIN_LIST = [0, 2, 3, 4]
    LEAVE_LIST = [3, 4]
