import random
import uuid

import allure
import pytest

from src.consts import suites
from src.consts.project import RESOURCES_PEM_DIR
from src.consts.steps_definition import TEST
from src.utils import random_util, response_util, encrypt_util, string_util, DotDict
from src.utils.response_util import XRequests

"""
Author: Lam Tran
Checklist
---------
POSITIVE
- All registered app ids
- Full payload
- Only required params in payload
- Input long length value into param
- Really long IP value
- Wrong IP format
- Junk fields in payload
- Junk query fields

NEGATIVE
- Wrong data type for params on header/payload
- Content-Type is not application/json
- Junk field on header/payload
- Input long length value into param
- Wrong public key
- Missing public key
- Missing encrypt
- Cross app_id
- Cross device_id
- Another app_id and device_id
"""

pytestmark = [
    allure.parent_suite(suites.SUT_OAUTH2),
    allure.suite("POST /token"),
    pytest.mark.user0,
    pytest.mark.ft_oauth2_0
]


# ---------#
# POSITIVE #
# ---------#

@pytest.mark.basic
def test_positive_login_with_required_params(data, post_token, token_req_params, json_schema):
    payload = dict(
        token_req_params(user=data.user)
    )
    _schema = json_schema(sub_schema_dir="oauth2")["post_200_token"]
    post_token(payload, schema=_schema)


@pytest.mark.basic
def test_positive_login_with_full_params(data, post_token, token_req_params, json_schema):
    payload = dict(
        token_req_params(user=data.user),
        ip="216.58.220.196"
    )
    _schema = json_schema(sub_schema_dir="oauth2")["post_200_token"]
    post_token(payload, schema=_schema)


@pytest.mark.basic
def test_positive_login_with_full_params_header(data, token_req_params, json_schema):
    _headers = {
        "device_uid": data["device_uid"],
        "app_id": data["app_id"],
        "user-agent": random_util.random_str_by_len(20),
        "Content-Type": "application/json"
    }
    payload = token_req_params(user=data.user)
    _schema = json_schema(sub_schema_dir="oauth2")["post_200_token"]
    XRequests.post(
        url=data.url.token,
        json=payload,
        headers=_headers,
        step=TEST, check_code=200, schema=_schema)


def test_positive_login_with_out_of_boundary_ip_length(data, post_token, token_req_params, json_schema):
    payload = dict(
        token_req_params(user=data.user),
        ip=random_util.random_str_by_len(100)
    )
    _schema = json_schema(sub_schema_dir="oauth2")["post_200_token"]
    post_token(
        payload,
        schema=_schema
    )


def test_positive_login_with_wrong_ip_format(data, post_token, token_req_params, json_schema):
    payload = dict(
        token_req_params(user=data.user),
        ip="216.58.220.196.んじゃ受けた😁😳👍"
    )
    _schema = json_schema(sub_schema_dir="oauth2")["post_200_token"]
    post_token(
        payload,
        schema=_schema
    )


def test_positive_login_with_payload_has_junk_fields(data, post_token, token_req_params, json_schema):
    payload = dict(
        token_req_params(user=data.user),
        data=[token_req_params()],
        _="shutdown -h now"
    )
    _schema = json_schema(sub_schema_dir="oauth2")["post_200_token"]
    post_token(
        payload,
        schema=_schema
    )


def test_positive_login_with_junk_query_params(data, token_req_params, json_schema):
    _headers = {
        "device_uid": data["device_uid"],
        "app_id": data["app_id"]
    }
    payload = token_req_params(user=data.user)
    _schema = json_schema(sub_schema_dir="oauth2")["post_200_token"]
    XRequests.post(
        url=data.url.token,
        headers=_headers,
        json=payload,
        params=dict(abc=123, xyz="shutdown -h now"),
        step=TEST, check_code=200, schema=_schema)


def test_positive_login_user_multiple_times(data, post_token, token_req_params):
    payload = token_req_params(user=data.user)
    for _ in range(20):
        post_token(
            payload,
            device_uid=str(uuid.uuid4()),
            app_id=random.choice(list(data["app_ids"].keys()))
        )


