import datetime
import time

import pytest
import requests

from src.consts.steps_definition import TEST, _OBSERVER, VERIFY, PREREQUISITE, CLEAN
from src.models.backend import subscription_model
from src.models.oauth2 import signup_model, token_model
from src.routes.base import Services, OAuth2Services
from src.utils import encrypt_util, response_util
from src.utils.email_util import SmtpServer, ImapServer
from src.utils.response_util import XRequests, catch_result_failed

CODE_OK = requests.status_codes.codes.ok


@pytest.fixture(scope="package")
def user_oauth2(data, headers):
    return dict(
        revoke=f"{data.username}_rv_01",
        changepass=f"{data.username}_cpw_01",
        refresh=f"{data.username}_rft_01",
    )


@pytest.fixture(scope="package")
def signup_req_params(data, public_key, fake_user):
    def _handler(user="", password="", **kwargs):
        return signup_model.required(
            username=user or fake_user(prefix=data.signup_prefix),
            password=password,
            **kwargs
        )

    return _handler


@pytest.fixture(scope="package")
def token_req_params(data, public_key, fake_user):
    def _handler(user="", password="", **kwargs):
        return token_model.required(
            username=user or fake_user(prefix=data.signup_prefix),
            password=password,
            **kwargs
        )

    return _handler


@pytest.fixture(scope="package")
def post_token(data, path_url):
    def _handler(payload, headers="", /, *,
                 device_uid="", app_id="", step=TEST, check_code=CODE_OK, schema='', live_in_3s=False):
        headers = headers or dict(
            device_uid=device_uid or data["device_uid"],
            app_id=data["app_ids"].get(app_id) or data["app_id"],
        )
        return OAuth2Services(headers).token.post(
            payload, step=step, check_code=check_code, schema=schema, live_in_3s=live_in_3s
        )

    return _handler


@pytest.fixture(scope="package")
def check_email(data):
    """post_check_email"""

    def _handler(payload, headers="", /, *, device_uid="", app_id="", step=TEST, check_code=CODE_OK, schema=''):
        headers = headers or dict(
            device_uid=device_uid or data["device_uid"],
            app_id=data["app_ids"].get(app_id) or data["app_id"],
        )

        return XRequests.post(
            url=data.url.checkemail, headers=headers, json=payload, step=step, check_code=check_code, schema=schema)

    return _handler


