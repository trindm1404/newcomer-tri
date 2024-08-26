from src.consts.steps_definition import PREREQUISITE
from src.models.backend import files_comment_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class FilesComment:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers

        endpoint = files_comment_model.endpoint()
        self.url_download = endpoint.url_download
        self.url_upload = endpoint.url_upload
        self.url_delete = endpoint.url_delete
        self.last_modified = endpoint.last_modified

    def required(self, comment_id="", file="", **kwargs):
        return files_comment_model.required(comment_id, file, **kwargs)

    def get_download(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(
            url=self.url_download, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def post_upload(self, payload, step=PREREQUISITE, check_code=201, schema=""):
        file = payload.pop("file", None)
        return XRequests.post(
            url=self.url_upload, headers=self.headers,
            data=payload, files=file, step=step, check_code=check_code, schema=schema
        )

    def post_delete(self, payload=None, *, uid=None, step=PREREQUISITE, check_code=200, schema=""):
        if not payload:
            uid = [uid] if not isinstance(uid, list) else uid
            payload = dict(data=[dict(uid=obj_uid) for obj_uid in uid])

        return XRequests.post(
            url=self.url_delete, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