# ---------#
# NEGATIVE #
# ---------#

def test_negative_login_with_empty_payload(post_token, json_schema):
    _schema = json_schema()["schema_general_single_error"]
    payload = dict()
    resp = post_token(payload, check_code=400, schema=_schema)
    response_util.check_payload_contains(
        resp["response_json"],
        dict(
            code="badRequest",
            message="grant_type is required",
        ),
        key="error",
    )


def test_negative_login_with_invalid_username(post_token, json_schema, token_req_params):
    _schema = json_schema()["schema_general_single_error"]
    payload = dict(token_req_params(user="invalid_username😁😳👍"))
    resp = post_token(payload, check_code=401, schema=_schema)
    response_util.check_payload_contains(
        resp["response_json"],
        dict(
            code="badRequest",
            message="username must be a valid email",
        ),
        key="error",
    )


def test_negative_login_with_username_does_not_exist(post_token, json_schema, token_req_params):
    _schema = json_schema()["schema_general_single_error"]
    payload = dict(token_req_params())
    resp = post_token(payload, check_code=401, schema=_schema)
    response_util.check_payload_contains(
        resp["response_json"],
        dict(
            code="badRequest",
            message="Login failed. Username or password invalid",
        ),
        key="error",
    )


def test_negative_login_with_empty_user_name(data, post_token, json_schema, public_key):
    _schema = json_schema()["schema_general_single_error"]
    payload = dict(
        username="",
        password=encrypt_util.encrypt_rsa_base64(data["password"], public_key),
        grant_type="password",
    )
    resp = post_token(payload, check_code=400, schema=_schema)
    response_util.check_payload_contains(
        resp["response_json"],
        dict(
            code="badRequest",
            message="username is not allowed to be empty",
        ),
        key="error",
    )


def test_negative_login_with_username_wrong_domain(data, post_token, json_schema, token_req_params, public_key):
    _schema = json_schema()["schema_general_single_error"]
    payload = dict(token_req_params(user=f"{data.user_prefix}{random_util.random_fake_username()}@abc.test"))
    resp = post_token(payload, check_code=401, schema=_schema)
    response_util.check_payload_contains(
        resp["response_json"],
        dict(
            code="badRequest",
            message="Login failed. Username or password invalid",
        ),
        key="error",
    )


def test_negative_login_with_invalid_password(data, post_token, json_schema, token_req_params):
    _schema = json_schema()["schema_general_single_error"]
    payload = dict(token_req_params(user=data.user, password="invalid_password😁😳👍"))
    resp = post_token(payload, check_code=401, schema=_schema)
    response_util.check_payload_contains(
        resp["response_json"],
        dict(
            code="badRequest",
            message="Login failed. Username or password invalid",
        ),
        key="error",
    )


def test_negative_login_with_empty_password(data, post_token, json_schema):
    schema = json_schema()["schema_general_single_error"]
    payload = dict(
        username=data.user,
        password="",
        grant_type="password",
    )
    resp = post_token(payload, check_code=400, schema=schema)
    response_util.check_payload_contains(
        resp["response_json"],
        dict(
            code="badRequest",
            message="password is not allowed to be empty",
        ),
        key="error",
    )


def test_negative_login_with_invalid_grant_type(data, post_token, json_schema, token_req_params):
    schema = json_schema()["schema_general_single_error"]
    payload = dict(token_req_params(user=data.user))
    payload.update(grant_type="abc😁😳👍")
    resp = post_token(payload, check_code=400, schema=schema)
    response_util.check_payload_contains(
        resp["response_json"],
        dict(
            code="badRequest",
            message="grant_type must be [password]",
        ),
        key="error",
    )


