import random
import time
import uuid

import allure
import pytest

from src.consts.error_messages import ErrMsgDict
from src.models.backend.devicetoken_model import DeviceOptions
from src.utils import response_util, string_util

pytestmark = [
    allure.parent_suite("[Flo Mobile] Device Token"),
    allure.suite("POST /devicetoken"),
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
        devicetoken_req_params, post_devicetoken, check_devicetoken_created_data
):
    payload = dict(data=devicetoken_req_params())
    resp_data = post_devicetoken(payload)
    check_devicetoken_created_data(resp_data, payload)


@pytest.mark.basic
@pytest.mark.load_test
def test_positive_full_params(
        devicetoken_full_params, post_devicetoken, check_devicetoken_created_data
):
    payload = dict(data=devicetoken_full_params())
    resp_data = post_devicetoken(payload)
    check_devicetoken_created_data(resp_data, payload)


def test_positive_readonly_params(devicetoken_full_params, post_devicetoken, logger):
    payload = devicetoken_full_params()
    payload_readonly = dict(id=23, created_date=11, updated_date=90)
    payload_full = dict(data=payload | payload_readonly)
    resp_data = post_devicetoken(payload_full)
    response_util.check_payload_not_contains(resp_data, payload_readonly)


def test_positive_junk_params(devicetoken_full_params, post_devicetoken, logger):
    payload = devicetoken_full_params()
    payload_junk = dict(junk_param="shutdown -h now", invalid=123)
    payload_full = dict(data=payload | payload_junk)
    resp_data = post_devicetoken(payload_full)
    response_util.check_payload_not_contains(resp_data, payload_junk)


@pytest.mark.parametrize(
    "param", ("device_type", "status_app_run", "device_env", "env_silent", "cert_env")
)
def test_positive_enum_params(
        devicetoken_req_params, post_devicetoken, check_devicetoken_created_data, param
):
    field = param
    values = dict(
        device_type=DeviceOptions.DeviceType().list_value(),
        status_app_run=DeviceOptions.StatusAppRun().list_value(),
        device_env=DeviceOptions.DeviceEnv().list_value(),
        env_silent=DeviceOptions.EnvSilent().list_value(),
        cert_env=DeviceOptions.CertEnv().list_value(),
    )
    for value in values[field]:
        payload = dict(data=devicetoken_req_params(**{f"{field}": value}))
        resp_data = post_devicetoken(payload)
        check_devicetoken_created_data(resp_data, payload)


@pytest.mark.parametrize("param", ("time_sent_silent", "time_received_silent"))
def test_positive_timestamp_params(
        devicetoken_req_params, post_devicetoken, check_devicetoken_created_data, param
):
    field = param
    payload = dict(
        data=devicetoken_req_params() | {f"{field}": round(time.time(), ndigits=3)}
    )
    resp_data = post_devicetoken(payload)
    check_devicetoken_created_data(resp_data, payload)


def test_positive_param_ref(
        devicetoken_req_params, post_devicetoken, check_devicetoken_created_data
):
    field = "ref"
    payload = dict(data=devicetoken_req_params() | {f"{field}": str(uuid.uuid1())})
    resp_data = post_devicetoken(payload)
    check_devicetoken_created_data(resp_data, payload)


# -------- #
# NEGATIVE #
# -------- #


def test_negative_empty_payload(schema_devicetoken, post_devicetoken, logger):
    payload = dict(data={})

    resp_error = post_devicetoken(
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
        schema_devicetoken, devicetoken_req_params, post_devicetoken, logger
):
    payload = dict(data=[devicetoken_req_params()])

    resp_error = post_devicetoken(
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


@pytest.mark.parametrize("param", ("device_token", "device_type"))
def test_negative_missing_each_required_params(
        logger,
        schema_devicetoken,
        devicetoken_req_params,
        post_devicetoken,
        runtime_profile,
        param,
):
    payload = dict(data=devicetoken_req_params())
    payload["data"].pop(param)

    msg = dict(
        device_token=ErrMsgDict(param).not_be_empty().string(),
        device_type=ErrMsgDict(param)
        .enum(DeviceOptions.DeviceType().string_list_value())
        .integer(),
    )
    if "40" in runtime_profile["env"]:
        msg["device_token"] = ErrMsgDict(param).string()

    resp_error = post_devicetoken(
        payload,
        check_code=400,
        schema=schema_devicetoken["single_error"],
    )["error"]

    response_util.check_payload_equals(
        resp_error, msg[param].attributes_empty().error_dict()
    )


@pytest.mark.parametrize("param", ("device_token", "device_type"))
def test_negative_required_param_with_empty_value(
        logger,
        schema_devicetoken,
        devicetoken_req_params,
        post_devicetoken,
        runtime_profile,
        param,
):
    payload = dict(data=devicetoken_req_params())
    payload["data"][param] = None

    msg = dict(
        device_token=ErrMsgDict(param).not_be_empty().string(),
        device_type=ErrMsgDict(param)
        .enum(DeviceOptions.DeviceType().string_list_value())
        .integer(),
    )
    if "40" in runtime_profile["env"]:
        msg["device_token"] = ErrMsgDict(param).string()

    resp_error = post_devicetoken(
        payload,
        check_code=400,
        schema=schema_devicetoken["single_error"],
    )["error"]

    response_util.check_payload_equals(
        resp_error, msg[param].attributes_param(None).error_dict()
    )


def test_negative_invalid_param_device_token(
        logger, schema_devicetoken, devicetoken_req_params, post_devicetoken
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

        payload = dict(data=devicetoken_req_params())
        payload["data"][param] = value

        resp_error = post_devicetoken(
            payload,
            check_code=400,
            schema=schema_devicetoken["single_error"],
        )["error"]

        error = dict(
            code="createFailed" if isinstance(value, str) else "validationFailed",
            message=msg,
            attributes=(
                payload["data"] if isinstance(value, str) else {f"{param}": value}
            ),
        )

        response_util.check_payload_equals(resp_error, error)


@pytest.mark.v41
@allure.issue(url="https://floware.atlassian.net/browse/FB-2517", name="FB-2517")
def test_negative_invalid_param_device_token_using_blank_FB_2517(
        logger, schema_devicetoken, devicetoken_req_params, post_devicetoken
):
    param = "device_token"
    msg_1 = f"{param} should not be empty"

    error_list = (("", msg_1),)

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=devicetoken_req_params())
        payload["data"][param] = value

        resp_error = post_devicetoken(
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


def test_negative_invalid_param_device_type(
        logger, schema_devicetoken, devicetoken_req_params, post_devicetoken
):
    param = "device_type"
    msg_1 = (
        ErrMsgDict(param).enum(DeviceOptions.DeviceType().string_list_value()).message
    )
    msg_2 = (
        ErrMsgDict(param)
        .enum(DeviceOptions.DeviceType().string_list_value())
        .integer()
        .message
    )

    error_list = (
        ("🤪-aa-🤪", msg_2),
        (dict(id=90), msg_2),
        ([11, 2, 3], msg_2),
        (True, msg_2),
        ("", msg_2),
        (1.1, msg_2),
        (-2.3, msg_2),
        (-1, msg_1),
        (DeviceOptions.DeviceType().list_value()[-1] + 1, msg_1),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=devicetoken_req_params())
        payload["data"][param] = value

        resp_error = post_devicetoken(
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


def test_negative_invalid_param_status_app_run(
        logger, schema_devicetoken, devicetoken_req_params, post_devicetoken
):
    param = "status_app_run"
    msg_1 = f"{param} must be one of the following values: 1, 2, 0"
    msg_2 = f"{param} must be one of the following values: 1, 2, 0, {param} must be an integer number"

    error_list = (
        ("🤪-aa-🤪", msg_2),
        (dict(id=90), msg_2),
        ([11, 2, 3], msg_2),
        (True, msg_2),
        ("", msg_2),
        (1.1, msg_2),
        (-2.3, msg_2),
        (-1, msg_1),
        (3, msg_1),
        (None, msg_2),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=devicetoken_req_params())
        payload["data"][param] = value

        resp_error = post_devicetoken(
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
        logger, schema_devicetoken, devicetoken_req_params, post_devicetoken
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
        (None, msg_2),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=devicetoken_req_params())
        payload["data"][param] = value

        resp_error = post_devicetoken(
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
        logger, schema_devicetoken, devicetoken_req_params, post_devicetoken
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
        (None, msg_2),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=devicetoken_req_params())
        payload["data"][param] = value

        resp_error = post_devicetoken(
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
        logger, schema_devicetoken, devicetoken_req_params, post_devicetoken
):
    param = "cert_env"
    cert_list = string_util.join_list_as_str(
        DeviceOptions.CertEnv().IOS_IPAD_CERTS
    )
    msg_1 = f"For iPhone, iPad {param} must be {cert_list}"
    msg_2 = f"For iPhone, iPad {param} must be {cert_list}, {param} must be an integer number"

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

        payload = dict(
            data=devicetoken_req_params(
                device_type=random.choice(
                    [DeviceOptions.DeviceType().ios, DeviceOptions.DeviceType().ipad]
                )
            )
        )
        payload["data"][param] = value

        resp_error = post_devicetoken(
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


def test_negative_invalid_param_cert_env_for_mac(
        logger, schema_devicetoken, devicetoken_req_params, post_devicetoken
):
    param = "cert_env"
    cert_list = string_util.join_list_as_str(DeviceOptions.CertEnv().MAC_CERTS)
    msg_1 = f"For MacOS {param} must be {cert_list}"
    msg_2 = f"For MacOS {param} must be {cert_list}, {param} must be an integer number"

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

        payload = dict(
            data=devicetoken_req_params(device_type=DeviceOptions.DeviceType().mac_qa)
        )
        payload["data"][param] = value

        resp_error = post_devicetoken(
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
        logger, schema_devicetoken, devicetoken_req_params, post_devicetoken, param
):
    msg = f"{param} must not be less than 0, {param} must be a number conforming to the specified constraints"

    error_list = (
        ("🤪-aa-🤪", msg),
        (dict(id=90), msg),
        ([11, 2, 3], msg),
        (True, msg),
        ("", msg),
        (None, msg),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=devicetoken_req_params())
        payload["data"][param] = value

        resp_error = post_devicetoken(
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


def test_negative_duplicate_items_in_multiple_requests(
        logger, schema_devicetoken, devicetoken_req_params, post_devicetoken
):
    params = devicetoken_req_params()
    payload = dict(data=params)

    post_devicetoken(payload)

    resp_error = post_devicetoken(
        payload,
        check_code=400,
        schema=schema_devicetoken["single_error"],
    )["error"]

    error = dict(
        code="alreadyExistDeviceToken",
        message="Already exist device token",
        attributes=payload["data"],
    )

    response_util.check_payload_equals(resp_error, error)
