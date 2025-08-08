import allure
import pytest

from src.consts import suites
from src.consts.steps_definition import PREREQUISITE, TEST
from src.models.backend import kanbans_model
from src.routes.base import Services

pytestmark = [
    allure.parent_suite(suites.SUT_KANBANS),
    allure.suite("POST /kanbans/delete"),
    pytest.mark.user2,
    pytest.mark.ft_collections_0,
]


# -------- #
# POSITIVE #
# -------- #


def test_positive_required_params(create_data_collections, check_deleted_data):
    resp = Services().kanbans.create(step=PREREQUISITE)

    payload = dict(data=[dict(id=resp["data"][0]["id"])])

    resp_delete = Services().kanbans.post_delete(payload=payload, step=TEST)

    check_deleted_data(resp_delete, payload)