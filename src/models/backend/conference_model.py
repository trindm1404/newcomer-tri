import random
import uuid
from dataclasses import dataclass

from src.models.dataclass_model import DataClassModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, datetime_util, random_util

api_name = "conference"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.conference,
        url_delete=ProjectInfo.data.url.conference_delete,
        url_send_invite=ProjectInfo.data.url.conference_send_invite,
        url_reply_invite=ProjectInfo.data.url.conference_reply_invite,
        url_valid_token=ProjectInfo.data.url.conference_valid_token,
        url_check_channel=ProjectInfo.data.url.conference_check_channel,
        url_move_channel=ProjectInfo.data.url.conference_move,
        last_modified=ProjectInfo.data.last_modified.conference,
        # real-time
        url_send_invite_realtime=ProjectInfo.data.url.conference_send_invite_realtime,
        url_reply_invite_realtime=ProjectInfo.data.url.conference_reply_invite_realtime,
        # landline and mobile phones
        url_call_phone=ProjectInfo.data.url.conference_call_phone,
        url_attendees_remove=ProjectInfo.data.url.conference_attendees_remove,
        # schedule call
        url_schedule_call=ProjectInfo.data.url.conference_schedule_call,
        # conference badges
        url_badges=ProjectInfo.data.url.conference_badges,
        url_last_used=ProjectInfo.data.url.conference_last_used,
        url_last_seen=ProjectInfo.data.url.conference_last_seen,
    ))


@dataclass
class ConfActions(DataClassModel):
    call: str = "call"
    chat: str = "chat"


@dataclass
class CallStatusEnum(DataClassModel):
    @dataclass
    class Outgoing(DataClassModel):
        successful: int = 10
        left: int = 10
        busy: int = 11
        declined: int = 12
        not_answer: int = 13
        canceled: int = 14

    @dataclass
    class Incoming(DataClassModel):
        successful: int = 20
        left: int = 21
        busy: int = 22
        declined: int = 23
        not_answer: int = 24
        canceled: int = 25  # if the caller cancel the call when ringing


@dataclass
class InviteStatusEnum(DataClassModel):
    send_invite: int = 1
    cancel_invite: int = 2


@dataclass
class FilterTypeEnum(DataClassModel):
    channel_name: int = 1
    participant: int = 2
    all: int = 3
    missed_status: int = 4
    vip: int = 5
    no_collection: int = 6


@dataclass
class ConfStatusEnum(DataClassModel):
    not_added: int = "not_added"  # when not yet adding the participant
    added: int = "add"  # when added the participant
    revoked: int = "revoked"  # in case revoke the participant
    leave: int = "leave"  # in case the participant leave (delete) the channel

    def out_conf(self):
        return [
            self.revoked,
            self.leave,
        ]


def required(title=None, share_title=None, **kwargs):
    payload = dict(
        title=title if title is not None else f"[FUNC] Conference {random_util.random_fake_username()}",
        share_title=(
            share_title if share_title is not None
            else f"{ProjectInfo.data.username}, {ProjectInfo.data.username_conf}"
        )
    ) | kwargs
    return payload


def full_params(**kwargs):
    payload = dict(
        description=f"description_{random_util.random_sentence()}",
        room_url=f"wss://signal.app.chime.aws/{random_util.random_str_by_len(10)}",
        vip=random.choice((0, 1)),
        enable_chat_history=random.choice((0, 1))
    )
    return payload | required(**kwargs)


# # # # # Send and Reply invite payload # # # # #
def invite(organizer=None, invitee=None, **kwargs):
    if invitee is not None:
        invitee = [invitee] if not isinstance(invitee, list) else invitee
        invitee = [dict(email=inv) for inv in invitee]
    else:
        invitee = [dict(email=f"{ProjectInfo.data.username_conf}{ProjectInfo.data.domain}")]

    meeting_id = str(uuid.uuid1())
    payload = dict(
        organizer=organizer or f"{ProjectInfo.data.user}",
        invitee=invitee,
        meeting_id=meeting_id,
        meeting_url=f"https://web.floware.com/meeting?{meeting_id}",
        call_type=random.choice((1, 2)),
    ) | kwargs

    return payload


def invite_send_required_params(organizer=None, invitee=None, invite_status=None, **kwargs):
    payload = dict(
        invite_status=invite_status or 1
    ) | kwargs
    return invite(organizer, invitee) | payload


def invite_reply_required_params(organizer=None, invitee=None, reply_status=None, **kwargs):
    payload = dict(
        reply_status=reply_status or CallStatusEnum.Incoming.successful,
    ) | kwargs
    return invite(organizer, invitee) | payload


def invite_send_full_params(organizer=None, invitee=None, invite_status=None, channel_id=None, **kwargs):
    payload = dict(
        channel_id=channel_id or random_util.random_int_by_len(5),
        external_meeting_id=str(uuid.uuid1()),
    ) | kwargs
    return invite_send_required_params(organizer, invitee, invite_status) | payload


def invite_reply_full_params(organizer=None, invitee=None, reply_status=None, channel_id=None, **kwargs):
    payload = dict(
        channel_id=channel_id or random_util.random_int_by_len(5),
    ) | kwargs
    return invite_reply_required_params(organizer, invitee, reply_status) | payload


# # # # # CHECK CHANNEL # # # # #

def check_channel_required_params(participants=None, emails=None, **kwargs):
    if participants:
        payload = dict(participants=participants)

    else:
        emails = emails or ProjectInfo.data.user
        emails = emails if isinstance(emails, list) else [emails]
        payload = dict(participants=[dict(email=email) for email in emails])

    return payload | kwargs


# # # # # MOVE CHANNEL # # # # #
def move_channel_required_params(collection_id=None, channel_uid=None, **kwargs):
    payload = dict(collection_id=collection_id, channel_uid=channel_uid or str(uuid.uuid1())) | kwargs
    return payload


# # # # # LANDLINE AND MOBILE PHONES # # # # #
def call_phone_required_params(meeting_id=None, phone_number=None, **kwargs):
    return dict(
        meeting_id=meeting_id or str(uuid.uuid4()),
        phone_number=phone_number or "+84798536635",
    ) | kwargs


def attendees_remove_required_params(meeting_id=None, attendee_id=None, **kwargs):
    return dict(
        meeting_id=meeting_id or str(uuid.uuid4()),
        attendee_id=attendee_id or str(uuid.uuid4()),
    ) | kwargs


# # # # # SCHEDULED CALL # # # # #
def schedule_call_required_params(page_size=None, channel_id=None, **kwargs):
    return dict(
        page_size=page_size if page_size is not None else 100,
        channel_id=channel_id or random_util.random_int_by_len(15),
    ) | kwargs


def schedule_call_full_params(page_size=None, channel_id=None, **kwargs):
    return dict(
        page_no=1,
        sort="+start_time",
        after_time=0,
        before_time=datetime_util.timestamp(),
        external_meeting_id=[str(uuid.uuid1())],
    ) | schedule_call_required_params(page_size, channel_id, **kwargs)


def get_last_used_full_params(channel_ids=None, **kwargs):
    if isinstance(channel_ids, list):
        channel_ids = ",".join([str(item) for item in channel_ids])

    params = dict(channel_ids=channel_ids)

    return params | kwargs


# # # # # LAST SEEN CALL # # # # #
def last_seen_required_params(channel_id=None, **kwargs):
    return dict(
        channel_id=channel_id or random_util.random_int_by_len(15),
    ) | kwargs
