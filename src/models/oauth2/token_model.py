from src.models.oauth2 import signup_model
from src.obj.project_data import ProjectInfo
from src.utils import DotDict

api_name = "token"


def endpoint():
    return DotDict(
        dict(
            url=ProjectInfo.data.url.token,
            url_token3s=ProjectInfo.data.url.oauth2_token3s + "/token"
        )
    )


def required(username, password, grant_type="", **kwargs):
    payload = signup_model.required(
        username=username,
        password=password,
        grant_type=grant_type,
        **kwargs
    )
    return payload


def full_params(**kwargs):
    payload = dict(
        ip="216.58.220.196"
    )
    return payload | required(**kwargs)
