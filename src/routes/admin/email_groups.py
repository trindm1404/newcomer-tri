from src.consts.steps_definition import _OBSERVER
from src.models.admin import email_groups_model
from src.obj.project_data import ProjectInfo
from src.utils import random_util
from src.utils.response_util import XRequests


class EmailGroup:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers_po
        self.url = email_groups_model.endpoint().url
        self.url_items = email_groups_model.endpoint().url_items

    def required(self, group_name="", **kwargs):
        return email_groups_model.required(group_name=group_name, **kwargs)

    def required_member(self, email="", **kwargs):
        return email_groups_model.required_member(email=email, **kwargs)

    def get(self, group_id=None, payload=None, *, step=_OBSERVER, check_code=200, schema=""):
        resp = XRequests.get(
            url=self.url + f"/{group_id}" if group_id else self.url_items,
            headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def post(self, payload=None, *, step=_OBSERVER, check_code=201, schema=""):
        resp = XRequests.post(
            url=self.url,
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def put(self, group_id=None, payload=None, *, step=_OBSERVER, check_code=200, schema=""):
        return XRequests.put(
            url=self.url + f"/{group_id}",
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def delete(self, group_id=None, step=_OBSERVER, check_code=204, schema=""):
        resp = XRequests.delete(
            url=self.url + f"/{group_id}",
            headers=self.headers,
            step=step, check_code=check_code, schema=schema
        )
        return resp

    def post_add_member(self, group_id=None, payload=None, *, step=_OBSERVER, check_code=201, schema=""):
        group_id = group_id or random_util.random_int_by_len(5)

        resp = XRequests.post(
            url=self.url + f"/{group_id}/add-member",
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def post_remove_member(self, group_id=None, payload=None, *, step=_OBSERVER, check_code=204, schema=""):
        group_id = group_id or random_util.random_int_by_len(5)

        resp = XRequests.post(
            url=self.url + f"/{group_id}/remove-member",
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def get_email_group_members(self, group_id=None, payload=None, *, step=_OBSERVER, check_code=200, schema=""):
        group_id = group_id or random_util.random_int_by_len(5)
        resp = XRequests.get(
            url=self.url + f"/{group_id}/members",
            headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )
        return resp
