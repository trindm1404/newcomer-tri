import os

from src.obj.project_data import ProjectInfo, ProjectData
from src.utils import random_util, DotDict

api_name = "files_comment"


def endpoint():
    return DotDict(dict(
        url_download=ProjectInfo.data.url.files_comment_download,
        url_upload=ProjectInfo.data.url.files_comment_upload,
        url_delete=ProjectInfo.data.url.files_comment_delete,
        last_modified=ProjectInfo.data.last_modified.files_comment
    ))


def required(comment_id=None, file=None, **kwargs):
    file_path = file
    file = os.path.basename(file_path) if file_path else None
    payload = dict(
        comment_id=comment_id or random_util.random_int_by_len(10),
        file=None
    ) | kwargs
    if file:
        file_io = open(file_path, "rb")
        payload["file"] = [("file", (file, file_io, f"{file}"))]
        ProjectData.pre_data.opened_files.append(file_io)

    return payload
