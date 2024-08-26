from src.consts.steps_definition import PREREQUISITE
from src.models.backend import trashes_model
from src.routes.base_request import BaseRequests
from src.utils.response_util import XRequests


class Trashes(BaseRequests):
    def __init__(self, headers=None):
        self.model = trashes_model
        super().__init__(self.model, headers)

    def post_recover(self, payload=None, *, item_id=None, step=PREREQUISITE, check_code=200, schema=""):
        if not payload:
            item_id = [item_id] if not isinstance(item_id, list) else item_id
            payload = dict(data=[dict(id=id_item) for id_item in item_id])

        return XRequests.post(
            url=self.endpoint.url_recover, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def trash_collection(self, payload=None, *, item_id=None, step=PREREQUISITE, check_code=201, schema=""):
        if not payload:
            item_id = [item_id] if not isinstance(item_id, list) else item_id
            payload = dict(data=[
                self.model.full_params(object_id=id_item)
                for id_item in item_id
            ])

        return self.post(
            payload=payload, step=step, check_code=check_code, schema=schema
        )
