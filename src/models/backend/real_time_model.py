from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, json_util

api_name = "real_time"


def endpoint():
    return DotDict(dict(
        url_real_time_socket=ProjectInfo.data.url.real_time_socket,
        url_real_time_statistics=ProjectInfo.data.url.real_time_statistics,
        url_real_time_settings=ProjectInfo.data.url.real_time_settings
    ))


channel_type_value = dict(CONFERENCE=1, COLLECTION=0)


class ChannelType:
    conference = "CONFERENCE"
    collection = "COLLECTION"
    conference_value = 1
    collection_value = 0

    @classmethod
    def get_dict(cls):
        return {
            cls.conference: cls.conference_value,
            cls.collection: cls.collection_value
        }

    @classmethod
    def get_keys(cls):
        return list(cls.get_dict().keys())

    @classmethod
    def get_values(cls):
        return list(cls.get_dict().values())

    @classmethod
    def get_key(cls, channel_value):
        return json_util.get_dict_key(cls.get_dict(), channel_value)

    @classmethod
    def get_value(cls, channel_key):
        return json_util.get_dict_value(cls.get_dict(), channel_key)


class EventType:
    hello = "HELLO"
    chat = "CHAT"
    chat_event = "CHAT_EVENT"
    event = "EVENT"
    notification = "NOTIFICATION"


class SendType:
    user = "USER"
    channel = "CHANNEL"
    broadcast = "BROADCAST"


class SettingNotify:
    class Name:
        chat_notify = "chat_notification"
        chat_notify_hide_message = "chat_notification_hide_message"
        chat_typing = "chat_typing"

    class Value:
        on = "on"
        off = "off"


class MsgCodeDetail(dict):
    def __init__(self, message_code, content, event_type=None, send_type=None):
        super().__init__()
        self.message_code = message_code
        self.content = content
        self.event_type = event_type or EventType.event
        self.send_type = send_type or SendType.channel

    # Support get attribute of class like a dict
    def __getattr__(self, key):
        return self[key]

    # Support set attribute of class like a dict
    def __setattr__(self, key, value):
        self[key] = value

    def get_content(self, *args):
        return self.content.format(*args)


