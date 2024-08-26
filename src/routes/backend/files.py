from src.routes.base_request import FileRequests

from src.consts.steps_definition import PREREQUISITE
from src.models.backend import files_model
from src.utils import file_util
from src.utils.response_util import XRequests


class Files(FileRequests):
    def __init__(self, headers=None):
        super().__init__(files_model, headers)

    def post_upload(
            self, payload=None, object_uid="", file_path="", step=PREREQUISITE, check_code=201, schema=""
    ):
        payload = payload or self.model.required(object_uid, file_path or file_util.random_file())
        resp = FileRequests.post_upload(self, payload, step=step, check_code=check_code, schema=schema)
        return resp

    def post_delete(self, payload=None, *, uid=None, mod=0, step=PREREQUISITE, check_code=200, schema=""):
        if not payload:
            uid_list = [uid] if not isinstance(uid, list) else uid
            payload = dict(data=[dict(id=_uid, mod=mod) for _uid in uid_list])

        resp = FileRequests.post_delete(self, payload, step=step, check_code=check_code, schema=schema)
        return resp
