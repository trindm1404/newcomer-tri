import time

from src.consts.steps_definition import PREREQUISITE
from src.models.backend import collections_model
from src.routes.base_request import BaseRequests
from src.utils import json_util
from src.utils.response_util import XRequests


class Collections(BaseRequests):
    def __init__(self, headers=None, email=None):
        self.model = collections_model
        super().__init__(self.model, headers, email)

    def create(self, payload=None, type=0, parent_id=0, amount=1, step=PREREQUISITE, **kwargs):
        payload = payload or dict(data=[self.model.required(type=type, parent_id=parent_id) for _ in range(amount)])
        retries = 0
        resp_col = None
        while retries <= 2:
            resp_col = self.post(payload, step=step, **kwargs)
            if resp_col.status_code == 201:
                break
            retries += 1
            payload["data"][0]["name"] = payload["data"][0]["name"] + f" {retries}"
            time.sleep(1)
        return resp_col

    def update_icon(self, payload=None, collection_id=None, icon=None, step=PREREQUISITE, **kwargs):
        payload = payload or dict(data=[dict(id=collection_id, icon=icon)])
        return self.put(payload, step=step, **kwargs)

    def get_badges(self, payload=None, step=PREREQUISITE, check_code=200, schema=""):
        payload = payload or dict()

        return XRequests.get(
            url=self.endpoint.url_badges,
            headers=self.headers,
            params=payload,
            step=step, check_code=check_code, schema=schema
        )

    def post_last_used(self, payload=None, collection_ids=None, step=PREREQUISITE, check_code=200, schema=""):
        collection_ids = json_util.convert_data_to_list(collection_ids)
        payload = payload or dict(data=[
            dict(collection_id=collection_id) for collection_id in collection_ids
        ])

        return XRequests.post(
            url=self.endpoint.url_last_used,
            headers=self.headers,
            json=payload,
            step=step, check_code=check_code, schema=schema
        )
