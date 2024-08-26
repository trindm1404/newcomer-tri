from src.obj.project_data import ProjectInfo
from src.utils import DotDict, datetime_util, random_util

api_name = "url_members"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.url_members,
        url_delete=ProjectInfo.data.url.url_members_delete,
        last_modified=ProjectInfo.data.last_modified.url_members
    ))


def required(collection_id, url=None, **kwargs):
    payload = (
        dict(
            collection_id=collection_id,
            url=url or f"https://www.{random_util.random_fake_username()}.com/",
        )
        | kwargs
    )
    return payload


def full_params(collection_id, url=None, **kwargs):
    payload = dict(
        title=f"[FUNC] Url member {random_util.random_fake_username()}",
        recent_date=datetime_util.timestamp(3),
        is_trashed=0,
    ) | required(collection_id, url, **kwargs)
    return payload
