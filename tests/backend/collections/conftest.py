import time

import pytest

from src.consts.steps_definition import PREREQUISITE, TEST, CLEAN
from src.models.backend import collections_model
from src.routes.base import Services
from src.utils import string_util

api_name = collections_model.api_name
start_test_time = time.time()


@pytest.fixture(scope="package")
def schema_collections(json_schema, schema_be_general):
    res = dict(success=json_schema(sub_schema_dir=api_name), **schema_be_general)
    return res


@pytest.fixture(scope="package")
def create_data_collections(user_test, user_col):
    def _handler(amount=1, **kwargs):
        return user_test.collections.create_data(
            create_params=dict(parent_id=0, is_trashed=0), amount=amount, modified_gte=start_test_time, **kwargs
        )

    return _handler


@pytest.fixture(scope="package")
def create_collections(post_collections):
    def _handler(amount=1):
        payload = dict(data=[
            collections_model.required() for _ in range(amount)
        ])
        return post_collections(payload, step=PREREQUISITE)

    return _handler


@pytest.fixture
def check_collections_created_data(logger):
    return collections_model.check_collections_created_data


@pytest.fixture
def check_collections_updated_data(logger):
    return collections_model.check_collections_updated_data


@pytest.fixture(scope="package")
def post_collections(logger, data, schema_collections):
    def _handler(payload, /, *, user_headers=None, step=TEST, check_code=201, schema=""):
        if not schema and step == TEST:
            schema = schema_collections["success"][f"post_{check_code}"]
        # logger.info(f"- [POST] Create {api_name}")
        resp = Services(user_headers).collections.post(payload, step=step, check_code=check_code, schema=schema)

        return resp

    return _handler


@pytest.fixture(scope="package")
def put_collections(logger, data, schema_collections):
    def _handler(payload, /, *, user_headers=None, step=TEST, check_code=200, schema=""):
        if not schema and step == TEST:
            schema = schema_collections["success"][f"put_{check_code}"]

        # logger.info(f"- [PUT] Update {api_name}")
        resp = Services(user_headers).collections.put(payload, step=step, check_code=check_code, schema=schema)
        return resp

    return _handler


@pytest.fixture(scope="package")
def get_collections(logger, data, schema_collections, res_yaml):
    def _handler(query_params, /, *, user_headers=None, step=TEST, check_code=200, schema="", schema_type="data"):
        if not schema and step == TEST:
            schema = schema_collections["success"][f"get_{check_code}"][schema_type]
        # logger.info(f"- [GET] Get {api_name}")
        resp = Services(user_headers).collections.get(
            query_params, step=step, check_code=check_code, schema=schema)
        return resp

    return _handler


@pytest.fixture(scope="package")
def delete_collections(logger, data, schema_collections):
    """post_delete_collections"""

    def _handler(payload=None, /, *, user_headers=None, step=TEST, check_code=200, schema="", item_id=None):
        if not schema and step == TEST:
            schema = schema_collections[f"delete_{check_code}"]

        # logger.info(f"- [POST] Delete {api_name}")
        resp = Services(user_headers).collections.post_delete(
            payload=payload, item_id=item_id, step=step, check_code=check_code, schema=schema)
        return resp

    return _handler


@pytest.fixture(scope="session")
def get_icon_shortcut(headers, data):
    field = "shortcut"
    resp = Services(headers).collection_icons.get(
        dict(page_size=1100, fields=field),
        step=PREREQUISITE, check_code=200)

    shortcut = [item[field] for item in resp.json()["data"]]
    return shortcut


@pytest.fixture(scope="package", autouse=True, name=string_util.unique_uuid1())
def rename_init_collections(logger, user_test, res_yaml):
    yield
    logger.info("Teardown: Rename init collections if needed")
    init_collections = res_yaml["initial_data"]["collections"]
    collections = user_test.collections.get(
        dict(
            page_size=len(init_collections),
            min_id=0
        )
    )["data"]
    payload = dict(
        data=[
            dict(
                id=collections[idx]["id"], name=item["name"]
            ) for idx, item in enumerate(init_collections) if collections[idx]["name"] != item["name"]
        ]
    )
    if payload["data"]:
        user_test.collections.put(payload, step=CLEAN)


# ---------- #
# CLEAN DATA #
# ---------- #


@pytest.fixture(scope="package", autouse=True, name=string_util.unique_uuid1())
def clean_collections(data, logger, runtime_profile, user_test, res_yaml):
    """
    Clean data:
    Collections from <time_clean> days ago
    not default collections
    """
    yield
    if not runtime_profile["clean_data"]:
        return

    resp_get = user_test.collections.get(
        dict(
            page_size=50,
            modified_lt=round(time.time(), ndigits=3) - runtime_profile["time_clean"],
        ),
        step=CLEAN,
        check_code=200,
    )
    id_list = [
        item["id"]
        for item in resp_get.json()["data"]
        if item["name"] not in [
            def_col["name"] for def_col in res_yaml["initial_data"]["collections"]
        ]
    ]

    delete_items = len(id_list)

    logger.info(f"Delete {delete_items} collections after testing")
    # Split the list up to 50 items in each part
    chunk_size = 50
    id_list_chunked = (
        id_list[i: i + chunk_size] for i in range(0, delete_items, chunk_size)
    )

    # Clean all collected data
    for ids in id_list_chunked:
        payload = dict(data=[dict(id=item_id) for item_id in ids])
        user_test.collections.post_delete(
            payload,
            step=CLEAN,
            check_code=200,
        )
