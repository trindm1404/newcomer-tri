from src.consts.steps_definition import PREREQUISITE
from src.models.backend import real_time_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class RealTime:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers
        self.model = real_time_model
        self.endpoint = self.model.endpoint()

    def get_socket(self, payload=None, step=PREREQUISITE, check_code=200, schema=""):
        payload = payload or dict()
        return XRequests.get(
            params=payload, url=self.endpoint.url_real_time_socket, headers=self.headers,
            step=step, check_code=check_code, schema=schema
        )

    def get_statistics(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        payload = payload or dict()
        return XRequests.get(
            params=payload, url=self.endpoint.url_real_time_statistics, headers=self.headers,
            step=step, check_code=check_code, schema=schema
        )

    def get_settings(self, payload=None, step=PREREQUISITE, check_code=200, schema=""):
        payload = payload or dict()
        return XRequests.get(
            params=payload, url=self.endpoint.url_real_time_settings, headers=self.headers,
            step=step, check_code=check_code, schema=schema
        )

    def put_settings(
            self, payload=None, setting_name="", value="",
            step=PREREQUISITE, check_code=200, schema=""
    ):
        payload = payload or dict(data=dict(name=setting_name, value=value))
        return XRequests.put(
            json=payload, url=self.endpoint.url_real_time_settings, headers=self.headers,
            step=step, check_code=check_code, schema=schema
        )
