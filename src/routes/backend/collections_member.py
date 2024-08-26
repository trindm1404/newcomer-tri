from src.consts.steps_definition import PREREQUISITE
from src.models.backend import collections_member_model
from src.routes.base_request import BaseRequests
from src.utils.response_util import XRequests


class CollectionsMember(BaseRequests):
    def __init__(self, headers=None):
        self.model = collections_member_model
        super().__init__(self.model, headers)

    def put_leave_share(self, payload=None, collection_id=0, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        payload = payload or dict(data=[dict(collection_id=collection_id)])
        return XRequests.put(
            json=payload, headers=self.headers, url=self.endpoint.url_leave_share,
            step=step, check_code=check_code, schema=schema, **kwargs
        )
