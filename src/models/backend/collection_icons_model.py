from src.obj.project_data import ProjectInfo
from src.utils import DotDict

api_name = "collection_icons"


def endpoint():
    return DotDict(
        dict(
            url=ProjectInfo.data.url.collection_icons,
            last_modified=ProjectInfo.data.last_modified.collection_icons,
        )
    )
