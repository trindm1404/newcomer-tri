import random
import time
import uuid

import pytest
import requests

from src.consts.steps_definition import TEST, CLEAN, PREREQUISITE
from src.models.backend import devicetoken_model
from src.routes.base import Services
from src.utils import random_util, response_util, string_util
from src.utils.response_util import XRequests, catch_result_failed

CODE_CREATED = requests.status_codes.codes.created
CODE_OK = requests.status_codes.codes.ok

DEVICE_USER_01 = "mem0"


@pytest.fixture(scope="package")
def schema_devicetoken(json_schema):
    return dict(
        success=json_schema(sub_schema_dir="devicetoken"),
        single_error=json_schema()["schema_general_single_error"],
    )


@pytest.fixture(scope="function")
def devicetoken_req_params():
    # devicetoken_required_params
    def _handler(device_token="", device_type=None, **kwargs):
        return Services().devicetoken.model.required(
            device_token=device_token, device_type=device_type, **kwargs
        )

    return _handler


@pytest.fixture(scope="function")
def devicetoken_full_params(devicetoken_req_params):
    def _handler(device_token="", device_type=None, **kwargs):
        payload = Services().devicetoken.model.full_params(
            device_token=device_token, device_type=device_type, **kwargs
        )

        return payload

    return _handler


@pytest.fixture(scope="function")
def put_devicetoken_full_params():
    def _handler(device_token="", **kwargs):
        payload = Services().devicetoken.model.put_full_params(
            device_token=device_token, **kwargs
        )

        return payload

    return _handler


@pytest.fixture
def create_devicetoken(
        devicetoken_full_params,
        post_devicetoken,
):
    def handler(amount=1):
        devicetoken_list = dict(data=[])
        for _ in range(amount):
            payload = dict(data=devicetoken_full_params())
            resp_data = post_devicetoken(payload, step=PREREQUISITE)["data"]
            devicetoken_list["data"].append(resp_data)
        return devicetoken_list

    return handler


@pytest.fixture
def check_devicetoken_created_data(data):
    @catch_result_failed
    def _handler(response, payload, is_get=False):
        payload_default = dict(
            status_app_run=0,
            device_env=0,
            env_silent=0,
            cert_env=0,
            time_sent_silent=0,
            time_received_silent=0
        )
        new_payload = payload_default | payload.get("data", payload)
        new_data = response["data"]

        if is_get:
            new_payload.pop("ref", None)

        payload_data = new_payload if isinstance(new_payload, list) else [new_payload]
        new_data = new_data if isinstance(new_data, list) else [new_data]
        updated_date_actual = sorted((item["updated_date"] for item in new_data))
        updated_date_expected = sorted((
            item["updated_date"] for item in new_data if item["updated_date"] == item["created_date"]
        ))

        result = [
            response_util.check_payload_contains(new_data, payload_data, api_info="payload"),
            response_util.check_data_equals(
                updated_date_actual, updated_date_expected, api_info="updated_date"
            ),
            response_util.check_duplicate_data(
                new_data, ["created_date"]
            )
        ]
        return all(result)

    return _handler


@pytest.fixture
def check_devicetoken_updated_data():
    @catch_result_failed
    def _handler(response, payload, old_data, is_get=False):
        result = []
        new_payload = old_data | payload.get("data", payload)
        new_data = response["data"]

        payload_data = new_payload if isinstance(new_payload, list) else [new_payload]
        new_data = new_data if isinstance(new_data, list) else [new_data]

        for idx, item in enumerate(payload_data):
            item.pop("time_received_silent", None)
            item.pop("updated_date", None)
            item.pop("ref", None)
            if item.pop("replied", None):
                result.append(response_util.check_data_not_equals(
                    new_data[idx]["time_received_silent"], new_data[idx]["time_sent_silent"]
                ))
                item.pop("time_received_silent", None)

        updated_date_actual = sorted((item["updated_date"] for item in new_data))
        updated_date_expected = sorted((
            item["updated_date"] for item in new_data if item["updated_date"] > item["created_date"]
        ))

        result.extend([
            response_util.check_payload_contains(new_data, payload_data, api_info="payload"),
            response_util.check_data_equals(
                updated_date_actual, updated_date_expected, api_info="updated_date"
            ),
            response_util.check_duplicate_data(
                new_data, ["created_date"]
            )
        ])

        return all(result)

    return _handler


