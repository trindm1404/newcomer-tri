from typing import Final

from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util

api_name: Final[str] = "chatting"


class ChatChannelType:
    """Chatting channel types (Flo API internal)"""
    CHAT_SHARED_COL: Final[int] = 0
    """Chatting in shared collection"""
    CHAT_CONFERENCE: Final[int] = 1
    """Chatting in conferencing"""


class ChatChimeStatus:
    """
    Enumerations for Chime request status (wrapped in API v4.1's response)
    """
    CHIME_FAIL: Final[int] = 0
    """Failed status in Chime request"""
    CHIME_SUCCESS: Final[int] = 1
    """Successful status in Chime request"""


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.chatting,
        url_delete=ProjectInfo.data.url.chatting_delete,
        url_messages=ProjectInfo.data.url.chatting_messages,
        url_websocket=ProjectInfo.data.url.chatting_websocket,
    ))


def required_chatting_message(internal_channel_id=None, msg="", internal_channel_type=1, **kwargs):
    payload = dict(
        internal_channel_id=internal_channel_id or random_util.random_int_by_len(15),
        internal_channel_type=internal_channel_type,
        msg=msg or random_util.random_sentence(),
    ) | kwargs
    return payload


def required_params_get_messages(
        internal_channel_id: int = None,
        internal_channel_type: int = None,
        **kwargs
):
    get_chan_id: int = internal_channel_id if internal_channel_id is not None else random_util.random_int_by_len(15)
    get_chan_type: int = internal_channel_type if internal_channel_type is not None else ChatChannelType.CHAT_CONFERENCE
    payload = dict(
        internal_channel_id=get_chan_id,
        internal_channel_type=get_chan_type
    ) | kwargs
    return payload


def full_params_get_messages(
        internal_channel_id: int = None,
        internal_channel_type: int = None,
        **kwargs
):
    kwa_max_results = kwargs.get("max_results", None)
    # kwa_next_token = kwargs.get("next_token", None)
    kwa_sort_order = kwargs.get("sort_order", None)

    payload = dict(
        max_results=kwa_max_results if kwa_max_results is not None else 10,
        # next_token=kwa_next_token if kwa_next_token else random_util.random_str_by_len(10),
        sort_order=kwa_sort_order if kwa_sort_order else "DESC"
    ) | required_params_get_messages(
        internal_channel_id=internal_channel_id,
        internal_channel_type=internal_channel_type,
        **kwargs
    )
    return payload
