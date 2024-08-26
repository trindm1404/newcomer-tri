import random
import time
import uuid

import pytest

from src.consts.files import FILES
from src.consts.steps_definition import CLEAN
from src.obj.object_enum import ObjectsModel
from src.routes.base import Services
from src.utils import random_util
from src.utils.response_util import XRequests

step = CLEAN
objs = ObjectsModel().linked_objects().dict
obj_url = objs["BOOKMARK"]


def obj_uid():
    return str(uuid.uuid4())


def obj_href(obj_type, email, calendar_uri, object_uid):
    return ObjectsModel.object_href_string(
        obj_type,
        email=email,
        calendar_uri=calendar_uri,
        object_uid=object_uid
    )


# handle
@pytest.fixture(scope="package")
def api_request(headers):
    def _handler(url, method="post", payload=None, item_id=None, *, pl_del=None, user_headers=headers, array=True):
        payload = payload or {}
        param_dict = {
            "post": {"payload": payload, "request": XRequests.post},
            "put": {"payload": payload | dict(id=item_id), "request": XRequests.put},
            "delete": {"payload": pl_del or dict(id=item_id), "request": XRequests.post}
        }
        _payload = [
            dict(data=param_dict[method]["payload"]),
            dict(data=[param_dict[method]["payload"]])
        ][array]

        resp = param_dict[method]["request"](url=url, json=_payload, headers=user_headers, step=step)

        return resp

    return _handler


@pytest.fixture(scope="package")
def request_full(headers, api_request):
    def _handler(
            url, url_delete, pl_post, *,
            put=True, pl_put=None, pl_del=None,
            array=True, user_headers=headers,
    ):
        general_params = dict(array=array, user_headers=user_headers)
        resp = api_request(url, "post", pl_post, **general_params)["data"]
        item_id = resp[0]["id"] if array else resp["id"]

        not put or api_request(url, "put", pl_put or pl_post, item_id, **general_params)
        api_request(url_delete, "delete", item_id=item_id, pl_del=pl_del, **general_params)

    return _handler


# ------------ #
# - PRE DATA - #
# ------------ #


@pytest.fixture(scope="package")
def users_scan(data, headers, access_token):
    return dict(
        owner=(headers, data.user),
        member=access_token(user=f"{data.username_share}"),
    )


@pytest.fixture(scope="package")
def pre_collection(users_scan, request):
    object_uid = obj_uid()
    resp = Services().collections.create(type=3, step=step)["data"][0]

    pl_link = Services().linked_collection_objects.model.required(resp["id"], object_uid, obj_url)
    Services().linked_collection_objects.post(dict(data=[pl_link]), step=step)

    Services().share_members.create(
        collection_id=resp["id"], calendar_uri=resp["calendar_uri"], shared_email=users_scan["member"][-1], step=step
    )
    Services(users_scan["member"][0]).share_members.answer(collection_id=resp["id"], step=step)

    def delete():
        Services().collections.post_delete(item_id=resp["id"], step=step)

    request.addfinalizer(delete)

    return dict(id=resp["id"], calendar_uri=resp["calendar_uri"], obj_uid=object_uid)


@pytest.fixture(scope="package")
def pre_channel(request):
    resp = Services().conference.create(step=step)["data"][0]

    def delete():
        Services().conference.post_delete(item_id=resp["id"], step=step)

    request.addfinalizer(delete)

    return resp["channel_id"]


# ----------- #
# - PAYLOAD - #
# ----------- #

@pytest.fixture(scope="package")
def pl_call_history(users_scan):
    current_time = round(time.time(), ndigits=3)
    payload = dict(
        organizer=users_scan["owner"][-1],
        invitee=users_scan["member"][-1],
        room_url=f"https://www.floware.com/meeting{random_util.random_int_by_len()}",
        room_id=obj_uid(),
        call_start_time=current_time,
        call_end_time=current_time,
        call_status=random.choice((1, 2, 3, 4)),
        call_type=random.choice((1, 2)),
        attendees=[dict(email=users_scan["member"][-1])],
        is_owner=1,
    )

    return payload