@pytest.mark.parametrize("params", ["username", "password", "grant_type"])
def test_negative_missing_required_params_in_payload(data, post_token, json_schema, token_req_params, params):
    schema = json_schema()["schema_general_single_error"]
    payload = dict(token_req_params(user=data.user))
    del payload[params]
    resp = post_token(payload, check_code=400, schema=schema)
    response_util.check_payload_contains(
        resp["response_json"],
        dict(
            code="badRequest",
            message=f"{params} is required",
        ),
        key="error",
    )


def test_negative_username_start_with_number(data, post_token, json_schema, token_req_params):
    schema = json_schema()["schema_general_single_error"]
    payload = dict(token_req_params(user=f"123{data.user}"))
    resp = post_token(payload, check_code=401, schema=schema)
    response_util.check_payload_contains(
        resp["response_json"],
        dict(
            code="badRequest",
            message="username must be a valid email",
        ),
        key="error",
    )


@pytest.mark.parametrize("length", [6, 32])
def test_negative_boundary_password(data, post_token, json_schema, token_req_params, length):
    schema = json_schema()["schema_general_single_error"]
    payload = dict(token_req_params(user=data.user, password=random_util.random_str_by_len(length)))
    resp = post_token(payload, check_code=401, schema=schema)
    response_util.check_payload_contains(
        resp["response_json"],
        dict(
            code="badRequest",
            message="Login failed. Username or password invalid",
        ),
        key="error",
    )


def test_negative_app_id(data, json_schema, token_req_params):
    schema = json_schema()["schema_general_single_error"]
    header = {
        "device_uid": data["device_uid"],
        "app_id": random_util.random_str_by_len(),
        "user-agent": random_util.random_str_by_len(20),
        "Content-Type": "application/json"
    }
    payload = token_req_params(user=data.user)
    resp = XRequests.post(
        url=data.url.token,
        json=payload,
        headers=header,
        step=TEST, check_code=400, schema=schema)
    response_util.check_payload_contains(
        resp,
        dict(
            code="badRequest",
            message="Invalid app_id",
        ),
        key="error",
    )


def test_negative_device_uid(data, json_schema, token_req_params):
    schema = json_schema()["schema_general_single_error"]
    header = {
        "app_id": data["app_id"],
        "user-agent": random_util.random_str_by_len(20),
        "Content-Type": "application/json"
    }
    payload = token_req_params(user=data.user)
    resp = XRequests.post(
        url=data.url.token,
        json=payload,
        headers=header,
        step=TEST, check_code=400, schema=schema)
    response_util.check_payload_contains(
        resp,
        dict(
            code="badRequest",
            message="device_uid is required",
        ),
        key="error",
    )


def test_negative_missing_authorization(data, post_token, json_schema, token_req_params):
    payload = dict(
        token_req_params(user=data.user)
    )
    access_token = post_token(payload)["data"]["access_token"]
    token_type = post_token(payload)["data"]["token_type"]
    device_uid = random_util.random_str_by_len(5)
    app_id = data["app_id"]

    get_bookmark_header = dict(
        device_uid=device_uid,
        app_id=app_id,
        Authorization=f"{token_type} {access_token}"
    )
    schema = json_schema()["schema_general_single_error"]
    resp = XRequests.get(
        url=data.url.urls,
        headers=get_bookmark_header,
        params=dict(page_size=1100, ids=random_util.random_int_by_len(7)),
        step=TEST, check_code=401, schema=schema)
    response_util.check_payload_contains(
        resp,
        dict(
            code="unauthorizedRequest",
            message="Unauthorized. Authorization info is undefined or the wrong format.",
        ),
        key="error",
    )


def test_negative_wrong_public_key(data, post_token, json_schema, load_file):
    schema = json_schema()["schema_general_single_error"]
    public_key = load_file(directory=RESOURCES_PEM_DIR, filename="invalid.pem", binary=True)
    payload = dict(
        username=data.user,
        password=encrypt_util.encrypt_rsa_base64(data["password"], public_key),
        grant_type="password",
    )
    resp = post_token(payload, check_code=401, schema=schema)
    response_util.check_payload_contains(
        resp,
        dict(
            code="badRequest",
            message="Login failed. Username or password invalid",
        ),
        key="error",
    )


