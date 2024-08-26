from src.consts.steps_definition import _OBSERVER
from src.models.admin import groups_model
from src.obj.object_query import AdminQueryParams
from src.obj.project_data import ProjectInfo, ProjectData
from src.utils.response_util import XRequests


class Groups:
    def __init__(self, headers=None, email=None):
        self.headers = headers or ProjectInfo.data.headers_po
        self.email = email or ProjectInfo.data.user_po
        self.username = self.email.split("@")[0]
        self.model = groups_model
        self.url = self.model.endpoint().url
        self.url_users = self.model.endpoint().url_users

    def required(self, name="", **kwargs):
        return groups_model.required(name=name, **kwargs)

    def full_params(self, **kwargs):
        return groups_model.full_params(**kwargs)

    def full_params_users(self, group_ids=None, type=0, emails=None, **kwargs):
        return groups_model.full_params_users(group_ids=group_ids, type=type, emails=emails, **kwargs)

    def virtual_groups(self):
        return groups_model.virtual_groups()

    def get(self, payload, item_id="", step=_OBSERVER, check_code=200, schema=""):
        return XRequests.get(
            url=self.url + f"/{item_id}" if item_id else self.url,
            headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def post(self, payload, step=_OBSERVER, check_code=201, schema=""):
        resp = XRequests.post(
            url=self.url,
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

        ProjectData.create_pre_data(self.model.api_name, [resp["data"]])
        return resp

    def put(self, payload, item_id="", step=_OBSERVER, check_code=200, schema=""):
        resp = XRequests.put(
            url=self.url + f"/{item_id}",
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

        ProjectData.update_pre_data(self.model.api_name, [resp["data"]])
        return resp

    def delete(self, item_id="", step=_OBSERVER, check_code=204, schema=""):
        resp = XRequests.delete(
            url=self.url + f"/{item_id}",
            headers=self.headers,
            step=step, check_code=check_code, schema=schema
        )

        ProjectData.delete_pre_data(self.model.api_name, [dict(id=item_id)])
        return resp

    def post_users(self, payload=None, group_ids=None, type=0, emails=None, step=_OBSERVER, check_code=201, schema=""):
        if not payload:
            payload = groups_model.full_params_users(group_ids=group_ids, type=type, emails=emails)
        return XRequests.post(
            url=self.url_users,
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def delete_users(self, payload=None, item_id="", emails=None, step=_OBSERVER, check_code=204, schema=""):
        if not payload:
            emails = [emails] if not isinstance(emails, list) else emails
            payload = dict(emails=emails)
        return XRequests.delete(
            url=self.url + f"/{item_id}/users",
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def get_all(self, keyword="", is_internal=0):
        total_count = 0
        resp_data = []
        max_rows = 200
        custom_params = dict(keyword=keyword) if keyword else dict()
        query_params = AdminQueryParams(1, max_rows, is_internal=is_internal, **custom_params)

        status = True
        while status:
            if query_params.page == 300:
                status = False

            resp = self.get(query_params.get_is_internal)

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
