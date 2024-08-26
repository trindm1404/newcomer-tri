from src.obj.project_data import ProjectInfo
from src.utils import DotDict

api_name = "contact"


def endpoint():
    return DotDict(
        dict(
            url=ProjectInfo.data.url.contact_info,
        )
    )


def required(email="", **kwargs):
    payload = (
            dict(
                email=email or ProjectInfo.data.user,
            ) | kwargs
    )
    return payload
