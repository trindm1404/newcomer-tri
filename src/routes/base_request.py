from typing import Callable

from src.consts.steps_definition import PREREQUISITE, VERIFY
from src.models.backend import api_last_modified_model
from src.obj.project_data import ProjectInfo, ProjectData
from src.utils.response_util import XRequests


class BaseRequests:
    def __init__(self, model, headers=None, email=None):
        self.headers = headers or ProjectInfo.data.headers
        self.email = email or ProjectInfo.data.user
        if isinstance(self.headers, dict) and "auto_request_id" in self.headers:
            self.email = self.headers.get("auto_request_id", "").split("-floauto.")[-1] + ProjectInfo.data.domain
        self.username = self.email.split("@")[0]

        self.model = model
        self.api_name = self.model.api_name
        self.endpoint = self.model.endpoint()
        self.last_modified = self.endpoint.last_modified

    @property
    def is_pre_api(self):
        return self.api_name in ["collections", "kanbans", "kanban_cards", "credential", "manual_rules"]

    @property
    def request_params(self):
        return dict(url=self.endpoint.url, headers=self.headers)

    def get(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        resp = XRequests.get(
            params=payload, **self.request_params, step=step, check_code=check_code, schema=schema, **kwargs
        )
        self.set_user_pre_data(resp, self.is_pre_api, is_create=True, is_update=True, is_delete=True)
        return resp

    def post(self, payload, step=PREREQUISITE, check_code=201, schema="", **kwargs):
        resp = XRequests.post(
            json=payload, **self.request_params, step=step, check_code=check_code, schema=schema, **kwargs
        )
        self.set_user_pre_data(resp, self.is_pre_api, is_create=True)
        return resp

    def put(self, payload, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        resp = XRequests.put(
            json=payload, **self.request_params, step=step, check_code=check_code, schema=schema, **kwargs
        )
        self.set_user_pre_data(resp, self.is_pre_api, is_update=True)
        return resp

    def post_delete(self, payload=None, *, item_id=None, step=PREREQUISITE, check_code=200, schema="", **kwargs):
        if not payload:
            item_id = [item_id] if not isinstance(item_id, list) else item_id
            payload = dict(data=[dict(id=id_item) for id_item in item_id])

        resp = XRequests.post(
            url=self.endpoint.url_delete, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema, **kwargs
        )
        self.set_user_pre_data(resp, self.is_pre_api, is_delete=True)
        return resp

    def get_last_modified(self, api_name=None, step=VERIFY, check_code=200, schema="", **kwargs):
        api_name = api_name or self.endpoint.last_modified
        url = api_last_modified_model.endpoint().url
        return XRequests.get(
            url=url, headers=self.headers,
            params=api_last_modified_model.required(api_name),
            step=step, check_code=check_code, schema=schema, **kwargs
        )

    def get_user_pre_data(self, amount=None, get_all=False, **kwargs):
        return dict(
            data=ProjectData.get_pre_data(
                self.api_name, data_del=False, get_all=get_all, username=self.username, **kwargs
            )[:amount],
            data_del=ProjectData.get_pre_data(
                self.api_name, data_del=True, get_all=get_all, username=self.username, **kwargs
            )[:amount]
        )

    def set_user_pre_data(self, resp, is_pre_api=True, is_create=False, is_update=False, is_delete=False):
        if not is_pre_api:
            return
        if is_create and resp.get("data"):
            ProjectData.create_pre_data(self.api_name, resp["data"], username=self.username)
        if is_update and resp.get("data"):
            ProjectData.update_pre_data(self.api_name, resp["data"], username=self.username)
        if is_delete and resp.get("data_del"):
            ProjectData.delete_pre_data(
                self.api_name, [dict(id=item["item_id"]) for item in resp["data_del"]], username=self.username)
        if is_delete and "delete" in resp.url and resp.get("data"):
            ProjectData.delete_pre_data(self.api_name, resp["data"], username=self.username)

    def _handle_share_pre_data(self, resp, is_create=False, is_update=False, is_delete=False):
        if is_create and resp.get("data"):
            ProjectData.create_pre_data(self.api_name, resp["data"], username=self.username)
        if is_update and resp.get("data"):
            ProjectData.update_pre_data(self.api_name, resp["data"], username=self.username)
        if is_delete and resp.get("data_del"):
            ProjectData.delete_pre_data(
                self.api_name, [dict(id=item["item_id"]) for item in resp["data_del"]], username=self.username)
        if is_delete and "delete" in resp.url and resp.get("data"):
            ProjectData.delete_pre_data(self.api_name, resp["data"], username=self.username)

    def create_data(
            self, create_func: Callable = None, create_params: dict = None, delete_func: Callable = None, delete_param: str = "id",
            amount=1, data_del=False, **kwargs
    ):
        create_params = create_params or {}
        item_filter = dict(**create_params, **kwargs)
        cur_amount = len(
            self.get_user_pre_data(amount=amount, **item_filter)["data_del" if data_del else "data"]
        )
        if cur_amount < amount:
            added_amount = amount - cur_amount
            create_payload = dict(
                data=[self.model.required(**create_params) for _ in range(added_amount)]
            )
            create_func = create_func or self.post
            resp_post = create_func(create_payload)
            if data_del:
                delete_payload = dict(
                    data=[{delete_param: item[delete_param]} for item in resp_post["data"]]
                )
                delete_func = delete_func or self.post_delete
                delete_func(payload=delete_payload)
        return self.get_user_pre_data(amount=amount, **item_filter)


class FileRequests(BaseRequests):
    def __init__(self, model, headers=None):
        super().__init__(model, headers)

    def get_download(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(
            url=self.endpoint.url_download, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def post_upload(self, payload, step=PREREQUISITE, check_code=201, schema=""):
        file = payload.pop("file", None)

        return XRequests.post(
            url=self.endpoint.url_upload, headers=self.headers,
            data=payload, files=file, step=step, check_code=check_code, schema=schema
        )
