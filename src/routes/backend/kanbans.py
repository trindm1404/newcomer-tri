from src.consts.steps_definition import PREREQUISITE
from src.models.backend import kanbans_model
from src.routes.backend.collections import Collections
from src.routes.base_request import BaseRequests
from src.utils.response_util import XRequests


class Kanbans(BaseRequests):
    def __init__(self, headers=None, email=None):
        self.model = kanbans_model
        super().__init__(self.model, headers, email)
        self.collections = Collections(self.headers)

    def create(self, payload=None, collection_id=None, kanban_type=0, amount=1, is_member=False, step=PREREQUISITE, **kwargs):
        if not payload:
            collection_id = collection_id or self.collections.create()["data"][0]["id"]
            collection_id = [collection_id] if not isinstance(collection_id, list) else collection_id
            payload = dict(data=[
                self.model.required(collection_id=col_id, kanban_type=kanban_type)
                for _ in range(amount)
                for col_id in collection_id
            ])
        post_func = self.post_member if is_member else self.post
        return post_func(payload, step=step, **kwargs)

    # ---- #
    # Sort #
    # ---- #

    def put_sort(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        resp = XRequests.put(
            json=payload, url=self.endpoint.url_sort, headers=self.headers,
            step=step, check_code=check_code, schema=schema, **kwargs
        )
        self.set_user_pre_data(resp, self.is_pre_api, is_update=True)
        return resp

    def put_reset_order(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        return XRequests.put(
            json=payload, url=self.endpoint.url_reset_order, headers=self.headers,
            step=step, check_code=check_code, schema=schema, **kwargs
        )

    # ------- #
    # Members #
    # ------- #

    @property
    def request_params_member(self):
        return dict(url=self.endpoint.url_member, headers=self.headers)

    def post_member(self, payload, step=PREREQUISITE, check_code=201, schema="", **kwargs):
        resp = XRequests.post(
            json=payload, **self.request_params_member, step=step, check_code=check_code, schema=schema, **kwargs
        )
        self.set_user_pre_data(resp, self.is_pre_api, is_create=True)
        return resp

    def put_member(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        resp = XRequests.put(
            json=payload, **self.request_params_member, step=step, check_code=check_code, schema=schema, **kwargs
        )
        self.set_user_pre_data(resp, self.is_pre_api, is_update=True)
        return resp

    def post_delete_member(self, payload=None, *, item_id=None, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        if not payload:
            item_id = [item_id] if not isinstance(item_id, list) else item_id
            payload = dict(data=[dict(id=id_item) for id_item in item_id])

        resp = XRequests.post(
            url=self.endpoint.url_member_delete, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema, **kwargs
        )
        self.set_user_pre_data(resp, self.is_pre_api, is_delete=True)
        return resp

    def put_member_sort(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        resp = XRequests.put(
            json=payload, url=self.endpoint.url_member_sort, headers=self.headers,
            step=step, check_code=check_code, schema=schema, **kwargs
        )
        self.set_user_pre_data(resp, self.is_pre_api, is_update=True)
        return resp
