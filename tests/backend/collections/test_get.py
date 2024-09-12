import random

import allure
import pytest

from src.consts import suites
from src.consts.steps_definition import PREREQUISITE, TEST
from src.routes.base import Services
from src.utils import datetime_util, response_util, test_util

pytestmark = [
    allure.parent_suite(suites.SUT_COLLECTIONS),
    allure.suite("GET /collections"),
    pytest.mark.user2,
    pytest.mark.ft_collections_0,
]


# -------- #
# POSITIVE #
# -------- #


@pytest.mark.basic
def test_positive_paging_with_min_id(logger, create_data_collections, get_collections):
    amount = 15
    resp_post_data = create_data_collections(amount=amount)
    test_util.verify_get_paging(get_collections, resp_post_data, paging_param="min_id")


def test_positive_only_page_size(logger, create_data_collections, get_collections):
    amount = 3
    create_data_collections(amount=amount)
    test_util.verify_get_page_size_only(get_collections)


def test_positive_param_modified_lt(logger, create_data_collections, get_collections):
    amount = 3
    resp_post_data = create_data_collections(amount=amount)
    test_util.verify_modified_lt(get_collections, resp_post_data)


def test_positive_param_ids(logger, create_data_collections, get_collections):
    amount = 5
    resp_post_data = create_data_collections(amount=amount)
    test_util.verify_ids(get_collections, resp_post_data)


@pytest.mark.basic
def test_positive_paging_with_modified_gte(logger, data, create_data_collections, get_collections, delete_collections,
                                           verify_deleted_items):
    amount = 15

    resp_post_data = create_data_collections(amount=amount)

    test_util.verify_get_paging(
        get_collections, resp_post_data, paging_param="modified_gte"
    )

    logger.info("-" * 20)
    logger.info("--- Delete items and check ---")
    modified_gte = datetime_util.timestamp(3)

    delete_collections(
        item_id=[item["id"] for item in resp_post_data["data"]], step=PREREQUISITE
    )

    resp_get_deleted_data = verify_deleted_items(
        api_url=data.url.collections,
        amount=len(resp_post_data["data"]),
        modified_gte=modified_gte,
        step=TEST,
    )["data_del"]

    test_util.verify_get_paging(
        get_collections,
        resp_get_deleted_data,
        paging_param="modified_gte",
        query_params=dict(has_del=1),
        schema_type="has_del",
    )


def test_positive_param_has_del(logger, create_data_collections, get_collections):
    resp_post_data = create_data_collections(data_del=True)
    test_util.verify_has_del(get_collections, resp_post_data, schema_type="has_del")


def test_positive_param_fields(logger, create_data_collections, get_collections, runtime_profile):
    amount = 3

    create_data_collections(amount=amount)

    payload = Services().collections.model.full_params()
    field_list = list(payload.keys()) + [
        "id",
        "realtime_channel",
        "created_date",
        "updated_date",
    ]

    junk_fields = ", junk_fields, abc"

    fields = ", ".join(
        random.sample(field_list, random.choice(range(1, len(field_list))))
    )

    logger.info(f"- fields = {fields}")
    query_params = dict(page_size=amount, fields=fields + junk_fields)

    resp_data = get_collections(query_params, schema_type="fields")["data"]
    test_util.check_data_get_params(resp_data, query_params, fields=fields.split(", "))


@allure.issue(url="https://floware.atlassian.net/browse/FB-1991", name="FB-1991")
def test_positive_param_fields_using_junk_params_FB_1991(logger, create_data_collections, get_collections,
                                                         runtime_profile):
    amount = 3

    create_data_collections(amount=amount)

    payload = Services().collections.model.full_params()
    field_list = list(payload.keys()) + [
        "id",
        "realtime_channel",
        "icon",
        "created_date",
        "updated_date",
        "channel_id"
    ]

    junk_fields = "junk_fields, abc"

    logger.info(f"- fields = {junk_fields}")
    query_params = dict(page_size=amount, fields=junk_fields)

    resp_data = get_collections(query_params, schema_type="fields")["data"]
    test_util.check_data_get_params(resp_data, query_params, fields=field_list)


def test_positive_junk_params(logger, create_data_collections, get_collections):
    amount = 3
    resp_post_data = create_data_collections(amount=amount)
    col_id = resp_post_data["data"][0]["id"]

    query_params = dict(
        page_size=amount,
        id=col_id,
        updated_date=resp_post_data["data"][1]["updated_date"],
    )

    resp_data = get_collections(query_params)["data"]

    response_util.check_data_equals(len(resp_data), amount)


def test_positive_full_params_no_has_del(logger, create_data_collections, get_collections):
    amount = 10

    resp_post_data = create_data_collections(amount=amount)

    # Sort id to get first and last id
    id_sorted = sorted(resp_post_data["data"], key=lambda x: x["id"])

    # Sort updated_date to get first and last updated time
    updated_date_sorted = sorted(
        resp_post_data["data"], key=lambda x: x["updated_date"]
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

    resp_data = get_collections(query_params, schema_type="fields")["data"]
    test_util.check_data_get_params(
        resp_data, query_params, min_page_size=2, fields=fields, sort_by="+updated_date"
    )


def test_positive_full_params_with_has_del(data, logger, create_data_collections, delete_collections, get_collections,
                                           runtime_profile, verify_deleted_items):
    amount = 10

    resp_post_data = create_data_collections(amount=amount)

    # Sort id to get first and last id
    id_sorted = sorted(resp_post_data["data"], key=lambda x: x["id"])
    modified_gte = datetime_util.timestamp(3)

    # Delete collection
    list_id = [id_sorted[i]["id"] for i in range(len(id_sorted)) if i > 4]
    delete_collections(item_id=list_id, step=PREREQUISITE)

    resp_get_deleted_data = verify_deleted_items(
        api_url=data.url.collections,
        amount=len(list_id),
        modified_gte=modified_gte,
        step=TEST,
    )["data_del"]

    # Sort updated_date to get first and last updated time
    deleted_updated_date_sorted = sorted(
        resp_get_deleted_data, key=lambda x: x["updated_date"]
    )

    modified_gte = deleted_updated_date_sorted[0]["updated_date"]
    modified_lt = deleted_updated_date_sorted[-1]["updated_date"]
    ids = [
        str(id_sorted[3]["id"]),
        str(id_sorted[5]["id"]),
        str(id_sorted[8]["id"]),
    ]
    fields = ["id", "name", "updated_date"]

    query_params = dict(
        page_size=111,
        modified_gte=modified_gte,
        modified_lt=modified_lt,
        ids=", ".join(ids),
        fields=", ".join(fields),
        has_del=1,
    )

    resp = get_collections(query_params, schema_type="fields")["response_json"]

    # Verify response data_del
    data_del_items = 4 if "40" in runtime_profile["env"] else 2
    query_params["ids"] = ", ".join(
        str(item) for item in [id_sorted[5]["id"], id_sorted[8]["id"]]
    )
    test_util.check_data_del_get_params(
        resp,
        query_params,
        min_page_size=data_del_items,
        ids_key="item_id",
        sort_by="+updated_date",
    )


# -------- #
# NEGATIVE #
# -------- #


def test_negative_missing_each_required_params(get_collections):
    test_util.verify_invalid_params_get(get_collections, "page_size", is_missing=True)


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
def test_negative_invalid_params(get_collections, param):
    test_util.verify_invalid_params_get(get_collections, param)


# ---------- #
# PERMISSION #
# ---------- #


@pytest.mark.parametrize("method", ("get", "post", "put", "delete"))
def test_negative_missing_authorization(method):
    match method:
        case "delete":
            method = "post"
            url = Services().collections.endpoint.url_delete
        case _:
            url = Services().collections.endpoint.url
    test_util.missing_authorization(method, url)


def test_negative_using_another_user_authorization(logger, data, headers_another, create_data_collections,
                                                   get_collections, schema_collections):
    collections = create_data_collections()
    col_id = collections["data"][0]["id"]
    another_headers = headers_another

    query_params = dict(page_size=1, ids=col_id)
    resp_data = get_collections(query_params, user_headers=another_headers)["data"]

    response_util.check_data_equals(len(resp_data), 0)
