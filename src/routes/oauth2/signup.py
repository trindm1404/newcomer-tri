from src.consts.steps_definition import PREREQUISITE
from src.models.oauth2 import signup_model
from src.obj.project_data import ProjectInfo, ProjectData
from src.utils.response_util import XRequests


class SignUp:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers_app
        self.model = signup_model
        self.endpoint = self.model.endpoint()

    def post(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        resp = XRequests.post(
            url=self.endpoint.url,
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        if resp.status_code == 200 and "unused" in payload["username"]:
            ProjectData.pre_data.signed_up_users.append(payload["username"])  # Collect users to clean up after testing
        return resp

    def create(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        payload = payload or self.model.full_params()
        return self.post(payload, step, check_code, schema)