@pytest.fixture(scope="package")
def pl_manual_rules(headers, data):
    payload = dict(
        name=f"auto763e90.mrs_{random_util.random_fake_username()}",
        match_type=random.choice((0, 1)),
        order_number=random_util.random_float_min_max(-9999999999.99999, 9999999999.99999),
        conditions=[dict(condition=6, operator=3, value=random_util.random_word())],
        destinations=[{"action": 1, "value": "Omni"}],
    )

    return payload


@pytest.fixture(scope="package")
def pl_metadata(fake_user, data):
    emails = [data.user, fake_user(domain="@gmail.com")]
    payload = dict(object_type=objs["GMAIL"], object_uid=random_util.random_str_by_len(16))
    metadata = {'from': [{'email': emails[0]}], 'to': [{'email': emails[-1]}], 'snippet': random_util.random_sentence()}
    trackings = dict(emails=[dict(email=emails[0])], message_id=str(uuid.uuid1()))
    return dict(
        metadata=metadata | payload,
        trackings=trackings | payload
    )


@pytest.fixture(scope="package")
def pl_platform_setting(headers, data, ):
    payload = dict(
        app_version=f"0.{random_util.random_int_min_max(1, 100)}.{random_util.random_int_by_len(5)}",
        data_setting=dict(confirm_delete=random_util.random_int_by_len()),
    )
    return payload


@pytest.fixture(scope="package")
def pl_histories(pre_collection, data):
    calendar_uri = pre_collection["calendar_uri"]
    pl = dict(
        action=4,
        source_object_type=data.object_types.dav.CONTACT,
        destination_object_type=data.object_types.dav.EVENT,
        source_object_uid=obj_uid(),
        destination_object_uid=obj_uid(),
    )
    payload = dict(
        **pl, source_object_href=obj_href(pl["source_object_type"], data.user, calendar_uri, pl["source_object_uid"]),
        destination_object_href=obj_href(
            pl["destination_object_type"], data.user, calendar_uri, pl["destination_object_uid"]
        )
    )
    return payload


# -------- #
# - FLOW - #
# -------- #

@pytest.fixture(scope="package")
def flow_trashes(request_full):
    sv = Services().trashes

    def _handler():
        # object
        request_full(sv.url, sv.url_delete, sv.required(object_uid=obj_uid(), object_type=objs["TODO"]), put=False)
        # collection
        collection_id = Services().collections.create(step=step)["data"][0]['id']
        item_id = sv.post(dict(data=[sv.required(collection_id)]), step=step)["data"][0]["id"]
        sv.post_recover(item_id=item_id, step=step)

        request_full(sv.url, sv.url_delete, sv.required(collection_id), put=False)

    return _handler


@pytest.fixture(scope="package")
def flow_kanbans(pre_collection):
    sv = Services().kanbans
    sv_kc = Services().kanban_cards

    def _handler():
        kanban_id = sv.create(pre_collection["id"], step=step)["data"][0]["id"]
        sv.put(dict(data=[sv.full_params(id=kanban_id)]), step=step)
        kanban_card = sv_kc.post(dict(data=[sv_kc.required(kanban_id, obj_uid(), obj_url)]), step=step)["data"][0]
        sv_kc.post_delete(item_id=kanban_card["id"], step=step)
        sv_kc.post_delete(item_id=kanban_id, step=step)

    return _handler


@pytest.fixture(scope="package")
def flow_collection_comments(pre_collection):
    sv_cmt = Services().collection_comments
    sv_file = Services().files_comment

    def _handler():
        payload = sv_cmt.required(pre_collection["id"], pre_collection["obj_uid"], obj_url)
        comment_id = sv_cmt.post(dict(data=[payload]), step=step)["data"][0]["id"]
        sv_cmt.put(dict(data=[dict(id=comment_id, comment="updated")]), step=step)

        # file comment
        pl_files = sv_file.required(comment_id, FILES[random.choice(list(FILES.keys()))])
        file_uid = sv_file.post_upload(pl_files, step=step)["data"]["uid"]
        sv_file.post_delete(uid=file_uid, step=step)
        sv_cmt.post_delete(item_id=comment_id, step=step)

    return _handler


