from src.obj.project_data import ProjectInfo
from src.utils import DotDict

api_name = "channel"


def endpoint():
    return DotDict(dict(
        url_status=ProjectInfo.data.url.channel_status,
    ))
