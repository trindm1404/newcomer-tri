from src.consts.steps_definition import PREREQUISITE
from src.models.backend import conference_history_model
from src.routes.base_request import BaseRequests
from src.utils import datetime_util
from src.utils.response_util import XRequests


class ConferenceHistory(BaseRequests):
    def __init__(self, headers=None, email=None):
        self.model = conference_history_model
        super().__init__(self.model, headers, email)

    def create(self, payload=None, organizer="", channel_id="", amount=1, *, step=PREREQUISITE, **kwargs):
        payload = payload or dict(data=[
            self.model.required(email=organizer, channel_id=channel_id) for _ in range(amount)
        ])
        return self.post(payload, step=step, **kwargs)

    def post_reply(self, payload=None, *, item_id=None, step=PREREQUISITE, check_code=201, schema=""):
        if not payload:
            item_id = [item_id] if not isinstance(item_id, list) else item_id
            payload = dict(data=[dict(id=id_item, revoke_time=datetime_util.timestamp(3)) for id_item in item_id])

        return XRequests.post(
            url=self.endpoint.url_reply, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
