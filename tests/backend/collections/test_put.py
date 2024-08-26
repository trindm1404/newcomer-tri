import random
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
    allure.suite("PUT /collections"),
    pytest.mark.user2,
    pytest.mark.ft_collections_0,
]


# -------- #
# POSITIVE #
# -------- #

@pytest.mark.load_test
@pytest.mark.parametrize("amount", [50])
def test_positive_multiple_items_in_payload(
        logger,
        data,
        create_data_collections,
        put_collections,
        check_collections_updated_data,
        amount,
):
    resp_post_data = create_data_collections(amount=amount)["data"]

    payload_put = dict(data=[])
    for i in range(len(resp_post_data)):
        payload_put["data"].append(
            dict(
                collections_model.full_params(
                    id=resp_post_data[i]["id"], type=random.choice((0, 1, 2, 3))
                )
            )
        )
    resp = put_collections(payload_put)

    check_collections_updated_data(resp, payload_put, resp_post_data)

    logger.info("- Verify duplicate updated_date")
    response_util.check_duplicate_data(resp["data"], "updated_date")


@pytest.mark.basic
def test_positive_full_params(
        logger,
        data,
        create_data_collections,
        put_collections,
        check_collections_updated_data,
):
    amount = 1
    resp_post_data = create_data_collections(amount=amount)["data"]

    payload_put = dict(
        data=[
            dict(
                collections_model.full_params(
                    id=resp_post_data[0]["id"], type=random.choice((0, 1, 2, 3))
                )
            )
        ]
    )
    resp = put_collections(payload_put)

    check_collections_updated_data(resp, payload_put, resp_post_data)


@pytest.mark.basic
def test_positive_param_name(
        logger,
        data,
        create_data_collections,
        put_collections,
        check_collections_updated_data,
):
    param = "name"
    enum_values = list(string_util.string_sample().values())

    amount = len(enum_values)
    resp_post_data = create_data_collections(amount=amount)["data"]

    payload_put = dict(data=[])
    for i in range(len(enum_values)):
        value = enum_values[i]
        logger.info(f"- {param!r}: {value!r}")
        payload_put["data"].append(
            dict(id=resp_post_data[i]["id"]) | {f"{param}": value}
        )
        logger.info("-" * 20)
    resp = put_collections(payload_put)

    check_collections_updated_data(resp, payload_put, resp_post_data)


@allure.issue(url="https://floware.atlassian.net/browse/FB-1984", name="FB-1984")
def test_positive_param_color_FB_1984(
        logger,
        data,
        create_data_collections,
        put_collections,
        check_collections_updated_data,
):
    param = "color"
    enum_values = [
        random.choice(data.collections_color),
        random.choice(data.collections_color),
    ]

    amount = len(enum_values)
    resp_post_data = create_data_collections(amount=amount)["data"]

    payload_put = dict(data=[])
    for i in range(len(enum_values)):
        value = enum_values[i]
        logger.info(f"- {param!r}: {value!r}")
        payload_put["data"].append(
            dict(id=resp_post_data[i]["id"]) | {f"{param}": value}
        )
        logger.info("-" * 20)
    resp = put_collections(payload_put)

    check_collections_updated_data(resp, payload_put, resp_post_data)


@pytest.mark.v41
def test_positive_param_color_using_hex_color(
        logger,
        data,
        create_data_collections,
        put_collections,
        check_collections_updated_data,
):
    param = "color"
    enum_values = [random_util.random_hex_color()]

    amount = len(enum_values)
    resp_post_data = create_data_collections(amount=amount)["data"]

    payload_put = dict(data=[])
    for i in range(len(enum_values)):
        value = enum_values[i]
        logger.info(f"- {param!r}: {value!r}")
        payload_put["data"].append(
            dict(id=resp_post_data[i]["id"]) | {f"{param}": value}
        )
        logger.info("-" * 20)
    resp = put_collections(payload_put)

    check_collections_updated_data(resp, payload_put, resp_post_data)


def test_positive_param_alerts(
        logger,
        data,
        create_data_collections,
        put_collections,
        check_collections_updated_data,
):
    param = "alerts"
    enum_values = [0, 1, 3]

    amount = len(enum_values)
    resp_post_data = create_data_collections(amount=amount)["data"]

    payload_put = dict(data=[])
    for i in range(len(enum_values)):
        value = [
            collections_model.full_params()["alerts"][0]
            for _ in range(enum_values[i])
        ]
        logger.info(f"- {param!r}: {value!r}")
        payload_put["data"].append(
            dict(id=resp_post_data[i]["id"]) | {f"{param}": value}
        )
        logger.info("-" * 20)
    resp = put_collections(payload_put)

    check_collections_updated_data(resp, payload_put, resp_post_data)


@pytest.mark.parametrize(
    "param", ("flag", "is_hide", "kanban_mode", "is_expand", "view_mode", "is_trashed")
)
def test_positive_boolean_params(
        logger,
        data,
        create_data_collections,
        put_collections,
        check_collections_updated_data,
        param,
):
    enum_values = [0, 1]
    amount = len(enum_values)
    resp_post_data = create_data_collections(amount=amount)["data"]

    payload_put = dict(data=[])
    for i in range(len(enum_values)):
        value = enum_values[i]
        logger.info(f"- {param!r}: {value!r}")
        payload_put["data"].append(
            dict(id=resp_post_data[i]["id"]) | {f"{param}": value}
        )
        logger.info("-" * 20)
    resp = put_collections(payload_put)

    check_collections_updated_data(resp, payload_put, resp_post_data)


def test_positive_param_icon(
        logger,
        data,
        create_data_collections,
        put_collections,
        check_collections_updated_data,
        get_icon_shortcut,
):
    param = "icon"
    enum_values = [random.choice(get_icon_shortcut), random.choice(get_icon_shortcut)]

    amount = len(enum_values)
    resp_post_data = create_data_collections(amount=amount)["data"]

    payload_put = dict(data=[])
    for i in range(len(enum_values)):
        value = enum_values[i]
        logger.info(f"- {param!r}: {value!r}")
        payload_put["data"].append(
            dict(id=resp_post_data[i]["id"]) | {f"{param}": value}
        )
        logger.info("-" * 20)
    resp = put_collections(payload_put)

    check_collections_updated_data(resp, payload_put, resp_post_data)


