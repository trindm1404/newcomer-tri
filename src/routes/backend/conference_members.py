import random
import time

from src.consts.steps_definition import PREREQUISITE
from src.models.backend import conference_members_model
from src.routes.backend.conference import Conference
from src.routes.base_request import BaseRequests
from src.utils import datetime_util
from src.utils.response_util import XRequests


class ConferenceMembers(BaseRequests):
    def __init__(self, headers=None, email=None):
        self.model = conference_members_model
        super().__init__(self.model, headers, email)
        self.conference = Conference(self.headers, self.email)

    def create(self, payload=None, channel_id="", email="", *, step=PREREQUISITE, **kwargs):
        emails = [email] if not isinstance(email, list) else email
        payload = payload or dict(data=[
            self.model.required(
                email=mail, channel_id=channel_id, is_creator=kwargs.pop("is_creator", 0)
            ) for mail in emails
        ])
        return self.post(payload, step=step, **kwargs)

    def put_remove(self, payload=None, *, item_id=None, step=PREREQUISITE, check_code=200, schema=""):
        if not payload:
            item_id = [item_id] if not isinstance(item_id, list) else item_id
            payload = dict(data=[dict(id=id_item, revoke_time=datetime_util.timestamp(3)) for id_item in item_id])

        resp = XRequests.put(
            url=self.endpoint.url_remove, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        if resp.status_code <= 400:
            time.sleep(1)  # Wait for the system to update the revoked status
        return resp

    # ---- Flow -----
    def create_conf_with_members(
            self, payload_conf=None, title=None, share_title=None,  # conference params
            payload_member=None, member_emails=None, is_creator=None,  # conference_member params
            channel_id=None
    ):
        if not channel_id:
            conference = self.conference.create(payload_conf, title=title, share_title=share_title)["data"]
            channel_id = conference[0]["channel_id"]
        else:
            conference = self.conference.get(dict(page_size=1, channel_ids=channel_id))["data"]
        member_emails = [member_emails] if not isinstance(member_emails, list) else member_emails

        is_creator_list = random.choices(
            list(self.model.member_types().values()), k=len(member_emails)
        ) if is_creator is None else [is_creator for _ in range(len(member_emails))]

        payload_member = payload_member or dict(data=[
            self.model.full_params(channel_id=channel_id, email=email, is_creator=is_creator)
            for email, is_creator in zip(member_emails, is_creator_list)
        ])

        members_data = self.create(payload_member)["data"]

        for item in members_data:
            item.update({key: value for key, value in conference[0].items() if key not in item.keys()})

        members_data.sort(key=lambda x: x["email"])  # for getting data easier

        return dict(
            conf_data=conference,
            members_data=members_data,
            channel_id=channel_id,
            title=title or share_title,
        )
