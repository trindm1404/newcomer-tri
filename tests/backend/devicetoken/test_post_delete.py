import uuid

import allure
import pytest

from src.utils import response_util

"""
Author: Quang Bui
"""

pytestmark = [
    allure.parent_suite("[Flo Mobile] Device Token"),
    allure.suite("POST /devicetoken/delete"),
    pytest.mark.user6,
    pytest.mark.ft_oauth2_0,
    pytest.mark.ft_conferencing_0,
]

worker_time_sleep = 5


# -------- #
# POSITIVE #
# -------- #


@pytest.mark.basic
@pytest.mark.load_test
def test_positive_full_params(create_devicetoken, delete_devicetoken):
    device_token = create_devicetoken()["data"][0]["device_token"]

    payload = dict(data=dict(device_token=device_token))
    resp = delete_devicetoken(payload)
    response_util.check_payload_equals(resp["data"], payload["data"])


def test_positive_junk_params(create_devicetoken, delete_devicetoken):
    device_token = create_devicetoken()["data"][0]["device_token"]

    payload = dict(data=dict(device_token=device_token))
    payload_junk = dict(junk_param="shutdown -h now", invalid=123)
    payload_full = dict(data=payload["data"] | payload_junk)
    resp = delete_devicetoken(payload_full)
    response_util.check_payload_equals(resp["data"], payload["data"])
    response_util.check_payload_not_contains(resp["data"], payload_junk)


# -------- #
# NEGATIVE #
# -------- #


def test_negative_empty_payload(schema_devicetoken, delete_devicetoken, logger):
    payload = dict(data={})

    resp_error = delete_devicetoken(
        payload,
        check_code=400,
        schema=schema_devicetoken["single_error"],
    )["error"]
    error = dict(
        code="validationFailed",
        message="data is invalid",
        attributes={},
    )
    response_util.check_payload_equals(resp_error, error)


def test_negative_data_as_array(schema_devicetoken, delete_devicetoken, logger):
    payload = dict(data=[dict(device_token=str(uuid.uuid1()))])

    resp_error = delete_devicetoken(
        payload,
        check_code=400,
        schema=schema_devicetoken["single_error"],
    )["error"]
    error = dict(
        code="badRequest",
        message="data must be an object",
        attributes=payload["data"],
    )
    response_util.check_payload_equals(resp_error, error)


def test_negative_missing_each_required_params(
    logger, schema_devicetoken, post_devicetoken
):
    param = "device_token"
    payload = dict(data=dict(device_token=str(uuid.uuid1())))
    payload["data"].pop(param)

    msg = dict(
        device_token="data is invalid",
    )

    resp_error = post_devicetoken(
        payload,
        check_code=400,
        schema=schema_devicetoken["single_error"],
    )["error"]

    error = dict(code="validationFailed", message=msg[param], attributes=dict())

    response_util.check_payload_equals(resp_error, error)


def test_negative_required_param_with_empty_value(
    logger, schema_devicetoken, delete_devicetoken
):
    param = "device_token"
    payload = dict(data=dict(device_token=str(uuid.uuid1())))
    payload["data"][param] = None

    msg = dict(
        device_token="device_token must be a string",
    )

    resp_error = delete_devicetoken(
        payload,
        check_code=400,
        schema=schema_devicetoken["single_error"],
    )["error"]

    error = dict(
        code="validationFailed", message=msg[param], attributes={f"{param}": None}
    )

    response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_device_token(
    logger, schema_devicetoken, devicetoken_req_params, delete_devicetoken
):
    param = "device_token"
    msg_1 = f"{param} must be a string"
    msg_2 = "Bad Request"

    error_list = (
        ("🤪-aa-🤪", msg_2),
        (dict(id=90), msg_1),
        ([11, 2, 3], msg_1),
        (True, msg_1),
        (1.1, msg_1),
        (-2.3, msg_1),
        (-1, msg_1),
        (5, msg_1),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=dict(device_token=str(uuid.uuid1())))
        payload["data"][param] = value

        resp_error = delete_devicetoken(
            payload,
            check_code=400,
            schema=schema_devicetoken["single_error"],
        )["error"]

        error = dict(
            code="badRequest" if value == "🤪-aa-🤪" else "validationFailed",
            message=msg,
            attributes=payload["data"] if value == "🤪-aa-🤪" else {f"{param}": value},
        )

        response_util.check_payload_equals(resp_error, error)


# ---------- #
# PERMISSION #
# ---------- #


def test_negative_using_access_token_another_account(
    data, headers_another, schema_devicetoken, create_devicetoken, delete_devicetoken
):
    another_headers = headers_another

    device_token = create_devicetoken()["data"][0]["device_token"]
    payload = dict(data=dict(device_token=device_token))

    resp = delete_devicetoken(
        payload,
        another_headers,
        check_code=400,
        schema=schema_devicetoken["single_error"],
    )
    response_util.check_payload_equals(
        resp["error"],
        dict(
            code="deviceTokenDoesNotExist",
            message="The item does not exist",
            attributes=payload["data"],
        ),
    )
