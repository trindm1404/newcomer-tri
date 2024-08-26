import random
import time
import uuid

import allure
import pytest

from src.consts import suites
from src.consts.error_messages import ErrMsgDict
from src.consts.steps_definition import PREREQUISITE
from src.models.backend import collections_model
from src.models.backend.collections_model import ColOpts
from src.utils import random_util, response_util, string_util, test_util

pytestmark = [
    allure.parent_suite(suites.SUT_COLLECTIONS),
    allure.suite("POST /collections"),
    pytest.mark.user2,
    pytest.mark.ft_collections_0,
]


# -------- #
# POSITIVE #
# -------- #


@pytest.mark.load_test
@pytest.mark.parametrize("amount", [50])
def test_positive_multiple_items_in_payload(post_collections, check_collections_created_data, logger, amount):
    payload = dict(
        data=[collections_model.full_params() for _ in range(amount)]
    )
    resp = post_collections(payload)
    check_collections_created_data(resp, payload)

    logger.info("- Verify duplicate created_date")
    response_util.check_duplicate_data(resp["data"], "created_date")


@pytest.mark.basic
def test_positive_required_params(post_collections, check_collections_created_data):
    payload = dict(data=[collections_model.required()])
    resp = post_collections(payload)

    check_collections_created_data(resp, payload)


@pytest.mark.basic
def test_positive_full_params(post_collections, check_collections_created_data):
    payload = dict(data=[collections_model.full_params()])
    resp = post_collections(payload)

    check_collections_created_data(resp, payload)


@pytest.mark.basic
@pytest.mark.parametrize("param", ("name", "ref"))
def test_positive_string_params(logger, data, post_collections, check_collections_created_data, param):
    list_values = list(string_util.string_sample().values())
    payload = test_util.handle_payload_list(
        collections_model.required, param, list_values
    )
    resp = post_collections(payload)

    check_collections_created_data(resp, payload)


def test_positive_param_color(data, post_collections, check_collections_created_data):
    param = "color"
    list_values = data.collections_color
    payload = test_util.handle_payload_list(
        collections_model.required, param, list_values
    )
    resp = post_collections(payload)

    check_collections_created_data(resp, payload)


@pytest.mark.v41
def test_positive_param_color_using_hex_color(data, post_collections, check_collections_created_data):
    payload = dict(
        data=[
            collections_model.required(color=random_util.random_hex_color())
        ]
    )
    resp = post_collections(payload)

    check_collections_created_data(resp, payload)


def test_positive_param_calendar_uri(logger, data, post_collections, check_collections_created_data):
    param = "calendar_uri"
    value = str(uuid.uuid4())
    payload = dict(data=[])
    logger.info(f"- {param!r}: {value!r}")
    payload["data"].append(
        collections_model.required() | {f"{param}": value}
    )
    logger.info("-" * 20)
    resp = post_collections(payload)

    check_collections_created_data(resp, payload)


def test_positive_param_parent_id_to_exceed_level(logger, post_collections, check_collections_created_data,
                                                  schema_collections):
    exceed_level = 8
    parent_id = 0

    for level in range(1, exceed_level + 1):
        logger.info(f"- Level: {level}")

        payload = dict(
            data=[dict(collections_model.full_params(parent_id=parent_id))]
        )

        if level == exceed_level:
            resp = post_collections(
                payload, check_code=400, schema=schema_collections["multiple_error"]
            )
            response_util.check_payload_contains(
                resp["response_json"],
                dict(
                    errors=[
                        dict(
                            code="collectionLevelExceeded",
                            message="The collection exceeds 7 levels",
                            attributes=dict(parent_id=parent_id),
                        )
                    ]
                ),
                key="error",
            )
            break

        resp = post_collections(payload)
        check_collections_created_data(resp, payload)

        parent_id = resp["data"][0]["id"]

        logger.info("-" * 20)


def test_positive_param_type(logger, data, post_collections, check_collections_created_data):
    param = "type"
    list_values = ColOpts.Type().list_value()

    payload = dict(data=[])
    for value in list_values:
        logger.info(f"- {param!r}: {value!r}")
        payload["data"].append(
            collections_model.required() | {f"{param}": value}
        )
        logger.info("-" * 20)
    resp = post_collections(payload)

    check_collections_created_data(resp, payload)


