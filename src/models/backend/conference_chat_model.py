import os
import uuid

from src.obj.project_data import ProjectInfo, ProjectData
from src.utils import DotDict, random_util

api_name = "conference_chat"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.conference_chat,
        url_messages=ProjectInfo.data.url.conference_chat_messages,
        url_messages_delete=ProjectInfo.data.url.conference_chat_messages_delete,
        url_delete=ProjectInfo.data.url.conference_chat_delete,
        url_upload=ProjectInfo.data.url.conference_chat_upload,
        url_download=ProjectInfo.data.url.conference_chat_download,
        last_modified=ProjectInfo.data.last_modified.conference_chat
    ))


def required(channel_id=None, message_type=0, message_uid="", message_text="", **kwargs):
    payload = dict(
        channel_id=channel_id or random_util.random_int_by_len(5),
        message_type=message_type,
        message_uid=message_uid or str(uuid.uuid1()),
        message_text=message_text or random_util.random_sentence()
    ) | kwargs

    return payload


def required_put(item_id=None, message_text=None, **kwargs):
    payload = dict(
        id=item_id or random_util.random_int_by_len(15),
        message_text=message_text or random_util.random_sentence(),
    ) | kwargs

    return payload


def required_file_upload(file=None, **kwargs):
    file_path = file
    file = os.path.basename(file_path) if file_path else None
    payload = dict(
        message_uid=str(uuid.uuid1()),
        file=None,
    ) | kwargs
    if file:
        file_io = open(file_path, "rb")
        payload["file"] = [("file", (file, file_io, f"{file}"))]
        ProjectData.pre_data.opened_files.append(file_io)

    return payload


def _required_messages(
        internal_channel_id: int = None,
        internal_channel_type: int = None,
        internal_message_uid: str = None,
        **kwargs
):
    """
    Common required parameters for /conference-chat/messages requests
    """
    channel_id: int = internal_channel_id if internal_channel_id is not None else random_util.random_int_by_len(15)
    channel_type: int = internal_channel_type if internal_channel_type is not None else 1
    message_uid: str = internal_message_uid or str(uuid.uuid4())

    payload = dict(
        internal_channel_id=channel_id,
        internal_channel_type=channel_type,
        internal_message_uid=message_uid
    ) | kwargs

    return payload


def required_get_messages(
        internal_channel_id: int = None,
        internal_channel_type: int = None,
        **kwargs
):
    """
    Required parameters for POST /conference-chat/messages/delete

    :param internal_channel_id: The internal channel ID (either conference ID or shared collection ID).
    :param internal_channel_type: The internal channel type.
     Choices: 0 (shared collection); 1 (conference). Defaults to 1.
    """
    payload = _required_messages(
        internal_channel_id,
        internal_channel_type,
        **kwargs
    )
    payload.pop("internal_message_uid", None)

    return payload


def required_put_messages(
        internal_channel_id: int = None,
        internal_channel_type: int = None,
        internal_message_uid: str = None,
        msg: str = None,
        **kwargs
):
    """
    Required parameters for PUT /conference-chat/messages

    :param internal_channel_id: The internal channel ID (either conference ID or shared collection ID).
    :param internal_channel_type: The internal channel type.
     Choices: 0 (shared collection); 1 (conference). Defaults to 1.
    :param internal_message_uid: Message UID supposed to be edited.
    :param msg: New message content.
    """
    msg_content: str = msg if msg is not None else random_util.random_sentence()
    payload = dict(msg=msg_content) | _required_messages(
        internal_channel_id,
        internal_channel_type,
        internal_message_uid,
        **kwargs
    )

    return payload


def required_post_messages_delete(
        internal_channel_id: int = None,
        internal_channel_type: int = None,
        internal_message_uid: str = None,
        **kwargs
):
    """
    Required parameters for POST /conference-chat/messages/delete

    :param internal_channel_id: The internal channel ID (either conference ID or shared collection ID).
    :param internal_channel_type: The internal channel type.
     Choices: 0 (shared collection); 1 (conference). Defaults to 1.
    :param internal_message_uid: Message UID supposed to be deleted.
    """
    payload = _required_messages(
        internal_channel_id,
        internal_channel_type,
        internal_message_uid,
        **kwargs
    )

    return payload
