import random
import time
import uuid

from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util

api_name = "call_history"


def endpoint():
    return DotDict(
        dict(
            url=ProjectInfo.data.url.call_history,
            url_delete=ProjectInfo.data.url.call_history_delete,
            last_modified=ProjectInfo.data.last_modified.call_history,
        )
    )


def required(**kwargs):
    payload = dict(
        is_owner=1,
        organizer=f"{ProjectInfo.data.username}{ProjectInfo.data.domain}",
        invitee=f"{ProjectInfo.data.username_conf}{ProjectInfo.data.domain}",
        attendees=[
            dict(
                email=f"{ProjectInfo.data.username}{ProjectInfo.data.domain}",
            ),
            dict(
                email=f"{ProjectInfo.data.username_conf}{ProjectInfo.data.domain}",
            )
        ],
        room_url=f"https://www.floware.com/meeting{random_util.random_int_by_len(10)}",
        room_id=str(uuid.uuid1()),
        call_start_time=round(time.time(), ndigits=3),
        call_end_time=round(time.time(), ndigits=3),
        call_status=random.choice((1, 2, 3, 4)),
        call_type=random.choice((1, 2)),
    ) | kwargs
    return payload
