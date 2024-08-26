from src.consts.steps_definition import PREREQUISITE
from src.models.backend import linked_collection_objects_model
from src.routes.backend.collections import Collections
from src.routes.base_request import BaseRequests


class LinkedCollectionObjects(BaseRequests):
    def __init__(self, headers=None):
        self.model = linked_collection_objects_model
        super().__init__(self.model, headers)
        self.collections = Collections

    def create(
            self,
            payload=None,
            *,
            collection_id=None,
            amount=1,
            step=PREREQUISITE,
            **kwargs
    ):
        if not payload:
            payload = dict(data=[self.model.required(collection_id=collection_id) for _ in range(amount)])

        return self.post(payload, step=step, **kwargs)

    def create_by_objects(
        self,
        *,
        collection_id=None,
        object_data=None,
        account_id=0,
        step=PREREQUISITE,
        **kwargs
    ):
        collection_id = (
            collection_id
            or self.collections(self.headers).create()["data"][0]["id"]
        )
        object_data = (
            object_data if isinstance(object_data, list) else [object_data]
        )
        payload = dict(
            data=[
                self.model.required(
                    collection_id=collection_id, **obj or dict(), required_only=True
                ) | dict(account_id=account_id)
                for obj in object_data
            ]
        )
        return self.post(payload, step=step, **kwargs)

    def create_by_collections(
        self,
        *,
        collection_id=None,
        object_data=None,
        step=PREREQUISITE,
        **kwargs
    ):
        collection_id = (
            collection_id if isinstance(object_data, list) else [collection_id]
        )
        payload = dict(
            data=[
                self.model.required(collection_id=col_id, **object_data)
                for col_id in collection_id
            ]
        )
        return self.post(payload, step=step, **kwargs)
