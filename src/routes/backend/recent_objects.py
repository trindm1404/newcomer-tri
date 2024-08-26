import random

from src.consts.steps_definition import PREREQUISITE
from src.models.backend import recent_objects_model
from src.obj.object_enum import ObjectsModel
from src.routes.base_request import BaseRequests


class RecentObjects(BaseRequests):
    def __init__(self, headers=None):
        self.model = recent_objects_model
        super().__init__(self.model, headers)

    def create(
            self,
            payload=None,
            *,
            step=PREREQUISITE,
            **kwargs
    ):
        if not payload:
            payload = dict(data=[self.model.required()])

        return self.post(payload, step=step, **kwargs)

    def create_by_objects(
            self,
            *,
            object_data=None,
            account_id=0,
            step=PREREQUISITE,
            **kwargs
    ):
        object_data = object_data or ObjectsModel.random_objects_data(
            object_type=random.choice(ObjectsModel.trackings().list_val)
        )
        object_data = (
            object_data if isinstance(object_data, list) else [object_data]
        )
        payload = dict(
            data=[
                self.model.required(**obj, required_only=True) | dict(account_id=account_id)
                for obj in object_data
            ]
        )
        return self.post(payload, step=step, **kwargs)
