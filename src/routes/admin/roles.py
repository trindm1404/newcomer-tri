from src.consts.steps_definition import _OBSERVER
from src.models.admin import roles_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class Roles:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers_po
        self.url = roles_model.endpoint().url

    def required(self, name="", **kwargs):
        return roles_model.required(name=name, **kwargs)

    def get(self, payload, item_id=None, step=_OBSERVER, check_code=200, schema=""):
        resp = XRequests.get(
            url=self.url + f"/{item_id}" if item_id else self.url, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def post(self, payload, step=_OBSERVER, check_code=201, schema=""):
        resp = XRequests.post(
            url=self.url,
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def put(self, item_id, payload, step=_OBSERVER, check_code=201, schema=""):
        resp = XRequests.put(
            url=self.url + f"/{item_id}",
            headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def delete(self, item_id="", step=_OBSERVER, check_code=204, schema=""):
        return XRequests.delete(
            url=self.url + f"/{item_id}",
            headers=self.headers,
            step=step, check_code=check_code, schema=schema
        )
