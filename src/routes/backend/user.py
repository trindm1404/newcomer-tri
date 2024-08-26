from src.consts.steps_definition import PREREQUISITE
from src.models.backend import user_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class User:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers
        self.model = user_model
        self.endpoint = user_model.endpoint()

    def required(self, fullname="", **kwargs):
        return self.model.required(fullname, **kwargs)

    @property
    def request_params(self):
        return dict(url=self.endpoint.url, headers=self.headers)

    def get_profile(self, payload=None, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(
            params=payload or dict(), **self.request_params,
            step=step, check_code=check_code, schema=schema)

    def put_profile(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.put(
            json=payload, **self.request_params,
            step=step, check_code=check_code, schema=schema)

    def post_terminate(self, payload=None, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.post(
            json=payload, url=self.endpoint.url_terminate, headers=self.headers,
            step=step, check_code=check_code, schema=schema)
