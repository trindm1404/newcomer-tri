from src.consts.steps_definition import PREREQUISITE
from src.models.backend import conference_model
from src.routes.base_request import BaseRequests
from src.utils.response_util import XRequests


class Conference(BaseRequests):
    def __init__(self, headers=None, email=None):
        self.model = conference_model
        super().__init__(self.model, headers, email)

    def invite_send_required(self, organizer=None, invitee=None, invite_status=1, **kwargs):
        return self.model.invite_send_required_params(organizer, invitee, invite_status, **kwargs)

    def invite_reply_required(self, organizer=None, invitee=None, reply_status=None, **kwargs):
        return self.model.invite_reply_required_params(organizer, invitee, reply_status, **kwargs)

    def invite_send_full_params(self, organizer=None, invitee=None, invite_status=1, channel_id=None, **kwargs):
        return self.model.invite_send_full_params(organizer, invitee, invite_status, channel_id, **kwargs)

    def invite_reply_full_params(self, organizer=None, invitee=None, reply_status=None, channel_id=None, **kwargs):
        return self.model.invite_reply_full_params(organizer, invitee, reply_status, channel_id, **kwargs)

    def create(self, payload=None, title=None, share_title=None, amount=1, *, step=PREREQUISITE, **kwargs):
        payload = payload or dict(
            data=[self.model.required(title=title, share_title=share_title) for _ in range(amount)])
        return self.post(payload, step=step, **kwargs)

    def post_send_invite(self, payload=None, step=PREREQUISITE, check_code=201, schema=""):
        return XRequests.post(
            url=self.endpoint.url_send_invite, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def post_reply_invite(self, payload=None, step=PREREQUISITE, check_code=201, schema=""):
        return XRequests.post(
            url=self.endpoint.url_reply_invite, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def get_valid_token(self, payload=None, step=PREREQUISITE, check_code=201, schema=""):
        return XRequests.get(
            url=self.endpoint.url_valid_token, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def post_check_channel(self, payload=None, step=PREREQUISITE, check_code=200, schema=""):
        resp = XRequests.post(
            url=self.endpoint.url_check_channel, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def post_move_channel(self, payload=None, step=PREREQUISITE, check_code=201, schema=""):
        resp = XRequests.post(
            url=self.endpoint.url_move_channel, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    # real-time
    def post_send_invite_realtime(self, payload=None, step=PREREQUISITE, check_code=201, schema=""):
        return XRequests.post(
            url=self.endpoint.url_send_invite_realtime, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def post_reply_invite_realtime(self, payload=None, step=PREREQUISITE, check_code=201, schema=""):
        return XRequests.post(
            url=self.endpoint.url_reply_invite_realtime, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    # landline and mobile phones
    def post_call_phone(self, payload=None, step=PREREQUISITE, check_code=201, schema=""):
        return XRequests.post(
            url=self.endpoint.url_call_phone, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def post_attendees_remove(self, payload=None, step=PREREQUISITE, check_code=201, schema=""):
        return XRequests.post(
            url=self.endpoint.url_attendees_remove, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    # schedule call
    def post_schedule_call(self, payload=None, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.post(
            url=self.endpoint.url_schedule_call, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    # conference badges/ last-used
    def get_badges(self, payload=None, step=PREREQUISITE, check_code=200, schema=""):
        payload = payload or dict()  # in case adding any params in the future

        return XRequests.get(
            url=self.endpoint.url_badges,
            headers=self.headers,
            params=payload,
            step=step, check_code=check_code, schema=schema
        )

    def get_last_used(self, payload=None, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(
            url=self.endpoint.url_last_used,
            headers=self.headers,
            params=payload,
            step=step, check_code=check_code, schema=schema
        )

    def put_last_seen(self, payload=None, channel_id=None, step=PREREQUISITE, check_code=200, schema=""):
        if not payload:
            item_id = [channel_id] if not isinstance(channel_id, list) else channel_id
            payload = dict(data=[dict(channel_id=id_item) for id_item in item_id])

        return XRequests.put(
            url=self.endpoint.url_last_seen,
            headers=self.headers,
            json=payload,
            step=step, check_code=check_code, schema=schema
        )
