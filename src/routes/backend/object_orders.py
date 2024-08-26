from src.consts.steps_definition import PREREQUISITE
from src.models.backend import object_orders_model
from src.routes.base_request import BaseRequests
from src.utils.response_util import XRequests


class ObjectOrders(BaseRequests):
    def __init__(self, headers=None):
        self.model = object_orders_model
        super().__init__(self.model, headers)

    def get_check_status(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        return XRequests.put(
            params=payload, url=self.endpoint.url_check_status, headers=self.headers,
            step=step, check_code=check_code, schema=schema, **kwargs
        )

    def get_reset_order_check_status(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        return XRequests.put(
            params=payload, url=self.endpoint.url_reset_order_check_status, headers=self.headers,
            step=step, check_code=check_code, schema=schema, **kwargs
        )
