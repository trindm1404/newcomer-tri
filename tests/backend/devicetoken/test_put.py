import time

import allure
import pytest

from src.models.backend.devicetoken_model import DeviceOptions
from src.utils import response_util

pytestmark = [
    allure.parent_suite("[Flo Mobile] Device Token"),
    allure.suite("PUT /devicetoken"),
    pytest.mark.user6,
    pytest.mark.ft_oauth2_0,
    pytest.mark.ft_conferencing_0,
]

worker_time_sleep = 5


# -------- #
# POSITIVE #
# -------- #
@pytest.mark.basic
def test_positive_required_params(
        create_devicetoken, put_devicetoken, check_devicetoken_updated_data
):
    resp_post_data = create_devicetoken()["data"][0]
    device_token = resp_post_data["device_token"]

    payload = dict(data=dict(device_token=device_token))
    resp_data = put_devicetoken(payload)
    response_util.check_data_greater_than(
        resp_data["updated_date"], resp_data["created_date"]
    )


@pytest.mark.basic
@pytest.mark.load_test
def test_positive_full_params(
        put_devicetoken_full_params,
        create_devicetoken,
        put_devicetoken,
        check_devicetoken_updated_data,
):
    resp_post_data = create_devicetoken()["data"][0]
    device_token = resp_post_data["device_token"]

    payload = dict(data=put_devicetoken_full_params(device_token=device_token))
    resp_data = put_devicetoken(payload)
    check_devicetoken_updated_data(resp_data, payload, resp_post_data)


def test_positive_readonly_params(
        put_devicetoken_full_params,
        create_devicetoken,
        put_devicetoken,
        check_devicetoken_updated_data,
):
    resp_post_data = create_devicetoken()["data"][0]
    device_token = resp_post_data["device_token"]

    payload = put_devicetoken_full_params(device_token=device_token)
    payload_readonly = dict(id=23, created_date=11, updated_date=90)
    payload_full = dict(data=payload | payload_readonly)
    resp_data = put_devicetoken(payload_full)
    check_devicetoken_updated_data(resp_data, payload, resp_post_data)
    response_util.check_payload_not_contains(resp_data, payload_readonly)


def test_positive_junk_params(
        put_devicetoken_full_params,
        create_devicetoken,
        put_devicetoken,
        check_devicetoken_updated_data,
):
    resp_post_data = create_devicetoken()["data"][0]
    device_token = resp_post_data["device_token"]

    payload = put_devicetoken_full_params(device_token=device_token)
    payload_junk = dict(junk_param="shutdown -h now", invalid=123)
    payload_full = dict(data=payload | payload_junk)
    resp_data = put_devicetoken(payload_full)
    check_devicetoken_updated_data(resp_data, payload, resp_post_data)
    response_util.check_payload_not_contains(resp_data, payload_junk)


@pytest.mark.parametrize(
    "param", ("status_app_run", "device_env", "env_silent", "cert_env")
)
def test_positive_enum_params(
        put_devicetoken_full_params,
        create_devicetoken,
        put_devicetoken,
        check_devicetoken_updated_data,
        param,
):
    field = param

    resp_post_data = create_devicetoken()["data"][0]
    device_token = resp_post_data["device_token"]
    values = dict(
        status_app_run=DeviceOptions.StatusAppRun().list_value(),
        device_env=DeviceOptions.DeviceEnv().list_value(),
        env_silent=DeviceOptions.EnvSilent().list_value(),
        cert_env=DeviceOptions.CertEnv().get_list_by_device_type(
            resp_post_data["device_type"]
        ),
    )

    for value in values[field]:
        payload = dict(data=dict(device_token=device_token) | {f"{field}": value})
        resp_data = put_devicetoken(payload)
        check_devicetoken_updated_data(resp_data, payload, resp_post_data)


def test_positive_param_replied(
        put_devicetoken_full_params,
        create_devicetoken,
        put_devicetoken,
        check_devicetoken_updated_data,
):
    field = "replied"
    values = dict(
        replied=[0, 1],
    )

    resp_post_data = create_devicetoken()["data"][0]
    device_token = resp_post_data["device_token"]

    for value in values[field]:
        payload = dict(data=dict(device_token=device_token) | {f"{field}": value})
        resp_data = put_devicetoken(payload)
        check_devicetoken_updated_data(resp_data, payload, resp_post_data)


@pytest.mark.parametrize("param", ("time_sent_silent", "time_received_silent"))
def test_positive_timestamp_params(
        put_devicetoken_full_params,
        create_devicetoken,
        put_devicetoken,
        check_devicetoken_updated_data,
        param,
):
    field = param
    resp_post_data = create_devicetoken()["data"][0]
    device_token = resp_post_data["device_token"]

    payload = dict(
        data=dict(device_token=device_token)
             | {f"{field}": round(time.time(), ndigits=3)}
    )
    resp_data = put_devicetoken(payload)
    check_devicetoken_updated_data(resp_data, payload, resp_post_data)


# -------- #
# NEGATIVE #
# -------- #


def test_negative_empty_payload(schema_devicetoken, put_devicetoken, logger):
    payload = dict(data={})

    resp_error = put_devicetoken(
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


def test_negative_data_as_array(
        schema_devicetoken, put_devicetoken_full_params, put_devicetoken, logger
):
    payload = dict(data=[put_devicetoken_full_params()])

    resp_error = put_devicetoken(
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


@pytest.mark.parametrize("param", ["device_token"])
def test_negative_missing_each_required_params(
        logger, schema_devicetoken, put_devicetoken_full_params, put_devicetoken, param
):
    payload = dict(data=put_devicetoken_full_params())
    payload["data"].pop(param)

    msg = dict(
        device_token="device_token must be a string",
    )

    resp_error = put_devicetoken(
        payload,
        check_code=400,
        schema=schema_devicetoken["single_error"],
    )["error"]

    error = dict(code="validationFailed", message=msg[param], attributes=dict())

    response_util.check_payload_equals(resp_error, error)


@pytest.mark.parametrize("param", ["device_token"])
def test_negative_required_param_with_empty_value(
        logger, schema_devicetoken, put_devicetoken_full_params, put_devicetoken, param
):
    payload = dict(data=put_devicetoken_full_params())
    payload["data"][param] = None

    msg = dict(
        device_token="device_token must be a string",
    )

    resp_error = put_devicetoken(
        payload,
        check_code=400,
        schema=schema_devicetoken["single_error"],
    )["error"]

    error = dict(
        code="validationFailed", message=msg[param], attributes={f"{param}": None}
    )

    response_util.check_payload_equals(resp_error, error)


@allure.issue(url="https://floware.atlassian.net/browse/FB-1917", name="FB-1917")
def test_negative_invalid_param_device_token_FB_1917(
        logger, schema_devicetoken, put_devicetoken_full_params, put_devicetoken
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

        payload = dict(data=put_devicetoken_full_params())
        payload["data"][param] = value

        resp_error = put_devicetoken(
            payload,
            check_code=400,
            schema=schema_devicetoken["single_error"],
        )["error"]

        error = dict(
            code="updateFailed" if isinstance(value, str) else "validationFailed",
            message=msg,
            attributes=(
                payload["data"] if isinstance(value, str) else {f"{param}": value}
            ),
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_status_app_run(
        logger, schema_devicetoken, put_devicetoken_full_params, put_devicetoken
):
    param = "status_app_run"
    msg_1 = f"{param} must be one of the following values: 1, 2, 0, {param} must be an integer number"
    msg_2 = (
        f"{param} must be a number conforming to the specified constraints, "
        f"{param} must be one of the following values: 1, 2, 0, {param} must be an integer number"
    )
    msg_3 = f"{param} must be one of the following values: 1, 2, 0"

    error_list = (
        ("🤪-aa-🤪", msg_2),
        (dict(id=90), msg_2),
        ([11, 2, 3], msg_2),
        (True, msg_2),
        ("", msg_2),
        (1.1, msg_1),
        (-2.3, msg_1),
        (-1, msg_3),
        (3, msg_3),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=put_devicetoken_full_params())
        payload["data"][param] = value

        resp_error = put_devicetoken(
            payload,
            check_code=400,
            schema=schema_devicetoken["single_error"],
        )["error"]

        error = dict(
            code="validationFailed",
            message=msg,
            attributes={f"{param}": value},
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_device_env(
        logger, schema_devicetoken, put_devicetoken_full_params, put_devicetoken
):
    param = "device_env"
    msg_1 = f"{param} must be one of the following values: 0, 1"
    msg_2 = f"{param} must be one of the following values: 0, 1, {param} must be an integer number"

    error_list = (
        ("🤪-aa-🤪", msg_2),
        (dict(id=90), msg_2),
        ([11, 2, 3], msg_2),
        (True, msg_2),
        ("", msg_2),
        (1.1, msg_2),
        (-2.3, msg_2),
        (-1, msg_1),
        (2, msg_1),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=put_devicetoken_full_params())
        payload["data"][param] = value

        resp_error = put_devicetoken(
            payload,
            check_code=400,
            schema=schema_devicetoken["single_error"],
        )["error"]

        error = dict(
            code="validationFailed",
            message=msg,
            attributes={f"{param}": value},
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_env_silent(
        logger, schema_devicetoken, put_devicetoken_full_params, put_devicetoken
):
    param = "env_silent"
    msg_1 = f"{param} must be one of the following values: 0, 1"
    msg_2 = f"{param} must be one of the following values: 0, 1, {param} must be an integer number"

    error_list = (
        ("🤪-aa-🤪", msg_2),
        (dict(id=90), msg_2),
        ([11, 2, 3], msg_2),
        (True, msg_2),
        ("", msg_2),
        (1.1, msg_2),
        (-2.3, msg_2),
        (-1, msg_1),
        (2, msg_1),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=put_devicetoken_full_params())
        payload["data"][param] = value

        resp_error = put_devicetoken(
            payload,
            check_code=400,
            schema=schema_devicetoken["single_error"],
        )["error"]

        error = dict(
            code="validationFailed",
            message=msg,
            attributes={f"{param}": value},
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_cert_env(
        logger, schema_devicetoken, put_devicetoken_full_params, put_devicetoken
):
    param = "cert_env"
    msg_1 = f"{param} must be one of the following values: 0, 1, 2, 3"
    msg_2 = f"{param} must be one of the following values: 0, 1, 2, 3, {param} must be an integer number"

    error_list = (
        ("🤪-aa-🤪", msg_2),
        (dict(id=90), msg_2),
        ([11, 2, 3], msg_2),
        (True, msg_2),
        ("", msg_2),
        (1.1, msg_2),
        (-2.3, msg_2),
        (-1, msg_1),
        (4, msg_1),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=put_devicetoken_full_params())
        payload["data"][param] = value

        resp_error = put_devicetoken(
            payload,
            check_code=400,
            schema=schema_devicetoken["single_error"],
        )["error"]

        error = dict(
            code="validationFailed",
            message=msg,
            attributes={f"{param}": value},
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_replied(
        logger, schema_devicetoken, put_devicetoken_full_params, put_devicetoken
):
    param = "replied"
    msg_2 = f"{param} must be an integer number"

    error_list = (
        ("🤪-aa-🤪", msg_2),
        (dict(id=90), msg_2),
        ([11, 2, 3], msg_2),
        (True, msg_2),
        ("", msg_2),
        (1.1, msg_2),
        (-2.3, msg_2),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=put_devicetoken_full_params())
        payload["data"][param] = value

        resp_error = put_devicetoken(
            payload,
            check_code=400,
            schema=schema_devicetoken["single_error"],
        )["error"]

        error = dict(
            code="validationFailed",
            message=msg,
            attributes={f"{param}": value},
        )

        response_util.check_payload_equals(resp_error, error)


@pytest.mark.parametrize("param", ("time_sent_silent", "time_received_silent"))
def test_negative_invalid_timestamp_param(
        logger, schema_devicetoken, put_devicetoken_full_params, put_devicetoken, param
):
    msg_1 = f"{param} must not be less than 0, {param} must be a number conforming to the specified constraints"

    error_list = (
        ("🤪-aa-🤪", msg_1),
        (dict(id=90), msg_1),
        ([11, 2, 3], msg_1),
        (True, msg_1),
        ("", msg_1),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=put_devicetoken_full_params())
        payload["data"][param] = value

        resp_error = put_devicetoken(
            payload,
            check_code=400,
            schema=schema_devicetoken["single_error"],
        )["error"]

        error = dict(
            code="validationFailed",
            message=msg,
            attributes={f"{param}": value},
        )

        response_util.check_payload_equals(resp_error, error)


# ---------- #
# PERMISSION #
# ---------- #


def test_negative_using_access_token_another_account(
        data,
        headers_another,
        schema_devicetoken,
        create_devicetoken,
        put_devicetoken_full_params,
        put_devicetoken,
):
    another_headers = headers_another

    resp_post_data = create_devicetoken()["data"][0]
    device_token = resp_post_data["device_token"]

    payload = dict(data=put_devicetoken_full_params(device_token=device_token))

    resp = put_devicetoken(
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
