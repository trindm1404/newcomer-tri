from src.consts.steps_definition import PREREQUISITE
from src.models.backend import collection_notifications_model
from src.routes.base_request import BaseRequests
from src.utils.response_util import XRequests


class CollectionNotifications(BaseRequests):
    def __init__(self, headers=None):
        self.model = collection_notifications_model
        super().__init__(self.model, headers)

    def put_status(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.put(
            url=self.endpoint.url_status,
            headers=self.headers,
            json=payload,
            step=step,
            check_code=check_code,
            schema=schema
        )
