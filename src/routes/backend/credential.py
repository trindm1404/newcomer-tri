from src.consts.steps_definition import PREREQUISITE
from src.models.backend import credential_model
from src.routes.base_request import BaseRequests
from src.utils.response_util import XRequests


class Credential(BaseRequests):
    def __init__(self, headers=None, email=None):
        self.model = credential_model
        super().__init__(self.model, headers, email)

    def get_salt(self, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(
            url=self.endpoint.url_salt, headers=self.headers,
            step=step, check_code=check_code, schema=schema
        )

    def create(self, payload=None, type=0, amount=1, step=PREREQUISITE, **kwargs):
        payload = payload or dict(data=[self.model.required(type=type) for _ in range(amount)])
        return self.post(payload, step=step, **kwargs)
