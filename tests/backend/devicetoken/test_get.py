import random

import allure
import pytest

from src.utils import response_util, test_util

"""
Author: Quang Bui
"""

pytestmark = [
    allure.parent_suite("[Flo Mobile] Device Token"),
    allure.suite("GET /devicetoken"),
    pytest.mark.user6,
    pytest.mark.ft_oauth2_0,
    pytest.mark.ft_conferencing_0
]


# -------- #
# POSITIVE #
# -------- #


@pytest.mark.basic
def test_positive_paging_with_min_id(logger, create_devicetoken, get_devicetoken):
    amount = 10
    resp_post_data = create_devicetoken(amount)["data"]
    test_util.verify_get_paging(get_devicetoken, resp_post_data, paging_param="min_id")


@pytest.mark.basic
def test_positive_paging_with_modified_gte(logger, create_devicetoken, get_devicetoken):
    amount = 10
    resp_post_data = create_devicetoken(amount)["data"]
    test_util.verify_get_paging(get_devicetoken, resp_post_data, paging_param="modified_gte")


def test_positive_only_page_size(logger, create_devicetoken, get_devicetoken):
    amount = 3
    create_devicetoken(amount=amount)
    test_util.verify_get_page_size_only(get_devicetoken)


def test_positive_param_modified_lt(logger, create_devicetoken, get_devicetoken):
    amount = 3
    resp_post_data = create_devicetoken(amount)["data"]

    # Sort updated_date to get first and last updated time
    updated_date_sorted = sorted(resp_post_data, key=lambda x: x["updated_date"])
    modified_lt = updated_date_sorted[1]["updated_date"]

    query_params = dict(page_size=5, modified_lt=modified_lt)

    resp_data = get_devicetoken(query_params)["data"]

    test_util.check_data_get_params(resp_data, query_params, is_sorted=False)


def test_positive_param_fields(
        logger, create_devicetoken, get_devicetoken, devicetoken_full_params):
    amount = 3
    create_devicetoken(amount)

    payload = devicetoken_full_params()
    field_list = list(payload.keys()) + [
        "id",
        "created_date",
        "updated_date",
    ]
    "ref" not in field_list or field_list.remove("ref")

    fields = ", ".join(random.sample(field_list, random.choice(range(1, len(field_list)))))

    logger.info(f"- fields = {fields}")
    query_params = dict(page_size=amount, fields=fields)

    resp_data = get_devicetoken(query_params, schema_type="fields")["data"]
    test_util.check_data_get_params(resp_data, query_params, fields=fields.split(", "))


def test_positive_full_params(logger, create_devicetoken, get_devicetoken):
    amount = 5
    resp_post_data = create_devicetoken(amount)["data"]

    # Sort updated_date to get first and last updated time
    updated_date_sorted = sorted(resp_post_data, key=lambda x: x["updated_date"])

    query_params = dict(
        page_size=amount,
        modified_gte=updated_date_sorted[0]["updated_date"],
    )

    resp_get_data = get_devicetoken(query_params)["data"]

    # Sort id to get first and last id
    id_sorted = sorted(resp_get_data, key=lambda x: x["id"])

    min_id = id_sorted[2]["id"]
    modified_gte = updated_date_sorted[0]["updated_date"]
    modified_lt = updated_date_sorted[-1]["updated_date"] + 0.0001
    fields = ["id", "device_token", "updated_date"]

    query_params = dict(
        page_size=110,
        min_id=min_id,
        modified_gte=modified_gte,
        modified_lt=modified_lt,
        fields=", ".join(fields),
    )

    resp_data = get_devicetoken(query_params, schema_type="fields")["data"]
    test_util.check_data_get_params(
        resp_data, query_params, min_page_size=2, fields=fields, sort_by="+updated_date"
    )


def test_positive_junk_params(logger, create_devicetoken, get_devicetoken):
    amount = 3
    resp_post_data = create_devicetoken(amount)["data"]

    query_params = dict(
        page_size=amount,
        updated_date=resp_post_data[1]["updated_date"],
        ids=23,
        has_del=1
    )

    resp = get_devicetoken(query_params)

    response_util.check_data_equals(len(resp["data"]), amount)
    response_util.check_data_equals(resp["data_del"], {})


# -------- #
# NEGATIVE #
# -------- #

def test_negative_missing_each_required_params(get_devicetoken):
    test_util.verify_invalid_params_get(get_devicetoken, "page_size", is_missing=True)


@pytest.mark.parametrize(
    "param",
    (
            "page_size",
            "min_id",
            "modified_gte",
            "modified_lt",
            "fields",
    ),
)
def test_negative_invalid_params(get_devicetoken, param):
    test_util.verify_invalid_params_get(get_devicetoken, param)


# ---------- #
# PERMISSION #
# ---------- #

def test_negative_using_another_user_authorization(
        logger, data, headers_another, create_devicetoken, get_devicetoken, schema_devicetoken
):
    resp_post_data = create_devicetoken()["data"]
    another_headers = headers_another

    query_params = dict(page_size=1, modified_gte=resp_post_data[0]["updated_date"])
    resp_data = get_devicetoken(query_params, headers=another_headers)["data"]

    response_util.check_data_equals(len(resp_data), 0)
