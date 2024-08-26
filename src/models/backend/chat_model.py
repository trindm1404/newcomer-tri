import os
import random
import uuid

from src.models.backend.real_time_model import ChannelType, channel_type_value
from src.models.dataclass_model import DataClassModel
from src.obj.project_data import ProjectInfo, ProjectData
from src.utils import DotDict, file_util, random_util

api_name = "chat"


def endpoint():
    return DotDict(
        dict(
            url_attachments=ProjectInfo.data.url.chat_attachments,
            url_delete=ProjectInfo.data.url.chat_delete,
            url_last_seen=ProjectInfo.data.url.chat_last_seen,
            url_messages=ProjectInfo.data.url.chat_messages,
            url_upload=ProjectInfo.data.url.chat_upload,
            url_download=ProjectInfo.data.url.chat_download,
        )
    )


class MetadataTypeEnum(DataClassModel):
    text: str = "text"
    mentions: str = "mentions"
    attachments: str = "attachments"


class ActionEnum(DataClassModel):
    chat: str = "chat"
    reply: str = "reply"
    quote: str = "quote"
    forward: str = "forward"


def required_params_get_messages(
    channel_id: int = None,
    channel_type: int | str = channel_type_value[ChannelType.conference],
    page_size: int = None,
    **kwargs,
) -> dict:
    """
    Build required params for GET /chat/messages requests
    :param channel_id: Chat channel ID.
    :param channel_type: Chat channel type. Choices: 0 (shared collection), 1 (conference). Defaults to 1.
    :param page_size: Page limits to query data.
    """
    channel_type = (
        channel_type
        if isinstance(channel_type, int)
        else channel_type_value[channel_type]
    )
    payload = (
        dict(
            channel_id=(
                channel_id
                if channel_id is not None
                else random_util.random_int_by_len(15)
            ),
            channel_type=channel_type,
            page_size=page_size if page_size is not None else 100,
        )
        | kwargs
    )
    return payload


def full_params_get_messages(
    channel_id: int = None,
    channel_type: int | str = channel_type_value[ChannelType.conference],
    page_size: int = 50,
    page_no: int = 1,
    **kwargs,
) -> dict:
    return (
        required_params_get_messages(
            channel_id=channel_id,
            channel_type=channel_type,
            page_size=page_size,
            page_no=page_no,
        )
        | kwargs
    )


def required_params_post_messages(
    channel_id: int = None,
    channel_type: int | str = channel_type_value[ChannelType.conference],
    **kwargs,
) -> dict:
    channel_type = (
        channel_type
        if isinstance(channel_type, int)
        else channel_type_value[channel_type]
    )
    payload = (
        dict(
            channel_id=(
                channel_id
                if channel_id is not None
                else random_util.random_int_by_len(15)
            ),
            channel_type=channel_type,
        )
        | kwargs
    )
    return payload


def full_params_post_messages(
    channel_id: int = None,
    channel_type: int | str = channel_type_value[ChannelType.conference],
    message_text: str = None,
    metadata: dict = None,
    **kwargs,
) -> dict:
    return (
        required_params_post_messages(
            channel_id=channel_id,
            channel_type=channel_type,
            message_text=message_text or random_util.random_sentence(),
            metadata=metadata or dict(),
        )
        | kwargs
    )


def required_params_get_attachments(
    channel_id: int = None,
    channel_type: int | str = channel_type_value[ChannelType.conference],
    page_size: int = None,
    **kwargs,
) -> dict:
    """
    Build required params for GET /chat/attachments requests
    :param channel_id: Chat channel ID.
    :param channel_type: Chat channel type. Choices: 0 (shared collection), 1 (conference). Defaults to 1.
    :param page_size: Page limits to query data.
    """
    channel_type = (
        channel_type
        if isinstance(channel_type, int)
        else channel_type_value[channel_type]
    )
    payload = (
        dict(
            channel_id=(
                channel_id
                if channel_id is not None
                else random_util.random_int_by_len(15)
            ),
            channel_type=channel_type,
            page_size=page_size if page_size is not None else 100,
        )
        | kwargs
    )
    return payload


