import random

from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict

api_name = "histories"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.histories,
        url_delete=ProjectInfo.data.url.histories_delete,
        last_modified=ProjectInfo.data.last_modified.histories
    ))


def required(
        action=None,
        source_object_type=None,
        destination_object_type=None,
        source_object_uid=None,
        destination_object_uid=None,
        *,
        source_object_href="",
        destination_object_href="",
        **kwargs
):
    if not source_object_type and destination_object_type:
        _destination_object_type = destination_object_type
        source_object_list = source_object_type_list_by_destination()[_destination_object_type]
        _source_object_type = random.choice(source_object_list)
    else:
        _source_object_type = source_object_type or random.choice(ObjectsModel.histories().source.list_val)

        destination_object_list = destination_object_type_list_by_source()[_source_object_type]
        _destination_object_type = (
            destination_object_type if destination_object_type is not None
            else random.choice(destination_object_list)
        )

    _source_object = dict(
        source_object_type=_source_object_type,
        source_object_uid=(
                source_object_uid
                or ObjectsModel.random_objects_data(_source_object_type)["object_uid"]
        ),
        source_object_href=(
                source_object_href
                or ObjectsModel.random_objects_data(_source_object_type).get("object_href", "")
        )
    )

    _destination_object = dict(
        destination_object_type=_destination_object_type,
        destination_object_uid=(
                destination_object_uid
                or ObjectsModel.random_objects_data(_destination_object_type)["object_uid"]
        ),
        destination_object_href=(
                destination_object_href
                or ObjectsModel.random_objects_data(_destination_object_type).get("object_href", "")
        )
    )

    actions = (
            action_list_by_type().get(_source_object_type, None)
            or action_list_by_type().get(_destination_object_type, None)
            or list(action_list().values())
    )

    return dict(
        **_source_object,
        **_destination_object,
        action=action or random.choice(actions)
    ) | kwargs


def full_params(
        action=None,
        source_object_type=None,
        destination_object_type=None,
        source_object_uid=None,
        destination_object_uid=None,
        *,
        source_object_href="",
        destination_object_href="",
        **kwargs
):
    payload = dict(
        source_account_id=0,
        destination_account_id=0,
        action_data="",
        path=random.choice(ProjectInfo.data.mail_boxes),
        is_trashed=random.choice((0, 1))
    ) | required(
        action,
        source_object_type,
        destination_object_type,
        source_object_uid,
        destination_object_uid,
        source_object_href=source_object_href,
        destination_object_href=destination_object_href,
        **kwargs
    )

    return payload


def action_list():
    return {
        "Skype chat": 4,
        "Skype call": 5,
        "Email sent": 6,
        "Email received": 7,
        "Meeting invitee": 8,
        "Phone call": 9,
        "SMS": 10,
    }


def action_list_by_type():
    return {
        "VCARD": (4, 5, 9, 10),
        "RECEIVER": (6, 7, 8),
        "SENDER": (6, 7, 8),
        "INVITEE": (6, 7, 8),
        "": (4, 5, 9, 10),
    }


def source_object_type_list_by_destination():
    return {
        "EMAIL": ObjectsModel.histories().source.list_val,
        "VEVENT": ObjectsModel.histories().source.list_val,
        "GMAIL": [item for item in ObjectsModel.histories().source.list_val if item != "INVITEE"],
        "EMAIL365": [item for item in ObjectsModel.histories().source.list_val if item != "INVITEE"],
    }


def destination_object_type_list_by_source():
    return {
        "VCARD": ObjectsModel.histories().destination.list_val,
        "RECEIVER": [item for item in ObjectsModel.histories().destination.list_val if item != ""],
        "SENDER": [item for item in ObjectsModel.histories().destination.list_val if item != ""],
        "INVITEE": ObjectsModel.custom(["EMAIL", "EVENT"]).list_val,
    }