@pytest.mark.parametrize(
    "param", ("flag", "is_hide", "kanban_mode", "is_expand", "view_mode", "is_trashed")
)
def test_positive_boolean_params(logger, data, post_collections, check_collections_created_data, param):
    list_values = [0, 1]

    payload = dict(data=[])
    for value in list_values:
        logger.info(f"- {param!r}: {value!r}")
        payload["data"].append(
            collections_model.required() | {f"{param}": value}
        )
        logger.info("-" * 20)
    resp = post_collections(payload)

    check_collections_created_data(resp, payload)


@pytest.mark.parametrize("param", ("due_date", "recent_time"))
def test_positive_timestamp_params(logger, data, post_collections, check_collections_created_data, param):
    list_values = [1, round(time.time(), ndigits=3)]

    payload = dict(data=[])
    for value in list_values:
        logger.info(f"- {param!r}: {value!r}")
        payload["data"].append(
            collections_model.required() | {f"{param}": value}
        )
        logger.info("-" * 20)
    resp = post_collections(payload)

    check_collections_created_data(resp, payload)


def test_positive_param_alerts(logger, data, post_collections, check_collections_created_data):
    param = "alerts"
    amount = [0, 1, 3]

    for value in amount:
        logger.info(f"- Amount: {value!r}")
        alert = [
            collections_model.full_params()["alerts"][0]
            for _ in range(value)
        ]

        payload = dict(
            data=[dict(collections_model.required() | {f"{param}": alert})]
        )
        logger.info("-" * 20)
        resp = post_collections(payload)

        check_collections_created_data(resp, payload)


def test_positive_param_icon(logger, data, post_collections, check_collections_created_data, get_icon_shortcut):
    param = "icon"
    list_values = [random.choices(get_icon_shortcut, k=k) for k in (1, 3, 5)]

    for value in list_values:
        logger.info(f"- {param!r}: {value!r}")
        payload = dict(
            data=[
                dict(collections_model.required() | {f"{param}": item})
                for item in value
            ]
        )
        logger.info("-" * 20)
        resp = post_collections(payload)

        check_collections_created_data(resp, payload)


def test_positive_readonly_params(post_collections, check_collections_created_data):
    payload = dict(data=[collections_model.full_params()])
    payload_readonly = dict(id=6, created_date=19, updated_date=90)
    payload_full = dict(data=[payload["data"][0] | payload_readonly])

    resp = post_collections(payload_full)
    check_collections_created_data(resp, payload)
    response_util.check_payload_not_contains(resp["data"], payload_readonly)


def test_positive_junk_params(post_collections, check_collections_created_data):
    payload = dict(data=[collections_model.full_params()])
    payload_junk = dict(
        junk_param="shutdown -h now",
        invalid=123,
    )
    payload_full = dict(data=[payload["data"][0] | payload_junk])

    resp = post_collections(payload_full)
    check_collections_created_data(resp, payload)
    response_util.check_payload_not_contains(resp["data"], payload_junk)


def test_positive_one_item_success_and_fail(
        post_collections,
        check_collections_created_data
):
    payload = dict(data=[collections_model.required(), dict(a=1)])
    resp_json = post_collections(payload, check_code=207)["response_json"]
    check_collections_created_data(resp_json, dict(data=[payload["data"][0]]))
    response_util.check_payload_equals(
        resp_json,
        dict(
            errors=[
                dict(
                    code="validationFailed",
                    message="name should not be null or undefined, name must be a string, name should not be empty",
                    attributes=dict(),
                )
            ]
        ),
        key="error",
    )


@pytest.mark.v41
def test_positive_duplicate_items_in_single_request(
        post_collections, check_collections_created_data
):
    col_name = random_util.random_title()
    params = collections_model.required(name=col_name)
    payload = dict(data=[params for _ in range(2)])

    resp_json = post_collections(payload, check_code=207)["response_json"]
    response_util.check_payload_contains(resp_json["data"][0], payload["data"][0])
    response_util.check_data_equals(
        resp_json["data"][0]["updated_date"], resp_json["data"][0]["created_date"]
    )

    response_util.check_payload_equals(
        resp_json,
        dict(
            errors=[
                ErrMsgDict(
                    attributes=dict(name=col_name)
                ).collectionDuplicatedName().error_dict()
            ]
        ),
        key="error",
    )


