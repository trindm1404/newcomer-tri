import random
import time

from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

REALTIME_TIMEOUT = 2
api_name = "api_last_modified"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.last_modified,
    ))


def required(api_name="", **kwargs):
    payload = dict(
        api_name=api_name or random.choice(ProjectInfo.data.api_name),
        updated_date=round(
            time.time() + random_util.random_float_min_max(-3, 3, ndigits_=3),
            ndigits=3
        )
    ) | kwargs
    return payload
