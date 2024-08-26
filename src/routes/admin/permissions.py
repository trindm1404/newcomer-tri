from src.consts.steps_definition import _OBSERVER
from src.models.admin import permissions_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class Permissions:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers_po
        self.url = permissions_model.endpoint().url

    def get(self, query_params=None, step=_OBSERVER, check_code=200, schema=""):
        resp = XRequests.get(
            url=self.url, params=query_params, headers=self.headers, step=step, check_code=check_code, schema=schema
        )
        return resp
