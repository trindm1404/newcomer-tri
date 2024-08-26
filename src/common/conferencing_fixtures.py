import random
import time

import pytest

from src.consts.steps_definition import PREREQUISITE, CLEAN
from src.models.backend import conference_model, conference_history_model
from src.models.backend.conference_model import CallStatusEnum
from src.models.chime import meetings_model
from src.routes.base import Services
from src.utils import json_util


# ---- #
# CALL #
# ---- #

@pytest.fixture(scope="module")
def make_a_call(
        logger,
        user_test,
):
    def _handler(
            conference_data: dict | list,
            external_meeting_id: str = None,
            *,
            owner_sv: Services = user_test,
            members: list = None,  # list of members' email
            duration: int = 5,  # seconds
            delete_meeting=True
    ) -> dict:
        conference_data = json_util.convert_data_to_list(conference_data)
        channel_id = conference_data[0]["channel_id"]
        channel_uid = conference_data[0]["uid"]
        attendees = (
            ([owner_sv.email] + members)
            if members
            else [mem["email"] for mem in conference_data[0]["participants"]]
        )
        meeting_info = dict(
            organizer=owner_sv.email,
            channel_id=channel_id,
            external_meeting_id=external_meeting_id,
        )
        # Create meeting
        logger.info("- [Organizer] Create meeting on Chime")
        payload_meeting = dict(
            data=meetings_model.full_params(
                **meeting_info,
                attendees=attendees,
                non_attendees=[],
                channel_uid=channel_uid,
            )
        )
        meeting_data = owner_sv.meetings.post(payload_meeting, step=PREREQUISITE)["data"]
        meeting_id = meeting_data["Meeting"]["MeetingId"]

        # Send invite
        logger.info("- [Organizer] Send invite")
        call_type = random.choice([1, 2])
        payload_send_invite = dict(
            data=conference_model.invite_send_full_params(
                owner_sv.email,
                members,
                1,
                channel_id,
                meeting_id=meeting_id,
                meeting_url=meeting_data["Meeting"]["MediaPlacement"]["SignalingUrl"],
                call_type=call_type,
                external_meeting_id=external_meeting_id,
            )
        )
        send_invite_data = owner_sv.conference.post_send_invite_realtime(
            payload=payload_send_invite, step=PREREQUISITE
        )["data"]

        # Create conference history
        logger.info("- [Organizer] Create history for himself")
        current_time_1 = round(time.time(), ndigits=3)

        payload_his = conference_history_model.full_params(
            meeting_id=meeting_id,
            **meeting_info,
            attendees=list(dict(email=_email) for _email in attendees),
            type=call_type,
            status=CallStatusEnum.Outgoing.not_answer,
            start_time=current_time_1,
            action_time=current_time_1,
            end_time=current_time_1,
        )
        history_data = owner_sv.conference_history.create(
            dict(data=[payload_his]), step=PREREQUISITE
        )["data"]

        if delete_meeting:
            time.sleep(duration)
            owner_sv.meetings.delete(meeting_id, step=CLEAN)

        return dict(
            meeting=meeting_data,
            send_invite=send_invite_data,
            history=history_data,
            payload_invite=payload_send_invite,
            payload_his=payload_his
        )

    return _handler
