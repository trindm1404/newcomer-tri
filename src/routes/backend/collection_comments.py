from typing import Final

from src.consts.steps_definition import TEST, PREREQUISITE
from src.models.backend import collection_comments_model
from src.models.backend.collection_histories_model import ColHisActions
from src.obj.project_data import ProjectInfo
from src.utils import datetime_util
from src.utils.response_util import XRequests


class CollectionComments:
    def __init__(self, headers=None):
        self.headers: Final = headers or ProjectInfo.data.headers
        self.model: Final = collection_comments_model
        self.endpoint: Final = self.model.endpoint()

    def required(self, collection_id=None, object_uid="", object_type="", **kwargs):
        return collection_comments_model.required(collection_id, object_uid, object_type, **kwargs)

    def full_params(self, **kwargs):
        return collection_comments_model.full_params(**kwargs)

    @property
    def request_params(self):
        return dict(url=self.endpoint.url, headers=self.headers)

    def get(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(params=payload, **self.request_params, step=step, check_code=check_code, schema=schema)

    def get_mentions(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(
            url=self.endpoint.url_mentions, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def post(self, payload, step=PREREQUISITE, check_code=201, schema=""):
        return XRequests.post(json=payload, **self.request_params, step=step, check_code=check_code, schema=schema)

    def put(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.put(json=payload, **self.request_params, step=step, check_code=check_code, schema=schema)

    def post_delete(self, payload=None, *, item_id=None, step=PREREQUISITE, check_code=200, schema=""):
        if not payload:
            item_id = [item_id] if not isinstance(item_id, list) else item_id
            payload = dict(data=[dict(id=id_item) for id_item in item_id])

        return XRequests.post(
            url=self.endpoint.url_delete, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def create_for_objects(
            self, collection_id=None, object_data=None, action=ColHisActions.commented, comment=None, *, payload=None
    ):
        object_data = object_data if isinstance(object_data, list) else [object_data]
        payload_comment = payload or dict(data=[
            self.model.full_params(
                collection_id=collection_id,
                object_uid=item['object_uid'],
                object_type=item['object_type'],
                comment=comment,
                action_time=datetime_util.timestamp(3) + float(f"0.00{i + 1}"),
            ) for i, item in enumerate(object_data)
        ])
        resp_comment = self.post(payload_comment, step=PREREQUISITE)
        match action:
            case ColHisActions.updated_comment:
                resp_comment = self.put(
                    dict(data=[
                        dict(id=item['id'], comment=item['comment'] + " updated")
                        for item in resp_comment['data']
                    ]), step=PREREQUISITE
                )
            case ColHisActions.deleted_comment:
                self.post_delete(
                    dict(data=[
                        dict(id=item['id']) for item in resp_comment['data']
                    ]), step=PREREQUISITE
                )

        return resp_comment
