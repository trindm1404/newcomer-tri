import random
import time
import uuid

from src.models.backend.third_party_account_model import ThirdAccountOpts
from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util

api_name = "metadata_emails"


def endpoint():
    return DotDict(
        dict(
            url=ProjectInfo.data.url.metadata_emails,
            url_delete=ProjectInfo.data.url.metadata_emails_delete,
            last_modified=ProjectInfo.data.last_modified.metadata_emails,
        )
    )


def required(object_uid=None, object_type=None, **kwargs):
    object_type = object_type or ObjectsModel.pick_random_object_type(ObjectsModel.metadata_emails())
    object_uid = object_uid or ObjectsModel.random_objects_data(object_type=object_type)["object_uid"]
    email_domain = kwargs.pop('domain', get_domain_by_obj_type(object_type))
    emails = [ProjectInfo.data.user, random_util.random_fake_username() + email_domain]
    user = random_util.random_int_min_max(0, 1)
    payload = {
                  'object_uid': object_uid,
                  'object_type': object_type,
                  'from': [{'email': emails[user]}],
                  'to': [{'email': emails[user - 1]}],
                  'snippet': random_util.random_sentence()
              } | kwargs
    return payload


def full_params(object_uid=None, object_type=None, **kwargs):
    object_type = object_type or ObjectsModel.pick_random_object_type(ObjectsModel.metadata_emails())
    current_time = round(time.time(), ndigits=3)
    payload = dict(
        cc=[{
            'email': random_util.random_fake_username() + random.choice(
                [ProjectInfo.data.domain, ThirdAccountOpts().Domain().random_value()])
        }],
        bcc=[{
            'email': random_util.random_fake_username() + random.choice(
                [ProjectInfo.data.domain, ThirdAccountOpts().Domain().random_value()])
        }],
        account_id=0,
        subject=random_util.random_title(),
        message_id=str(uuid.uuid1()),
        sent_date=current_time - 5,
        received_date=current_time,
        ref=str(uuid.uuid1())
    )
    return payload | required(object_uid=object_uid, object_type=object_type, **kwargs)


def put_full_params(**kwargs):
    current_time = round(time.time(), ndigits=3)
    payload = dict(
        id=random_util.random_int_by_len(15),
        cc=[{
            'email': random_util.random_fake_username() + random.choice(
                [ProjectInfo.data.domain, ThirdAccountOpts().Domain().random_value()])
        }],
        bcc=[{
            'email': random_util.random_fake_username() + random.choice(
                [ProjectInfo.data.domain, ThirdAccountOpts().Domain().random_value()])
        }],
        subject=random_util.random_title(),
        received_date=current_time,
    ) | {
        'to': [{
            'email': random_util.random_fake_username() + random.choice(
                [ProjectInfo.data.domain, ThirdAccountOpts().Domain().random_value()])
        }],
        'snippet': random_util.random_sentence()
    }

    return payload | kwargs


def get_domain_by_obj_type(object_type):
    match object_type:
        case ObjectsModel.GMAIL:
            return ThirdAccountOpts.Domain().google
        case ObjectsModel.EMAIL365:
            return ThirdAccountOpts.Domain().ms365
        case _:
            return random.choice([ProjectInfo.data.domain, ThirdAccountOpts.Domain().random_value()])
