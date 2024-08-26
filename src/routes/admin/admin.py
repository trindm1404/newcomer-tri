from src.consts.steps_definition import _OBSERVER
from src.models.admin import admin_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class Admin:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers_po
        self.url_get_info_by_email = admin_model.endpoint().url_get_info_by_email
        self.url_update_subscription = admin_model.endpoint().url_update_subscription
        self.url_extend_expired_date = admin_model.endpoint().url_extend_expired_date
        self.url_migrate_data = admin_model.endpoint().url_migrate_data
        self.url_users = admin_model.endpoint().url_users

    def required(self, emails=None, role=None, **kwargs):
        return admin_model.required(emails=emails, role=role, **kwargs)

    # ----- #
    # USERS #
    # ----- #

    def get_users(self, payload, item_id=None, step=_OBSERVER, check_code=200, schema=""):
        resp = XRequests.get(
            url=self.url_users + f"/{item_id}" if item_id else self.url_users, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def post_users(self, payload, step=_OBSERVER, check_code=201, schema=""):
        resp = XRequests.post(
            url=self.url_users,
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def delete_users(self, item_id="", payload=None, step=_OBSERVER, check_code=204, schema=""):
        item_id = [item_id] if not isinstance(item_id, list) else item_id
        payload = payload or dict(data=[dict(id=_id) for _id in item_id])
        return XRequests.post(
            url=f"{self.url_users}/remove",
            headers=self.headers,
            json=payload,
            step=step, check_code=check_code, schema=schema
        )

    # ------ #
    # OTHERS #
    # ------ #

    def get_info_by_email(self, payload, step=_OBSERVER, check_code=200, schema=""):
        resp = XRequests.get(
            url=self.url_get_info_by_email, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def post_update_subscription(self, payload, step=_OBSERVER, check_code=201, schema=""):
        resp = XRequests.post(
            url=self.url_update_subscription,
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def post_extend_expired_date(self, payload, step=_OBSERVER, check_code=201, schema=""):
        resp = XRequests.post(
            url=self.url_extend_expired_date,
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def post_migrate_data(self, payload, step=_OBSERVER, check_code=201, schema=""):
        resp = XRequests.post(
            url=self.url_migrate_data,
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp
