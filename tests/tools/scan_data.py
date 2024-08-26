import allure

from src.consts.steps_definition import _LOGIN, PREREQUISITE
from src.models.backend.real_time_model import ChannelType
from src.models.backend.share_members_model import SharedAccessEnum
from src.utils import response_util, encrypt_util
from src.utils.response_util import XRequests

pytestmark = [
    allure.parent_suite("Tools"),
    allure.suite("Verify generate new data")
]


@allure.suite("GET /system-collections")
def test_positive_generate_system_collections_for_existing_user_PT_236843377(
        logger, data, headers_app, get_all_users, post_token, token_req_params, verify_system_collections):
    list_user = get_all_users

    logger.info(f"- Total users: <b>{len(list_user)}</b>")

    count = 0
    count_failed = 0
    for user in list_user:
        logger.info(f"{'-' * 5} Checking user: {user} {'-' * 5}")
        headers_user = headers_app()
        resp = post_token(dict(token_req_params(user=user)), headers_user, step=_LOGIN)
        if resp["response"].status_code == 200:
            headers_user["authorization"] = f'{resp["data"]["token_type"]} {resp["data"]["access_token"]}'
            col_verified = verify_system_collections(headers=headers_user)

            if not col_verified:
                logger.critical("-> FAILED")
                count_failed += 1
            else:
                logger.info("-> PASSED")
            count += 1

    logger.info(f"{'-' * 15} Result {'-' * 15}")
    logger.info(f"- Users verified: <b>{count}</b>")
    logger.info(f"  - Users passed: <b>{count - count_failed}</b>")
    logger.info(f"  - Users failed: <b>{count_failed}</b>")
    response_util.check_data_equals(count_failed, 0)

    logger.info(f"- Users cannot login: <b>{len(list_user) - count}</b>")


@allure.suite("GET /kanbans")
def test_positive_generate_kanbans_list_for_existing_user_PT_236843377(
        logger, data, headers_app, get_all_users, post_token, token_req_params, res_yaml, verify_system_kanbans):
    list_user = get_all_users
    page_size = 1100

    logger.info(f"- Total users: <b>{len(list_user)}</b>")

    count = 0
    count_failed = 0
    for user in list_user:
        logger.info(f"{'-' * 5} Checking user: {user} {'-' * 5}")
        headers_user = headers_app()
        resp = post_token(dict(token_req_params(user=user)), headers_user, step=_LOGIN)
        if resp["response"].status_code == 200:
            headers_user["authorization"] = f'{resp["data"]["token_type"]} {resp["data"]["access_token"]}'
            resp_col = XRequests.get(
                url=data.url.collections,
                headers=headers_user,
                params=dict(page_size=page_size, fields='id, name, type')
            )
            col_list = [
                item['id'] for item in resp_col.json()['data']
                if item['type'] != 3
            ]

            col_total = len(col_list)
            col_verified = 0
            logger.info(f"... Scanning {len(col_list)} collections")
            for col_id in col_list:
                col_verified += verify_system_kanbans(col_id, headers=headers_user)

            if col_verified < col_total:
                logger.critical("-> FAILED")
                count_failed += 1
            else:
                logger.info("-> PASSED")
            count += 1

    logger.info(f"{'-' * 15} Result {'-' * 15}")
    logger.info(f"- Users verified: <b>{count}</b>")
    logger.info(f"  - Users passed: <b>{count - count_failed}</b>")
    logger.info(f"  - Users failed: <b>{count_failed}</b>")
    response_util.check_data_equals(count_failed, 0)

    logger.info(f"- Users cannot login: <b>{len(list_user) - count}</b>")


@allure.suite("GET /kanbans")
def test_positive_generate_kanbans_member_list_for_existing_user_PT_236843377(
        logger, data, headers_app, get_all_users, post_token, token_req_params, verify_system_kanbans_member):
    list_user = get_all_users
    page_size = 1100

    logger.info(f"- Total users: <b>{len(list_user)}</b>")

    count = 0
    count_failed = 0
    for user in list_user:
        logger.info(f"{'-' * 5} Checking user: {user} {'-' * 5}")
        headers_user = headers_app()
        resp = post_token(dict(token_req_params(user=user)), headers_user, step=_LOGIN)
        if resp["response"].status_code == 200:
            headers_user["authorization"] = f'{resp["data"]["token_type"]} {resp["data"]["access_token"]}'
            resp_col = XRequests.get(
                url=data.url.collections,
                headers=headers_user,
                params=dict(page_size=page_size, fields='id, name, type')
            )
            col_list = [item['id'] for item in resp_col.json()['data'] if item['type'] == 3]
            resp_col_mem = XRequests.get(
                url=data.url.share_members_member,
                headers=headers_user,
                params=dict(page_size=page_size, fields='id, collection_id, shared_email')
            )
            col_list_mem = [
                item['collection_id'] for item in resp_col_mem.json()['data'] if item['shared_email'] == user
            ]

            col_total = len(col_list) + len(col_list_mem)
            col_verified = 0
            logger.info(f"... Scanning {len(col_list)} share collections")
            for col_id in col_list:
                col_verified += verify_system_kanbans_member(col_id, headers=headers_user, is_member=False)

            logger.info(f"... Scanning {len(col_list_mem)} shared collections")
            for col_id in col_list_mem:
                col_verified += verify_system_kanbans_member(col_id, headers=headers_user, is_member=True)

            if col_verified < col_total:
                logger.critical("-> FAILED")
                count_failed += 1
            else:
                logger.info("-> PASSED")
            count += 1

    logger.info(f"{'-' * 15} Result {'-' * 15}")
    logger.info(f"- Users verified: <b>{count}</b>")
    logger.info(f"  - Users passed: <b>{count - count_failed}</b>")
    logger.info(f"  - Users failed: <b>{count_failed}</b>")
    response_util.check_data_equals(count_failed, 0)

    logger.info(f"- Users cannot login: <b>{len(list_user) - count}</b>")


@allure.suite("GET /conference")
@allure.issue(url="https://floware.atlassian.net/browse/FB-2646", name="FB-2646")
def test_positive_migrate_conference_uid_for_old_data_FB_2646(
        logger, data, headers_app, get_all_users, post_token, token_req_params, verify_conference_uid):
    list_user = get_all_users
    page_size = 1100

    logger.info(f"- Total users: <b>{len(list_user)}</b>")

    count = 0
    count_failed = 0
    for user in list_user:
        logger.info(f"{'-' * 5} Checking user: {user} {'-' * 5}")
        headers_user = headers_app()
        resp = post_token(dict(token_req_params(user=user)), headers_user, step=_LOGIN)
        if resp["response"].status_code == 200:
            headers_user["authorization"] = f'{resp["data"]["token_type"]} {resp["data"]["access_token"]}'
            resp_col = XRequests.get(
                url=data.url.conference,
                headers=headers_user,
                params=dict(page_size=page_size, fields='id, uid, channel_id, email, participants')
            )
            conf_list = [item for item in resp_col['data'] if len(item["participants"]) > 1]

            col_total = len(conf_list)
            col_verified = 0
            logger.info(f"... Scanning {len(conf_list)} conference")
            for conf in conf_list:
                col_verified += verify_conference_uid(conf)

            if col_verified < col_total:
                logger.critical("-> FAILED")
                count_failed += 1
            else:
                logger.info("-> PASSED")
            count += 1

    logger.info(f"{'-' * 15} Result {'-' * 15}")
    logger.info(f"- Users verified: <b>{count}</b>")
    logger.info(f"  - Users passed: <b>{count - count_failed}</b>")
    logger.info(f"  - Users failed: <b>{count_failed}</b>")
    response_util.check_data_equals(count_failed, 0)

    logger.info(f"- Users cannot login: <b>{len(list_user) - count}</b>")


@allure.suite("GET /conference")
@allure.issue(url="https://floware.atlassian.net/browse/FB-2655", name="FB-2655")
def test_positive_migrate_channel_arn_for_old_channel_FB_2655(
        logger, data, headers_app, get_all_users, post_token, token_req_params,
        get_all_data_api, verify_channel_arn_created,
):
    list_user = get_all_users
    logger.info(f"- Total users: <b>{len(list_user)}</b>")

    count = 0
    count_failed = 0
    endpoint = "conference"
    for user in list_user:
        logger.info(f"{'-' * 5} Checking user: {user} {'-' * 5}")
        headers_user = headers_app()
        resp = post_token(dict(token_req_params(user=user)), headers_user, step=_LOGIN)
        if resp["response"].status_code == 200:
            headers_user["authorization"] = f'{resp["data"]["token_type"]} {resp["data"]["access_token"]}'
            query_params = dict(
                modified_gte=0,
                fields="id, channel_id, email, revoke_time, created_date, updated_date",
                sort="+created_date"
            )
            resp_col = get_all_data_api(
                query_params, paging_param="page_no", paging_step=1, paging_field="id",
                endpoint=endpoint, user_headers=headers_user,
            )["data"]

            if not resp_col:
                continue

            # valid_channel_list = [item["channel_id"] for item in resp_col if not item["revoke_time"]]
            valid_channel_list = [item["channel_id"] for item in resp_col]
            invalid_channel_list = list(set(item["channel_id"] for item in resp_col) - set(valid_channel_list))

            logger.info(f"... Scanning {len(valid_channel_list)} channels")
            col_verified = verify_channel_arn_created(valid_channel_list, invalid_channel_list, headers_user)

            if not col_verified:
                logger.critical("-> FAILED")
                count_failed += 1
            else:
                logger.info("-> PASSED")
            count += 1

    logger.info(f"{'-' * 15} Result {'-' * 15}")
    logger.info(f"- Users verified: <b>{count}</b>")
    logger.info(f"  - Users passed: <b>{count - count_failed}</b>")
    logger.info(f"  - Users failed: <b>{count_failed}</b>")
    response_util.check_data_equals(count_failed, 0)

    logger.info(f"- Users cannot login: <b>{len(list_user) - count}</b>")


@allure.suite("GET /collections")
@allure.issue(url="https://floware.atlassian.net/browse/FB-2705", name="FB-2705")
def test_positive_migrate_channel_arn_for_old_shared_collection_FB_2705(
        logger, data, headers_app, post_token, token_req_params,
        get_all_data_api, verify_channel_arn_created, get_all_users,
):
    list_user = get_all_users
    logger.info(f"- Total users: <b>{len(list_user)}</b>")

    count = 0
    count_failed = 0
    for user in list_user:
        logger.info(f"{'-' * 5} Checking user: {user} {'-' * 5}")
        headers_user = headers_app()
        resp = post_token(dict(token_req_params(user=user)), headers_user, step=_LOGIN)
        if resp["response"].status_code == 200:
            headers_user["authorization"] = f'{resp["data"]["token_type"]} {resp["data"]["access_token"]}'
            query_params = dict(
                modified_gte=0,
                fields="id, type, shared_status, created_date, updated_date",
            )
            resp_col = get_all_data_api(
                query_params,
                endpoint="collections", user_headers=headers_user,
            )["data"]

            resp_col.extend(
                item for item in get_all_data_api(
                    query_params, endpoint="collections_member", user_headers=headers_user
                )["data"] if item["shared_status"] == 1 and item["access"] != SharedAccessEnum.viewer
            )

            if not resp_col:
                continue

            valid_channel_list = list(set([item["id"] for item in resp_col if item["type"] == 3]))
            # invalid_channel_list = list(set(item["id"] for item in resp_col) - set(valid_channel_list))

            logger.info(f"... Scanning {len(valid_channel_list)} channels")
            col_verified = verify_channel_arn_created(
                valid_channel_list, [], headers_user, internal_channel_type=0
            )

            if not col_verified:
                logger.critical("-> FAILED")
                count_failed += 1
            else:
                logger.info("-> PASSED")
            count += 1

    logger.info(f"{'-' * 15} Result {'-' * 15}")
    logger.info(f"- Users verified: <b>{count}</b>")
    logger.info(f"  - Users passed: <b>{count - count_failed}</b>")
    logger.info(f"  - Users failed: <b>{count_failed}</b>")
    response_util.check_data_equals(count_failed, 0)

    logger.info(f"- Users cannot login: <b>{len(list_user) - count}</b>")


def test_migrate_password_all_user(
        get_all_users, logger, headers_app, token_req_params, post_token, data, public_key
):
    failed_users = []
    OLD_PASSWORD = "Floware!@#123Floware"
    PASSWORD = "Aa@12345"
    list_user = get_all_users
    logger.info(f"- Total users: <b>{len(list_user)}</b>")

    count = 0
    count_failed = 0
    for user in list_user:

        logger.info(f"{'-' * 5} Checking user: {user} {'-' * 5}")
        headers_user = headers_app()

        resp = post_token(dict(token_req_params(user=user, password=OLD_PASSWORD)), headers_user, step=_LOGIN)
        if resp["response"].status_code == 200:
            headers_user["authorization"] = f'{resp["data"]["token_type"]} {resp["data"]["access_token"]}'
            payload_change_pass = dict(new_password=encrypt_util.encrypt_rsa_base64(PASSWORD, public_key))

            resp = XRequests.post(
                url=data.url.changepass,
                headers=headers_user,
                json=payload_change_pass,
                step=PREREQUISITE, check_code=200
            )

            if not resp["response"].status_code == 200:
                logger.critical("-> FAILED")
                count_failed += 1
            else:
                logger.info("-> PASSED")
            count += 1

        else:
            failed_users.append(user)

    logger.info(f"{'-' * 15} Result {'-' * 15}")
    logger.info(f"- Users verified: <b>{count}</b>")
    logger.info(f"  - Users passed: <b>{count - count_failed}</b>")
    logger.info(f"  - Users failed: <b>{count_failed}</b>")
    logger.info(f"  - Users failed list: <b>{failed_users}</b>")
    response_util.check_data_equals(count_failed, 0)

    logger.info(f"- Users cannot login: <b>{len(list_user) - count}</b>")


