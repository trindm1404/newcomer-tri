import random
import time

import allure
import pytest

from src.consts import suites
from src.consts.error_messages import ErrMsgDict
from src.routes.base import Services
from src.utils import random_util, response_util, test_util

pytestmark = [
    allure.parent_suite(suites.SUT_COLLECTIONS),
    allure.suite("POST /collections/delete"),
    pytest.mark.user2,
    pytest.mark.ft_collections_0,
]


# -------- #
# POSITIVE #
# -------- #


@pytest.mark.basic
@pytest.mark.delete_collection
def test_positive_full_params(
        logger,
        data,
        create_data_collections,
        delete_collections,
        check_deleted_data,
):
    amount = 1
    resp_post_data = create_data_collections(amount=amount)["data"]
    payload = dict(data=[dict(id=resp_post_data[0]["id"])])
    resp = delete_collections(payload)
    check_deleted_data(resp, payload)


@pytest.mark.v41
@pytest.mark.delete_collection
def test_positive_duplicate_items_in_single_request(
        data,
        delete_collections,
        create_data_collections,
        verify_deleted_items,
        check_deleted_data,
):
    amount = 1
    col = create_data_collections(amount=amount)["data"]
    col_id = col[0]["id"]
    payload = dict(data=[dict(id=col_id)])
    payload["data"].append(payload["data"][0])

    resp = delete_collections(payload)
    check_deleted_data(resp, payload["data"].pop(0))

    verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=col[0]["updated_date"],
        ids=col_id,
    )


@pytest.mark.delete_collection
def test_positive_one_item_success_and_fail(
        delete_collections,
        create_data_collections,
        runtime_profile,
        check_deleted_data,
):
    amount = 1
    col = create_data_collections(amount=amount)["data"]
    col_id = col[0]["id"]
    payload = dict(data=[dict(id=col_id), dict(id="abc")])

    resp = delete_collections(payload, check_code=207)
    check_deleted_data(resp, payload["data"][0])

    msg = "id must be an integer number"
    if "40" in runtime_profile["env"]:
        msg = "id must be a positive number, id must be an integer number"

    error = dict(
        errors=[
            dict(
                code="validationFailed",
                message=msg,
                attributes=dict(id=payload["data"][1]["id"]),
            )
        ]
    )
    response_util.check_payload_equals(resp["error"], error)


@pytest.mark.delete_collection
def test_positive_junk_param_in_payload(
        delete_collections, create_data_collections, check_deleted_data
):
    amount = 1
    col = create_data_collections(amount=amount)["data"]
    col_id = col[0]["id"]
    payload = dict(data=[dict(id=col_id, _abc="shutdown -h now")])

    resp = delete_collections(payload)
    payload["data"][0].pop("_abc")
    check_deleted_data(resp, payload)
    response_util.check_payload_not_contains(
        resp, dict(_abc="shutdown -h now"), key="data[0]"
    )


@pytest.mark.delete_collection
def test_positive_parent_id_within_7_levels(
        data,
        post_collections,
        delete_collections,
        get_collections,
        logger,
        verify_deleted_items,
):
    max_level = 7
    resp = dict(data=[])
    col_ids = []
    parent_id = 0
    for index in range(max_level):
        resp = post_collections(
            dict(data=[Services().collections.model.required(parent_id=parent_id)])
        )
        parent_id = resp["data"][0]["id"]
        col_ids.append(parent_id)

    sorted_col_ids = sorted(col_ids)
    delete_id = random.choice(sorted_col_ids)

    payload_delete = dict(data=[dict(id=delete_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)

    expected_result = [item for item in sorted_col_ids if item >= delete_id]

    verify_deleted_items(
        api_url=data.url.collections,
        amount=len(expected_result),
        modified_gte=resp["data"][0]["updated_date"],
        ids=expected_result,
    )


@pytest.mark.load_test
@pytest.mark.delete_collection
@pytest.mark.parametrize("amount", [50])
def test_positive_multiple_items_in_payload(
        delete_collections,
        create_data_collections,
        logger,
        amount,
        check_deleted_data,
):
    resp_post_data = create_data_collections(amount=amount)["data"]
    payload = dict(data=[dict(id=_id["id"]) for _id in resp_post_data])
    resp = delete_collections(payload)
    check_deleted_data(resp, payload)


# -------- #
# NEGATIVE #
# -------- #


def test_negative_missing_required_param(
        schema_collections, delete_collections, runtime_profile
):
    resp = delete_collections(
        dict(data=[dict()]), check_code=400, schema=schema_collections["multiple_error"]
    )
    error = dict(
        code="validationFailed",
        message="id must be an integer number",
        attributes=dict(),
    )
    if "40" in runtime_profile["env"]:
        error = dict(
            code="collectionNotFound", message="Collection not found", attributes=dict()
        )
    response_util.check_payload_equals(resp["error"], error, key="errors[0]")


def test_negative_invalid_param_id(
        logger, delete_collections, schema_collections, runtime_profile
):
    param = "id"
    msg_1 = f"{param} must be an integer number"
    msg_2 = f"{param} must be a positive number, {msg_1}"
    msg_3 = f"{msg_2}, id should not be empty"
    msg_5 = "Collection not found"

    code_1 = "validationFailed"
    code_2 = "collectionNotFound"

    error_list = (
        ("🤪-aa-🤪", code_1, msg_1),
        (dict(id=90), code_1, msg_1),
        ([11, 2, 3], code_1, msg_1),
        (True, code_1, msg_1),
        ("", code_1, msg_1),
        (1.1, code_1, msg_1),
        (None, code_1, msg_1),
        (random_util.random_int_by_len(15), code_2, msg_5),
    )

    if "40" in runtime_profile["env"]:
        error_list = (
            ("🤪-aa-🤪", code_1, msg_2),
            (dict(id=90), code_1, msg_2),
            ([11, 2, 3], code_1, msg_2),
            (True, code_1, msg_2),
            ("", code_1, msg_3),
            (1.1, code_1, msg_1),
            (None, code_2, msg_5),
            (random_util.random_int_by_len(15), code_2, msg_5),
        )

    for value, code, msg in error_list:
        logger.info("-" * 20)

        logger.info(f"- {param} = '{value}'")

        payload = dict(data=[dict(id=random_util.random_int_by_len(15))])
        payload["data"][0][param] = value

        resp_error = delete_collections(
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


def test_negative_invalid_param_data(delete_collections):
    payload = Services().collections.model.required()
    test_util.verify_invalid_param_data_multiple_objects(delete_collections, payload)


# ---------- #
# PERMISSION #
# ---------- #


def test_negative_using_another_user_authorization(
        logger,
        data,
        headers_another,
        create_data_collections,
        delete_collections,
        schema_collections,
):
    col = create_data_collections()
    col_id = col["data"][0]["id"]
    another_headers = headers_another

    payload = dict(data=[dict(id=col_id)])
    resp_data = delete_collections(
        payload,
        user_headers=another_headers,
        check_code=400,
        schema=schema_collections["multiple_error"],
    )

    error = dict(
        errors=[
            ErrMsgDict(
                attributes=dict(id=col_id),
            ).collectionNotFound().error_dict()
        ]
    )
    response_util.check_data_equals(resp_data["error"], error)


def test_negative_duplicate_items_with_multiple_request(
        data,
        create_collections,
        delete_collections,
        schema_collections,
        logger,
        verify_deleted_items,
):
    resp_post = create_collections()
    col_id = resp_post["data"][0]["id"]

    payload_delete = dict(data=[dict(id=col_id)])
    resp_delete = delete_collections(payload_delete)
    response_util.check_payload_equals(resp_delete["response_json"], payload_delete)

    verify_deleted_items(
        api_url=data.url.collections,
        amount=1,
        modified_gte=resp_post["data"][0]["updated_date"],
        ids=col_id,
    )

    time.sleep(1)

    resp_delete = delete_collections(
        payload_delete,
        check_code=400,
        schema=schema_collections["multiple_error"],
    )
    response_util.check_payload_contains(
        resp_delete["response_json"],
        dict(
            errors=[
                dict(
                    code="collectionNotFound",
                    message="Collection not found",
                    attributes=dict(id=col_id),
                )
            ]
        ),
        key="error",
    )
