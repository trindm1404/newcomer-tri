import os
import uuid

from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo, ProjectData
from src.utils import DotDict, random_util

api_name = "file_member"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.file_member,
        url_download=ProjectInfo.data.url.file_member_download,
        url_upload=ProjectInfo.data.url.file_member_upload,
        url_delete=ProjectInfo.data.url.file_member_delete,
        last_modified=ProjectInfo.data.last_modified.file_member
    ))


def required(collection_id=None, object_uid="", file=None, **kwargs):
    file_path = file
    file = os.path.basename(file_path) if file_path else None
    payload = dict(
        collection_id=collection_id or random_util.random_int_by_len(20),
        object_uid=object_uid or str(uuid.uuid4()),
        object_type=ObjectsModel.NOTE,
        file=None
    ) | kwargs
    if file:
        file_io = open(file_path, "rb")
        payload["file"] = [("file", (file, file_io, f"{file}"))]
        ProjectData.pre_data.opened_files.append(file_io)

    return payload


def full_params(**kwargs):
    payload = dict(
        local_path=f"/{random_util.random_str_by_len(5)}",
        client_id=random_util.random_str_by_len(5)
    ) | required(**kwargs)

    return payload
