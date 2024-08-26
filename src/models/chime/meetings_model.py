import uuid

from src.models.backend.third_party_account_model import ThirdAccountOpts
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util

api_name = "meetings"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.meetings,
    ))


def required(organizer="", attendees=None, external_meeting_id="", **kwargs):
    payload = dict(
        Organizer=organizer or ProjectInfo.data.user,
        Attendees=(
            attendees if attendees is not None
            else [ProjectInfo.data.user]
        ),
        ExternalMeetingId=external_meeting_id or str(uuid.uuid4()),
    ) | kwargs
    return payload


def full_params(*, non_attendees=None, channel_id=None, channel_title=None, **kwargs):
    domain = ThirdAccountOpts.Domain().random_value()
    payload = dict(
        NonAttendees=non_attendees if non_attendees is not None else [
            f"{ProjectInfo.data.user_prefix}{random_util.random_fake_username()}{domain}"
        ],
        ChannelId=channel_id if channel_id is not None else random_util.random_int_by_len(15),
        ChannleTitle=channel_title if channel_title is not None else random_util.random_title(),
    )
    return payload | required(**kwargs)
