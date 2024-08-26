from src.consts.steps_definition import PREREQUISITE
from src.models.backend import collections_instance_member_model
from src.routes.base_request import BaseRequests


class CollectionsInstanceMember(BaseRequests):
    def __init__(self, headers=None):
        self.model = collections_instance_member_model
        super().__init__(self.model, headers)

    def create(self, payload=None, collection_id=None, step=PREREQUISITE, **kwargs):
        collection_id = [collection_id] if not isinstance(collection_id, list) else collection_id
        payload = payload or dict(data=[self.model.required(collection_id=col_id) for col_id in collection_id])
        return self.post(payload, step=step, **kwargs)
