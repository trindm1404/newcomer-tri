from src.consts.steps_definition import PREREQUISITE
from src.models.backend import setting_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class Setting:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers
        self.endpoint = setting_model.endpoint()
        self.model = setting_model

    @property
    def request_params(self):
        return dict(url=self.endpoint.url, headers=self.headers)

    def get(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(params=payload, **self.request_params, step=step, check_code=check_code, schema=schema)

    def put(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.put(json=payload, **self.request_params, step=step, check_code=check_code, schema=schema)
