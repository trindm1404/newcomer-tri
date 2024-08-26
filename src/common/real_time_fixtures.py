import pytest

from src.consts.steps_definition import TEST
from src.models.backend import real_time_model
from src.models.backend.real_time_model import MessageCode, EventType, ChannelType, MsgCodeDetail, SendType
from src.obj.object_enum import ObjectsModel
from src.routes.base import Services
from src.test_helpers.real_time_helper import compress_file_event, check_socket_event
from src.utils import response_util, json_util


@pytest.fixture(scope="package")
def check_no_new_socket_event(logger):
    def _handler(message_code_list, timeout=2, sio_list=None):
        message_code_list = (
            message_code_list
            if isinstance(message_code_list, list)
            else [message_code_list]
        )

        message_code_list = [
            (item.message_code if isinstance(item, MsgCodeDetail) else item) for item in message_code_list
        ]

        sio_list = sio_list if isinstance(sio_list, list) else [sio_list]

        for sio in sio_list:
            logger.info(f"- User {sio.username} not receive: {', '.join(message_code_list)!r} EVENT !")
            sio.recv(message_code=message_code_list, timeout=timeout)
            response_util.check_data_equals(sio.recv_msg_code, [])

    return _handler


@pytest.fixture(scope="package")
def check_socket_comment(logger):
    def _handler(
            comment_data, author_sv,
            msg_code=MessageCode.object_comment_create,
            sio_list=None,
    ):
        # expected data
        event_type = EventType.event
        send_type = real_time_model.SendType.channel
        exp_metadata = {
            k: v for k, v in comment_data.items()
            if k not in (
                ["created_date", "updated_date", "action", "parent_id", "mentions", "object_href"]
                if msg_code == MessageCode.object_comment_delete else ["created_date", "updated_date", "action", ])
        }
        # --------

        sio_list = sio_list if isinstance(sio_list, list) else [sio_list]

        for sio in sio_list:
            logger.info(f" - User {sio.username!r} receive {msg_code.message_code!r} {event_type} !")
            check_socket_event(
                sio.recv_msg_code,
                event_type=event_type,
                send_type=send_type,
                channel_type=ChannelType.collection,
                sender="SYSTEM",
                message_code=msg_code.message_code,
                content=msg_code.get_content(author_sv.email),
                metadata=exp_metadata,
                channel=comment_data["collection_id"]
            )

    return _handler


@pytest.fixture(scope="package")
def check_socket_comment_mention(logger):
    def _handler(
            comment_data, author_sv,
            mentioned_emails: list = None,  # mentioned emails
            sio_list=None,
    ):
        # sio_list: [(user_sv, sio), ...]
        # expected data
        msg_code = MessageCode.object_comment_mention
        event_type = EventType.event
        send_type = real_time_model.SendType.user
        exp_metadata = {
            k: v for k, v in comment_data.items()
            if k not in ["created_date", "updated_date", "action", ]
        }
        # --------

        sio_list = sio_list if isinstance(sio_list, list) else [sio_list]
        for user_sv, sio in sio_list:
            if user_sv.email in mentioned_emails:
                logger.info(f"- User receives {msg_code.message_code!r} {event_type!r}")

                check_socket_event(
                    sio.recv_msg_code,
                    event_type=event_type,
                    channel_type=ChannelType.collection,
                    send_type=send_type,
                    sender="SYSTEM",
                    message_code=msg_code.message_code,
                    metadata=exp_metadata,
                    content=msg_code.get_content(author_sv.email),
                    channel=user_sv.email
                )

    return _handler


