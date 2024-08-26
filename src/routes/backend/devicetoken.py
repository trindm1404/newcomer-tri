from src.consts.steps_definition import PREREQUISITE
from src.models.backend import devicetoken_model
from src.routes.base_request import BaseRequests
from src.utils.response_util import XRequests


class DeviceToken(BaseRequests):
    def __init__(self, headers=None):
        self.model = devicetoken_model
        super().__init__(self.model, headers)

    def post_delete(self, payload=None, *, device_token=None, step=PREREQUISITE, check_code=200, schema=""):
        payload = payload or dict(data=dict(device_token=device_token))
        return XRequests.post(
            url=self.endpoint.url_delete, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