@pytest.fixture(scope="package")
def post_signup(data):
    def _handler(payload, headers="", /, *, device_uid="", app_id="", step=TEST, check_code=CODE_OK, schema=''):
        headers = headers or dict(
            device_uid=device_uid or data["device_uid"],
            app_id=data["app_ids"].get(app_id) or data["app_id"],
        )

        resp = OAuth2Services(headers).signup.post(
            payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    return _handler


@pytest.fixture(scope="package")
def check_signup_data(logger, data, post_token):
    @catch_result_failed
    def _handler(response, login_payload=None, login_headers=None):
        result = []
        datetime_now = datetime.datetime.now()
        expires_timestamp = response["data"]["expires_in"] / 1000.0
        act_expires_in = datetime.datetime.fromtimestamp(expires_timestamp)
        exp_expires_in = datetime_now + datetime.timedelta(hours=4)

        logger.info("- Signed up time: " + datetime_now.strftime("%d-%m-%Y %H:%M:%S"))
        logger.info("- Expired time: " + act_expires_in.strftime("%d-%m-%Y %H:%M:%S"))
        result += [
            # Check token_type
            response_util.check_data_equals(response["data"]["token_type"], "Bearer", api_info="token_type"),
            # Check expires_in
            response_util.check_data_equals(act_expires_in.hour, exp_expires_in.hour, api_info="expires_in_hour"),
            response_util.check_data_less_or_equals(act_expires_in.hour - datetime_now.hour, 4,
                                                    api_info="expires_in_duration"),
        ]

        if login_payload:
            # Check token_data
            resp_login = post_token(login_payload, login_headers)
            result += [
                response_util.check_payload_contains(resp_login, response, api_info="token_data"),
                response_util.check_data_equals(resp_login["data"]["migrate_status"], 2, api_info="migrate_status")
            ]
        return all(result)

    return _handler


@pytest.fixture(scope="package")
def post_revoke(data, new_revoke_token):
    def _handler(payload, header='', /, *, params='', step=TEST, check_code=CODE_OK, schema=''):
        return XRequests.post(
            url=data.url.revoke, headers=header or new_revoke_token(), json=payload, params=params,
            step=step, check_code=check_code, schema=schema)

    return _handler


@pytest.fixture(scope="package")
def new_revoke_token(data, access_token, user_oauth2):
    def handler(*, username=user_oauth2["revoke"], device_uid=data["device_uid"], app_id=data["app_id"]):
        token, _ = access_token(
            user=username,
            device_uid=device_uid,
            app_id=app_id)
        return token

    return handler


@pytest.fixture(scope="package")
def post_change_password(data, new_change_pass_token):
    def _handler(payload, header=None, /, *, params='', step=TEST, check_code=CODE_OK, schema=''):
        return XRequests.post(
            url=data.url.changepass,
            headers=header or new_change_pass_token(),
            json=payload,
            params=params,
            step=step, check_code=check_code, schema=schema)

    return _handler


@pytest.fixture(scope="package")
def new_change_pass_token(data, access_token, user_oauth2):
    def handler(*, username=user_oauth2["changepass"], device_uid=data["device_uid"], app_id=data["app_id"]):
        token, _ = access_token(
            user=username,
            device_uid=device_uid,
            app_id=app_id)
        return token

    return handler


@pytest.fixture(scope="function")
def change_password_to_default(
        data, logger, user_oauth2, post_change_password, public_key, token_req_params, post_token):
    """change_default_password_after_testing"""
    yield
    logger.info("Change to default password after testing")
    default_password = encrypt_util.encrypt_rsa_base64(data["password"], public_key)
    payload = token_req_params(
        user=f"{user_oauth2['changepass']}{data.domain}",
        password="floware@2022"
    )
    resp = post_token(payload, step=VERIFY)
    header = dict(
        device_uid=data["device_uid"],
        app_id=data["app_id"],
        authorization=f"{resp['data']['token_type']} {resp['data']['access_token']}"
    )
    post_change_password(dict(new_password=default_password), header, step=CLEAN)


@pytest.fixture(scope="package")
def post_reset_password(data):
    def _handler(payload, header="", /, *, step=TEST, check_code=CODE_OK, schema=""):
        return XRequests.post(
            url=data.url.resetpass,
            headers=header or dict(
                device_uid=data["device_uid"],
                app_id=data["app_id"]
            ),
            json=payload,
            step=step, check_code=check_code, schema=schema)

    return _handler


@pytest.fixture(scope="package")
def new_token_to_refresh(data, access_token, user_oauth2, post_revoke, token_req_params, post_token, res_yaml):
    def handler(
            username=user_oauth2["refresh"],
            device_uid=data["device_uid"],
            app_id=data["app_id"],
            is_revoke=True,
            live_in_3s=True
    ):
        token, _ = access_token(
            user=username,
            device_uid=device_uid,
            app_id=app_id)
        if is_revoke:
            post_revoke(dict(revoke_type="all_device"), token)
        login_payload = token_req_params(user=f"{username}{data.domain}")
        resp = post_token(login_payload, live_in_3s=live_in_3s)
        time.sleep(3.5)  # Wait for token is expired
        return resp["data"]

    return handler


@pytest.fixture(scope="package")
def refresh_token_required_params(new_token_to_refresh):
    def _handler(grant_type="refresh_token", refresh_token=""):
        return dict(
            grant_type=grant_type,
            refresh_token=refresh_token or new_token_to_refresh()["refresh_token"]
        )

    return _handler


@pytest.fixture(scope="package")
def post_refresh_token(data, headers_app):
    def _handler(payload="", header="", /, *, params="", step=TEST, check_code=CODE_OK, schema=""):
        return XRequests.post(
            url=data.url.refresh,
            headers=header or headers_app(),
            json=payload,
            params=params,
            step=step, check_code=check_code, schema=schema)

    return _handler


# Collections
@pytest.fixture(scope="package")
def collections_default_list(res_yaml):
    return res_yaml['initial_data']['collections']


@pytest.fixture(scope="package")
def verify_initial_collections(data, collections_default_list):
    def _handler(user_headers):
        resp = XRequests.get(
            url=data.url.collections, headers=user_headers, params=dict(page_size=100), step=VERIFY, check_code=200)
        resp_get_data = resp.json()["data"]
        response_util.check_payload_equals(len(resp_get_data), len(collections_default_list))

        # resp_get_data = sorted(resp_get_data, key=lambda x: x["type"])
        # default_list = sorted(collections_default_list, key=lambda x: x["type"])
        default_list = collections_default_list
        for idx, item in enumerate(resp_get_data):
            response_util.check_payload_contains(item, default_list[idx])
        return resp_get_data

    return _handler


# Setting
@pytest.fixture(scope="package")
def setting_default_params(res_yaml):
    def _handler(default_folder, default_cal=""):
        setting = res_yaml['initial_data']['setting']
        setting["default_folder"] = default_folder
        setting["default_cal"] = default_cal
        return setting

    return _handler


@pytest.fixture(scope="package")
def verify_initial_setting(data, setting_default_params, json_schema, runtime_profile):
    def _handler(user_headers, collections_list, *, timezone="America/Chicago", is_migrated=False):
        default_setting = dict(timezone=timezone)

        if "40" in runtime_profile["env"]:
            default_collection = [item for item in collections_list if item["name"] == "General"]
            default_cal = default_collection[0]['calendar_uri'] if is_migrated else ""
            default_setting = setting_default_params(default_collection[0]['id'], default_cal) | default_setting

        field_list = json_schema(sub_schema_dir="setting")['get_200']['data']['properties']['data']['required']

        resp = Services(user_headers).setting.get(dict(), step=VERIFY)
        resp_get_data = resp.json()["data"]
        response_util.check_fields_in_data(resp_get_data, field_list)
        response_util.check_payload_contains(resp_get_data, default_setting)

    return _handler


# Address Book
@pytest.fixture(scope="package")
def verify_initial_address_book(data, data_dav):
    def _handler(user_email):
        dav = data_dav(username=user_email)
        object_href = f"{data.url.dir_addressbookserver}{user_email}/{user_email}"
        full_url = f"{dav['url_sabredav']}{object_href}"

        resp = XRequests.request(method="PROPFIND", url=full_url, auth=dav["auth"])
        response_util.check_response(resp, step=VERIFY, check_code=207)
        response_util.check_data_contains(resp.text, f"<d:href>{object_href}/</d:href>")

        return resp

    return _handler


# Calendar
@pytest.fixture(scope="package")
def verify_initial_calendar(data, data_dav):
    def _handler(user_email, collection, *, password=data.password):
        dav = data_dav(username=user_email, password=password)
        object_href = f"{data.url.dir_calendarserver}{user_email}/{collection['calendar_uri']}"
        full_url = f"{dav['url_sabredav']}{object_href}"

        resp = XRequests.request(method="PROPFIND", url=full_url, auth=dav["auth"], headers=dict(Depth="1"))
        response_util.check_response(resp, step=VERIFY, check_code=207)
        response_util.check_data_contains(resp.text, f"<d:displayname>{collection['name']}</d:displayname>")

        return resp

    return _handler


# Kanbans
@pytest.fixture(scope="package")
def kanbans_default_list(res_yaml):
    return res_yaml['initial_data']['kanbans']


@pytest.fixture(scope="package")
def verify_initial_kanbans(data, kanbans_default_list):
    def _handler(user_headers, collection, is_migrated=False):
        resp = XRequests.get(
            url=data.url.kanbans,
            headers=user_headers,
            params=dict(page_size=100, collection_id=collection['id']),
            step=VERIFY, check_code=200)
        resp_get_data = resp.json()["data"]

        actual_list = [item for item in resp_get_data if item["collection_id"] == collection['id']]

        response_util.check_payload_equals(len(actual_list), len(kanbans_default_list))

        actual_list = sorted(actual_list, key=lambda x: x["order_number"])
        default_list = kanbans_default_list

        if is_migrated:
            not_migrated = ('show_done_todo', 'sort_by_type')
            default_list = [{key: val for key, val in sub.items() if key not in not_migrated} for sub in default_list]
        for idx, item in enumerate(actual_list):
            response_util.check_payload_contains(item, default_list[idx])
        return actual_list

    return _handler


# URLs bookmark
@pytest.fixture(scope="package")
def urls_bookmark_default_list(res_yaml):
    return res_yaml['initial_data']['urls_bookmark']


@pytest.fixture(scope="package")
def verify_initial_urls_bookmark(data, urls_bookmark_default_list):
    def _handler(user_headers):
        resp = XRequests.get(
            url=data.url.urls, headers=user_headers, params=dict(page_size=100), step=VERIFY, check_code=200)
        resp_get_data = resp.json()["data"]
        response_util.check_payload_equals(len(resp_get_data), len(urls_bookmark_default_list))

        resp_get_data = sorted(resp_get_data, key=lambda x: x["order_number"])
        # default_list = sorted(urls_bookmark_default_list, key=lambda x: x["title"])
        default_list = urls_bookmark_default_list
        for idx, item in enumerate(resp_get_data):
            response_util.check_payload_contains(item, default_list[idx])
        return resp_get_data

    return _handler


# System collections
@pytest.fixture(scope="package")
def system_collections_default_list(res_yaml):
    return res_yaml['initial_data']['system_collections']


@pytest.fixture(scope="package")
def verify_initial_system_collections(data, system_collections_default_list):
    def _handler(user_headers):
        resp = XRequests.get(
            url=data.url.system_collections, headers=user_headers, params=dict(page_size=100),
            step=VERIFY, check_code=200)
        resp_get_data = resp.json()["data"]
        response_util.check_payload_equals(len(resp_get_data), len(system_collections_default_list))

        # resp_get_data = sorted(resp_get_data, key=lambda x: x["type"])
        # default_list = sorted(system_collections_default_list, key=lambda x: x["type"])
        default_list = system_collections_default_list
        for idx, item in enumerate(resp_get_data):
            response_util.check_payload_contains(item, default_list[idx])
        return resp_get_data

    return _handler


# Last modified
@pytest.fixture(scope="package")
def verify_initial_last_modified(data, collections_default_list):
    def _handler(user_headers):
        resp = XRequests.get(
            url=data.url.last_modified, headers=user_headers, step=VERIFY, check_code=200)
        resp_get_data = resp.json()["data"]
        response_util.check_data_equals(resp_get_data, [])

    return _handler


# User profile
@pytest.fixture(scope="package")
def verify_initial_user_profile(data):
    def handler(user_headers, email):
        resp = XRequests.get(
            url=data.url.user_profile, headers=user_headers, params=dict(page_size=10), step=VERIFY, check_code=200)
        fullname = email.split("@")[0]
        default_value = dict(
            email=email,
            fullname=fullname,
            quota_limit_bytes=0,
            disabled=0,
            description="Flo",
            gender=0,
            birthday='0'
        )
        response_util.check_payload_contains(resp.json()["data"], default_value)

    return handler


# Subscription
@pytest.fixture(scope="package")
def verify_initial_subscription(data, collections_default_list, runtime_profile):
    def _handler(user_headers):
        env = data["env"]
        subscription_default = subscription_model.subscription_default()[env]
        resp = XRequests.get(
            url=data.url.subscription, headers=user_headers, step=VERIFY, check_code=200)
        response_util.check_data_not_equals(resp.json().get("data", {}), {})
        resp_get_data = resp.json()["data"]
        default_value = {
            "name": subscription_default["name"],
            "period": subscription_default["period"],
            "subs_type": subscription_default["subs_type"],
            "description": "",
            "transaction_id": "",
            "purchase_type": 0,
            "purchase_status": 0 if subscription_default["name"] == "Standard" else 1,
        }
        default_components = [
            {
                "name": "Storage",
                "used": 0,
                "comp_type": 1,
            },
            {
                "name": "3rd party account",
                "used": 0,
                "comp_type": 2,
            }
        ]
        response_util.check_payload_contains(resp_get_data, default_value)
        response_util.check_payload_contains(resp_get_data['components'], default_components)

    return _handler


# Domail server
@pytest.fixture(scope="package")
def verify_initial_domail_server(data, logger):
    def _handler(email, password):
        logger.info("  - Login SMTP server")
        smtp_info = (
            email,
            password,
            data.smtp_host,
            data.smtp_port
        )

        with SmtpServer(*smtp_info):
            logger.info(f"Connected SMTP successfully: {smtp_info[2]}:{smtp_info[3]}")
            logger.info(f"Username: {smtp_info[0]}")

        logger.info("  - Login IMAP server")
        imap_info = (
            email,
            password,
            data.imap_host,
            data.imap_port
        )

        with ImapServer(*imap_info):
            logger.info(f"Connected IMAP successfully: {imap_info[2]}:{imap_info[3]}")
            logger.info(f"Username: {imap_info[0]}")

    return _handler


@pytest.fixture
def get_users(data, headers_po, *, step=_OBSERVER, check_code=200, schema=""):
    def handler(params, headers=headers_po):
        required = all(k in params for k in ("page", "max_rows"))
        if not required:
            params = dict(page=1, max_rows=200) | params
        return XRequests.get(
            url=data.url_admin.users, headers=headers, params=params, step=step, check_code=check_code, schema=schema
        )

    return handler


@pytest.fixture
def get_groups(data, headers_po):
    def handler(headers=headers_po, page=1, max_rows=200, *, keyword, is_internal=1, group_id=None):
        url = data.url_admin.groups
        if group_id:
            url = f"{data.url_admin.groups}/{group_id}"

        query_params = dict(page=page, max_rows=max_rows, keyword=keyword, is_internal=is_internal)

        return XRequests.get(
            url=url, headers=headers, params=query_params, step=_OBSERVER, check_code=200)

    return handler


@pytest.fixture
def post_groups(data, headers_po, get_groups, logger):
    def handler(headers=headers_po, *, name, is_internal=0, description=""):
        resp_get = get_groups(headers=headers, keyword=name, is_internal=is_internal)
        if [item for item in resp_get["data"] if item["name"] == name]:
            logger.info(f"- Group {name!r} is already exists")
            return resp_get
        return XRequests.post(
            url=data.url_admin.groups,
            headers=headers,
            json=dict(name=name, description=description),
            step=_OBSERVER, check_code=200)

    return handler


@pytest.fixture
def delete_groups(data, headers_po):
    def handler(headers=headers_po, *, group_id=None):
        url = f"{data.url_admin.groups}/{group_id}"
        return XRequests.delete(url=url, headers=headers, step=_OBSERVER, check_code=204)

    return handler


@pytest.fixture(scope="package")
def post_collections(data, headers):
    def _handler(payload, /, *, user_header=headers, step=VERIFY, check_code=201, schema=""):
        return XRequests.post(
            url=data.url.collections, headers=user_header, json=payload,
            step=step, check_code=check_code, schema=schema
        )

    return _handler


@pytest.fixture(scope="package")
def create_third_party_account(data, headers):
    """post_third_party_account"""

    def handler(
            payload, *, user_header=headers, check_code=201, step=PREREQUISITE, schema=""
    ):
        return XRequests.post(
            url=data.url.third_party_account,
            headers=user_header,
            json=payload,
            step=step, check_code=check_code, schema=schema
        )

    return handler


# ----------- #
# DYNAMIC KEY #
# ----------- #


@pytest.fixture(scope="package")
def schema_dynamic_key(json_schema):
    return dict(
        success=json_schema(sub_schema_dir="dynamic_key"),
    )


@pytest.fixture(scope="package")
def get_dynamic_key(data, schema_dynamic_key):
    def _handler(headers="", /, *, device_uid="", app_id="", step=TEST, check_code=CODE_OK, schema=''):
        headers = headers or dict(
            device_uid=device_uid or data["device_uid"],
            app_id=data["app_ids"].get(app_id) or data["app_id"],
        )

        if not schema and step == TEST:
            schema = schema_dynamic_key["success"][f"get_{check_code}"]

        return XRequests.get(
            url=data.url.dynamic_key, headers=headers, step=step, check_code=check_code, schema=schema)

    return _handler