def test_positive_duplicate_name_in_different_levels(
        logger, post_collections, check_collections_created_data
):
    max_level = 7
    col_name = random_util.random_title()
    parent_id = 0
    for i in range(max_level):
        logger.info(f"- Level: {i + 1}")
        payload = dict(
            data=[
                collections_model.required(
                    name=col_name, parent_id=parent_id
                )
            ]
        )
        resp = post_collections(payload)
        check_collections_created_data(resp, payload)
        parent_id = resp["data"][0]["id"]
        logger.info("-" * 20)


# -------- #
# NEGATIVE #
# -------- #


def test_positive_duplicate_items_in_multiple_requests(
        post_collections, check_collections_created_data, schema_collections
):
    col_name = random_util.random_title()
    params = collections_model.required(name=col_name)
    payload = dict(data=[params])
    post_collections(payload)

    resp_json = post_collections(
        payload, check_code=400, schema=schema_collections["multiple_error"]
    )["response_json"]

    response_util.check_payload_equals(
        resp_json,
        dict(
            errors=[
                ErrMsgDict(
                    attributes=dict(name=col_name),
                ).collectionDuplicatedName().error_dict()
            ]
        ),
        key="error",
    )


@pytest.mark.parametrize("param", ("name", "color"))
def test_negative_missing_each_required_params(
        data, post_collections, schema_collections, runtime_profile, param
):
    msg = dict(
        name=ErrMsgDict(param)
        .not_be_null_or_undefined()
        .string()
        .not_be_empty()
        .error_dict(),
        color=ErrMsgDict(param)
        .not_be_null_or_undefined()
        .hexa_color_code()
        .not_be_empty()
        .error_dict(),
    )
    test_util.verify_invalid_params_multiple_objects(
        api_function=post_collections,
        payload=dict(data=[collections_model.required()]),
        invalid_param_name=param,
        error_dict=msg,
        is_missing=True
    )


@pytest.mark.parametrize("param", ("name", "color"))
def test_negative_required_param_with_empty_value(
        data, post_collections, schema_collections, runtime_profile, param
):
    msg = dict(
        name=ErrMsgDict(param)
        .not_be_null_or_undefined()
        .string()
        .not_be_empty()
        .error_dict(),
        color=ErrMsgDict(param)
        .not_be_null_or_undefined()
        .hexa_color_code()
        .not_be_empty()
        .error_dict(),
    )
    test_util.verify_invalid_params_multiple_objects(
        api_function=post_collections,
        payload=dict(data=[collections_model.required()]),
        invalid_param_name=param,
        error_dict=msg,
        is_missing=False
    )


def test_negative_invalid_param_name(
        logger,
        post_collections,
        schema_collections,
):
    param = "name"
    msg_1 = ErrMsgDict(param).string()
    msg_2 = ErrMsgDict(param).not_be_empty()

    test_util.verify_invalid_params_multiple_objects(
        api_function=post_collections,
        payload=dict(data=[collections_model.required()]),
        invalid_param_name=param,
        error_dict=test_util.handle_error().error_data(
            param=param,
            type_param=str,
            values=(
                (dict(id=90), msg_1),
                ([11, 2, 3], msg_1),
                (True, msg_1),
                ("", msg_2),
                (1.1, msg_1),
                (0, msg_1),
                (1, msg_1),
            )
        )
    )


def test_negative_invalid_param_color(
        logger, data, post_collections, schema_collections
):
    param = "color"
    msg_1 = ErrMsgDict(param).hexa_color_code()
    msg_2 = msg_1 + ErrMsgDict().not_be_empty()

    test_util.verify_invalid_params_multiple_objects(
        api_function=post_collections,
        payload=dict(data=[collections_model.required()]),
        invalid_param_name=param,
        error_dict=test_util.handle_error().error_data(
            param=param,
            type_param=str,
            values=(
                ("🤪-aa-🤪", msg_1),
                (dict(color="#d06a65"), msg_1),
                (["#d06a65", "#9fc6e7"], msg_1),
                (True, msg_1),
                ("", msg_2),
                (1.1, msg_1),
                (0, msg_1),
                (1, msg_1),
            )
        )
    )


def test_negative_invalid_param_calendar_uri(
        logger,
        post_collections,
        schema_collections,
):
    param = "calendar_uri"
    msg_1 = ErrMsgDict(param).uuid_or_fqdn()

    test_util.verify_invalid_params_multiple_objects(
        api_function=post_collections,
        payload=dict(data=[collections_model.required()]),
        invalid_param_name=param,
        error_dict=test_util.handle_error().error_data(
            param=param,
            type_param=str,
            values=(
                ("🤪-aa-🤪", msg_1),
                (dict(id=90), msg_1),
                ([11, 2, 3], msg_1),
                (True, msg_1),
                ("", msg_1),
                (1.1, msg_1),
                (0, msg_1),
                (1, msg_1),
                (None, msg_1),
            )
        )
    )


def test_negative_using_exist_calendar_uri(
        logger,
        post_collections,
        schema_collections,
):
    cal_uri = str(uuid.uuid4())
    payload_01 = dict(
        data=[
            collections_model.required() | dict(calendar_uri=cal_uri)
            for _ in range(2)
        ]
    )

    resp_json = post_collections(payload_01, check_code=207)["response_json"]
    response_util.check_payload_contains(resp_json["data"][0], payload_01["data"][0])
    response_util.check_data_equals(
        resp_json["data"][0]["updated_date"], resp_json["data"][0]["created_date"]
    )

    response_util.check_payload_equals(
        resp_json,
        dict(
            errors=[
                ErrMsgDict(
                    attributes=dict(calendar_uri=cal_uri),
                )
                .collectionDuplicatedCalendarUriBatch()
                .error_dict()
            ]
        ),
        key="error",
    )

    payload_02 = dict(
        data=[collections_model.required() | dict(calendar_uri=cal_uri)]
    )

    resp_json = post_collections(
        payload_02, check_code=400, schema=schema_collections["multiple_error"]
    )["response_json"]

    response_util.check_payload_equals(
        resp_json,
        dict(
            errors=[
                ErrMsgDict(
                    attributes=dict(calendar_uri=cal_uri),
                )
                .collectionCalendarUriAlreadyExists()
                .error_dict()
            ]
        ),
        key="error",
    )


def test_negative_invalid_param_parent_id(
        logger, post_collections, schema_collections, runtime_profile
):
    param = "parent_id"
    msg_1 = ErrMsgDict(param).integer()
    msg_2 = ErrMsgDict(param).not_be_less_than(0)
    msg_3 = msg_2 + msg_1
    msg_4 = ErrMsgDict(param).not_be_empty() + msg_3

    test_util.verify_invalid_params_multiple_objects(
        api_function=post_collections,
        payload=dict(data=[collections_model.required()]),
        invalid_param_name=param,
        error_dict=test_util.handle_error().error_data(
            param=param,
            type_param=str,
            values=(
                ("🤪-aa-🤪", msg_3),
                (dict(id=90), msg_3),
                ([11, 2, 3], msg_3),
                (True, msg_3),
                ("", msg_4),
                (1.1, msg_1),
                (-1, msg_2),
                (None, msg_4),
            )
        )
    )


def test_negative_not_exist_parent_id(
        logger, data, post_collections, schema_collections
):
    param = "parent_id"
    value = random_util.random_int_by_len(15)

    logger.info(f"- {param} = '{value}'")

    payload = dict(data=[collections_model.required()])
    payload["data"][0][param] = value

    resp_error = post_collections(
        payload,
        check_code=400,
        schema=schema_collections["multiple_error"],
    )["error"]

    error = dict(
        errors=[
            ErrMsgDict(
                attributes={"parent_id": value},
            )
            .collectionParentNotFound()
            .error_dict()
        ]
    )

    response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_type(
        logger,
        post_collections,
        schema_collections,
):
    param = "type"
    msg_1 = ErrMsgDict(param).enum(ColOpts.Type().string_list_value())
    test_util.verify_invalid_params_multiple_objects(
        api_function=post_collections,
        payload=dict(data=[collections_model.required()]),
        invalid_param_name=param,
        error_dict=test_util.handle_error().error_data(
            param=param,
            type_param=str,
            values=(
                ("🤪-aa-🤪", msg_1),
                (dict(id=90), msg_1),
                ([11, 2, 3], msg_1),
                (True, msg_1),
                ("", msg_1),
                (1.1, msg_1),
                (-1, msg_1),
                (4, msg_1),
                (None, msg_1),
            )
        )
    )


@pytest.mark.parametrize("param", ("due_date", "recent_time"))
def test_negative_invalid_timestamp_params(
        logger, post_collections, schema_collections, param
):
    msg_1 = ErrMsgDict(param).not_be_less_than(0)
    msg_2 = msg_1 + ErrMsgDict().number()
    test_util.verify_invalid_params_multiple_objects(
        api_function=post_collections,
        payload=dict(data=[collections_model.required()]),
        invalid_param_name=param,
        error_dict=test_util.handle_error().error_data(
            param=param,
            type_param=str,
            values=(
                ("🤪-aa-🤪", msg_2),
                (dict(id=90), msg_2),
                ([11, 2, 3], msg_2),
                (True, msg_2),
                ("", msg_2),
                (-1, msg_1),
                (None, msg_2),
            )
        )
    )


def test_negative_invalid_param_alerts(
        logger,
        post_collections,
        schema_collections,
):
    param = "alerts"
    msg_1 = ErrMsgDict(param).max_elements().array().object_or_array()
    msg_2 = ErrMsgDict("uid").not_be_null_or_undefined().uuid().string().not_be_empty()
    msg_3 = ErrMsgDict(param).object_or_array()
    test_util.verify_invalid_params_multiple_objects(
        api_function=post_collections,
        payload=dict(data=[collections_model.required()]),
        invalid_param_name=param,
        error_dict=test_util.handle_error().error_data(
            param=param,
            type_param=str,
            values=(
                ("🤪-aa-🤪", msg_1),
                (dict(id=90), msg_2),
                ([11, 2, 3], msg_3),
                (True, msg_1),
                ("", msg_1),
                (1.1, msg_1),
                (-1, msg_1),
                (0, msg_1),
                (1, msg_1),
                (None, msg_1),
            )
        )
    )


def test_negative_invalid_param_alerts_uid(
        logger,
        post_collections,
        schema_collections,
):
    param = "uid"
    msg_4 = ErrMsgDict(param).uuid()
    msg_1 = msg_4 + ErrMsgDict(param).string()
    msg_2 = msg_4 + ErrMsgDict(param).not_be_empty()
    msg_3 = (
            ErrMsgDict(param).not_be_null_or_undefined()
            + msg_1
            + ErrMsgDict(param).not_be_empty()
    )
    test_util.verify_invalid_params_multiple_objects(
        api_function=post_collections,
        payload=dict(data=[collections_model.full_params()]),
        invalid_param_name=param,
        error_dict=test_util.handle_error().error_data(
            param=param,
            type_param=str,
            values=(
                ("🤪-aa-🤪", msg_4),
                (dict(id=90), msg_1),
                ([11, 2, 3], msg_1),
                (True, msg_1),
                ("", msg_2),
                (1.1, msg_1),
                (-1, msg_1),
                (0, msg_1),
                (1, msg_1),
                (None, msg_3),
            )
        ),
        param_path=f'["alerts"][0]'
    )


def test_negative_invalid_param_alerts_action(
        logger,
        post_collections,
        schema_collections,
):
    param = "action"

    msg_4 = ErrMsgDict(param).enum(ColOpts.Action().string_list_value())
    msg_1 = msg_4 + ErrMsgDict(param).string()
    msg_2 = msg_4 + ErrMsgDict(param).not_be_empty()
    msg_3 = (
            ErrMsgDict(param).not_be_null_or_undefined()
            + msg_1
            + ErrMsgDict(param).not_be_empty()
    )

    error_list = (
        ("AUDIOS", msg_4),
        ("🤪-aa-🤪", msg_4),
        (dict(id=90), msg_1),
        ([11, 2, 3], msg_1),
        (True, msg_1),
        ("", msg_2),
        (1.1, msg_1),
        (-1, msg_1),
        (0, msg_1),
        (1, msg_1),
        (None, msg_3),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[collections_model.full_params()])
        payload["data"][0]["alerts"][0][param] = value

        resp_error = post_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                msg.error_dict(
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_alerts_description(
        logger,
        post_collections,
        schema_collections,
):
    param = "description"
    msg_1 = ErrMsgDict(param).string()
    msg_2 = ErrMsgDict(param).not_be_empty()
    msg_3 = ErrMsgDict(param).not_be_null_or_undefined() + msg_1 + msg_2

    error_list = (
        (dict(id=90), msg_1),
        ([11, 2, 3], msg_1),
        (True, msg_1),
        ("", msg_2),
        (1.1, msg_1),
        (-1, msg_1),
        (0, msg_1),
        (1, msg_1),
        (None, msg_3),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[collections_model.full_params()])
        payload["data"][0]["alerts"][0][param] = value

        resp_error = post_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                msg.error_dict(
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_alerts_trigger(
        logger,
        post_collections,
        schema_collections,
):
    param = "trigger"
    msg_1 = ErrMsgDict(param).property_object_or_array()
    msg_2 = ErrMsgDict(param).not_be_null_or_undefined().boolean().not_be_empty()
    msg_3 = ErrMsgDict(param).not_be_empty() + msg_1
    msg_4 = ErrMsgDict(param).not_be_null_or_undefined() + msg_3

    error_list = (
        (dict(id=90), msg_2),
        ("🤪-aa-🤪", msg_1),
        ([11, 2, 3], msg_1),
        (True, msg_1),
        ("", msg_3),
        (1.1, msg_1),
        (-1, msg_1),
        (0, msg_1),
        (1, msg_1),
        (None, msg_4),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[collections_model.full_params()])
        payload["data"][0]["alerts"][0][param] = value

        resp_error = post_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                msg.error_dict(
                    param=param if value != dict(id=90) else "past",
                    attributes={f"{param}": value},
                )
            ]
        )

        if isinstance(value, list):
            error["errors"][0]["attributes"] = {"0": value[0]}
        elif isinstance(value, dict):
            error["errors"][0]["attributes"] = {}

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_alerts_trigger_past(
        logger,
        post_collections,
        schema_collections,
):
    param = "past"
    msg_1 = ErrMsgDict(param).boolean()
    msg_2 = msg_1 + ErrMsgDict(param).not_be_empty()
    msg_3 = ErrMsgDict(param).not_be_null_or_undefined() + msg_2

    error_list = (
        ("🤪-aa-🤪", msg_1),
        (dict(id=90), msg_1),
        ([11, 2, 3], msg_1),
        ("", msg_2),
        (1.1, msg_1),
        (-1, msg_1),
        (0, msg_1),
        (1, msg_1),
        (None, msg_3),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[collections_model.full_params()])
        payload["data"][0]["alerts"][0]["trigger"][param] = value

        resp_error = post_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                msg.error_dict(
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


@pytest.mark.parametrize("param", ("weeks", "days", "hours", "minutes", "seconds"))
def test_negative_invalid_param_alerts_trigger_params(
        logger, post_collections, schema_collections, param
):
    # param = "weeks"
    match param:
        case "weeks":
            greater_than = 4
        case "days":
            greater_than = 30
        case "hours":
            greater_than = 24
        case _:
            greater_than = 60

    msg_1 = ErrMsgDict(param).integer()
    msg_4 = ErrMsgDict(param).not_be_less_than(0)
    msg_5 = ErrMsgDict(param).not_be_greater_than(greater_than)
    msg_2 = msg_5 + msg_4 + msg_1
    msg_3 = msg_2 + ErrMsgDict(param).not_be_empty()
    msg_6 = ErrMsgDict(param).not_be_null_or_undefined() + msg_3

    error_list = (
        ("🤪-aa-🤪", msg_2),
        (dict(id=90), msg_2),
        ([11, 2, 3], msg_2),
        ("", msg_3),
        (1.1, msg_1),
        (-1, msg_4),
        (greater_than + 1, msg_5),
        (None, msg_6),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[collections_model.full_params()])
        payload["data"][0]["alerts"][0]["trigger"][param] = value

        resp_error = post_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                msg.error_dict(
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


@pytest.mark.parametrize("param", ("is_hide", "kanban_mode", "is_expand", "view_mode"))
def test_negative_invalid_boolean_integer_params(
        logger, post_collections, schema_collections, param
):
    msg_1 = ErrMsgDict(param).enum("0, 1")
    msg_2 = msg_1 + ErrMsgDict(param).integer()

    test_util.verify_invalid_params_multiple_objects(
        api_function=post_collections,
        payload=dict(data=[collections_model.required()]),
        invalid_param_name=param,
        error_dict=test_util.handle_error().error_data(
            param=param,
            type_param=int,
            values=(
                ("🤪-aa-🤪", msg_2),
                (dict(id=90), msg_2),
                ([11, 2, 3], msg_2),
                (True, msg_2),
                ("", msg_2),
                (1.1, msg_2),
                (-1, msg_1),
                (2, msg_1),
                (None, msg_2),
            )
        )
    )


@pytest.mark.parametrize("param", ("flag", "is_trashed"))
def test_negative_invalid_boolean_params(
        logger,
        post_collections,
        schema_collections,
        param
):
    msg_1 = ErrMsgDict(param).enum("0, 1")

    test_util.verify_invalid_params_multiple_objects(
        api_function=post_collections,
        payload=dict(data=[collections_model.required()]),
        invalid_param_name=param,
        error_dict=test_util.handle_error().error_data(
            param=param,
            type_param=int,
            values=(
                ("🤪-aa-🤪", msg_1),
                (dict(id=90), msg_1),
                ([11, 2, 3], msg_1),
                (True, msg_1),
                ("", msg_1),
                (1.1, msg_1),
                (-1, msg_1),
                (2, msg_1),
                (None, msg_1),
            )
        )
    )


def test_negative_invalid_param_icon(
        logger,
        post_collections,
        schema_collections,
):
    param = "icon"

    msg_1 = ErrMsgDict(param).string()
    msg_2 = ErrMsgDict(param).collectionIconNotFound()
    msg_3 = ErrMsgDict(param).not_be_empty()
    msg_4 = msg_1 + msg_3

    error_list = (
        ("🤪-aa-🤪", msg_2),
        (dict(id=90), msg_1),
        ([11, 2, 3], msg_1),
        (True, msg_1),
        ("", msg_3),
        (1.1, msg_1),
        (-1, msg_1),
        (2, msg_1),
        (None, msg_4),
    )

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[collections_model.required()])
        payload["data"][0][param] = value

        resp_error = post_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                msg.error_dict(
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_data(post_collections):
    payload = collections_model.required()
    test_util.verify_invalid_param_data_multiple_objects(post_collections, payload)


# -------- #
# SCENARIO #
# -------- #


@pytest.mark.v41
def test_negative_set_parent_for_share_collection(
        post_collections, get_collections, schema_collections
):
    payload = dict(data=[collections_model.required()])
    resp = post_collections(payload)
    parent_id = resp["data"][0]["id"]

    payload = dict(
        data=[collections_model.required(type=3, parent_id=parent_id)]
    )
    resp = post_collections(
        payload, check_code=400, schema=schema_collections["multiple_error"]
    )
    error = dict(
        errors=[
            ErrMsgDict(
                attributes=dict(type=3, parent_id=parent_id),
            )
            .unableToSetParent()
            .error_dict()
        ]
    )
    response_util.check_payload_equals(resp["error"], error)


@allure.issue(url="https://floware.atlassian.net/browse/FB-1974", name="FB-1974")
def test_negative_set_parent_using_trashed_collection_FB_1974(
        data,
        headers,
        post_collections,
        get_collections,
        schema_collections,
        trash_objects,
        verify_trashed_items,
):
    payload = dict(data=[collections_model.required()])
    resp = post_collections(payload)
    parent_id = resp["data"][0]["id"]

    resp_trash = trash_objects("FOLDER", dict(object_id=parent_id), step=PREREQUISITE)

    # Verify collection
    verify_trashed_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_trash["data"][0]["updated_date"],
        ids=parent_id,
        is_trashed=1,
    )

    payload = dict(data=[collections_model.required(parent_id=parent_id)])
    resp = post_collections(
        payload, check_code=400, schema=schema_collections["multiple_error"]
    )
    error = dict(
        errors=[
            ErrMsgDict(
                attributes=dict(parent_id=parent_id),
            )
            .collectionTrashed()
            .error_dict()
        ]
    )
    response_util.check_payload_equals(resp["error"], error)
