import allure
import pytest

from src.consts import suites
from src.consts.steps_definition import PREREQUISITE
from src.models.backend import kanbans_model
from src.routes.base import Services

pytestmark = [
    allure.parent_suite(suites.SUT_KANBANS),
    allure.suite("POST /kanbans"),
    pytest.mark.user2,
    pytest.mark.ft_collections_0,
]


# -------- #
# POSITIVE #
# -------- #



def test_positive_required_params(create_data_collections, check_kanbans_created_data):
    resp_collection = create_data_collections()

    payload = dict(data=[{**kanbans_model.required(), "collection_id": resp_collection["data"][0]["id"]}])
    resp = Services().kanbans.create(payload=payload, step=PREREQUISITE)

    check_kanbans_created_data(resp, payload)


def test_positive_full_params(create_data_collections, check_kanbans_created_data):
    resp_collection = create_data_collections()

    payload = dict(data=[{**kanbans_model.full_params(), "collection_id": resp_collection["data"][0]["id"]}])
    resp = Services().kanbans.create(payload=payload, step=PREREQUISITE)

    check_kanbans_created_data(resp, payload)