from src.obj.project_data import ProjectInfo
from src.utils import DotDict


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url_admin.permissions,
    ))