@pytest.fixture(scope="package")
def flow_collection_histories(pre_collection):
    def _handler():
        pl_hitories = Services().collection_histories.required(
            pre_collection["id"], obj_url, pre_collection["obj_uid"]
        )
        history_data = Services().collection_histories.post(dict(data=[pl_hitories]), step=step)["data"][0]

        collection_2 = Services().collections.create(type=3, step=step)["data"][0]
        pl_activities = Services().collection_activities.required(
            collection_activity_id=history_data["collection_activity_id"],
            collection_id=collection_2["id"],
            object_uid=obj_uid(),
            content="content"
        )
        Services().collection_activities.put(dict(data=[pl_activities]), step=step)

    return _handler


@pytest.fixture(scope="package")
def flow_url_members(pre_collection, users_scan):
    member, _ = users_scan["member"]

    def _handler():
        payload = Services().url_members.required(pre_collection["id"])
        urls = Services(member).url_members.post(dict(data=[payload]), step=step)["data"][0]
        pl_link = Services().linked_collection_object_members.model.required(pre_collection["id"], urls["uid"], obj_url)
        Services(member).linked_collection_object_members.post(dict(data=[pl_link]), step=step)
        Services(member).url_members.put(dict(data=[payload | dict(id=urls["id"])]), step=step)
        Services(member).url_members.post_delete(dict(data=[payload | dict(id=urls["id"])]))

    return _handler


@pytest.fixture(scope="package")
def flow_trash_members(pre_collection, users_scan, data):
    member, _ = users_scan["member"]
    object_uid = obj_uid()
    obj_type = objs["TODO"]

    def _handler():
        pl_link = Services().linked_collection_object_members.model.required(pre_collection["id"], object_uid, obj_type)
        Services(member).linked_collection_object_members.post(dict(data=[pl_link]), step=step)
        payload = Services().trash_members.model.required(
            object_uid=object_uid, object_type=obj_type,
            object_href=obj_href(obj_type, data.user, pre_collection["calendar_uri"], object_uid)
        )
        Services(member).trash_members.post(dict(data=[payload]), step=step)

    return _handler


# -----------------------


