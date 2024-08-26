from src.consts.steps_definition import PREREQUISITE
from src.models.backend import contact_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class Contact:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers
        self.model = contact_model
        self.endpoint = self.model.endpoint()

    def get_info(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(
            params=payload, url=self.endpoint.url, headers=self.headers,
            step=step, check_code=check_code, schema=schema
        )
