from src.consts.steps_definition import PREREQUISITE
from src.models.chime import attendees_model, meetings_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class Attendees:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers
        self.url = attendees_model.endpoint().url
        self.url_meetings = meetings_model.endpoint().url

    def required(self, attendees=None, meeting_id="", **kwargs):
        return attendees_model.required(attendees, meeting_id, **kwargs)

    def full_params(self, attendees=None, meeting_id="", non_attendees=None, **kwargs):
        return attendees_model.full_params(
            attendees=attendees,
            meeting_id=meeting_id,
            non_attendees=non_attendees,
            **kwargs
        )

    def get_list(
            self, meeting_id, max_results=20, next_token="", query_params=None, step=PREREQUISITE, check_code=200, schema=""):
        if not query_params:
            query_params = {
                "max-results": max_results,
                "next-token": next_token
            }
        return XRequests.get(
            url=f"{self.url_meetings}/{meeting_id}/attendees", headers=self.headers,
            params=query_params, step=step, check_code=check_code, schema=schema
        )

    def get(self, meeting_id, item_id, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(
            url=f"{self.url_meetings}/{meeting_id}/attendees/{item_id}", headers=self.headers,
            step=step, check_code=check_code, schema=schema
        )

    def post(self, payload, step=PREREQUISITE, check_code=201, schema=""):
        return XRequests.post(
            json=payload, url=self.url, headers=self.headers,
            step=step, check_code=check_code, schema=schema
        )

    def delete(self, meeting_id, item_id, step=PREREQUISITE, check_code=204, schema=""):
        return XRequests.delete(
            url=f"{self.url_meetings}/{meeting_id}/attendees/{item_id}", headers=self.headers,
            step=step, check_code=check_code, schema=schema
        )
