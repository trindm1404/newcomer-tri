import time
import uuid

from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util, encrypt_util

api_name = "contact_avatar"


def endpoint():
    return DotDict(
        dict(
            url=ProjectInfo.data.url.contact_avatar,
        )
    )


def required(m=None, u=None, ad=None, **kwargs):
    payload = dict(
        m=m or encrypt_util.hash_md5(ProjectInfo.data.user),
        u=u or f"{str(uuid.uuid1())}.vcf",
        ad=ad or random_util.random_int_by_len(5)
    ) | kwargs

    return payload


def full_params(m=None, u=None, ad=None, tm=None, **kwargs):
    current_time = round(time.time(), ndigits=4)
    payload = dict(
        tm=tm or current_time
    )

    return payload | required(m, u, ad, **kwargs)
