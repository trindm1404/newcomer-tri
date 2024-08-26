from src.consts.steps_definition import PREREQUISITE
from src.models.oauth2 import token_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class Token:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers_app
        self.model = token_model
        self.endpoint = self.model.endpoint()

    def post(self, payload, step=PREREQUISITE, check_code=200, schema="", live_in_3s=False):
        _url = self.endpoint.url_token3s if live_in_3s else self.endpoint.url
        resp = XRequests.post(
            url=_url,
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp
