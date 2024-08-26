import io
import os
import random
import time

from PIL import Image

from src.consts.files import FILES
from src.consts.steps_definition import PREREQUISITE
from src.models.backend import real_time_model
from src.models.backend.real_time_model import MessageCode, SendType, ChannelType, EventType
from src.obj.project_data import ProjectData, ProjectInfo
from src.routes.base import Services
from src.utils import response_util, file_util, datetime_util
from src.utils.real_time_util import RealTimeServer
from src.utils.response_util import catch_result_failed

compress_file_event = MessageCode.chat_upload_compress
thumbnails_file_event = MessageCode.chat_upload_thumbnail
revoked_code = MessageCode.conference_revoke_participant


def check_get_message_data(resp_get, exp_payload, email):
    exp_payload = exp_payload if isinstance(exp_payload, list) else [exp_payload]
    for item in exp_payload:
        item.update(dict(email=email, deleted_date=0))

    response_util.check_payload_contains(resp_get, exp_payload)


def check_get_reply_number_param_data(resp_get, reply_times):
    keys = ["parent_uid", "reply_number", "content_marked", "message_marked"]
    pl_get = {k: v for k, v in resp_get.items() if k in keys}
    # expect = {key: None for key in keys if not key == "reply_number"}
    expect = dict(message_marked={}, content_marked="", parent_uid="")
    expect.update({"reply_number": reply_times})
    response_util.check_data_equals(pl_get, expect)


def check_get_reply_quote_fw_message_data(resp_get, resp_post, reply=False):
    keys = [
        "channel_id",
        "channel_type",
        "message_text",
        "message_uid",
        "parent_uid",
        "message_marked",
        "content_marked",
    ]
    actual = {k: v for k, v in resp_get.items() if k in keys}
    expect = {k: v for k, v in resp_post.items() if k in keys}
    (
        expect.update({"content_marked": ""})
        if reply
        else expect.update({"parent_uid": ""})
    )
    response_util.check_data_equals(actual, expect)


def check_get_last_seen_data(resp_get, un_seen_users, *seen_info):
    # seen_info should be input as:
    # (message_uid_1, email_1 - user read the message), (message_uid_2, email_2) or (message_uid_1, [email_1, email_2])
    # un_seen_users give None if there's no unseen users

    expected_data = []
    if un_seen_users:
        unseen_users = un_seen_users if isinstance(un_seen_users, list) else [un_seen_users]
        expected_data.extend(
            [dict(message_uid=None, email=service.email) for service in unseen_users]
        )

    for info in seen_info:
        message_uid, user_service = info
        if isinstance(user_service, list):
            expected_data.extend(
                [dict(message_uid=message_uid, email=service.email) for service in user_service]
            )

        else:
            expected_data.append(dict(message_uid=message_uid, email=user_service.email))

    resp_get.sort(key=lambda x: x["email"])
    expected_data.sort(key=lambda x: x["email"])

    response_util.check_payload_equals(resp_get, expected_data)


def adjust_socket_msg(recv_data, removed_fields: list = None):
    removed_fields = removed_fields or [
        "time",
        "message_uid",
        "event_timestamp",
        "updated_date",
        "parent_uid",
        "message_marked",
        "content_marked",
    ]

    def _adjusted_dict(payload_dict):
        return {k: v for k, v in payload_dict.items() if k not in removed_fields}

    res = []

    for item in recv_data:
        res += [
            {
                "header": _adjusted_dict(item["header"]),
                "payload": _adjusted_dict(item["payload"]) | {
                    "metadata": _adjusted_dict(item["payload"].get("metadata", {}))
                },
            }
        ]

    return res


def check_socket_event(
        recv_data,
        *,
        message_code,
        content,
        event_type,
        send_type=SendType.user,
        metadata: dict = None,
        sender="",
        channel="",
        channel_type=ChannelType.conference,
        remove_fields=None,
        **kwargs,
):
    expected_chat_message_uid = [
        {},
        {"chat_message_uid": kwargs.get("chat_message_uid")},
    ][kwargs.get("chat_message_uid") is not None]
    expected_channel = dict()

    if channel:
        if "@" not in str(channel):
            expected_channel = (
                {
                    "channel": f"{ChannelType.get_key(channel_type)}_{channel}",
                }
                if event_type != EventType.chat_event
                else {
                    "channel_type": ChannelType.get_value(channel_type),
                    "channel_id": channel,
                }
            )
        else:
            expected_channel = {"channel": f"user_{channel}"}

    expected_extra = (
            expected_chat_message_uid
            | expected_channel
            | kwargs.get("expected_payload", {})
    )
    # expected data
    exp_recv_event = [
        {
            "header": {
                "event_type": event_type,
                "send_type": send_type,
                **({"from": sender} if sender else {}),
            },
            "payload": {
                "message_code": message_code,
                "content": content,
                "metadata": metadata,
                **expected_extra,
            },
        }
    ]

    return response_util.check_payload_contains(recv_data, exp_recv_event)


@catch_result_failed
def check_upload_file_data(file_paths, resp) -> bool:
    resp = resp.get("data", resp)
    file_paths = file_paths if isinstance(file_paths, list) else [file_paths]
    file_name_list = [file_util.get_file_name(file_path) for file_path in file_paths]

    result = [
        response_util.check_data_equals(
            item["updated_date"], item["created_date"],
            api_info="updated_date & created_date"
        ) for item in resp
    ]

    result.append(
        response_util.check_payload_contains(
            resp, [dict(filename=file_name, ext=file_name.split(".")[-1]) for file_name in file_name_list]
        ))

    return all(result)


def wait_for_events(timeout=5, message_code=None, amount=0, sio_list=None, content=None, is_any=False):
    sio_list = sio_list if isinstance(sio_list, list) else [sio_list]

    # for code in msg_code:
    for sio in sio_list:
        sio.recv(
            timeout=timeout, amount=amount, message_code=message_code, content=content, is_any=is_any
        )


def wait_socket_compressed_file(time_out=60, sio=None, file_path=None, file_uid=None):
    socket_event = compress_file_event
    list_file_compressed = ["png", "jpeg", "mp4"]
    if any(keyword in str(file_path) for keyword in list_file_compressed):
        types = "video's" if "mp4" in str(file_path) else "image's"
        socket_content = socket_event.get_content(types, file_uid)
        return wait_for_events(
            timeout=time_out, message_code=socket_event.message_code, sio_list=sio, content=socket_content)


def wait_socket_thumbnails_image_file(time_out=60, sio=None, file_uid=None):
    socket_event = thumbnails_file_event
    socket_content = socket_event.get_content("image's", file_uid)

    return wait_for_events(
        timeout=time_out, message_code=socket_event.message_code, sio_list=sio, content=socket_content)


def check_download_file(resp, file_path, check_equal=False):
    resp_content = resp.content
    original_file_size = os.path.getsize(file_path)
    files_compressed = ["png", 'jpeg', "mp4"]
    func = response_util.check_data_less_than if (
            any(item in str(file_path) for item in files_compressed)
            and not check_equal
    ) else response_util.check_data_equals

    return func(len(resp_content), original_file_size, api_info=f"Compressed size {len(resp_content)}B")


@catch_result_failed
def check_thumbnails_data(resp_download, file_type, file_upload_path):
    image_data = io.BytesIO(resp_download.content)
    image = Image.open(image_data)
    ProjectData.pre_data.opened_files.append(image)
    actual_width, actual_height = image.size
    actual_image_type = image.format.lower()
    actual_data = dict(image_type=actual_image_type, height=actual_height, width=actual_width)

    thumb_w = 0
    if file_type == actual_image_type:
        width, height = file_util.get_image_size(file_upload_path)
        thumb_w = round(96 * width / height)
    payload_data = dict(
        image_type=file_type if file_type == actual_image_type else "png",
        height=96,
        width=thumb_w if file_type == actual_image_type else 144
    )

    return response_util.check_data_equals(actual_data, payload_data)


def check_compressed_image_video(resp_download, file_path, check_equals=False):
    compressed_size = len(resp_download.content)
    original_file_size = os.path.getsize(file_path)

    func = response_util.check_data_equals if check_equals else response_util.check_data_less_than
    return func(compressed_size, original_file_size)


def select_file_image_video_upload(file_extension=None, file_compress=True):
    if not file_extension:
        files_default_compress = ["png", "jpeg", "mp4"]
        files_type = (
            files_default_compress if file_compress
            else [k for k, v in FILES.items() if any(text not in str(v) for text in files_default_compress)]
        )
        file_extension = random.choice(files_type)
    file_paths = FILES[file_extension]
    return file_paths


def verify_channel_created(
        channel_ids,
        channel_type=ChannelType.conference,
        user_headers=None,
        **kwargs,
):
    data = ProjectInfo.get_config_data()
    channel_id_list = (
        [channel_ids] if not isinstance(channel_ids, list) else channel_ids
    )
    retries = kwargs.get("retries", data.retries)
    sleep = kwargs.get("sleep", data.sleep)
    exp_channel_name = [f"{channel_type}_{str(item)}" for item in channel_id_list]
    channel_type = ChannelType.get_key(channel_type)
    if channel_type == ChannelType.conference:
        channel_service = Services(user_headers).conference.get
        query_ids = dict(
            channel_ids=", ".join(str(item_id) for item_id in channel_id_list)
        )
    else:
        channel_service = (
            Services(user_headers).collections_member.get if kwargs.get("is_member")
            else Services(user_headers).collections.get
        )
        query_ids = dict(ids=", ".join(str(item_id) for item_id in channel_id_list))

    time.sleep(1)  # Waiting for worker create 'channel'
    act_channel_name = None
    query_params = dict(page_size=len(channel_id_list)) | query_ids
    for i in range(retries):
        resp = channel_service(query_params, step=PREREQUISITE, check_code=0)

        act_channel_name = [
            item["realtime_channel"]
            for item in resp["data"]
            if item["realtime_channel"] != ""
        ]
        cond_1 = len(act_channel_name) == len(channel_id_list)
        if any((cond_1,)):
            break

        datetime_util.wait_for_worker(
            sleep, i + 1, retries, "for worker creating 'channel'"
        )

    response_util.check_data_equals(
        sorted(act_channel_name),
        sorted(exp_channel_name),
        api_info="realtime_channel",
    )
    return act_channel_name


def wait_and_check_worker_gen_thumbnail(
        payload_download=None, author_sv=None, file_uid=None, file_type=None, **kwargs
):
    data = ProjectInfo.get_config_data()
    resp_download = ''
    retries = kwargs.get("retries", data.retries)
    for i in range(data.retries):

        resp_download = author_sv.chat.get_chat_download(payload_download, check_code=None)
        if resp_download.status_code == 200:
            break

        datetime_util.wait_for_worker(
            current_try=i + 1,
            retries=retries,
            message="wait for worker 'upload file'"
        )

    response_util.check_data_contains(resp_download.url, f"{file_uid}.thumbnail.{file_type}")
    return resp_download


def check_default_thumb(resp_download=None, default_thumb_name=None, file_uid=None, file_type=None):
    data = ProjectInfo.get_config_data()
    if "static-cdn." in resp_download.url:
        response_util.check_data_equals(
            resp_download.url,
            f"{data.url.cdn}/thumb/{default_thumb_name}",
        )
    else:
        # Incase worker gen thumbnails too fast
        response_util.check_data_contains(resp_download.url, f"{file_uid}.thumbnail.{file_type}")


def emit_typing_event(
        sio: RealTimeServer,
        channel_id,
        channel_type=real_time_model.ChannelType.conference,
        end_typing=False,
):
    message_code = real_time_model.MessageCode
    msg_code = (
        message_code.chat_user_end_typing
        if end_typing
        else message_code.chat_user_typing
    )
    sio.emit(
        "client_message",
        {"message_code": msg_code.message_code, "channel": f"{channel_type}_{channel_id}"},
    )


def socket_payload_member(members_data, share_title=True):
    """
    generate expected payload for checking field metadata in socket message
    """
    res = {
              "member_id": members_data["id"],
              "channel_id": members_data["channel_id"],
              "share_title": members_data["share_title"] if share_title else members_data["title"],
          } | (
              {"email": members_data.get("email")} if members_data.get("email")
              else {"phone_number": members_data.get("phone_number")}
          )
    return res