def test_positive_readonly_params(
        logger,
        data,
        create_data_collections,
        put_collections,
        check_collections_updated_data,
):
    amount = 1
    resp_post_data = create_data_collections(amount=amount)["data"]

    payload_put = dict(
        data=[collections_model.required(id=resp_post_data[0]["id"])]
    )

    payload_readonly = dict(
        type=random.choice((0, 1, 2, 3)), created_date=19, updated_date=90
    )
    payload_full = dict(data=[payload_put["data"][0] | payload_readonly])
    resp = put_collections(payload_full)

    check_collections_updated_data(resp, payload_put, resp_post_data)
    response_util.check_payload_not_contains(resp["data"], payload_readonly)


def test_positive_junk_params(
        logger,
        data,
        create_data_collections,
        put_collections,
        check_collections_updated_data,
):
    amount = 1
    resp_post_data = create_data_collections(amount=amount)["data"]

    payload_put = dict(
        data=[collections_model.required(id=resp_post_data[0]["id"])]
    )

    payload_junk = dict(
        junk_param="shutdown -h now",
        invalid=123,
    )
    payload_full = dict(data=[payload_put["data"][0] | payload_junk])
    resp = put_collections(payload_full)

    check_collections_updated_data(resp, payload_put, resp_post_data)
    response_util.check_payload_not_contains(resp["data"], payload_junk)


def test_positive_one_item_success_and_fail(
        logger,
        data,
        create_data_collections,
        put_collections,
        check_collections_updated_data,
):
    param = "name"
    enum_values = [random_util.random_title(), 123]

    amount = len(enum_values)
    resp_post_data = create_data_collections(amount=amount)["data"]

    payload_put = dict(data=[])
    for i in range(len(enum_values)):
        value = enum_values[i]
        logger.info(f"- {param!r}: {value!r}")
        payload_put["data"].append(
            dict(id=resp_post_data[i]["id"]) | {f"{param}": value}
        )
        logger.info("-" * 20)
    resp = put_collections(payload_put, check_code=207)

    u_item = 0 if resp_post_data[0]["id"] == resp["data"][0]["id"] else 1
    check_collections_updated_data(
        resp, dict(data=[payload_put["data"][0]]), resp_post_data[u_item]
    )

    response_util.check_payload_equals(
        resp["error"],
        dict(
            errors=[
                dict(
                    code="validationFailed",
                    message="name must be a string",
                    attributes=dict(name=123),
                )
            ]
        ),
    )


@pytest.mark.v41
def test_positive_duplicate_items_in_single_request(
        logger,
        data,
        create_data_collections,
        put_collections,
        check_collections_updated_data,
):
    param = collections_model.required()

    amount = 1
    resp_post_data = create_data_collections(amount=amount)["data"]

    payload_put = dict(data=[])
    for i in range(2):
        payload_put["data"].append(dict(id=resp_post_data[0]["id"]) | param)
    resp = put_collections(payload_put, check_code=207)

    check_collections_updated_data(
        resp, dict(data=[payload_put["data"][0]]), resp_post_data
    )

    response_util.check_payload_equals(
        resp["error"],
        dict(
            errors=[
                dict(
                    code="collectionDuplicatedIdBatch",
                    message="Duplicated collection id",
                    attributes=dict(id=resp_post_data[0]["id"]),
                )
            ]
        ),
    )


# ---------------- #
# CHILD COLLECTION #
# ---------------- #


def test_positive_param_parent_id(
        logger, data, create_collections, put_collections, check_collections_updated_data
):
    param = "parent_id"
    amount = 2
    resp_post_data = create_collections(amount=amount)["data"]

    enum_values = [resp_post_data[-1]["id"], 0]

    for i in range(len(enum_values)):
        value = enum_values[i]
        payload_put = dict(data=[])
        logger.info(f"- {param!r}: {value!r}")
        payload_put["data"].append(
            dict(id=resp_post_data[0]["id"]) | {f"{param}": value}
        )
        logger.info("-" * 20)
        resp = put_collections(payload_put)

        check_collections_updated_data(resp, payload_put, resp_post_data[0])


def test_positive_param_parent_id_within_7_levels(
        logger, data, create_collections, put_collections, check_collections_updated_data
):
    param = "parent_id"
    max_level = random_util.random_int_min_max(3, 7)
    resp_post_data = create_collections(amount=max_level)["data"]
    id_sorted = sorted(resp_post_data, key=lambda x: x["id"])

    parent_id = 0
    payload_put = dict(data=[])
    for i in range(len(id_sorted)):
        logger.info(f"- Level: {i + 1!r}")
        payload_put["data"].append(
            dict(id=id_sorted[i]["id"]) | {f"{param}": parent_id}
        )
        parent_id = id_sorted[i]["id"]
        logger.info("-" * 20)
    resp = put_collections(payload_put)
    check_collections_updated_data(resp, payload_put, resp_post_data)


def test_positive_param_parent_id_with_exceed_level(
        logger,
        data,
        create_collections,
        put_collections,
        check_collections_updated_data,
        schema_collections,
):
    param = "parent_id"
    exceed_level = 8
    resp_post_data = create_collections(amount=exceed_level)["data"]
    id_sorted = sorted(resp_post_data, key=lambda x: x["id"])

    parent_id = 0

    for i in range(len(id_sorted)):
        logger.info(f"- Level: {i + 1!r}")
        payload_put = dict(data=[dict(id=id_sorted[i]["id"]) | {f"{param}": parent_id}])
        if (i + 1) == exceed_level:
            resp = put_collections(
                payload_put, check_code=400, schema=schema_collections["multiple_error"]
            )
            response_util.check_payload_contains(
                resp["response_json"],
                dict(
                    errors=[
                        dict(
                            code="collectionLevelExceeded",
                            message="The collection exceeds 7 levels",
                            attributes=dict(id=id_sorted[i]["id"], parent_id=parent_id),
                        )
                    ]
                ),
                key="error",
            )
            break
        resp = put_collections(payload_put)
        check_collections_updated_data(resp, payload_put, [id_sorted[i]])
        parent_id = id_sorted[i]["id"]
        logger.info("-" * 20)


@allure.issue(url="https://floware.atlassian.net/browse/FB-1985", name="FB-1985")
def test_negative_param_parent_id_with_exceed_level_in_single_request_FB_1985(
        logger, data, create_collections, put_collections, check_collections_updated_data
):
    param = "parent_id"
    exceed_level = 8
    resp_post_data = create_collections(amount=exceed_level)["data"]
    id_sorted = sorted(resp_post_data, key=lambda x: x["id"])
    parent_id = 0
    payload_put = dict(data=[])
    for i in range(len(id_sorted)):
        logger.info(f"- Level: {i + 1!r}")
        payload_put["data"].append(
            dict(id=id_sorted[i]["id"]) | {f"{param}": parent_id}
        )
        parent_id = id_sorted[i]["id"]
        logger.info("-" * 20)

    resp = put_collections(payload_put, check_code=207)

    expected_resp_post_data_data = [
        item
        for item in resp_post_data
        if item["id"] != resp["error"]["errors"][0]["attributes"]["id"]
    ]
    expected_payload_put = dict(
        data=[
            item
            for item in payload_put["data"]
            if item["id"] != resp["error"]["errors"][0]["attributes"]["id"]
        ]
    )
    check_collections_updated_data(
        resp, expected_payload_put, expected_resp_post_data_data
    )
    response_util.check_payload_contains(
        resp["response_json"]["error"]["errors"],
        [
            dict(
                code="collectionLevelExceeded",
                message="The collection exceeds 7 levels",
            )
        ],
    )


@allure.issue(url="https://floware.atlassian.net/browse/FB-1994", name="FB-1994")
def test_positive_duplicate_name_in_different_levels_FB_1994(
        logger,
        data,
        create_collections,
        put_collections,
        check_collections_updated_data,
        schema_collections,
):
    max_level = 7
    col_name = random_util.random_title()
    resp_post_data = create_collections(amount=max_level)["data"]
    id_sorted = sorted(resp_post_data, key=lambda x: x["id"])

    parent_id = 0
    for i in range(len(id_sorted)):
        logger.info(f"- Level: {i + 1!r}")
        payload_put = dict(
            data=[
                dict(id=id_sorted[i]["id"]) | {"name": col_name, "parent_id": parent_id}
            ]
        )
        resp = put_collections(payload_put)
        check_collections_updated_data(resp, payload_put, [id_sorted[i]])
        parent_id = id_sorted[i]["id"]
        logger.info("-" * 20)


@allure.issue(url="https://floware.atlassian.net/browse/FB-1994", name="FB-1994")
def test_positive_duplicate_name_in_different_levels_in_single_request_FB_1994(
        logger,
        data,
        create_collections,
        put_collections,
        check_collections_updated_data,
        schema_collections,
):
    max_level = 7
    col_name = random_util.random_title()
    resp_post_data = create_collections(amount=max_level)["data"]
    id_sorted = sorted(resp_post_data, key=lambda x: x["id"])

    parent_id = 0
    payload_put = dict(data=[])
    for i in range(len(id_sorted)):
        logger.info(f"- Level: {i + 1!r}")
        payload_put["data"].append(
            dict(id=id_sorted[i]["id"]) | {"name": col_name, "parent_id": parent_id}
        )
        parent_id = id_sorted[i]["id"]
        logger.info("-" * 20)
    resp = put_collections(payload_put)
    check_collections_updated_data(resp, payload_put, resp_post_data)


# -------- #
# NEGATIVE #
# -------- #


@pytest.mark.parametrize("param", ("id",))
def test_negative_missing_each_required_params(
        data, put_collections, param
):
    msg = dict(
        id=ErrMsgDict(
            param=param,
            attributes=dict(),
        )
        .not_be_null_or_undefined()
        .positive()
        .integer()
        .not_be_empty()
        .error_dict()
    )
    test_util.verify_invalid_params_multiple_objects(
        api_function=put_collections,
        payload=dict(data=[collections_model.required()]),
        invalid_param_name=param,
        error_dict=msg,
        is_missing=True
    )


@pytest.mark.parametrize("param", ("id",))
def test_negative_required_param_with_empty_value(
        data, put_collections, param
):
    msg = dict(
        id=ErrMsgDict(
            param=param,
            attributes=dict(),
        )
        .not_be_null_or_undefined()
        .positive()
        .integer()
        .not_be_empty()
        .error_dict()
    )
    test_util.verify_invalid_params_multiple_objects(
        api_function=put_collections,
        payload=dict(data=[collections_model.required()]),
        invalid_param_name=param,
        error_dict=msg,
        is_missing=False
    )


def test_negative_readonly_params_only(
        logger,
        data,
        put_collections,
        schema_collections,
        create_data_collections,
        runtime_profile,
        check_collections_updated_data,
):
    params = ["id", "calendar_id", "type"]
    amount = 1
    resp_post_data = create_data_collections(amount=amount)["data"]
    collection_id = resp_post_data[0]["id"]

    value = dict(
        id=collection_id,
        calendar_id=str(uuid.uuid4()),
        type=random.choice((0, 1, 2, 3)),
    )

    for param in params:
        logger.info(f"- Update with {param!r} only")
        payload = dict(data=[dict(id=collection_id)])
        payload["data"][0][param] = value[param]
        if "40" in runtime_profile["env"]:
            resp = put_collections(
                payload,
                check_code=400,
                schema=schema_collections["multiple_error"],
            )
            response_util.check_payload_contains(
                resp["response_json"],
                dict(
                    errors=[
                        dict(
                            code="collectionNothingToUpdate",
                            message="Nothing to update",
                            attributes={"id": collection_id},
                        )
                    ]
                ),
                key="error",
            )
        else:
            resp = put_collections(payload)
            resp_post_data[0].pop("updated_date", None)
            check_collections_updated_data(
                resp, dict(data=resp_post_data), resp_post_data[0]
            )


def test_negative_invalid_param_id(
        logger,
        put_collections,
        schema_collections,
):
    param = "id"
    msg_1 = f"{param} must be an integer number"
    msg_2 = f"{param} must be a positive number, {msg_1}"
    msg_3 = f"{msg_2}, id should not be empty"
    msg_4 = f"id should not be null or undefined, {msg_3}"
    msg_5 = "Collection not found"

    code_1 = "validationFailed"
    code_2 = "collectionNotFound"

    error_list = (
        ("🤪-aa-🤪", code_1, msg_2),
        (dict(id=90), code_1, msg_2),
        ([11, 2, 3], code_1, msg_2),
        (True, code_1, msg_2),
        ("", code_1, msg_3),
        (1.1, code_1, msg_1),
        (None, code_1, msg_4),
        (random_util.random_int_by_len(15), code_2, msg_5),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[collections_model.required()])
        payload["data"][0][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_name(
        logger,
        put_collections,
        schema_collections,
):
    param = "name"
    msg_1 = f"{param} must be a string"
    msg_2 = f"{param} should not be empty"

    code_1 = "validationFailed"

    error_list = (
        (dict(id=90), code_1, msg_1),
        ([11, 2, 3], code_1, msg_1),
        (True, code_1, msg_1),
        ("", code_1, msg_2),
        (1.1, code_1, msg_1),
        (0, code_1, msg_1),
        (1, code_1, msg_1),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[dict(id=random_util.random_int_by_len(15))])
        payload["data"][0][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_exist_name(
        logger,
        data,
        put_collections,
        schema_collections,
        create_collections,
        runtime_profile,
):
    param = "name"
    resp_post_data = create_collections(amount=2)["data"]
    collection_id = resp_post_data[-1]["id"]
    collection_name = resp_post_data[0]["name"]

    payload = dict(data=[dict(id=collection_id)])
    payload["data"][0][param] = collection_name
    resp = put_collections(
        payload,
        check_code=400,
        schema=schema_collections["multiple_error"],
    )
    response_util.check_payload_contains(
        resp["response_json"],
        dict(
            errors=[
                dict(
                    code="collectionDuplicatedName",
                    message="Duplicated collection name at the same level",
                    attributes=(
                        {"id": collection_id, f"{param}": collection_name}
                        # if "40" in runtime_profile["env"]
                        # else {f"{param}": collection_name}
                    ),
                )
            ]
        ),
        key="error",
    )


def test_negative_invalid_param_color(
        logger,
        data,
        put_collections,
        schema_collections,
        runtime_profile,
):
    param = "color"
    msg_1 = f"{param} must be a hexa color code"
    if "40" in runtime_profile["env"]:
        msg_1 = (
            f"{param} must be one of the following values: {', '.join(data.collections_color)}, "
            f"{param} must be a hexadecimal color"
        )

    msg_2 = f"{msg_1}, {param} should not be empty"

    code_1 = "validationFailed"

    error_list = (
        (dict(id=90), code_1, msg_1),
        ([11, 2, 3], code_1, msg_1),
        (True, code_1, msg_1),
        ("", code_1, msg_2),
        (1.1, code_1, msg_1),
        (0, code_1, msg_1),
        (1, code_1, msg_1),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[dict(id=random_util.random_int_by_len(15))])
        payload["data"][0][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_parent_id(
        logger, put_collections, schema_collections, runtime_profile
):
    param = "parent_id"
    msg_1 = f"{param} must not be less than 0"
    msg_2 = f"{param} must be an integer number"
    msg_3 = f"{msg_1}, {msg_2}"
    msg_4 = f"{param} should not be empty, {msg_1}, {msg_2}"

    code_1 = "validationFailed"

    error_list = (
        ("🤪-aa-🤪", code_1, msg_3),
        (dict(id=90), code_1, msg_3),
        ([11, 2, 3], code_1, msg_3),
        (True, code_1, msg_3),
        ("", code_1, msg_4),
        (1.1, code_1, msg_2),
        (-1, code_1, msg_1),
        (None, code_1, msg_4),
    )

    if "40" in runtime_profile["env"]:
        error_list = (
            ("🤪-aa-🤪", code_1, msg_3),
            (dict(id=90), code_1, msg_3),
            ([11, 2, 3], code_1, msg_3),
            (True, code_1, msg_3),
            ("", code_1, msg_3),
            (1.1, code_1, msg_2),
            (-1, code_1, msg_1),
            (None, code_1, msg_3),
        )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[dict(id=random_util.random_int_by_len(15))])
        payload["data"][0][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_not_exist_parent_id(
        logger, data, put_collections, schema_collections, create_data_collections
):
    param = "parent_id"
    resp_post_data = create_data_collections(amount=1)["data"]
    collection_id = resp_post_data[0]["id"]
    parent_id = random_util.random_int_by_len(15)

    payload = dict(data=[dict(id=collection_id)])
    payload["data"][0][param] = parent_id
    resp = put_collections(
        payload,
        check_code=400,
        schema=schema_collections["multiple_error"],
    )
    response_util.check_payload_contains(
        resp["response_json"],
        dict(
            errors=[
                dict(
                    code="collectionParentNotFound",
                    message="Parent collection is not found",
                    attributes={"id": collection_id, f"{param}": parent_id},
                )
            ]
        ),
        key="error",
    )


@pytest.mark.parametrize("param", ("due_date", "recent_time"))
def test_negative_invalid_timestamp_params(
        logger, put_collections, schema_collections, param
):
    msg_1 = f"{param} must not be less than 0"
    msg_2 = f"{msg_1}, {param} must be a number conforming to the specified constraints"

    code_1 = "validationFailed"

    error_list = (
        ("🤪-aa-🤪", code_1, msg_2),
        (dict(id=90), code_1, msg_2),
        ([11, 2, 3], code_1, msg_2),
        (True, code_1, msg_2),
        ("", code_1, msg_2),
        (-1, code_1, msg_1),
        (None, code_1, msg_2),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[dict(id=random_util.random_int_by_len(15))])
        payload["data"][0][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_alerts(
        logger,
        put_collections,
        schema_collections,
):
    param = "alerts"
    msg_1 = ErrMsgDict(param).max_elements().array().object_or_array()
    msg_2 = ErrMsgDict(param).not_be_null_or_undefined().uuid().string().not_be_empty()
    msg_3 = ErrMsgDict(param).object_or_array()

    error_list = (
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

    for value, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[dict(id=random_util.random_int_by_len(15))])
        payload["data"][0][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                msg.error_dict(
                    param=param if not isinstance(value, dict) else "uid",
                    attributes={f"{param}": value},
                )
            ]
        )

        if isinstance(value, list):
            error["errors"][0]["attributes"] = {"0": value[0]}
        elif isinstance(value, dict):
            error["errors"][0]["attributes"] = {}

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_alerts_uid(
        logger,
        put_collections,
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

    error_list = (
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

        payload = dict(
            data=[
                collections_model.full_params(
                    id=random_util.random_int_by_len(15)
                )
            ]
        )
        payload["data"][0]["alerts"][0][param] = value

        resp_error = put_collections(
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


def test_negative_invalid_param_alerts_action(
        logger,
        put_collections,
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

        payload = dict(
            data=[
                collections_model.full_params(
                    id=random_util.random_int_by_len(15)
                )
            ]
        )
        payload["data"][0]["alerts"][0][param] = value

        resp_error = put_collections(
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
        put_collections,
        schema_collections,
):
    param = "description"
    msg_1 = f"{param} must be a string"
    msg_2 = f"{param} should not be empty"
    msg_3 = (
        f"{param} should not be null or undefined, {msg_1}, {param} should not be empty"
    )

    code_1 = "validationFailed"

    error_list = (
        (dict(id=90), code_1, msg_1),
        ([11, 2, 3], code_1, msg_1),
        (True, code_1, msg_1),
        ("", code_1, msg_2),
        (1.1, code_1, msg_1),
        (-1, code_1, msg_1),
        (0, code_1, msg_1),
        (1, code_1, msg_1),
        (None, code_1, msg_3),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(
            data=[
                collections_model.full_params(
                    id=random_util.random_int_by_len(15)
                )
            ]
        )
        payload["data"][0]["alerts"][0][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_alerts_trigger(
        logger,
        put_collections,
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

        payload = dict(
            data=[
                collections_model.full_params(
                    id=random_util.random_int_by_len(15)
                )
            ]
        )
        payload["data"][0]["alerts"][0][param] = value

        resp_error = put_collections(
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
        put_collections,
        schema_collections,
):
    param = "past"
    msg_1 = f"{param} must be a boolean value"
    msg_2 = f"{msg_1}, {param} should not be empty"
    msg_3 = f"{param} should not be null or undefined, {msg_2}"

    code_1 = "validationFailed"

    error_list = (
        ("🤪-aa-🤪", code_1, msg_1),
        (dict(id=90), code_1, msg_1),
        ([11, 2, 3], code_1, msg_1),
        ("", code_1, msg_2),
        (1.1, code_1, msg_1),
        (-1, code_1, msg_1),
        (0, code_1, msg_1),
        (1, code_1, msg_1),
        (None, code_1, msg_3),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(
            data=[
                collections_model.full_params(
                    id=random_util.random_int_by_len(15)
                )
            ]
        )
        payload["data"][0]["alerts"][0]["trigger"][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_alerts_trigger_weeks(
        logger,
        put_collections,
        schema_collections,
):
    param = "weeks"
    msg_1 = f"{param} must be an integer number"
    msg_4 = f"{param} must not be less than 0"
    msg_5 = f"{param} must not be greater than 4"
    msg_2 = f"{msg_5}, {msg_4}, {msg_1}"
    msg_3 = f"{msg_2}, {param} should not be empty"
    msg_6 = f"{param} should not be null or undefined, {msg_3}"

    code_1 = "validationFailed"

    error_list = (
        ("🤪-aa-🤪", code_1, msg_2),
        (dict(id=90), code_1, msg_2),
        ([11, 2, 3], code_1, msg_2),
        ("", code_1, msg_3),
        (1.1, code_1, msg_1),
        (-1, code_1, msg_4),
        (5, code_1, msg_5),
        (None, code_1, msg_6),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(
            data=[
                collections_model.full_params(
                    id=random_util.random_int_by_len(15)
                )
            ]
        )
        payload["data"][0]["alerts"][0]["trigger"][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_alerts_trigger_days(
        logger,
        put_collections,
        schema_collections,
):
    param = "days"
    msg_1 = f"{param} must be an integer number"
    msg_4 = f"{param} must not be less than 0"
    msg_5 = f"{param} must not be greater than 30"
    msg_2 = f"{msg_5}, {msg_4}, {msg_1}"
    msg_3 = f"{msg_2}, {param} should not be empty"
    msg_6 = f"{param} should not be null or undefined, {msg_3}"

    code_1 = "validationFailed"

    error_list = (
        ("🤪-aa-🤪", code_1, msg_2),
        (dict(id=90), code_1, msg_2),
        ([11, 2, 3], code_1, msg_2),
        ("", code_1, msg_3),
        (1.1, code_1, msg_1),
        (-1, code_1, msg_4),
        (31, code_1, msg_5),
        (None, code_1, msg_6),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(
            data=[
                collections_model.full_params(
                    id=random_util.random_int_by_len(15)
                )
            ]
        )
        payload["data"][0]["alerts"][0]["trigger"][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_alerts_trigger_hours(
        logger,
        put_collections,
        schema_collections,
):
    param = "hours"
    msg_1 = f"{param} must be an integer number"
    msg_4 = f"{param} must not be less than 0"
    msg_5 = f"{param} must not be greater than 24"
    msg_2 = f"{msg_5}, {msg_4}, {msg_1}"
    msg_3 = f"{msg_2}, {param} should not be empty"
    msg_6 = f"{param} should not be null or undefined, {msg_3}"

    code_1 = "validationFailed"

    error_list = (
        ("🤪-aa-🤪", code_1, msg_2),
        (dict(id=90), code_1, msg_2),
        ([11, 2, 3], code_1, msg_2),
        ("", code_1, msg_3),
        (1.1, code_1, msg_1),
        (-1, code_1, msg_4),
        (25, code_1, msg_5),
        (None, code_1, msg_6),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(
            data=[
                collections_model.full_params(
                    id=random_util.random_int_by_len(15)
                )
            ]
        )
        payload["data"][0]["alerts"][0]["trigger"][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_alerts_trigger_minutes(
        logger,
        put_collections,
        schema_collections,
):
    param = "minutes"
    msg_1 = f"{param} must be an integer number"
    msg_4 = f"{param} must not be less than 0"
    msg_5 = f"{param} must not be greater than 60"
    msg_2 = f"{msg_5}, {msg_4}, {msg_1}"
    msg_3 = f"{msg_2}, {param} should not be empty"
    msg_6 = f"{param} should not be null or undefined, {msg_3}"

    code_1 = "validationFailed"

    error_list = (
        ("🤪-aa-🤪", code_1, msg_2),
        (dict(id=90), code_1, msg_2),
        ([11, 2, 3], code_1, msg_2),
        ("", code_1, msg_3),
        (1.1, code_1, msg_1),
        (-1, code_1, msg_4),
        (61, code_1, msg_5),
        (None, code_1, msg_6),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(
            data=[
                collections_model.full_params(
                    id=random_util.random_int_by_len(15)
                )
            ]
        )
        payload["data"][0]["alerts"][0]["trigger"][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_alerts_trigger_seconds(
        logger,
        put_collections,
        schema_collections,
):
    param = "seconds"
    msg_1 = f"{param} must be an integer number"
    msg_4 = f"{param} must not be less than 0"
    msg_5 = f"{param} must not be greater than 60"
    msg_2 = f"{msg_5}, {msg_4}, {msg_1}"
    msg_3 = f"{msg_2}, {param} should not be empty"
    msg_6 = f"{param} should not be null or undefined, {msg_3}"

    code_1 = "validationFailed"

    error_list = (
        ("🤪-aa-🤪", code_1, msg_2),
        (dict(id=90), code_1, msg_2),
        ([11, 2, 3], code_1, msg_2),
        ("", code_1, msg_3),
        (1.1, code_1, msg_1),
        (-1, code_1, msg_4),
        (61, code_1, msg_5),
        (None, code_1, msg_6),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(
            data=[
                collections_model.full_params(
                    id=random_util.random_int_by_len(15)
                )
            ]
        )
        payload["data"][0]["alerts"][0]["trigger"][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


@pytest.mark.parametrize("param", ("is_hide", "kanban_mode", "is_expand", "view_mode"))
def test_negative_invalid_boolean_params(
        logger, put_collections, schema_collections, param
):
    msg_1 = f"{param} must be one of the following values: 0, 1"
    msg_2 = f"{msg_1}, {param} must be an integer number"

    code_1 = "validationFailed"

    error_list = (
        ("🤪-aa-🤪", code_1, msg_2),
        (dict(id=90), code_1, msg_2),
        ([11, 2, 3], code_1, msg_2),
        (True, code_1, msg_2),
        ("", code_1, msg_2),
        (1.1, code_1, msg_2),
        (-1, code_1, msg_1),
        (2, code_1, msg_1),
        (None, code_1, msg_2),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[dict(id=random_util.random_int_by_len(15))])
        payload["data"][0][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_flag(logger, put_collections, schema_collections):
    param = "flag"
    msg_1 = f"{param} must be one of the following values: 0, 1"

    code_1 = "validationFailed"

    error_list = (
        ("🤪-aa-🤪", code_1, msg_1),
        (dict(id=90), code_1, msg_1),
        ([11, 2, 3], code_1, msg_1),
        (True, code_1, msg_1),
        ("", code_1, msg_1),
        (1.1, code_1, msg_1),
        (-1, code_1, msg_1),
        (2, code_1, msg_1),
        (None, code_1, msg_1),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[dict(id=random_util.random_int_by_len(15))])
        payload["data"][0][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_is_trashed(logger, put_collections, schema_collections):
    param = "is_trashed"
    msg_1 = f"{param} must be one of the following values: 0, 1"

    code_1 = "validationFailed"

    error_list = (
        ("🤪-aa-🤪", code_1, msg_1),
        (dict(id=90), code_1, msg_1),
        ([11, 2, 3], code_1, msg_1),
        (True, code_1, msg_1),
        ("", code_1, msg_1),
        (1.1, code_1, msg_1),
        (-1, code_1, msg_1),
        (2, code_1, msg_1),
        (None, code_1, msg_1),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[dict(id=random_util.random_int_by_len(15))])
        payload["data"][0][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_icon(logger, put_collections, schema_collections):
    param = "icon"

    msg_1 = f"{param} must be a string"
    msg_2 = "Collection icon not found"
    msg_3 = f"{param} should not be empty"
    msg_4 = f"{msg_1}, {msg_3}"

    code_1 = "validationFailed"
    code_2 = "collectionIconNotFound"

    error_list = (
        ("🤪-aa-🤪", code_2, msg_2),
        (dict(id=90), code_1, msg_1),
        ([11, 2, 3], code_1, msg_1),
        (True, code_1, msg_1),
        ("", code_1, msg_3),
        (1.1, code_1, msg_1),
        (-1, code_1, msg_1),
        (2, code_1, msg_1),
        (None, code_1, msg_4),
    )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[dict(id=random_util.random_int_by_len(15))])
        payload["data"][0][param] = value

        resp_error = put_collections(
            payload,
            check_code=400,
            schema=schema_collections["multiple_error"],
        )["error"]

        error = dict(
            errors=[
                dict(
                    code=code,
                    message=msg,
                    attributes={f"{param}": value},
                )
            ]
        )

        response_util.check_payload_equals(resp_error, error)


def test_negative_invalid_param_data(put_collections):
    payload = collections_model.required()
    test_util.verify_invalid_param_data_multiple_objects(put_collections, payload)


# ---------- #
# PERMISSION #
# ---------- #


def test_negative_using_another_user_authorization(
        logger,
        data,
        headers_another,
        create_data_collections,
        put_collections,
        schema_collections,
):
    col = create_data_collections()
    col_id = col["data"][0]["id"]
    another_headers = headers_another

    payload_put = dict(data=[collections_model.required(id=col_id)])
    resp_data = put_collections(
        payload_put,
        user_headers=another_headers,
        check_code=400,
        schema=schema_collections["multiple_error"],
    )

    error = dict(
        errors=[
            ErrMsgDict(
                attributes=dict(id=col_id),
            )
            .collectionNotFound()
            .error_dict(),
        ]
    )
    response_util.check_data_equals(resp_data["error"], error)


# -------- #
# SCENARIO #
# -------- #


def test_positive_collections_tree_within_7_levels(
        logger, data, post_collections, put_collections, check_collections_updated_data
):
    param = "parent_id"
    max_level = 7
    tree_level_01 = random_util.random_int_min_max(1, max_level - 1)
    tree_level_02 = max_level - tree_level_01

    def _create_tree(level):
        _tree_ids = []
        _parent_id = 0
        for index in range(level):
            _resp = post_collections(
                dict(
                    data=[collections_model.required(parent_id=_parent_id)]
                ),
                step=PREREQUISITE,
            )
            _parent_id = _resp["data"][0]["id"]
            _tree_ids.append(_resp["data"][0])
        return _tree_ids

    logger.info(f"- Create first collections tree with {tree_level_01} levels")
    tree_ids_01 = _create_tree(tree_level_01)
    logger.info(f"- Create second collections tree with {tree_level_02} levels")
    tree_ids_02 = _create_tree(tree_level_02)
    logger.info("- Merge 2 collections trees within 7 levels")
    payload_put = dict(
        data=[dict(id=tree_ids_02[0]["id"]) | {f"{param}": tree_ids_01[-1]["id"]}]
    )
    resp = put_collections(payload_put)
    check_collections_updated_data(resp, payload_put, [tree_ids_02[0]])


def test_positive_collections_tree_exceed_level(
        logger,
        data,
        post_collections,
        put_collections,
        check_collections_updated_data,
        schema_collections,
):
    param = "parent_id"
    max_level = 8
    tree_level_01 = random_util.random_int_min_max(1, max_level - 1)
    tree_level_02 = max_level - tree_level_01

    def _create_tree(level):
        _tree_ids = []
        _parent_id = 0
        for index in range(level):
            _resp = post_collections(
                dict(
                    data=[collections_model.required(parent_id=_parent_id)]
                ),
                step=PREREQUISITE,
            )
            _parent_id = _resp["data"][0]["id"]
            _tree_ids.append(_resp["data"][0])
        return _tree_ids

    logger.info(f"- Create first collections tree with {tree_level_01} levels")
    tree_ids_01 = _create_tree(tree_level_01)
    logger.info(f"- Create second collections tree with {tree_level_02} levels")
    tree_ids_02 = _create_tree(tree_level_02)
    logger.info("- Merge 2 collections trees with exceed level")
    payload_put = dict(
        data=[dict(id=tree_ids_02[0]["id"]) | {f"{param}": tree_ids_01[-1]["id"]}]
    )
    resp_put = put_collections(
        payload_put, check_code=400, schema=schema_collections["multiple_error"]
    )

    error = dict(
        errors=[
            dict(
                code="collectionLevelExceeded",
                message="The collection exceeds 7 levels",
                attributes=dict(
                    id=tree_ids_02[0]["id"], parent_id=tree_ids_01[-1]["id"]
                ),
            )
        ]
    )
    response_util.check_payload_equals(resp_put["error"], error)


def test_negative_set_parent_collection_using_itself(
        data, headers, post_collections, put_collections, schema_collections
):
    payload_post_01 = dict(data=[collections_model.required()])
    resp_post_data_01 = post_collections(
        payload_post_01, step=PREREQUISITE, check_code=201
    )
    parent_id = resp_post_data_01["data"][0]["id"]

    payload = dict(
        data=[collections_model.required(id=parent_id, parent_id=parent_id)]
    )
    resp_put = put_collections(
        payload, check_code=400, schema=schema_collections["multiple_error"]
    )

    error = dict(
        errors=[
            dict(
                code="collectionParentItself",
                message="Could not set itself as parent collection",
                attributes=dict(id=parent_id, parent_id=parent_id),
            )
        ]
    )
    response_util.check_payload_equals(resp_put["error"], error)


def test_negative_set_parent_collection_using_child_collection(
        data, headers, post_collections, put_collections, schema_collections
):
    payload_post_01 = dict(data=[collections_model.required()])
    resp_post_data_01 = post_collections(
        payload_post_01, step=PREREQUISITE, check_code=201
    )
    parent_id = resp_post_data_01["data"][0]["id"]

    payload_post_02 = dict(
        data=[collections_model.required(parent_id=parent_id)]
    )
    resp_post_data_02 = post_collections(
        payload_post_02, step=PREREQUISITE, check_code=201
    )
    child_id = resp_post_data_02["data"][0]["id"]

    payload = dict(
        data=[collections_model.required(id=parent_id, parent_id=child_id)]
    )
    resp_put = put_collections(
        payload, check_code=400, schema=schema_collections["multiple_error"]
    )

    error = dict(
        errors=[
            dict(
                code="collectionCircularReference",
                message="Collection tree could not have circular reference",
                attributes=dict(id=parent_id, parent_id=child_id),
            )
        ]
    )
    response_util.check_payload_equals(resp_put["error"], error)


@allure.issue(url="https://floware.atlassian.net/browse/FB-1986", name="FB-1986")
def test_negative_multiple_items_with_circular_reference_FB_1986(
        logger, data, create_collections, put_collections, check_collections_updated_data
):
    param = "parent_id"
    max_level = random_util.random_int_min_max(2, 6)
    resp_post_data = create_collections(amount=max_level)["data"]
    id_sorted = sorted(resp_post_data, key=lambda x: x["id"])

    payload_put = dict(data=[])
    for i in range(len(id_sorted)):
        logger.info(f"- Level: {i + 1!r}")
        payload_put["data"].append(
            dict(id=id_sorted[i]["id"]) | {f"{param}": id_sorted[i - 1]["id"]}
        )
        logger.info("-" * 20)
    resp = put_collections(payload_put, check_code=207)
    expected_resp_post_data_data = [
        item
        for item in resp_post_data
        if item["id"] != resp["error"]["errors"][0]["attributes"]["id"]
    ]
    expected_payload_put = dict(
        data=[
            item
            for item in payload_put["data"]
            if item["id"] != resp["error"]["errors"][0]["attributes"]["id"]
        ]
    )
    check_collections_updated_data(
        resp, expected_payload_put, expected_resp_post_data_data
    )

    error = dict(
        errors=[
            dict(
                code="collectionCircularReference",
                message="Collection tree could not have circular reference",
            )
        ]
    )
    response_util.check_payload_contains(resp["error"]["errors"], error["errors"])


@allure.issue(url="https://floware.atlassian.net/browse/FB-1974", name="FB-1974")
def test_negative_set_parent_collection_using_trashed_collection_FB_1974(
        data,
        headers,
        post_collections,
        put_collections,
        schema_collections,
        trash_objects,
        verify_trashed_items,
):
    payload_post_01 = dict(data=[collections_model.required()])
    resp_post_data_01 = post_collections(
        payload_post_01, step=PREREQUISITE, check_code=201
    )
    parent_id = resp_post_data_01["data"][0]["id"]

    payload_post_02 = dict(data=[collections_model.required()])
    resp_post_data_02 = post_collections(
        payload_post_02, step=PREREQUISITE, check_code=201
    )
    trash_id = resp_post_data_02["data"][0]["id"]

    resp_trash = trash_objects("FOLDER", dict(object_id=trash_id), step=PREREQUISITE)

    # Verify collection
    verify_trashed_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_trash["data"][0]["updated_date"],
        ids=trash_id,
        is_trashed=1,
    )

    payload = dict(
        data=[collections_model.required(id=parent_id, parent_id=trash_id)]
    )
    resp_put = put_collections(
        payload, check_code=400, schema=schema_collections["multiple_error"]
    )

    error = dict(
        errors=[
            dict(
                code="collectionTrashed",
                message="Collection is trashed",
                attributes=dict(id=parent_id, parent_id=trash_id),
            )
        ]
    )
    response_util.check_payload_equals(resp_put["error"], error)


@allure.issue(url="https://floware.atlassian.net/browse/FB-1992", name="FB-1992")
def test_negative_move_and_change_name_collections_with_duplicate_name_from_different_levels_to_same_level_FB_1992(
        logger, data, post_collections, put_collections, schema_collections
):
    max_level = 7
    col_ids = []
    parent_id = 0
    for index in range(max_level):
        resp = post_collections(
            dict(data=[collections_model.required(parent_id=parent_id)]),
            step=PREREQUISITE,
        )
        parent_id = resp["data"][0]["id"]
        col_ids.append(resp["data"][0])

    sorted_col_ids = sorted(col_ids, key=lambda k: k["id"])

    for i in range(1, len(sorted_col_ids) - 1):
        logger.info(f"- Level: {i}")
        payload_put = dict(
            data=[
                dict(id=sorted_col_ids[i]["id"])
                | {
                    "name": sorted_col_ids[i - 1]["name"],
                    "parent_id": sorted_col_ids[i - 1]["parent_id"],
                }
            ]
        )
        resp_put = put_collections(
            payload_put, check_code=400, schema=schema_collections["multiple_error"]
        )

        error = dict(
            errors=[
                dict(
                    code="collectionDuplicatedName",
                    message="Duplicated collection name at the same level",
                    attributes=dict(
                        id=sorted_col_ids[i]["id"], name=sorted_col_ids[i - 1]["name"]
                    ),
                )
            ]
        )
        response_util.check_payload_equals(resp_put["error"], error)
        logger.info("-" * 20)


@allure.issue(url="https://floware.atlassian.net/browse/FB-1992", name="FB-1992")
def test_negative_move_collections_with_duplicate_name_from_different_levels_to_same_level_FB_1992(
        logger, data, post_collections, put_collections, schema_collections
):
    col_name = random_util.random_title()
    max_level = 7
    col_ids = []
    parent_id = 0
    for index in range(max_level):
        resp = post_collections(
            dict(
                data=[
                    collections_model.required(
                        name=col_name, parent_id=parent_id
                    )
                ]
            ),
            step=PREREQUISITE,
        )
        parent_id = resp["data"][0]["id"]
        col_ids.append(resp["data"][0])

    sorted_col_ids = sorted(col_ids, key=lambda k: k["id"])

    for i in range(1, len(sorted_col_ids) - 1):
        logger.info(f"- Level: {i}")
        payload_put = dict(
            data=[
                dict(id=sorted_col_ids[i]["id"])
                | {"parent_id": sorted_col_ids[i - 1]["parent_id"]}
            ]
        )
        resp_put = put_collections(
            payload_put, check_code=400, schema=schema_collections["multiple_error"]
        )

        error = dict(
            errors=[
                dict(
                    code="collectionDuplicatedName",
                    message="Duplicated collection name at the same level",
                    attributes=dict(
                        id=sorted_col_ids[i]["id"], name=sorted_col_ids[i - 1]["name"]
                    ),
                )
            ]
        )
        response_util.check_payload_equals(resp_put["error"], error)
        logger.info("-" * 20)


@allure.issue(url="https://floware.atlassian.net/browse/FB-1992", name="FB-1992")
def test_negative_move_collections_with_duplicate_name_from_different_levels_to_same_level_in_single_request_FB_1992(
        logger,
        data,
        post_collections,
        put_collections,
        schema_collections,
        check_collections_updated_data,
):
    col_name = random_util.random_title()
    max_level = 7
    col_ids = []
    parent_id = 0
    for index in range(max_level):
        resp = post_collections(
            dict(
                data=[
                    collections_model.required(
                        name=col_name, parent_id=parent_id
                    )
                ]
            ),
            step=PREREQUISITE,
        )
        parent_id = resp["data"][0]["id"]
        col_ids.append(resp["data"][0])

    sorted_col_ids = sorted(col_ids, key=lambda k: k["id"])
    update_fields = random.choice((["id", "parent_id"], ["id", "parent_id", "name"]))

    for i in range(1, len(sorted_col_ids) - 1):
        logger.info(f"- Level: {i}")
        payload_put = dict(
            data=[
                {k: v for k, v in item.items() if k in update_fields}
                for item in sorted_col_ids
            ]
        )
        payload_put["data"][i]["parent_id"] = sorted_col_ids[i - 1]["parent_id"]
        resp_put = put_collections(payload_put, check_code=207)
        expected_resp_put_data = [
            item for item in sorted_col_ids if item["id"] != sorted_col_ids[i]["id"]
        ]
        expected_payload_put = dict(
            data=[
                item for item in sorted_col_ids if item["id"] != sorted_col_ids[i]["id"]
            ]
        )
        check_collections_updated_data(
            resp_put, expected_payload_put, expected_resp_put_data
        )

        error = dict(
            errors=[
                dict(
                    code="collectionDuplicatedName",
                    message="Duplicated collection name at the same level",
                    attributes=dict(
                        id=sorted_col_ids[i]["id"], name=sorted_col_ids[i - 1]["name"]
                    ),
                )
            ]
        )
        response_util.check_payload_equals(resp_put["error"], error)
        logger.info("-" * 20)


@allure.issue(url="https://floware.atlassian.net/browse/FB-1992", name="FB-1992")
def test_negative_move_collections_with_duplicate_name_from_different_levels_of_other_tree_to_same_level_FB_1992(
        logger, data, post_collections, put_collections, schema_collections
):
    col_name = random_util.random_title()
    max_level = 7
    col_ids = []
    parent_id = 0
    for index in range(max_level):
        resp = post_collections(
            dict(
                data=[
                    collections_model.required(
                        name=col_name, parent_id=parent_id
                    )
                ]
            ),
            step=PREREQUISITE,
        )
        parent_id = resp["data"][0]["id"]
        col_ids.append(resp["data"][0])

    col_name_02 = random_util.random_title()
    col_ids_02 = []
    parent_id = 0
    for index in range(2):
        resp = post_collections(
            dict(
                data=[
                    collections_model.required(
                        name=col_name_02, parent_id=parent_id
                    )
                ]
            ),
            step=PREREQUISITE,
        )
        col_name_02 = col_name
        parent_id = resp["data"][0]["id"]
        col_ids_02.append(resp["data"][0])

    sorted_col_ids = sorted(col_ids, key=lambda k: k["id"])
    sorted_col_ids_02 = sorted(col_ids_02, key=lambda k: k["id"])

    for i in range(1, len(sorted_col_ids) - 1):
        logger.info(f"- Level: {i}")
        payload_put = dict(
            data=[
                dict(id=sorted_col_ids_02[1]["id"])
                | {"parent_id": sorted_col_ids[i - 1]["parent_id"]}
            ]
        )
        resp_put = put_collections(
            payload_put, check_code=400, schema=schema_collections["multiple_error"]
        )

        error = dict(
            errors=[
                dict(
                    code="collectionDuplicatedName",
                    message="Duplicated collection name at the same level",
                    attributes=dict(
                        id=sorted_col_ids_02[1]["id"],
                        name=sorted_col_ids[i - 1]["name"],
                    ),
                )
            ]
        )
        response_util.check_payload_equals(resp_put["error"], error)
        logger.info("-" * 20)
