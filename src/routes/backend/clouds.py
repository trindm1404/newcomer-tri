from src.consts.steps_definition import PREREQUISITE
from src.models.backend import clouds_model
from src.routes.base_request import BaseRequests
from src.utils.response_util import XRequests


class Clouds(BaseRequests):
    def __init__(self, headers=None):
        self.model = clouds_model
        super().__init__(self.model, headers)

    def create(self, payload=None, amount=1, step=PREREQUISITE, **kwargs):
        payload = payload or dict(data=[self.model.required() for _ in range(amount)])
        return self.post(payload, step=step, **kwargs)

    # ---- #
    # Sort #
    # ---- #

    def put_sort(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        return XRequests.put(
            json=payload, url=self.endpoint.url_sort, headers=self.headers,
            step=step, check_code=check_code, schema=schema, **kwargs
        )

    def put_reset_order(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        return XRequests.put(
            json=payload, url=self.endpoint.url_reset_order, headers=self.headers,
            step=step, check_code=check_code, schema=schema, **kwargs
        )
