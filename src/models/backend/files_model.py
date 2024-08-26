import os
import uuid

from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo, ProjectData
from src.utils import DotDict, random_util

api_name = "files"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.files,
        url_upload=ProjectInfo.data.url.files,
        url_download=ProjectInfo.data.url.files_download,
        url_delete=ProjectInfo.data.url.files_delete,
        last_modified=ProjectInfo.data.last_modified.files
    ))


def required(object_uid="", file_path=None, **kwargs):
    file_name = os.path.basename(file_path) if file_path else None
    payload = dict(
        object_uid=object_uid or str(uuid.uuid4()),
        object_type=ObjectsModel.NOTE,
        file=None
    ) | kwargs
    if file_name:
        file_io = open(file_path, "rb")
        payload["file"] = [("file", (file_name, file_io, f"{file_name}"))]
        ProjectData.pre_data.opened_files.append(file_io)

    return payload


def full_params(object_uid="", file_path=None, **kwargs):
    payload = dict(
        local_path=f"/{random_util.random_str_by_len(5)}",
        client_id=random_util.random_str_by_len(5)
    ) | required(object_uid, file_path, **kwargs)

    return payload
