from src.consts.steps_definition import PREREQUISITE
from src.models.backend import kanban_cards_model
from src.routes.backend.kanbans import Kanbans
from src.routes.base_request import BaseRequests
from src.utils.response_util import XRequests


class KanbanCards(BaseRequests):
    def __init__(self, headers=None):
        self.model = kanban_cards_model
        super().__init__(self.model, headers)
        self.kanbans = Kanbans(self.headers)

    def required(self, kanban_id=None, object_uid=None, object_type=None, **kwargs):
        return self.model.required(kanban_id, object_uid, object_type, **kwargs)

    def full_params(self, **kwargs):
        return self.model.full_params(**kwargs)

    def create(
            self,
            payload=None,
            *,
            kanban_id=None,
            is_member=False,
            step=PREREQUISITE,
            **kwargs
    ):
        if not payload:
            payload = dict(data=[self.model.required(kanban_id=kanban_id)])

        post_func = self.post if not is_member else self.post_member

        return post_func(payload, step=step, **kwargs)

    def create_by_objects(
        self,
        *,
        collection_id=None,
        kanban_id=None,
        object_data=None,
        account_id=0,
        is_member=False,
        kanban_type=0,
        step=PREREQUISITE,
        **kwargs
    ):
        kanban_id = (
            kanban_id
            or self.kanbans.create(
                collection_id=collection_id, is_member=is_member, kanban_type=kanban_type
            )["data"][0]["id"]
        )
        object_data = (
            object_data if isinstance(object_data, list) else [object_data]
        )
        payload = dict(
            data=[
                self.model.required(
                    kanban_id=kanban_id, **obj or dict(), required_only=True
                ) | dict(account_id=account_id)
                for obj in object_data
            ]
        )
        return self.post(payload, step=step, **kwargs)

    def create_by_kanbans(
        self,
        *,
        kanban_id=None,
        object_data=None,
        step=PREREQUISITE,
        **kwargs
    ):
        kanban_id = kanban_id if isinstance(object_data, list) else [kanban_id]
        payload = dict(
            data=[
                self.model.required(kanban_id=kan_id, **object_data)
                for kan_id in kanban_id
            ]
        )
        return self.post(payload, step=step, **kwargs)

    # ---- #
    # Sort #
    # ---- #

    def put_sort(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        return XRequests.put(
            json=payload, url=self.endpoint.url_sort, headers=self.headers,
            step=step, check_code=check_code, schema=schema, **kwargs
        )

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
        return XRequests.post(
            json=payload, **self.request_params_member, step=step, check_code=check_code, schema=schema, **kwargs
        )

    def put_member(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        return XRequests.put(
            json=payload, **self.request_params_member, step=step, check_code=check_code, schema=schema, **kwargs
        )

    def post_member_delete(self, payload=None, *, item_id=None, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        if not payload:
            item_id = [item_id] if not isinstance(item_id, list) else item_id
            payload = dict(data=[dict(id=id_item) for id_item in item_id])

        return XRequests.post(
            url=self.endpoint.url_member_delete, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema, **kwargs
        )

    def put_member_sort(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        return XRequests.put(
            json=payload, url=self.endpoint.url_member_sort, headers=self.headers,
            step=step, check_code=check_code, schema=schema, **kwargs
        )