@pytest.fixture(scope="package")
def check_socket_object(logger, ):
    def _handler(
            collection_history_data, author_sv,
            object_type="",
            sio_list=None,
            **kwargs
    ):
        removed_fields = [
            "id", "action", "updated_date", "created_date",
            "object_type", "content", "last_object_title", "comment_id", "status"
        ]
        # expected data
        event_type = EventType.event
        exp_metadata = {
            k: v for k, v in collection_history_data.items()
            if k not in (
                removed_fields if object_type != ObjectsModel.BOOKMARK
                else removed_fields + ["object_href", "assignees"]
            )
        }
        exp_metadata["object_title"] = kwargs.get("object_title", collection_history_data["content"])
        # --------
        msg_code = MessageCode.FloObjects(object_type).get_by_bool_action(
            updated=kwargs.get("updated", False), trashed=kwargs.get("trashed", False)
        )

        sio_list = sio_list if isinstance(sio_list, list) else [sio_list]

        for sio in sio_list:
            logger.info(f" - User {sio.username!r} receive {msg_code.message_code!r} {event_type} !")
            check_socket_event(
                sio.recv_msg_code,
                event_type=event_type,
                channel_type=ChannelType.collection,
                send_type=SendType.channel,
                sender="SYSTEM",
                metadata=exp_metadata,
                message_code=msg_code.message_code,
                content=msg_code.get_content(author_sv.email),
                channel=collection_history_data["collection_id"]

            )

    return _handler


@pytest.fixture(scope="package")
def check_socket_collection_notifications(logger, ):
    def _handler(
            notification_data: dict,
            deleted_date=None,  # in case checking event collection_notification_created, give this param
            sio_list=None,
            updated=False,  # in case checking event collection_notification_updated, set this param -> True
    ):
        removed_fields = [
            "comment_id", "object_href", "email",
            "last_object_title", "assignees"
        ]
        msg_code = (
            MessageCode.collection_notification_deleted if deleted_date
            else MessageCode.collection_notification_updated if updated
            else MessageCode.collection_notification_created
        )

        sio_list = json_util.convert_data_to_list(sio_list)
        event_type = EventType.event
        send_type = SendType.channel if msg_code == MessageCode.collection_notification_created else SendType.user

        # expected data

        update_removed_fields = [
            "created_date", "content", "action", "collection_id", "object_type", "object_uid",
        ]

        exp_metadata = {
            k: v for k, v in notification_data.items()
            if k not in (
                removed_fields + update_removed_fields if updated else removed_fields
            )
        }

        if deleted_date:
            exp_metadata = {
                "id": notification_data["id"],
                "deleted_date": deleted_date
            }

        # --------

        for sio in sio_list:
            logger.info(f" - User {sio.services.username!r} receive {msg_code.message_code!r} {event_type} !")
            check_socket_event(
                sio.recv_msg_code,
                event_type=event_type,
                channel_type=ChannelType.collection,
                send_type=send_type,
                sender="SYSTEM",
                metadata=exp_metadata,
                message_code=msg_code.message_code,
                content=msg_code.content,
                channel=notification_data["collection_id"] if msg_code == MessageCode.collection_notification_created
                else sio.services.email
            )

    return _handler


@pytest.fixture(scope="package")
def check_socket_share_members(logger, ):
    def _handler(
            col_data, author_sv, target_user_sv=None,
            msg_code=MessageCode.shared_collection_join,
            sio_list=None,
            removed=False,  # in case being removed,
    ):
        # expected data
        target_user_sv = target_user_sv or author_sv
        event_type = EventType.event
        send_type = real_time_model.SendType.channel
        receiver = col_data["id"]
        content = msg_code.get_content(target_user_sv.email, col_data["name"])

        if msg_code.message_code == MessageCode.shared_collection_invite.message_code or removed:
            send_type = real_time_model.SendType.user
            receiver = target_user_sv.email
            content = msg_code.get_content("You" if removed else col_data["name"], col_data["name"])

        # --------

        sio_list = sio_list if isinstance(sio_list, list) else [sio_list]

        for sio in sio_list:
            logger.info(f" - User {sio.username!r} receive  {msg_code.message_code!r} {event_type} !")
            check_socket_event(
                sio.recv_msg_code,
                event_type=event_type,
                channel_type=ChannelType.collection,
                send_type=send_type,
                sender=author_sv.email,
                metadata={
                    "from": author_sv.email,
                    "email": target_user_sv.email,
                    "collection_id": col_data["id"],
                    "collection_name": col_data["name"]
                },
                message_code=msg_code.message_code,
                content=content,
                channel=receiver,
            )

    return _handler


