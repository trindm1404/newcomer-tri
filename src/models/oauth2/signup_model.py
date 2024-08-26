from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util, encrypt_util

api_name = "signup"


def endpoint():
    return DotDict(
        dict(
            url=ProjectInfo.data.url.signup,
        )
    )


def required(username="", password="", grant_type="", **kwargs):
    payload = dict(
        username=username or (ProjectInfo.data.signup_prefix + random_util.random_fake_username() + ProjectInfo.data.domain),
        password=encrypt_util.encrypt_rsa_base64(password or ProjectInfo.data.password, ProjectInfo.data.public_key),
        grant_type=grant_type or "password"
    ) | kwargs

    return payload


def full_params(**kwargs):
    payload = dict(
        timezone="Asia/Ho_Chi_Minh",
        ip="192.168.0.1",
        internal_group=random_util.random_int_min_max(1, 6)
    )
    return payload | required(**kwargs)
