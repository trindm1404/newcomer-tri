from src.consts.steps_definition import PREREQUISITE
from src.models.backend import suggested_collections_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class SuggestedCollections:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers

        self.endpoint = suggested_collections_model.endpoint()
        self.model = suggested_collections_model

    @property
    def request_params(self):
        return dict(url=self.endpoint.url, headers=self.headers)

    def get(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(params=payload, **self.request_params, step=step, check_code=check_code, schema=schema)

    def post(self, payload, step=PREREQUISITE, check_code=201, schema=""):
        return XRequests.post(json=payload, **self.request_params, step=step, check_code=check_code, schema=schema)

    def put(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.put(json=payload, **self.request_params, step=step, check_code=check_code, schema=schema)

    def post_delete(self, payload=None, *, item_id=None, step=PREREQUISITE, check_code=200, schema=""):
        if not payload:
            item_id = [item_id] if not isinstance(item_id, list) else item_id
            payload = dict(data=[dict(id=id_item) for id_item in item_id])

        return XRequests.post(
            url=self.endpoint.url_delete, headers=self.headers, json=payload,
            step=step, check_code=check_code, schema=schema
        )

    def create(self, payload=None, collection_ids=None, step=PREREQUISITE, **kwargs):
        collection_ids = [collection_ids] if not isinstance(collection_ids, list) else collection_ids
        payload = payload or dict(data=[self.model.required(collection_id=_id) for _id in collection_ids])
        return self.post(payload, step=step, **kwargs)
