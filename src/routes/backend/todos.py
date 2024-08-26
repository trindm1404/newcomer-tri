from src.consts.steps_definition import PREREQUISITE
from src.models.backend import todos_model
from src.routes.base_request import BaseRequests
from src.utils.response_util import XRequests


class Todos(BaseRequests):
    def __init__(self, headers=None):
        self.model = todos_model
        super().__init__(self.model, headers)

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

    def get_order(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        return XRequests.get(
            params=payload, url=self.endpoint.url_order, headers=self.headers,
            step=step, check_code=check_code, schema=schema, **kwargs
        )

    def post_delete_order(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        return XRequests.post(
            json=payload, url=self.endpoint.url_delete_order, headers=self.headers,
            step=step, check_code=check_code, schema=schema, **kwargs
        )