@pytest.fixture
def check_devicetoken_deleted_data(logger):
    @catch_result_failed
    def _handler(response, payload):
        logger.info("--- Check deleted data ---")
        new_payload = payload.get("data", payload)
        new_data = response["data"]

        result = [
            response_util.check_payload_contains(
                new_data, new_payload, api_info="payload"
            )
        ]

        return all(result)

    return _handler


@pytest.fixture(scope="package")
def post_devicetoken(data, headers, schema_devicetoken, request, delete_devicetoken):
    def handler(
            payload,
            headers=headers,
            *,
            check_code=CODE_CREATED,
            schema="",
            step=TEST,
    ):
        if not schema and step == TEST:
            schema = schema_devicetoken["success"][f"post_{check_code}"]
        resp_return = Services(headers).devicetoken.post(
            payload, step=step, check_code=check_code, schema=schema)

        def delete():
            delete_devicetoken(
                payload=dict(data=dict(device_token=resp_return["data"]["device_token"])), step=CLEAN)

        if resp_return["data"]:
            request.addfinalizer(delete)

        return resp_return

    return handler


@pytest.fixture(scope="package")
def put_devicetoken(data, headers, schema_devicetoken):
    def handler(
            payload,
            headers=headers,
            *,
            check_code=CODE_OK,
            schema="",
            step=TEST,
    ):
        if not schema and step == TEST:
            schema = schema_devicetoken["success"][f"put_{check_code}"]
        return Services(headers).devicetoken.put(
            payload, step=step, check_code=check_code, schema=schema
        )

    return handler


@pytest.fixture(scope="package")
def delete_devicetoken(data, headers, schema_devicetoken):
    """post_delete_devicetoken"""

    def handler(
            payload=None,
            headers=headers,
            *,
            check_code=CODE_OK,
            schema="",
            step=TEST,
            device_token=None
    ):
        if not payload:
            payload = dict(data=dict(device_token=device_token))
        if not schema and step == TEST:
            schema = schema_devicetoken["success"][f"delete_{check_code}"]
        return Services(headers).devicetoken.post_delete(
            payload, step=step, check_code=check_code, schema=schema
        )

    return handler


@pytest.fixture(scope="package")
def get_devicetoken(data, headers, schema_devicetoken):
    def handler(
            params,
            headers=headers,
            *,
            check_code=CODE_OK,
            schema="",
            schema_type="data",
            step=TEST
    ):
        if not schema and step == TEST:
            schema = schema_devicetoken["success"][f"get_{check_code}"][schema_type]
        return Services(headers).devicetoken.get(
            params, step=step, check_code=check_code, schema=schema
        )

    return handler


@pytest.fixture(scope="package")
def post_revoke(data, new_revoke_token):
    def _handler(payload, header='', /, *, params='', step=TEST, check_code=CODE_OK, schema=''):
        return XRequests.post(
            url=data.url.revoke, headers=header or new_revoke_token(), json=payload, params=params,
            step=step, check_code=check_code, schema=schema)

    return _handler


@pytest.fixture(scope="package")
def new_revoke_token(data, access_token):
    def handler(*, username=DEVICE_USER_01, device_uid="", app_id=data["app_id"]):
        token, _ = access_token(
            user=f"{data.username}_{username}",
            device_uid=device_uid or str(uuid.uuid1()),
            app_id=app_id)
        return token

    return handler


# ----------- #
# Send invite #
# ----------- #

flo_app = "ipad"


