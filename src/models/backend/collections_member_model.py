from src.obj.project_data import ProjectInfo
from src.utils import DotDict

api_name = "collections_member"


def endpoint():
    return DotDict(
        dict(
            url=ProjectInfo.data.url.collections_member,
            url_leave_share=ProjectInfo.data.url.collections_member_leave_share,
            last_modified=ProjectInfo.data.last_modified.collections_member
        )
    )