@pytest.fixture(scope="package")
def dynamic_fixture(
        logger, pl_call_history, pl_histories, pl_manual_rules, pl_metadata, pl_platform_setting,
        flow_kanbans, flow_collection_histories, flow_trash_members,
        flow_trashes, flow_collection_comments, flow_url_members,
        data, api_request, request_full, pre_collection, users_scan, pre_channel,
):
    member, member_email = users_scan["member"]
    url = data.url

    def _handler(endpoint):
        logger.info(f"- API {endpoint!r}")
        match endpoint:
            case "api_last_modified":
                Services().api_last_modifed.put(dict(data=[Services().api_last_modifed.required()]), step=step)

            case "call_history":
                resp = api_request(url.call_history, payload=pl_call_history)["data"][0]
                api_request(url.call_history_delete, "delete", pl_del=dict(id=resp["id"], room_id=resp["room_id"]))

            case "clouds":
                request_full(url.clouds, url.clouds_delete, dict(bookmark_data=random_util.random_str_by_len()))

            case "collection_comments":
                flow_collection_comments()

            case "collection_histories":
                flow_collection_histories()

            case "collections":
                sv = Services().collections
                request_full(sv.url, sv.url_delete, sv.required())

            case "collections_instance_member":
                sv = Services().collections_instance_member.endpoint
                payload = sv.required(pre_collection["id"])
                request_full(sv.url, sv.url_delete, payload, user_headers=member)

            case "conference":
                sv = Services().conference
                sv.post_send_invite(dict(data=sv.invite_send_required(invitee=member_email)), step=step)
                sv.post_reply_invite(dict(data=sv.invite_reply_required(invitee=member_email)), step=step)
                request_full(sv.url, sv.url_delete, sv.required())

            case "conference_chat":
                sv = Services().conference_chat
                request_full(sv.url, sv.url_delete, sv.required(pre_channel), pl_put=dict(message_text="db write"))

            case "conference_history":
                sv = Services().conference_history
                request_full(sv.url, sv.url_delete, sv.required(channel_id=pre_channel))

            case "conference_members":
                sv = Services().conference_members
                conf_mem = sv.post(dict(data=[sv.required(pre_channel, member_email)]), step=step)["data"]
                sv.put(dict(data=[dict(id=conf_mem[0]["id"], is_creator=0)]), step=step)
                sv.put_remove(item_id=conf_mem[0]["id"], step=step)

            case "device_token":
                sv = Services().devicetoken
                device_token = sv.post(dict(data=sv.required(device_type=0)), step=step)["data"]["device_token"]
                sv.put(dict(data=sv.required(device_type=device_token)), step=step)
                sv.post_delete(device_token=device_token, step=step)

            case "histories":
                request_full(url.histories, url.histories_delete, pl_histories, put=False)

            case "kanbans":
                flow_kanbans()

            case "linked_collection_object_members":
                sv = Services().linked_collection_object_members
                payload = sv.required(pre_collection["id"], obj_uid(), objs["TODO"])
                request_full(sv.url, sv.url_delete, payload, put=False, user_headers=member)

            case "linked_collection_objects":
                sv = Services().linked_collection_objects
                payload = sv.required(pre_collection["id"], obj_uid(), objs["TODO"])
                request_full(sv.url, sv.url_delete, payload, put=False)

            case "linked_objects":
                sv = Services().linked_objects
                payload = sv.required(obj_uid(), obj_url, obj_uid(), objs.CONFERENCING)
                request_full(sv.url, sv.url_delete, payload, put=False)

            case "manual_rules":
                request_full(url.manual_rules, url.manual_rules_delete, pl_manual_rules)

            case "metadata_emails":
                request_full(
                    url.metadata_emails, url.metadata_emails_delete, pl_metadata["metadata"],
                    pl_put=dict(subject=random_util.random_title())
                )

            case "platform_setting":
                _id = api_request(url.platform_setting, payload=pl_platform_setting, array=False)["data"]["id"]
                api_request(url.platform_setting, "put", pl_platform_setting, _id, array=False)

            case "recent_objects":
                payload = dict(object_type=objs["CONTACT"], object_uid=obj_uid(), object_href="object_href")
                request_full(url.recent_objects, url.recent_objects_delete, payload, put=False)

            case "share_members":
                collection = Services().collections.create(type=3, step=step)["data"][0]
                resp = Services().share_members.create(
                    collection_id=collection["id"], calendar_uri=collection["calendar_uri"],
                    shared_email=member_email, step=step
                )
                Services(member).share_members.answer(collection_id=collection["id"], step=step)
                Services().share_members.put_un_share(dict(data=[dict(id=resp["data"][0]["id"])]), step=step)

            case "suggested_collections":
                sv = Services().suggested_collections
                payload = sv.required(pre_collection["id"])
                request_full(sv.url, sv.url_delete, payload, pl_put=dict(frequency_used=123))

            case "subscriptions":
                Services().subscription.post(dict(data=Services().subscription.full_params()), step=step)

            case "system_collections":
                sv = Services().system_collections
                request_full(sv.url, sv.url_delete, sv.required())

            case "third_party_account":
                sv = Services().third_party_account
                request_full(sv.url, sv.url_delete, sv.required())

            case "trackings":
                request_full(url.trackings, url.trackings_delete, pl_metadata["trackings"])

            case "trash_members":
                flow_trash_members()

            case "trashes":
                return flow_trashes()

            case "url_members":
                flow_url_members()

            case "urls":
                request_full(Services().urls.url, Services().urls.url_delete, Services().urls.model.required())

            case "user_profile":
                Services().user_profile.put(dict(data=Services().user_profile.required()), step=step)

    return _handler
