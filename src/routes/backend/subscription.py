from src.consts.steps_definition import PREREQUISITE
from src.models.backend import subscription_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class Subscription:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers

        endpoint = subscription_model.endpoint()
        self.url = endpoint.url
        self.last_modified = endpoint.last_modified

    def full_params(self, **kwargs):
        return subscription_model.full_params(**kwargs)

    def subscription_list(self):
        return subscription_model.subscription_list()

    def subscription_default(self):
        return subscription_model.subscription_default()

    def subscription_default_params(self):
        return subscription_model.subscription_default_params()

    @property
    def request_params(self):
        return dict(url=self.url, headers=self.headers)

    def get(self, payload=None, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(params=payload, **self.request_params, step=step, check_code=check_code, schema=schema)

    def post(self, payload, step=PREREQUISITE, check_code=201, schema=""):
        return XRequests.post(json=payload, **self.request_params, step=step, check_code=check_code, schema=schema)