@pytest.fixture(scope="package")
def check_socket_trashes(logger, ):
    def _handler(
            col_data, author_sv,
            msg_code=MessageCode.owner_trash_shared_collection,
            sio_list=None,
    ):
        # expected data
        event_type = EventType.event
        send_type = real_time_model.SendType.channel
        # --------

        sio_list = sio_list if isinstance(sio_list, list) else [sio_list]

        for sio in sio_list:
            logger.info(f" - User {sio.username!r} receive {msg_code.message_code!r} {event_type} !")
            check_socket_event(
                sio.recv_msg_code,
                event_type=event_type,
                channel_type=ChannelType.collection,
                send_type=send_type,
                sender="SYSTEM",
                metadata={
                    "from": author_sv.email,
                    "collection_id": col_data["id"],
                    "collection_name": col_data["name"]
                },
                message_code=msg_code.message_code,
                content=msg_code.get_content(author_sv.email, col_data["name"]),
                channel=col_data["id"],
            )

    return _handler


@pytest.fixture(scope="package")
def get_chat_download():
    """
    Fixture: GET /chat/messages to get real-time chat messages
    TODO Should replace this fixture by direct call to route method
    """

    def _handler(
            payload=None,
            actor_service: Services = None,
            check_code=200,
            step=TEST,
            schema="",
    ):
        actor_service = actor_service or Services()
        resp = actor_service.chat.get_chat_download(
            payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    return _handler


# ----- CHECK DATA ----- #


@pytest.fixture(scope="package")
def check_socket_generate_thumbnail_completed(logger):
    """
    This fixture is used to check new socket EVENT: gen thumbnails is complete
    """

    def _handler(
            message_data, channel_id,
            channel_type=real_time_model.ChannelType.conference, sio_list=None
    ):
        msg_code = MessageCode.chat_upload
        event_type = EventType.event
        file_uid = message_data["metadata"]["attachments"][0]["file_uid"]
        for sio in sio_list:
            logger.info(f" - User receive {MessageCode.chat_upload.message_code!r} {event_type} !")
            check_socket_event(
                sio.recv_msg_code,
                event_type=event_type,
                message_code=msg_code.message_code,
                content=f"The image's thumbnail with file uid {file_uid} was created successfully.",
                metadata=dict(
                    uid=file_uid,
                    channel_id=channel_id,
                    isComplete=True
                ),
                send_type=SendType.channel,
                sender="SYSTEM",
                channel_type=channel_type,
                channel=channel_id,
            )

    return _handler


@pytest.fixture(scope="package")
def check_socket_compressed_file(logger):
    """
    This fixture is used to check new socket EVENT: compressed file
    """

    def _handler(
            channel_id, file_path, file_uid,
            channel_type=real_time_model.ChannelType.conference,
            sio_list=None
    ):
        socket_event = compress_file_event
        event_type = EventType.event
        types = "video's" if "mp4" in str(file_path) else "image's"
        socket_content = socket_event.get_content(types, file_uid)

        for sio in sio_list:
            logger.info(f" - User receive {MessageCode.chat_upload.message_code!r} {event_type} !")
            check_socket_event(
                sio.recv_msg_code,
                event_type=event_type,
                message_code=socket_event.message_code,
                content=socket_content,
                metadata=dict(
                    uid=file_uid,
                    channel_id=channel_id,
                    isComplete=True
                ),
                send_type=SendType.channel,
                sender="SYSTEM",
                channel_type=channel_type,
                channel=channel_id,
            )

    return _handler
