import uuid

import pytest

from src.consts.steps_definition import PREREQUISITE
from src.models.backend import chat_model
from src.models.backend.real_time_model import ChannelType
from src.routes.base import Services
from src.utils import random_util, file_util


@pytest.fixture(scope="package")
def metadata_payload_message(users_test):
    """
    This fixture provide default "email_list"
    More details in gen_payload_chat_message function
    """

    def _handler(
            channel_id,
            channel_type=ChannelType.conference,
            mention=False,
            email_list: list = None,
            file_paths=None,
            file_data=None,
            message_text=None,
            message_uid=None,
            **kwargs
    ):
        email_list = email_list or [
            users_test.member.email,
        ]

        payload_message = chat_model.gen_metadata_payload_message(
            channel_id,
            channel_type=channel_type,
            message_text=message_text,
            mention=mention,
            email_list=email_list,
            file_paths=file_paths,
            file_data=file_data,
            message_uid=message_uid,
        ) | kwargs

        return payload_message

    return _handler


@pytest.fixture(scope="package")
def create_new_chat_message(
        users_test,
        metadata_payload_message,
):
    """
    This fixture is used to POST message into channel
    Params:
    - channel_id: use default channel_id if None

    - mention: True if you want to mention someone in the message
        + mention_email_list: the specific ones you want to mention,
    default: random choosing "owner, member, owner & member"

    - upload_file: True if you want to chat message with attachments
        + message_upload_file: input any message_text you want when chat message with file
        + **kwargs: here is used for file_paths, in case you want to upload multiple files,
        otherwise, one file will be randomly chose
    """

    def _handler(
            channel_id=None,
            channel_type=ChannelType.conference,
            message_text=None,
            mention=False,
            mention_email_list=None,
            upload_file=False,
            service: Services = None,
            **kwargs,
    ):
        service = service or users_test.owner
        if upload_file:
            message_data = service.chat.post_message_with_attachments(
                channel_id=channel_id,
                channel_type=channel_type,
                mention=mention,
                email_list=mention_email_list or [users_test.owner.email, users_test.member.email],
                amount_file=kwargs.get("amount_file", 1),
                file_paths=kwargs.get("file_paths", None),
                message_text=message_text,
            )

        else:
            payload_message = metadata_payload_message(
                channel_id,
                channel_type=channel_type,
                message_text=message_text or random_util.random_sentence(),
                mention=mention,
                email_list=mention_email_list,
            )
            message_data = service.chat.post_messages(
                dict(data=payload_message), step=PREREQUISITE
            )["data"]

        return message_data

    return _handler


@pytest.fixture(scope="package")
def upload_file_to_message(logger, ):
    """
    This fixture used for uploading file into message prior to post a message with attachments
    """

    def _handler(
            channel_id,
            message_uid=str(uuid.uuid1()),
            file_paths=None,  # use this param when want to upload specific file
            amount=1,  # use this param when want to upload specific amount of file
            channel_type=ChannelType.conference,
            actor_service=None,
            use_storage=False,
    ):
        actor_service = actor_service or Services()
        file_paths = file_paths or file_util.random_file(amount=amount, get_list=True)
        file_paths = file_paths if isinstance(file_paths, list) else [file_paths]

        logger.info(f"- uploading {len(file_paths)} files...")

        payload = chat_model.full_params_upload(
            file_paths, channel_id,
            channel_type=channel_type,
            message_uid=message_uid,
        )

        if use_storage:
            # Comment this line because it belongs to another future ticket
            # file_data = actor_service.storage.post_upload_chat_attachment(payload)["data"]
            file_data = None
        else:
            file_data = actor_service.chat.post_chat_upload(payload)["data"]

        return file_data

    return _handler


@pytest.fixture(scope="package")
def put_last_seen_messages(users_test, logger):
    def _handler(message_info, service=None, channel_type=ChannelType.conference):
        """
        PUT last-seen required message
        message_info: [dict(channel_id=channel_id, message_uid=message_uid)]
        """
        service = service or users_test.member_2
        message_info = message_info if isinstance(message_info, list) else [message_info]

        for item in message_info:
            payload = chat_model.full_params_put_last_seen(
                channel_id=(channel_id := item["channel_id"]),
                channel_type=channel_type,
                message_uid=(message_uid := item["message_uid"])
            )

            logger.info(f"- {service.username} Put last seen message: {message_uid}, of channel: {channel_id}")
            service.chat.put_last_seen(dict(data=payload))

    return _handler