class MessageCode:
    # shared collection
    shared_collection_invite = MsgCodeDetail(
        message_code="shared_collection_invite",
        content="You have been invited to the shared collection: {}",
        send_type=SendType.user
    )
    shared_collection_join = MsgCodeDetail(
        message_code="shared_collection_join",
        content="{} has joined the shared collection: {}",
    )
    shared_collection_decline = MsgCodeDetail(
        message_code="shared_collection_decline",
        content="{} has declined to join the shared collection: {}",
    )
    shared_collection_remove = MsgCodeDetail(
        message_code="shared_collection_remove",
        content="{} have been removed from the shared collection: {}",
        send_type=SendType.user
    )
    shared_collection_leave = MsgCodeDetail(
        message_code="shared_collection_leave",
        content="{} has left the shared collection: {}",
    )

    # shared collection
    owner_trash_shared_collection = MsgCodeDetail(
        message_code="owner_trash_shared_collection",
        content="{} has move to trashed the shared collection: {}",
    )
    owner_recover_shared_collection = MsgCodeDetail(
        message_code="owner_recover_shared_collection",
        content="{} has recover from trashed the shared collection: {}",
    )
    # shared object, name based on sabreDav name for getting message based on object_type
    vevent_created = MsgCodeDetail(
        message_code="event_created",
        content="New Event",
    )
    vevent_updated = MsgCodeDetail(
        message_code="event_updated",
        content="Event Updated",
    )
    vevent_trashed = MsgCodeDetail(
        message_code="event_trashed",
        content="Event Trashed",
    )

    vtodo_created = MsgCodeDetail(
        message_code="todo_created",
        content="New ToDo",
    )
    vtodo_updated = MsgCodeDetail(
        message_code="todo_updated",
        content="ToDo Updated",
    )
    vtodo_trashed = MsgCodeDetail(
        message_code="todo_trashed",
        content="ToDo Trashed",
    )

    vjournal_created = MsgCodeDetail(
        message_code="note_created",
        content="New Note",
    )
    vjournal_updated = MsgCodeDetail(
        message_code="note_updated",
        content="Note Updated",
    )
    vjournal_trashed = MsgCodeDetail(
        message_code="note_trashed",
        content="Note Trashed",
    )

    url_created = MsgCodeDetail(
        message_code="url_created",
        content="New Website",
    )
    url_updated = MsgCodeDetail(
        message_code="url_updated",
        content="Website Updated",
    )
    url_trashed = MsgCodeDetail(
        message_code="url_trashed",
        content="Website Trashed",
    )

    object_comment_create = MsgCodeDetail(
        message_code="object_comment_create",
        content="{} has add new a comment in the shared collection",
    )
    object_comment_update = MsgCodeDetail(
        message_code="object_comment_update",
        content="{} has updated a comment in the shared collection",
    )
    object_comment_delete = MsgCodeDetail(
        message_code="object_comment_delete",
        content="{} has deleted a comment in the shared collection",
    )
    object_comment_mention = MsgCodeDetail(
        message_code="object_comment_mention",
        content="{} has mention you to a comment in the shared collection",
        send_type=SendType.user
    )
    collection_notification_created = MsgCodeDetail(
        message_code="collection_notification_created",
        content="Notification created",
    )
    collection_notification_updated = MsgCodeDetail(
        message_code="collection_notification_updated",
        content="Notification updated",
    )
    collection_notification_deleted = MsgCodeDetail(
        message_code="collection_notification_deleted",
        content="Notification deleted",
    )
    # -------------
    # send-invite
    send_invite = MsgCodeDetail(
        message_code="conference_send_invite",
        content="You has been invited to a meeting",
        event_type=EventType.notification,
        send_type=SendType.user
    )
    cancel_invite = MsgCodeDetail(
        message_code="conference_cancel_invite",
        content="The meeting has been canceled",
        send_type=SendType.user
    )
    # -------------
    # reply-invite
    reply_successful = MsgCodeDetail(
        message_code="conference_reply_invite_success",
        content="{} has accepted to the meeting"
    )
    reply_left = MsgCodeDetail(
        message_code="conference_reply_invite_left",
        content="{} has left to the meeting"
    )
    reply_busy = MsgCodeDetail(
        message_code="conference_reply_invite_busy",
        content="{} has been busy to join the meeting"
    )
    reply_declined = MsgCodeDetail(
        message_code="conference_reply_invite_decline",
        content="{} has declined to the meeting"
    )
    reply_not_answer = MsgCodeDetail(
        message_code="conference_reply_invite_not_answer",
        content="{} hasn't answered to the meeting"
    )
    reply_canceled = MsgCodeDetail(
        message_code="conference_reply_invite_cancel",
        content="{} has canceled to the meeting"
    )
    # -------------
    # conference
    conference_add_participant = MsgCodeDetail(
        message_code="conference_add_participant",
        content="{} has been added to the conference: {}",
    )
    conference_revoke_participant = MsgCodeDetail(
        message_code="conference_revoke_participant",
        content="{} has been removed the conference: {}",
    )
    conference_member_delete_channel = MsgCodeDetail(
        message_code="conference_member_delete_channel",
        content="{} has left the conference: {}",
    )
    conference_update_last_seen = MsgCodeDetail(
        message_code="conference_update_last_seen",
        content="You have updated last seen for the conference: {}",
    )
    conference_missed_call = MsgCodeDetail(
        message_code="conference_missed_call",
        content="You have missed a meeting from the channel: {}",
    )
    # -------------
    # chat
    chat_user_online = MsgCodeDetail(
        message_code="chat_user_online",
        content="{} have go online",
        event_type=EventType.chat_event,
        send_type=SendType.user
    )
    chat_user_offline = MsgCodeDetail(
        message_code="chat_user_offline",
        content="{} have go offline",
        event_type=EventType.chat_event,
        send_type=SendType.user
    )
    chat_user_typing = MsgCodeDetail(
        message_code="chat_user_typing",
        content="{} is typing",
        event_type=EventType.chat_event,
    )
    chat_user_end_typing = MsgCodeDetail(
        message_code="chat_user_end_typing",
        content="{} is end typing",
        event_type=EventType.chat_event,
    )
    chat_user_last_seen = MsgCodeDetail(
        message_code="chat_user_last_seen",
        content="{} is updated last seen",
        event_type=EventType.chat_event,
    )
    chat_user_message = MsgCodeDetail(
        message_code="chat_user_message",
        content="",
        event_type=EventType.chat,
    )
    chat_new_message = MsgCodeDetail(
        message_code="chat_new_message",
        content="",
        event_type=EventType.notification,
        send_type=SendType.user
    )
    chat_user_mention = MsgCodeDetail(
        message_code="chat_user_mention",
        content="You were mentioned in a message by {}.",
        send_type=SendType.user
    )
    chat_user_edited = MsgCodeDetail(
        message_code="chat_user_edited",
        content="{} is updated  message {}",
        event_type=EventType.chat_event,
    )
    chat_user_deleted = MsgCodeDetail(
        message_code="chat_user_deleted",
        content="{} is deleted message {}",
        event_type=EventType.chat_event,
    )
    chat_upload = MsgCodeDetail(
        message_code="api_chat_upload",
        content=""
    )
    chat_upload_thumbnail = MsgCodeDetail(
        message_code="api_chat_upload",
        content="The {} thumbnail with file uid {} was created successfully."
    )
    chat_upload_compress = MsgCodeDetail(
        message_code="api_chat_upload",
        content="The {} compression with file uid {} was created successfully."
    )
    # -------------
    # conference
    conference_meeting_start = MsgCodeDetail(
        message_code="conference_meeting_start",
        content="Meeting {} is started",
    )
    conference_meeting_end = MsgCodeDetail(
        message_code="conference_meeting_end",
        content="Meeting {} is ended",
    )
    conference_meeting_attendee_joined = MsgCodeDetail(
        message_code="conference_meeting_attendee_joined",
        content="{email} have joined to {conference_title} call",
    )
    conference_meeting_attendee_left = MsgCodeDetail(
        message_code="conference_meeting_attendee_left",
        content="{email} have leaved from the {conference_title} call",
    )
    # -------------
    # api last modified
    api_last_modified = MsgCodeDetail(
        message_code="api_last_modified",
        content="You got last modified for API: {}"
    )

    # Get full message code
    # EX: reply_successful ->
    # MsgCodeDetail(message_code="conference_reply_invite_success", content="{} has accepted to the meeting")
    @classmethod
    def get_message_code(cls, attr):
        return getattr(cls, attr)

    class FloObjects:
        def __init__(self, object_type):
            self.object_type = ObjectsModel.convert_to_object_value(object_type)
            self.created = MessageCode.get_message_code(f"{self.object_type.lower()}_created")
            self.updated = MessageCode.get_message_code(f"{self.object_type.lower()}_updated")
            self.trashed = MessageCode.get_message_code(f"{self.object_type.lower()}_trashed")

        def get_by_action(self, action):
            return getattr(self, action)

        def get_by_bool_action(self, updated=False, trashed=False):
            if updated:
                return self.updated
            if trashed:
                return self.trashed
            return self.created


# ------ Params ------ #
def full_params_put_settings(setting_name="", value=""):
    return dict(name=setting_name, value=value)


if __name__ == "__main__":
    print(MessageCode.FloObjects(ObjectsModel.EVENT).created)
