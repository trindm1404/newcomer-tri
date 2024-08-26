from src.consts.steps_definition import PREREQUISITE
from src.models.backend import system_collections_model
from src.routes.base_request import BaseRequests


class SystemCollections(BaseRequests):
    def __init__(self, headers=None, email=None):
        self.model = system_collections_model
        super().__init__(self.model, headers, email)

    def create(self, payload=None, type=0, parent_id=0, amount=1, step=PREREQUISITE, **kwargs):
        payload = payload or dict(data=[self.model.required(type=type) for _ in range(amount)])
        return self.post(payload, step=step, **kwargs)
