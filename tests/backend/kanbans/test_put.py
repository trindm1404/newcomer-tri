import allure
import pytest

from src.consts import suites
from src.consts.error_messages import ErrMsgDict
from src.consts.steps_definition import PREREQUISITE
from src.models.backend import kanbans_model
from src.routes.base import Services
from src.utils import random_util, test_util

pytestmark = [
    allure.parent_suite(suites.SUT_KANBANS),
    allure.suite("PUT /kanbans"),
    pytest.mark.user2,
    pytest.mark.ft_collections_0,
]


# -------- #
# POSITIVE #
# -------- #


def test_positive_full_params(check_kanbans_updated_data):
    resp_old = Services().kanbans.create(step=PREREQUISITE)

    payload_put = dict(
        data=[
            dict(
                kanbans_model.put_full_params(
                    id=resp_old["data"][0]["id"]
                )
            )
        ]
    )

    resp_new = Services().kanbans.put(payload=payload_put)

    check_kanbans_updated_data(resp_new, payload_put, resp_old)

def test_positive_param_name(check_kanbans_updated_data):
        resp_old = Services().kanbans.create(step=PREREQUISITE)

        payload_put = dict(
            data=[
                dict(
                    kanbans_model.put_full_params(
                        id=resp_old["data"][0]["id"],
                        name=f"[FUNC] Kanban updated {random_util.random_fake_username()}"
                    )
                )
            ]
        )

        resp_new = Services().kanbans.put(payload=payload_put)

        check_kanbans_updated_data(resp_new, payload_put, resp_old)


# -------- #
# NEGATIVE #
# -------- #


@pytest.mark.parametrize("param", ("id",))
def test_negative_missing_each_required_params(data, put_kanbans, param):
    msg = dict(
        id=ErrMsgDict(
            param=param,
            attributes=dict(),
        )
        .positive()
        .integer()
    )

    test_util.verify_invalid_params_multiple_objects(
        api_function=put_kanbans,
        payload=dict(data=[kanbans_model.put_required()]),
        invalid_param_name=param,
        error_dict=msg,
        is_missing=True
    )

@pytest.mark.parametrize("param", ("id",))
def test_negative_required_param_with_empty_value(data, put_kanbans, param):
    msg = dict(
        id=ErrMsgDict(
            param=param,
            attributes=dict(),
        )
        .positive()
        .integer()
    )
    test_util.verify_invalid_params_multiple_objects(
        api_function=put_kanbans,
        payload=dict(data=[kanbans_model.required()]),
        invalid_param_name=param,
        error_dict=msg,
        is_missing=False
    )