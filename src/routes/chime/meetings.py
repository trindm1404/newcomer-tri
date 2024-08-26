from src.consts.steps_definition import PREREQUISITE
from src.models.chime import meetings_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class Meetings:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers
        self.model = meetings_model
        self.endpoint = self.model.endpoint()
        self.url = self.endpoint.url

    def required(self, organizer="", attendees=None, external_meeting_id="", **kwargs):
        return self.model.required(organizer, attendees, external_meeting_id, **kwargs)

    def full_params(
        self,
        organizer="",
        attendees=None,
        external_meeting_id="",
        non_attendees=None,
        **kwargs,
    ):
        return self.model.full_params(
            organizer=organizer,
            attendees=attendees,
            external_meeting_id=external_meeting_id,
            non_attendees=non_attendees,
            **kwargs,
        )

    def get(self, item_id, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(
            url=f"{self.url}/{item_id}",
            headers=self.headers,
            step=step,
            check_code=check_code,
            schema=schema,
        )

    def post(self, payload, step=PREREQUISITE, check_code=201, schema=""):
        return XRequests.post(
            json=payload,
            url=self.url,
            headers=self.headers,
            step=step,
            check_code=check_code,
            schema=schema,
        )

    def delete(self, item_id=None, step=PREREQUISITE, check_code=204, schema=""):
        return XRequests.delete(
            url=f"{self.url}/{item_id}",
            headers=self.headers,
            step=step,
            check_code=check_code,
            schema=schema,
        )