def test_negative_raw_password(data, post_token, json_schema, token_req_params):
    schema = json_schema()["schema_general_single_error"]
    payload = dict(
        username=data.user,
        password=data["password"],
        grant_type="password",
    )
    resp = post_token(payload, check_code=401, schema=schema)
    response_util.check_payload_contains(
        resp,
        dict(
            code="badRequest",
            message="Login failed. Username or password invalid",
        ),
        key="error",
    )


def test_negative_customize_encrypted_password(data, post_token, json_schema, load_file):
    schema = json_schema()["schema_general_single_error"]
    public_key = load_file(directory=RESOURCES_PEM_DIR, filename="invalid.pem", binary=True)
    payload = dict(
        username=data.user,
        password=f"{encrypt_util.encrypt_rsa_base64(data['password'], public_key)}{random_util.random_str_by_len()}",
        grant_type="password",
    )
    resp = post_token(payload, check_code=401, schema=schema)
    response_util.check_payload_contains(
        resp,
        dict(
            code="badRequest",
            message="Login failed. Username or password invalid",
        ),
        key="error"
    )


def test_negative_missing_app_id(data, json_schema, token_req_params):
    schema = json_schema()["schema_general_single_error"]
    header = {
        "device_uid": data["device_uid"],
        "user-agent": random_util.random_str_by_len(20),
        "Content-Type": "application/json"
    }
    payload = token_req_params(user=data.user)
    resp = XRequests.post(
        url=data.url.token,
        json=payload,
        headers=header,
        step=TEST, check_code=400, schema=schema)
    response_util.check_payload_contains(
        resp,
        dict(
            code="badRequest",
            message="app_id is required",
        ),
        key="error",
    )


@pytest.mark.parametrize("app", ["ios", "ipad", "mac"])
def test_negative_cross_app_id(data, json_schema, token_req_params, post_token, res_yaml, app):
    payload = dict(
        token_req_params(user=data.user)
    )
    access_token = post_token(payload)["data"]["access_token"]
    token_type = post_token(payload)["data"]["token_type"]

    app_id = DotDict(res_yaml["app_ids"].items())[app]
    get_bookmark_header = dict(
        device_uid=data["device_uid"],
        app_id=string_util.decode_base64(app_id),
        Authorization=f"{token_type} {access_token}"
    )
    schema = json_schema()["schema_general_single_error"]
    resp = XRequests.get(
        url=data.url.urls,
        headers=get_bookmark_header,
        params=dict(page_size=1100, ids=random_util.random_int_by_len(7)),
        step=TEST, check_code=401, schema=schema)
    response_util.check_payload_contains(
        resp,
        dict(
            code="unauthorizedRequest",
            message="Unauthorized. Authorization info is undefined or the wrong format.",
        ),
        key="error",
    )


@pytest.mark.parametrize("app", ["ios", "ipad", "mac"])
def test_negative_another_app_id_and_device_id(data, json_schema, token_req_params, post_token, res_yaml, app):
    payload = dict(
        token_req_params(user=data.user)
    )
    access_token = post_token(payload)["data"]["access_token"]
    token_type = post_token(payload)["data"]["token_type"]

    app_id = DotDict(res_yaml["app_ids"].items())[app]
    get_bookmark_header = dict(
        device_uid=random_util.random_str_by_len(),
        app_id=string_util.decode_base64(app_id),
        Authorization=f"{token_type} {access_token}"
    )
    schema = json_schema()["schema_general_single_error"]
    resp = XRequests.get(
        url=data.url.urls,
        headers=get_bookmark_header,
        params=dict(page_size=1100, ids=random_util.random_int_by_len(7)),
        step=TEST, check_code=401, schema=schema)
    response_util.check_payload_contains(
        resp,
        dict(
            code="unauthorizedRequest",
            message="Unauthorized. Authorization info is undefined or the wrong format.",
        ),
        key="error",
    )
