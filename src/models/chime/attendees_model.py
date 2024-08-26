from src.models.backend.third_party_account_model import ThirdAccountOpts
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util

api_name = "attendees"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.attendees,
    ))


def required(attendees=None, meeting_id="", **kwargs):
    payload = dict(
        Attendees=(
            attendees if attendees is not None
            else [f"{ProjectInfo.data.member_prefix}1{ProjectInfo.data.domain}"]
        ),
        MeetingId=meeting_id
    ) | kwargs
    return payload


def full_params(*, non_attendees=None, **kwargs):
    domain = ThirdAccountOpts.Domain().random_value()
    payload = dict(
        NonAttendees=non_attendees if non_attendees is not None else [
            f"{ProjectInfo.data.user_prefix}{random_util.random_fake_username()}{domain}"
        ],
    )
    return payload | required(**kwargs)
