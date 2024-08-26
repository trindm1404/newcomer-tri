from src.consts.steps_definition import PREREQUISITE
from src.models.backend import linked_collection_object_members_model
from src.routes.base_request import BaseRequests


class LinkedCollectionObjectMembers(BaseRequests):
    def __init__(self, headers=None):
        self.model = linked_collection_object_members_model
        super().__init__(self.model, headers)

    def required(self, collection_id=None, object_uid=None, object_type=None, **kwargs):
        return self.model.required(collection_id, object_uid, object_type, **kwargs)

    def full_params(self, **kwargs):
        return self.model.full_params(**kwargs)

    def create(
            self,
            payload=None,
            *,
            collection_id=None,
            step=PREREQUISITE,
            **kwargs
    ):
        if not payload:
            payload = dict(data=[self.model.required(collection_id=collection_id)])

        return self.post(payload, step=step, **kwargs)

    def create_by_objects(
        self,
        collection_id=None,
        object_data=None,
        step=PREREQUISITE,
        **kwargs
    ):
        object_data = object_data if isinstance(object_data, list) else [object_data]
        payload = dict(data=[self.model.required(
            collection_id=collection_id, **obj or dict()
        ) for obj in object_data
        ])
        return self.post(payload, step=step, **kwargs)