@pytest.fixture(scope="session")
def user_conf(access_token):
    """user_conference"""
    return access_token(app_id=flo_app)


@pytest.fixture(scope="session")
def user_conf_members(data, user_conf, access_token):
    """user_conference_members"""
    return dict(
        owner_user=user_conf,
        member_user_1=access_token(user=f"{data.member_prefix}1", app_id=flo_app),
    )


@pytest.fixture(scope="session")
def user_conf_group(data, user_conf_members, access_token):
    """user_conference_group"""
    return dict(
        **user_conf_members,
        member_user_2=access_token(user=f"{data.member_prefix}2", app_id=flo_app),
    )


@pytest.fixture(scope="package")
def create_device_token(data, request, delete_device_token, logger, runtime_profile):
    env = str(runtime_profile["env"])
    payload = devicetoken_model.devicetoken_list_for_voip()

    def handler(headers):
        resp_device_token = XRequests.post(
            data.url.devicetoken,
            headers=headers,
            json=dict(
                data=dict(
                    device_token=random_util.random_str_by_len(64),
                ) | payload[env.replace("40", "")][flo_app]
            ),
            step=PREREQUISITE, check_code=201)

        request.addfinalizer(lambda: delete_device_token(resp_device_token["data"]["device_token"], headers))
        return response_util.response_common_data(resp_device_token)

    return handler


@pytest.fixture(scope="package")
def delete_device_token(data):
    def handler(device_token, headers):
        XRequests.post(
            data.url.devicetoken_delete,
            headers=headers,
            json=dict(
                data=dict(
                    device_token=device_token,
                )
            ),
            step=CLEAN, check_code=200)

    return handler


@pytest.fixture(scope="function")
def devicetoken_send_invite_params(data):
    def _handler(
            organizer=None, invitee=None, meeting_url=None, meeting_id=None, invite_status=None, call_type=None,
            **kwargs
    ):
        organizer = organizer or data.user
        if invitee is not None:
            invitee = [invitee] if not isinstance(invitee, list) else invitee
            invitee = [dict(email=inv) for inv in invitee]
        else:
            invitee = [dict(email=f"{data.member_prefix}1{data.domain}")]
        meeting_id = meeting_id or str(uuid.uuid1())
        payload = dict(
            organizer=organizer,
            invitee=invitee,
            room_url=meeting_url or f"wss://signal.m3.as1.app.chime.aws/control/{meeting_id}",
            room_id=meeting_id,
            invite_status=invite_status or 1,
            call_type=call_type or random.choice((1, 2)),
        )

        return payload | kwargs

    return _handler


@pytest.fixture(scope="package")
def conf_send_invite(data, headers, schema_devicetoken):
    """post_conference_send_invite"""

    def _handler(
            payload,
            /,
            *,
            step=TEST,
            check_code=CODE_CREATED,
            schema="",
            user_headers=headers
    ):
        if not schema and step == TEST:
            schema = schema_devicetoken["success"][f"post_{check_code}_send_invite"]

        return XRequests.post(
            url=data.url.devicetoken_send_invite,
            headers=user_headers,
            json=payload,
            step=step, check_code=check_code, schema=schema)

    return _handler


@pytest.fixture(scope="package", autouse=True, name=string_util.unique_uuid1())
def clean_device_token(logger, runtime_profile, get_devicetoken, delete_devicetoken):
    """Clean data: device token from "time_clean" days ago"""
    yield
    if not runtime_profile['clean_data']:
        return
    resp_get = get_devicetoken(
        dict(page_size=50, modified_lt=round(time.time(), ndigits=3) - runtime_profile["time_clean"]), step=CLEAN
    )["data"]
    id_list = [item["device_token"] for item in resp_get]

    logger.info(f"Delete {len(id_list)} device token after testing")
    # Clean all collected data
    for item in id_list:
        delete_devicetoken(payload=dict(data=dict(device_token=item)), step=CLEAN)
