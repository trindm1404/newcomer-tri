from src.consts.steps_definition import _OBSERVER
from src.models.admin import users_model
from src.obj.object_query import AdminQueryParams
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class Users:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers_po
        self.url = users_model.endpoint().url
        self.url_export = users_model.endpoint().url_export
        self.url_me = users_model.endpoint().url_me
        self.url_frozen = users_model.endpoint().url_frozen
        self.url_frozen_export = users_model.endpoint().url_frozen_export
        self.url_freeze = users_model.endpoint().url_freeze
        self.url_unfreeze = users_model.endpoint().url_unfreeze
        self.url_recover_deleted = users_model.endpoint().url_recover_deleted
        self.url_terminate = users_model.endpoint().url_terminate
        self.url_2fa_login = users_model.endpoint().url_2fa_login
        self.url_2fa_status = users_model.endpoint().url_2fa_status
        self.url_2fa_enable = users_model.endpoint().url_2fa_enable
        self.url_2fa_verification = users_model.endpoint().url_2fa_verification

    # ----- #
    # USERS #
    # ----- #

    def get(self, payload, step=_OBSERVER, check_code=200, schema=""):
        return XRequests.get(
            url=self.url, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def get_export(self, payload, step=_OBSERVER, check_code=200, schema=""):
        return XRequests.get(
            url=self.url_export, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def get_me(self, payload=None, step=_OBSERVER, check_code=200, schema=""):
        return XRequests.get(
            url=self.url_me, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    # --------------- #
    # FREEZE & DELETE #
    # --------------- #

    def get_frozen(self, payload, step=_OBSERVER, check_code=200, schema=""):
        return XRequests.get(
            url=self.url_frozen, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def get_frozen_export(self, payload, step=_OBSERVER, check_code=200, schema=""):
        return XRequests.get(
            url=self.url_frozen_export, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def put_freeze(self, payload=None, emails=None, step=_OBSERVER, check_code=200, schema=""):
        if not payload:
            payload = dict(emails=[emails] if not isinstance(emails, list) else emails)
        return XRequests.put(
            url=self.url_freeze, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def put_unfreeze(self, payload=None, emails=None, step=_OBSERVER, check_code=200, schema=""):
        if not payload:
            payload = dict(emails=[emails] if not isinstance(emails, list) else emails)
        return XRequests.put(
            url=self.url_unfreeze, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def delete(self, payload=None, emails=None, step=_OBSERVER, check_code=200, schema=""):
        if not payload:
            payload = dict(emails=[emails] if not isinstance(emails, list) else emails)
        return XRequests.delete(
            url=self.url, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def put_recover_deleted(self, payload=None, emails=None, step=_OBSERVER, check_code=200, schema=""):
        if not payload:
            payload = dict(emails=[emails] if not isinstance(emails, list) else emails)
        return XRequests.put(
            url=self.url_recover_deleted, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    # --------- #
    # TERMINATE #
    # --------- #

    def get_terminate(self, payload, step=_OBSERVER, check_code=200, schema=""):
        return XRequests.get(
            url=self.url_terminate, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def put_terminate(self, payload=None, email=None, active_status=1, step=_OBSERVER, check_code=200, schema=""):
        if not payload:
            payload = [dict(email=email, activeStatus=active_status)]
        return XRequests.put(
            url=self.url_terminate, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def get_all(self, keyword="", is_internal=0):
        total_count = 0
        resp_data = []
        max_rows = 200
        custom_params = dict(keyword=keyword, is_internal=is_internal) if keyword else dict(is_internal=is_internal)
        query_params = AdminQueryParams(1, max_rows, **custom_params)

        status = True
        while status:
            if query_params.page == 300:
                status = False

            resp = self.get(query_params.required)

            count = len(resp["data"])
            total_count += count
            resp_data.extend(resp["data"])
            query_params.page += 1
            if count < max_rows:
                status = False

        return dict(
            data=resp_data,
            total_count=total_count
        )

    # --------- #
    # USERS MFA #
    # --------- #

    def post_2fa_login(self, payload, step=_OBSERVER, check_code=200, schema=""):
        return XRequests.post(
            url=self.url_2fa_login, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def get_2fa_status(self, payload, step=_OBSERVER, check_code=200, schema=""):
        return XRequests.get(
            url=self.url_2fa_status, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def put_2fa_enable(self, payload=None, step=_OBSERVER, check_code=200, schema=""):
        return XRequests.put(
            url=self.url_2fa_enable, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def post_2fa_verification(self, payload, step=_OBSERVER, check_code=200, schema=""):
        return XRequests.post(
            url=self.url_2fa_verification, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
