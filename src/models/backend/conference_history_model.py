import random
import time
import uuid

from src.models.backend.conference_model import CallStatusEnum
from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

api_name = "conference_history"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.conference_history,
        url_delete=ProjectInfo.data.url.conference_history_delete,
        url_reply=ProjectInfo.data.url.conference_history_reply,
        last_modified=ProjectInfo.data.last_modified.conference_history
    ))


def required(organizer="", channel_id="", **kwargs):
    status_values = CallStatusEnum.Outgoing().list_value() + CallStatusEnum.Incoming().list_value()

    current_time = round(time.time(), ndigits=3)
    payload = dict(
        organizer=organizer or f"{ProjectInfo.data.user}",
        channel_id=channel_id or random_util.random_int_by_len(5),
        start_time=current_time,
        type=random.choice((1, 2)),  # 1 = video, 2 = audio
        status=random.choice(status_values),
        meeting_id=str(uuid.uuid1()),
    ) | kwargs

    return payload


def full_params(organizer="", channel_id="", **kwargs):
    current_time = round(time.time(), ndigits=3)
    payload = dict(
        attendees=[
            dict(email=f"{ProjectInfo.data.username_conf}{ProjectInfo.data.domain}")
        ],
        end_time=current_time + 60,
        action_time=current_time + 60,
        external_meeting_id=str(random_util.random_int_by_len(5))
    )
    return payload | required(organizer, channel_id, **kwargs)


def required_put(item_id=None, status=None, **kwargs):
    status_values = CallStatusEnum.Outgoing().list_value() + CallStatusEnum.Incoming().list_value()
    payload = dict(
        id=item_id,
        status=status or random.choice(status_values),
    ) | kwargs

    return payload


def full_params_put(item_id=None, status=None, **kwargs):
    current_time = round(time.time(), ndigits=3)
    payload = dict(
        start_time=current_time,
        end_time=current_time + 60,
        action_time=current_time + 60,
    )
    return payload | required_put(item_id, status, **kwargs)


def reply_required(channel_id=None, status=None, **kwargs):
    payload = dict(
        channel_id=channel_id or random_util.random_int_by_len(6),
        status=status or CallStatusEnum.Incoming().random_value(),
        action_time=round(time.time(), ndigits=3),
        type=random.choice([1, 2]),
        meeting_id=str(uuid.uuid4())
    )

    return payload | kwargs


def reply_full_params(channel_id=None, status="", **kwargs):
    payload = dict(
        caller_email=f"{ProjectInfo.data.user}",
        external_meeting_id=str(random_util.random_int_by_len(5))
    )

    return payload | reply_required(channel_id, status, **kwargs)