def full_params_get_attachments(
    channel_id: int = None,
    channel_type: int | str = channel_type_value[ChannelType.conference],
    page_size: int = 50,
    page_no: int = 1,
    **kwargs,
) -> dict:
    """
    Build full params for GET /chat/attachments requests
    :param channel_id: Chat channel ID.
    :param channel_type: Chat channel type. Choices: 0 (shared collection), 1 (conference). Defaults to 1.
    :param page_size: Page data limits to query.
    :param page_no: Page number to get data.
    """
    return (
        required_params_get_messages(
            channel_id=channel_id,
            channel_type=channel_type,
            page_size=page_size,
            page_no=page_no,
        )
        | kwargs
    )


def required_params_post_delete(
    channel_id: int = None,
    channel_type: int | str = channel_type_value[ChannelType.conference],
    message_uid: str = None,
    **kwargs,
) -> dict:
    channel_type = (
        channel_type
        if isinstance(channel_type, int)
        else channel_type_value[channel_type]
    )
    payload = (
        dict(
            channel_id=(
                channel_id
                if channel_id is not None
                else random_util.random_int_by_len(15)
            ),
            channel_type=channel_type,
            message_uid=message_uid or str(uuid.uuid4()),
        )
        | kwargs
    )
    return payload


def required_params_put_messages(
    channel_id: int = None,
    channel_type: int | str = channel_type_value[ChannelType.conference],
    message_uid: str = None,
    **kwargs,
) -> dict:
    channel_type = (
        channel_type
        if isinstance(channel_type, int)
        else channel_type_value[channel_type]
    )
    payload = (
        dict(
            channel_id=(
                channel_id
                if channel_id is not None
                else random_util.random_int_by_len(15)
            ),
            channel_type=channel_type,
            message_uid=message_uid or str(uuid.uuid4()),
        )
        | kwargs
    )
    return payload


def full_params_put_messages(
    channel_id: int = None,
    channel_type: int | str = channel_type_value[ChannelType.conference],
    message_uid: str = None,
    message_text: str = None,
    metadata: dict = None,
    **kwargs,
) -> dict:
    return (
        required_params_put_messages(
            channel_id=channel_id,
            channel_type=channel_type,
            message_uid=message_uid,
            message_text=message_text or f"updated - {random_util.random_sentence()}",
            metadata=metadata or dict(),
        )
        | kwargs
    )


def full_params_put_last_seen(
    channel_id: int = None,
    channel_type: int | str = channel_type_value[ChannelType.conference],
    message_uid: str = None,
    **kwargs,
) -> dict:
    channel_type = (
        channel_type
        if isinstance(channel_type, int)
        else channel_type_value[channel_type]
    )
    payload = (
        dict(
            channel_id=(
                channel_id
                if channel_id is not None
                else random_util.random_int_by_len(15)
            ),
            channel_type=channel_type,
            message_uid=message_uid or str(uuid.uuid1()),
        )
        | kwargs
    )
    return payload


def full_params_get_download_file(
    channel_id: int = None,
    channel_type: int | str = channel_type_value[ChannelType.conference],
    file_uid: str = None,
    file_type: int = 1,
    **kwargs,
) -> dict:
    channel_type = (
        channel_type
        if isinstance(channel_type, int)
        else channel_type_value[channel_type]
    )
    payload = (
        dict(
            channel_id=(
                channel_id
                if channel_id is not None
                else random_util.random_int_by_len(15)
            ),
            channel_type=channel_type,
            file_uid=file_uid or str(uuid.uuid1()),
            file_type=file_type
        )
        | kwargs
    )
    return payload


