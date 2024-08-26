import time
import uuid

from src.obj import project_data
from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

api_name = "collection_comments"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.collection_comments,
        url_delete=ProjectInfo.data.url.collection_comments_delete,
        last_modified=ProjectInfo.data.last_modified.collection_comments,
        url_mentions=ProjectInfo.data.url.collection_comments_mentions
    ))


def required(collection_id=None, object_uid="", object_type="", **kwargs):
    payload = dict(
        collection_id=collection_id or random_util.random_int_by_len(15),
        object_type=object_type or ObjectsModel.random_share_object_type(),
        object_uid=object_uid or str(uuid.uuid4()),
    ) | kwargs

    return payload


def full_params(**kwargs):
    object_type_val = kwargs.pop("object_type", None) or ObjectsModel.random_share_object_type()
    obj_name = ObjectsModel.get_object_key_by_value(object_type_val).capitalize()
    payload = dict(
        action_time=round(time.time(), ndigits=3),
        comment=kwargs.pop("comment", None) or f"Comment for this {obj_name}: {random_util.random_sentence()}",
        parent_id=0
    )

    mentions = kwargs.pop("mentions", [])
    if mentions:
        for item in mentions:
            mention_text = item.get("mention_text", f'@{item["email"]}')
            payload["comment"] += f' {mention_text}' if mention_text not in payload["comment"] else ""
        payload["mentions"] = mentions

    return payload | required(object_type=object_type_val, **kwargs)


def param_mentions(emails=None, **kwargs):
    emails = emails or f"{project_data.username_share}{project_data.domain}"
    emails = [emails] if not isinstance(emails, list) else emails

    comment = "Comment mentions user:"
    mentions = []
    for item in emails:
        if isinstance(item, dict):
            mention_text = item.get("mention_text", f'@{item["email"]}')
            comment += f' {mention_text}'
            mentions.append(
                dict(
                    email=item["email"],
                    mention_text=mention_text
                )
            )
        elif isinstance(item, (list, tuple)):
            mention_text = item[1]
            comment += f' {mention_text}'
            mentions.append(
                dict(
                    email=item[0],
                    mention_text=mention_text
                )
            )
        else:
            comment += f" @{item}"
            mentions.append(
                dict(
                    email=item,
                )
            )

    return dict(
        comment=kwargs.get("comment", comment),
        mentions=kwargs.get("mentions", mentions)
    )
