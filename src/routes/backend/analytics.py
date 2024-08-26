from src.consts.steps_definition import PREREQUISITE
from src.models.backend import analytics_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class Analytics:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers
        self.model = analytics_model
        self.endpoint = self.model.endpoint()

    def post_events(self, payload=None, event_id="", step=PREREQUISITE, check_code=201, schema=""):
        payload = payload or dict(data=[self.model.required_events(event_id)])

        resp = XRequests.post(
            headers=self.headers,
            url=self.endpoint.url_events,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def post_events_click(self, payload=None, step=PREREQUISITE, check_code=201, schema=""):
        resp = XRequests.post(
            headers=self.headers,
            url=self.endpoint.url_events_click,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp
