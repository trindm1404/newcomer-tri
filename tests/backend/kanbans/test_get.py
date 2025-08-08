import random

import allure
import pytest

from src.consts import suites
from src.consts.steps_definition import PREREQUISITE, TEST
from src.routes.base import Services
from src.utils import datetime_util, response_util, test_util
from tests.backend.kanbans.conftest import get_kanbans

pytestmark = [
    allure.parent_suite(suites.SUT_KANBANS),
    allure.suite("GET /kanbans"),
    pytest.mark.user2,
    pytest.mark.ft_collections_0,
]


# -------- #
# POSITIVE #
# -------- #

def test_positive_paging_with_min_id(logger, get_kanbans):
    resp_post_kanbans = Services().kanbans.create(amount=15, step=PREREQUISITE)
    test_util.verify_get_paging(get_kanbans, resp_post_kanbans, paging_param="min_id")

def test_positive_only_page_size(logger, get_kanbans):
    test_util.verify_get_page_size_only(get_kanbans)

def test_positive_param_ids(logger, get_kanbans):
    resp_post_kanbans = Services().kanbans.create(amount=5, step=PREREQUISITE)
    test_util.verify_ids(get_kanbans, resp_post_kanbans)

def test_positive_param_fields(logger, get_kanbans):
    payload = Services().kanbans.model.full_params()
    field_list = list(payload.keys()) + [
        "id",
        "created_date",
        "updated_date",
        "order_number",
        "order_update_time"
    ]

    junk_fields = ", junk_fields, abc"

    fields = ", ".join(
        random.sample(field_list, random.choice(range(1, len(field_list))))
    )

    logger.info(f"- fields = {fields}")
    query_params = dict(page_size=3, fields=fields + junk_fields)

    resp_data = get_kanbans(query_params, schema_type="fields")
    test_util.check_data_get_params(resp_data, query_params, fields=fields.split(", "))

def test_positive_junk_params(logger, get_kanbans):
    resp_post_kanbans = Services().kanbans.create(amount=3, step=PREREQUISITE)

    col_id = resp_post_kanbans["data"][0]["id"]

    query_params = dict(
        page_size=3,
        junk_id=col_id,
        junk_updated_date=resp_post_kanbans["data"][1]["updated_date"]
    )

    resp_data = get_kanbans(query_params)["data"]

    response_util.check_data_equals(len(resp_data), 3)


def test_positive_full_params_no_has_del(logger, get_kanbans):
    amount = 10
    resp_post_kanbans = Services().kanbans.create(amount=amount, step=PREREQUISITE)

    # Sort id to get first and last id
    id_sorted = sorted(resp_post_kanbans["data"], key=lambda x: x["id"])

    # Sort updated_date to get first and last updated time
    updated_date_sorted = sorted(
        resp_post_kanbans["data"], key=lambda x: x["updated_date"]
    )

    modified_gte = updated_date_sorted[0]["updated_date"]
    modified_lt = updated_date_sorted[-1]["updated_date"] + 0.0001
    ids = [
        str(id_sorted[3]["id"]),
        str(id_sorted[5]["id"]),
        str(id_sorted[8]["id"]),
    ]
    fields = ["id", "name", "updated_date"]

    query_params = dict(
        page_size=110,
        modified_gte=modified_gte,
        modified_lt=modified_lt,
        ids=", ".join(ids),
        fields=", ".join(fields),
        has_del=0,
    )

    resp_data = get_kanbans(query_params, schema_type="fields")["data"]
    test_util.check_data_get_params(
        resp_data, query_params, min_page_size=2, fields=fields, sort_by="+updated_date"
    )

def test_positive_full_params_with_has_del(data, logger, get_kanbans, verify_deleted_items):
    amount = 10
    resp_post_kanbans = Services().kanbans.create(amount=amount, step=PREREQUISITE)

    id_sorted = sorted(resp_post_kanbans["data"], key=lambda x: x["id"])

    # Delete kanban
    list_id = [id_sorted[i]["id"] for i in range(len(id_sorted)) if i > 4]
    modified_gte = datetime_util.timestamp(3)

    Services().kanbans.post_delete(item_id=list_id, step=PREREQUISITE)

    resp_data = verify_deleted_items(
        api_url=data.url.kanbans,
        amount=len(list_id),
        modified_gte=modified_gte,
        step=TEST,
    )["data_del"]


# -------- #
# NEGATIVE #
# -------- #

def test_negative_missing_each_required_params(get_kanbans):
    test_util.verify_invalid_params_get(get_kanbans, "page_size", is_missing=True)


@pytest.mark.parametrize(
    "param",
    (
            "page_size",
            "min_id",
            "ids",
            "modified_gte",
            "modified_lt",
            "has_del",
            "fields",
    ),
)
def test_negative_invalid_params(get_kanbans, param):
    test_util.verify_invalid_params_get(get_kanbans, param)


# ---------- #
# PERMISSION #
# ---------- #


@pytest.mark.parametrize("method", ("get", "post", "put", "delete"))
def test_negative_missing_authorization(method):
    match method:
        case "delete":
            method = "post"
            url = Services().kanbans.endpoint.url_delete
        case _:
            url = Services().kanbans.endpoint.url
    test_util.missing_authorization(method, url)


def test_negative_using_another_user_authorization(logger, data, headers_another, create_data_collections,
                                                   get_kanbans):
    resp_post_kanbans = Services().kanbans.create()
    col_id = resp_post_kanbans["data"][0]["id"]
    another_headers = headers_another

    query_params = dict(page_size=1, ids=col_id)
    resp_data = get_kanbans(query_params, user_headers=another_headers)["data"]

    response_util.check_data_equals(len(resp_data), 0)