@allure.suite("GET /collections")
@allure.issue(url="https://floware.atlassian.net/browse/FB-2975", name="FB-2975")
def test_positive_migrate_channel_realtime_for_old_shared_collection_FB_2975(
        logger, data, headers_app, post_token, token_req_params,
        get_all_data_api, get_all_users, verify_channel_realtime_created
):
    list_user = get_all_users
    logger.info(f"- Total users: <b>{len(list_user)}</b>")

    count = 0
    count_failed = 0
    for user in list_user:
        logger.info(f"{'-' * 5} Checking user: {user} {'-' * 5}")
        headers_user = headers_app()
        resp = post_token(dict(token_req_params(user=user)), headers_user, step=_LOGIN)

        if resp["response"].status_code == 200:
            headers_user["authorization"] = f'{resp["data"]["token_type"]} {resp["data"]["access_token"]}'
            query_params = dict(
                modified_gte=0,
                fields="id, type, shared_status, created_date, updated_date, realtime_channel",
            )
            resp_col = get_all_data_api(
                query_params,
                endpoint="collections", user_headers=headers_user,
            )["data"]

            resp_col.extend(
                item for item in get_all_data_api(
                    query_params, endpoint="collections_member", user_headers=headers_user
                )["data"]
            )

            if not resp_col:
                continue

            # all_col_ids = [item["id"] for item in resp_col]
            shared_col_ids = list(set([item["id"] for item in resp_col if item["type"] == 3]))
            # normal_col_ids = list(set(all_col_ids) - set(shared_col_ids))

            realtime_channels = [item for item in resp_col if item["id"] in shared_col_ids]
            # normal_channels = [item for item in resp_col if item["id"] in normal_col_ids]

            logger.info(f"... Scanning {len(realtime_channels)} channels")
            col_verified = verify_channel_realtime_created(realtime_channels)

            if not col_verified:
                logger.critical("-> FAILED")
                count_failed += 1
            else:
                logger.info("-> PASSED")
            count += 1

    logger.info(f"{'-' * 15} Result {'-' * 15}")
    logger.info(f"- Users verified: <b>{count}</b>")
    logger.info(f"  - Users passed: <b>{count - count_failed}</b>")
    logger.info(f"  - Users failed: <b>{count_failed}</b>")
    response_util.check_data_equals(count_failed, 0)

    logger.info(f"- Users cannot login: <b>{len(list_user) - count}</b>")


@allure.suite("GET /conference")
@allure.issue(url="https://floware.atlassian.net/browse/FB-2975", name="FB-2975")
def test_positive_migrate_channel_realtime_for_old_conference_FB_2975(
        logger, data, headers_app, post_token, token_req_params,
        get_all_data_api, get_all_users, verify_channel_realtime_created
):
    list_user = get_all_users
    logger.info(f"- Total users: <b>{len(list_user)}</b>")

    count = 0
    count_failed = 0
    for user in list_user:
        logger.info(f"{'-' * 5} Checking user: {user} {'-' * 5}")
        headers_user = headers_app()
        resp = post_token(dict(token_req_params(user=user)), headers_user, step=_LOGIN)

        if resp["response"].status_code == 200:
            headers_user["authorization"] = f'{resp["data"]["token_type"]} {resp["data"]["access_token"]}'
            query_params = dict(
                modified_gte=0,
                fields="id, channel_id, email, revoke_time, created_date, updated_date, realtime_channel",
                sort="+created_date"
            )
            resp_cof = get_all_data_api(
                query_params, paging_param="page_no", paging_step=1, paging_field="id",
                endpoint="conference", user_headers=headers_user,
            )["data"]

            if not resp_cof:
                continue

            logger.info(f"... Scanning {len(resp_cof)} channels")
            col_verified = verify_channel_realtime_created(resp_cof, channel_type=ChannelType.conference)

            if not col_verified:
                logger.critical("-> FAILED")
                count_failed += 1
            else:
                logger.info("-> PASSED")
            count += 1

    logger.info(f"{'-' * 15} Result {'-' * 15}")
    logger.info(f"- Users verified: <b>{count}</b>")
    logger.info(f"  - Users passed: <b>{count - count_failed}</b>")
    logger.info(f"  - Users failed: <b>{count_failed}</b>")
    response_util.check_data_equals(count_failed, 0)

    logger.info(f"- Users cannot login: <b>{len(list_user) - count}</b>")
