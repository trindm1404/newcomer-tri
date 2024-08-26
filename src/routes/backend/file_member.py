from src.consts.steps_definition import PREREQUISITE
from src.models.backend import file_member_model
from src.routes.base_request import FileRequests


class FileMember(FileRequests):
    def __init__(self, headers=None):
        super().__init__(file_member_model, headers)

    def post_delete(self, payload=None, *, uid=None, collection_id=None, step=PREREQUISITE, check_code=200, schema=""):
        if not payload:
            uid = [uid] if not isinstance(uid, list) else uid
            payload = dict(data=[dict(uid=_uid, collection_id=collection_id) for _uid in uid])

        return FileRequests.post_delete(self, payload, step=step, check_code=check_code, schema=schema)
