import uuid

import allure
import pytest

from src.consts import suites
from src.consts.steps_definition import TEST
from src.utils import datetime_util, logging_util, response_util

pytestmark = [
    allure.parent_suite(suites.SUT_FUNCTION_FLOW),
    allure.suite("/collections"),
    pytest.mark.user2,
    pytest.mark.ft_collections_0,
    pytest.mark.flow,
]


# -------- #
# SCENARIO #
# -------- #


@pytest.mark.basic
def test_positive_flow_collections(
        logger,
        data,
        user_test,
        post_collections,
        put_collections,
        delete_collections,
        check_collections_created_data,
        check_collections_updated_data,
        check_deleted_data,
        get_paging_modified_gte,
        verify_last_modified,
        verify_deleted_items,
):
    """
    Scenario: Collections

    + Steps:
        - Get last modified time
        - Create items
        - Verify last modified time
        - Sync created items by paging and last modified time
        - Update items
        - Verify last modified time
        - Sync updated items by paging and last modified time
        - Delete items
        - Verify items are deleted
        - Verify last modified time
        - Sync deleted items by paging and last modified time

    + Expected:
        - Sync items successfully
    """
    user_sv = user_test
    api_sv = user_sv.collections
    required_params = api_sv.model.required
    full_params = api_sv.model.full_params
    amount_post = 6
    amount_put = amount_post - 1
    amount_delete = amount_put - 1
    # logging_util.logging_title(" Prerequisite ")
    # with allure.step(
    #     f"# Prerequisite"
    # ):
    #     ...
    logging_util.logging_title(" Start test ")
    with allure.step("# Get last modified time"):
        resp_last_modified = user_sv.api_last_modified.get(
            dict(api_name=api_sv.endpoint.last_modified), step=TEST
        )["data"]
        last_modified = resp_last_modified[0]["updated_date"] if resp_last_modified else 0
        logger.info(f"- First last modified: {last_modified}")

    query_params = dict(
        page_size=3, modified_gte=datetime_util.calc_offset_modified(last_modified)
    )

    with allure.step(
            f"# Create items ({amount_post} items, check last modified, get paging)"
    ):
        logger.info(f"# Create items ({amount_post} items)")
        payload_post = dict(
            data=[required_params(ref=str(uuid.uuid4()))]
                 + [full_params(ref=str(uuid.uuid4())) for _ in range(amount_post - 1)]
        )
        resp_post = post_collections(payload_post, step=TEST)
        check_collections_created_data(resp_post, payload_post)

        last_modified_post = sorted(
            [item["updated_date"] for item in resp_post["data"]]
        )[-1]

        logger.info("# Verify last modified time")
        verify_last_modified(
            api_sv=api_sv,
            updated_date=last_modified_post,
        )
        logger.info(f"- Create last modified: {last_modified_post}")

        logger.info("# Sync created items by paging and last modified time")
        resp_get_data_1 = get_paging_modified_gte(
            api_sv=api_sv,
            query_params=query_params,
            last_modified=last_modified_post,
        )
        response_util.check_data_equals(
            len(resp_get_data_1["data"]), amount_post, api_info="amount"
        )
        check_collections_created_data(resp_get_data_1, payload_post, is_get=True)

    query_params["modified_gte"] = datetime_util.calc_offset_modified(
        last_modified_post
    )

    with allure.step(
            f"# Update items ({amount_put} items, check last modified, get paging)"
    ):
        logger.info(f"# Update items ({amount_put} items)")
        payload_put = dict(
            data=[required_params(id=resp_get_data_1["data"][0]["id"])]
                 + [full_params(id=item["id"]) for item in resp_get_data_1["data"][1:amount_put]]
        )

        resp_put = put_collections(payload_put, step=TEST)
        check_collections_updated_data(
            resp_put, payload_put, resp_get_data_1["data"][0:amount_put]
        )

        last_modified_put = sorted([item["updated_date"] for item in resp_put["data"]])[
            -1
        ]

        logger.info("# Verify last modified time")
        verify_last_modified(
            api_sv=api_sv,
            updated_date=last_modified_put,
        )
        logger.info(f"- Update last modified: {last_modified_put}")

        logger.info("# Sync updated items by paging and last modified time")
        resp_get_data_2 = get_paging_modified_gte(
            api_sv=api_sv,
            query_params=query_params,
            last_modified=last_modified_put,
        )
        response_util.check_data_equals(
            len(resp_get_data_2["data"]), amount_put, api_info="amount"
        )
        check_collections_updated_data(
            resp_get_data_2, payload_put, resp_get_data_1["data"][0:amount_put]
        )

    query_params["modified_gte"] = datetime_util.calc_offset_modified(last_modified_put)
    query_params["has_del"] = 1

    with allure.step(
            f"# Delete items ({amount_delete} items, check deleted, check last modified, get paging)"
    ):
        logger.info(f"# Delete items ({amount_delete} items)")
        delete_ids = [item["id"] for item in resp_post["data"][:amount_delete]]
        payload_delete = dict(data=[dict(id=item_id) for item_id in delete_ids])
        resp_delete = delete_collections(payload_delete, step=TEST)
        check_deleted_data(resp_delete, payload_delete)

        logger.info("# Verify items are deleted")
        resp_get_data_3 = verify_deleted_items(
            api_sv=api_sv,
            amount=amount_delete,
            ids=delete_ids,
            modified_gte=last_modified_put,
            step=TEST,
        )["data_del"]

        last_modified_del = sorted([item["updated_date"] for item in resp_get_data_3])[
            -1
        ]

        logger.info("# Verify last modified time")
        verify_last_modified(
            api_sv=api_sv,
            updated_date=last_modified_del,
        )
        logger.info(f"- Delete last modified: {last_modified_del}")

        logger.info("# Sync deleted items by paging and last modified time")
        resp_get_data_4 = get_paging_modified_gte(
            api_sv=api_sv,
            query_params=query_params,
            last_modified=last_modified_del,
        )
        response_util.check_data_equals(
            len(resp_get_data_4["data_del"]), amount_delete, api_info="amount"
        )
        check_deleted_data(resp_get_data_4, payload_delete, is_get=True)
