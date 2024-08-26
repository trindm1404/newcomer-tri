from src.consts.steps_definition import PREREQUISITE
from src.models.backend import manual_rules_model
from src.routes.base_request import BaseRequests


class ManualRules(BaseRequests):
    def __init__(self, headers=None):
        self.model = manual_rules_model
        super().__init__(self.model, headers)

    def create(self, payload=None, amount=1, step=PREREQUISITE, **kwargs):
        payload = payload or dict(data=[self.model.required() for _ in range(amount)])
        return self.post(payload, step=step, **kwargs)