def full_params_upload(
    file_paths=None,
    channel_id=None,
    message_uid="",
    channel_type=ChannelType.conference,
    **kwargs,
):
    channel_type = ChannelType.get_value(channel_type)
    file_paths = file_paths if isinstance(file_paths, list) else [file_paths]
    list_file_name = (
        [os.path.basename(file_path) for file_path in file_paths]
        if file_paths else None
    )

    payload = dict(
        channel_id=channel_id or random_util.random_int_by_len(5),
        channel_type=channel_type,
        message_uid=message_uid or str(uuid.uuid1()),
        # file=[
        #     (
        #         "file",
        #         (file, open(file_path, "rb"), file_util.get_mime_type(file_path)),
        #     )
        #     for file, file_path in zip(list_file_name, file_paths)
        # ]
        # if list_file_name
        # else None,
        file=None
    ) | kwargs

    if list_file_name:
        payload["file"] = []
        for file, file_path in zip(list_file_name, file_paths):
            file_io = open(file_path, "rb")
            payload["file"].append(
                (
                    "file",
                    (file, file_io, file_util.get_mime_type(file_path)),
                ))
            ProjectData.pre_data.opened_files.append(file_io)

    return payload


def full_params_download(
    channel_id=None,
    file_uid=None,
    channel_type=channel_type_value[ChannelType.conference],
    **kwargs,
):
    channel_type = (
        channel_type
        if isinstance(channel_type, int)
        else channel_type_value[channel_type]
    )
    payload = (
        dict(
            channel_id=channel_id or random_util.random_int_by_len(15),
            channel_type=channel_type,
            file_uid=file_uid or str(uuid.uuid4()),
        )
        | kwargs
    )

    return payload


# --------
def gen_param_mentions(
    input_emails: list = None, fake_items_num: int = 1
) -> list[dict[str, str]]:
    """
    Generate param `metadata.mentions` from specific emails list or generating fake emails
    """
    mentions_dict = list()

    if input_emails:
        for email_item in input_emails:
            mentions_dict.append(dict(email=email_item))
    else:
        fake_username = random_util.random_fake_username()
        api_domain = ProjectInfo.data.domain
        for counter in range(fake_items_num):
            mentions_dict.append(
                dict(email=f"{fake_username}_{counter + 1}{api_domain}")
            )

    return mentions_dict


def gen_param_attachments(file_paths=None, file_data=None, **kwargs):
    """
    this function will generate param attachments for payload message, specifically:
    - file_paths: apply for POST method, when the file has not been uploaded yet
    - file_data: apply for PUT method, when the file already uploaded
    """

    result = None
    if file_paths:
        file_paths = file_paths if isinstance(file_paths, list) else [file_paths]
        result = [
            dict(
                name=file_path.stem,
                type=file_util.get_mime_type(file_path=file_path),
                size=random_util.random_int_by_len(5),
                file_uid="",
                **kwargs,
            )
            for file_path in file_paths
        ]

    if file_data:
        result = [
            dict(
                name=item["filename"],
                type=file_util.get_mime_type(file_data=item),
                size=item["size"],
                file_uid=item["uid"],
                **kwargs,
            )
            for item in file_data
        ]

    return result


# ----
def gen_metadata_payload_message(
    channel_id,
    channel_type=channel_type_value[ChannelType.conference],
    message_text=None,
    mention=False,
    email_list: list = None,
    sample=True,  # option to choose if you want to randomly sample the email list
    file_paths=None,
    file_data=None,
    message_uid=None,  # case PUT
):
    """
    This function will wrap the payload for metadata message
    Main params:
        - message_text:
        - mention: True when you want to mention someone
            + email_list: the list of emails used for random mentioning, default = owner & member of users_test
            (*) message_text in this case will be auto generate in the right format

        case upload file:
        - file_paths for POST method
        - file_data for PUT method
            + message_text: if is None -> the payload WON'T contain message_text
    """

    payload_message = required_params_post_messages(
        channel_id, channel_type=channel_type, metadata={}
    )
    payload_message.update(
        {
            k: v
            for k, v in (("message_text", message_text), ("message_uid", message_uid))
            if v is not None
        }
    )

    if file_paths or file_data:
        payload_message["metadata"]["attachments"] = gen_param_attachments(
            file_paths, file_data
        )

    if mention:
        mention_emails = email_list if not sample else random.sample(
            email_list, k=random_util.random_int_min_max(1, len(email_list))
        )
        payload_message["message_text"] = (
            f"{message_text if message_text else ''} mention {' '.join(f'@{item}' for item in mention_emails)}"
        )
        payload_message["metadata"]["mentions"] = gen_param_mentions(mention_emails)

    return payload_message
