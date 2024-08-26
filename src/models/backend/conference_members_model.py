import random

from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util

api_name = "conference_members"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.conference_members,
        url_remove=ProjectInfo.data.url.conference_members_remove,
        last_modified=ProjectInfo.data.last_modified.conference_members
    ))


def required(channel_id=None, email=None, phone_number=None, **kwargs):
    payload = (
            dict(
                channel_id=channel_id or random_util.random_int_by_len(5),
                email=email if email is not None else random_util.generate_user_email()[0],
            )
            | kwargs
    )

    if phone_number:
        payload.update(phone_number=random_util.generate_phone_number() if phone_number is True else phone_number)
        payload.pop("email")

    return payload


def full_params(**kwargs):
    payload = dict(
        is_creator=random.choice(list(member_types().values())),
    )
    return payload | required(**kwargs)


def full_params_put(item_id, is_creator=None):
    valid_is_creator = [member_types()["normal"], member_types()["creator"]]
    payload = dict(
        is_creator=is_creator or random.choice(valid_is_creator),
        id=item_id
    )
    return payload


def member_types():
    return dict(
        normal=0,
        creator=1,
        temp=2
    )
