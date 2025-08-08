import functools
import math
import random
import time
import uuid
from contextlib import suppress
from operator import mul

import pytest
import requests
import yaml
from pyjsonpath import JsonPath
from requests import Response
from requests.auth import HTTPDigestAuth
from tqdm import trange

from src.consts.project import (
    CONFIG_DIR,
    RESOURCES_PEM_DIR,
    RESOURCES_SCHEMA_DIR,
    RESOURCES_YAML_DIR,
)
from src.consts.steps_definition import CLEAN, PREREQUISITE, TEST
from src.models.oauth2 import signup_model, token_model
from src.obj.email_info import MailBoxes, EmailInfo
from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo, ProjectData
from src.routes.base import AdminServices, Services, OAuth2Services
from src.utils import (
    DotDict,
    datetime_util,
    dav_util,
    encrypt_util,
    json_util,
    random_util,
    string_util,
    qr_otp_util,
    response_util,
)
from src.utils.response_util import (
    XRequests,
    catch_server_error,
    check_common_data,
    show_requests_log,
)

exist_calendar_uri = []


# --------- #
# DIRECTORY #
# --------- #


@pytest.fixture(scope="session")
def res_yaml():
    """
    Load all data in file (*.yaml / *.yml) at resources/yaml
    """

    files = ("*.yaml", "*.yml")
    res = []

    for file in files:
        for path_glob in RESOURCES_YAML_DIR.glob(file):
            with path_glob.open("r") as _f:
                res.append((path_glob.name.split(".")[0], yaml.full_load(_f)))
    return dict(res)


# ------------- #
# Authorization #
# ------------- #


@pytest.fixture(scope="session")
def headers(access_token):
    """
    Support return only headers authorization via data config wrapper of access_token
    """
    _token, _ = access_token()
    ProjectInfo.data.headers = _token
    return _token


@pytest.fixture(scope="session")
def headers_po(data, access_token):
    """
    Support return only headers authorization via data config wrapper of access_token
    """
    _token, _ = access_token(user=data.user_po)
    _token_code = _token["authorization"].split(" ")[1]
    _token["cookie"] = f"authorization={_token_code}"

    ProjectInfo.data.headers_po = _token
    return _token


@pytest.fixture(scope="session")
def headers_dev(data, access_token):
    """
    Support return only headers authorization via data config wrapper of access_token
    """
    _token, _ = access_token(user=data.user_dev)
    _token_code = _token["authorization"].split(" ")[1]
    _token["cookie"] = f"authorization={_token_code}"

    ProjectInfo.data.headers_dev = _token
    return _token


@pytest.fixture(scope="session")
def headers_another(data, access_token):
    """
    Support return only headers authorization via data config wrapper of access_token
    """
    _token, _ = access_token(user=data.username_another, device_uid=str(uuid.uuid4()))
    ProjectInfo.data.headers_another = _token
    return _token


@pytest.fixture(scope="session")
def headers_app(data, runtime_profile):
    def _handler(*, device_uid="", app_id="", user_agent=None, username=None, expires_in=""):
        app_id = data["app_ids"].get(app_id.lower()) or app_id or data["app_id"]
        app = [k for k, v in data["app_ids"].items() if v == app_id][0]
        _username = username.split("@")[0] if username else data.username
        _headers = {
            "device_uid": device_uid or data["device_uid"],
            "app_id": app_id,
            "user-agent": user_agent or data["app_user_agents"][app],
            "auto_request_id": f"{expires_in}-floauto.{_username}",
        }
        if encoding := runtime_profile["encoding"]:
            if encoding not in ["gzip", "deflate"]:
                raise ValueError(f"Unsupported encoding {encoding}")
            _headers |= {
                "Accept-Encoding": encoding
            }

        return _headers

    return _handler


@pytest.fixture(scope="session")
def headers_po_2fa(data, access_token):
    """
    Support return only headers authorization via data config wrapper of access_token
    """
    _token, _ = access_token(user=data.user_po_2fa, is_2fa=True)
    _token_code = _token["authorization"].split(" ")[1]
    _token["cookie"] = f"authorization={_token_code}"
    ProjectInfo.data.headers_2fa = _token
    return _token


@pytest.fixture(scope="session")
def user_test(data, headers):
    a = Services(headers, data["user"])
    return a


@pytest.fixture(scope="session")
def access_token(data, public_key, fake_user, headers_app, access_token_2fa_login):
    """
    Signup and sign in user account and return access_token
    """
    headers = dict()
    existed_users = []

    def _checkexist(user=""):
        _status = (user in existed_users) or XRequests.post(
            url=data["url"]["checkemail"], headers=headers, json=dict(email=user)
        ).json()["data"]["is_exist"]
        return _status

    def _newtoken(user="", password="", internal_group=0):
        return OAuth2Services(headers).signup.post(
            signup_model.required(
                username=user,
                password=password,
                **dict(internal_group=internal_group) if internal_group else dict(),
            )
        )

    def _gettoken(user="", password="", is_2fa=False):
        if is_2fa:
            header_2fa_login = access_token_2fa_login(user, password)
            put_2fa = AdminServices(header_2fa_login).users.put_2fa_enable()
            qr_base64 = put_2fa["data"]["qr_code"]
            otp = qr_otp_util.get_otp_from_qr_code(qr_base64)
            return AdminServices(header_2fa_login).users.post_2fa_verification(payload=dict(totp_token=otp))
        else:
            a =  OAuth2Services(headers).token.post(
                token_model.required(
                    username=user,
                    password=password,
                )
            )
            return a

    def wrapper(
            *,
            user="",
            device_uid="",
            app_id="",
            fake=False,
            internal_group=data.internal_user.auto.group,
            password="",
            is_service=False,
            is_2fa=False
    ) -> Services | tuple:
        username = (user or data["user"]) if not fake else fake_user()
        username = username if "@" in username else f"{username}{data['domain']}"

        nonlocal headers
        headers = headers_app(
            device_uid=device_uid,
            app_id=app_id,
            username=username,
            expires_in=str(int(datetime_util.timestamp() + 14400))
        )

        user_exist = _checkexist(username)
        resp = (
            _newtoken(username, password, internal_group)
            if not user_exist
            else _gettoken(username, password, is_2fa)
        )
        existed_users.append(username)
        _status_code = resp.status_code
        assert _status_code == 200, (
            f"Failed OAuth2!\n"
            f"User: {username} | Message: {resp['error']['message']!r}"
        )

        token = resp.json()["data"]["access_token"]
        token_type = resp.json()["data"].get("token_type") or "Bearer"
        headers["authorization"] = f"{token_type} {token}"

        if is_service:
            return Services(headers, username)

        return headers, username

    return wrapper


@pytest.fixture(scope="session")
def access_token_2fa_login(
        data,
        public_key,
        headers_app,
):
    def _handler(
            user="",
            password="",
    ):
        _username = user or data.user_po_2fa
        _username = _username if "@" in _username else f"{_username}{data['domain']}"
        _headers = headers_app(username=_username)
        payload = dict(
            username=_username,
            password=encrypt_util.encrypt_rsa_base64(
                password or data["password"], public_key
            ),
            grant_type="password",
        )
        resp = AdminServices().users.post_2fa_login(payload=payload)
        token = resp["data"]["access_token"]
        token_type = "Bearer"
        _headers["authorization"] = f"{token_type} {token}"
        return _headers

    return _handler


@pytest.fixture(scope="session")
def access_auth(config):
    """Sign in exist user via digest authentication support for flo dav"""

    def _handler(*, username=config["user"], password=config["password"]):
        return HTTPDigestAuth(username, password)

    return _handler()


@pytest.fixture(scope="session")
def json_schema_load(logger):
    """
    Load all schema at resources/schema
    Component value: backend, web, admin
    """

    def _handler(*, schema_dir=RESOURCES_SCHEMA_DIR, sub_schema_dir=""):
        res = json_util.load_schema(
            schema_dir=schema_dir, sub_schema_dir=sub_schema_dir
        )
        return res

    return _handler


# ------ #
#  DATA  #
# ------ #


@pytest.fixture(scope="session")
def config(runtime_profile):
    """
    Load file yaml in folder config via 'env' flag
    """
    profile = f"{runtime_profile['env']}.yaml"
    path = CONFIG_DIR / profile

    if not path.is_file():
        __tracebackhide__ = True
        raise FileNotFoundError(path)

    with path.open() as _f:
        config = yaml.full_load(_f)

    # Custom url endpoint of config
    url_custom = [
        item.replace("url_", "") for item in runtime_profile.keys() if "url_" in item
    ]
    for key_api in config["url"]:
        for url in url_custom:
            if runtime_profile[f"url_{url}"]:
                config["url"][key_api] = (
                    runtime_profile[f"url_{key_api}"]
                    if url == key_api
                    else (
                        runtime_profile[f"url_{url}"]
                        if url in key_api
                        else config["url"][key_api]
                    )
                )

    envs = [item for item in ["dev", "qa", "staging", "prod"] if item in runtime_profile["env"]] or ["qa"]
    config["env"] = envs[0]

    # Added domain
    config["domain"] = f"@{config['user'].partition('@')[-1]}"
    # Change config of user
    config["user"] = (
        (
            f"{runtime_profile['user']}{config['domain']}"
            if "@" not in runtime_profile["user"]
            else runtime_profile["user"]
        )
        if "user" in runtime_profile
        else config["user"]
    )

    # Change config password
    config["password"] = (
        runtime_profile["password"]
        if "password" in runtime_profile
        else string_util.decode_base64(config["password"])
    )

    # Check trick
    if config["domain"] not in config["user"]:
        __tracebackhide__ = True
        pytest.fail(f"Wrong domain {config['user'].partition('@')[-1]!r} in user")

    config["username"] = config["user"].partition("@")[0]
    config["member_prefix"] = config["username"] + "_mem"
    config["username_share"] = config["username_conf"] = config["member_prefix"] + "1"

    # Retries mode
    config["retries"] = runtime_profile["retries"] + 1
    config["sleep"] = runtime_profile["sleep"]

    config_dict = DotDict(config)
    ProjectInfo.set_project_config(config_dict)
    return config_dict


@pytest.fixture(scope="session")
def data(runtime_profile, res_yaml, config):
    """
    Data need for the projects
    """
    endpoint = res_yaml["endpoint"]

    # Handling cook data url
    for key_api in endpoint:
        cook_url = dict(
            (key, f"{config['url'][key_api]}{value}")
            for key, value in endpoint[key_api].items()
        )
        config["url"] = config["url"] | cook_url
        if key_api == "sabredav":
            config["url"] = config["url"] | dict(
                (f"dir_{key}", value) for key, value in endpoint[key_api].items()
            )

    # Handling admin url
    if runtime_profile["gateway"]:
        config["url"]["admin"] = config["url"]["admin"].replace("intl-api", "api")

    endpoint_admin = res_yaml["endpoint_admin"]

    # Handling cook data url
    for key_api in endpoint_admin:
        cook_url = dict(
            (key, f"{config['url'][key_api]}{value}")
            for key, value in endpoint_admin[key_api].items()
        )
        config["url_admin"] = cook_url

    full_data = config
    full_data["alias"] = {
        k: string_util.decode_base64(v) for k, v in res_yaml["alias"].items()
    }
    full_data["app_ids"] = {
        k: string_util.decode_base64(v) for k, v in res_yaml["app_ids"].items()
    }
    full_data["app_user_agents"] = res_yaml["app_user_agents"]
    full_data["app_id"] = full_data["app_ids"][runtime_profile["flo_app"].lower()]
    full_data["device_uid"] = runtime_profile["device_uid"] or str(uuid.uuid4())
    full_data["timezones"] = res_yaml["timezones"]

    # General data
    full_data["endpoints"] = {
        endpoint_type: {key: key for key in endpoint[endpoint_type].keys()}
        for endpoint_type in endpoint.keys()
    }
    full_data["object_types"] = dict()
    full_data["object_types"]["dav"] = ObjectsModel.dav().dict
    full_data["object_types"]["api"] = ObjectsModel.api().dict
    full_data["mail_boxes"] = res_yaml["general_data"]["mail_boxes"]
    full_data["collections_color"] = res_yaml["general_data"]["collections_color"]
    full_data["kanbans_color"] = res_yaml["general_data"]["kanban_lists_color"]
    full_data["internal_user"] = res_yaml["general_data"]["internal_user"]
    full_data["api_name"] = list(res_yaml["general_data"]["last_modified"].keys())
    full_data["last_modified"] = {
        key: items[0]
        for items in res_yaml["general_data"]["last_modified"].items()
        for key in items[1]
    }

    # User prefixes
    full_data["user_prefixes"] = res_yaml["user_prefix"]
    default_user_prefix = (
            res_yaml["general_data"]["internal_user"]["auto"]["prefix"] + "_"
    )
    full_data["user_prefix"] = default_user_prefix
    full_data["external_prefix"] = f"auto_ext_unused_"
    full_data["signup_prefix"] = full_data["admin_signup_prefix"] = f"{default_user_prefix}unused_"
    full_data["username_another"] = f"{default_user_prefix}other_1"
    full_data["username_another_2"] = f"{default_user_prefix}other_2"

    full_data_dict = DotDict(full_data)
    ProjectInfo.set_config_data(full_data_dict)
    return full_data_dict


@pytest.fixture(scope="session")
def path_url(res_yaml):
    """
    Load path url in resources
    *** WARNING: Only get the path of url
    """

    endpoint = dict()
    for key_api in res_yaml["endpoint"]:
        endpoint = endpoint | dict(
            (key, value) for key, value in res_yaml["endpoint"][key_api].items()
        )
    return DotDict(endpoint)


@pytest.fixture(scope="session")
def fake_user(data, res_yaml, logger):
    """
    Generate fake user and avoid banned words
    """

    def random_user_handler(*, prefix=data["signup_prefix"], suffix="", domain=""):
        domain = domain if domain else data["domain"]
        bw = res_yaml["banned_words"]
        bw_partial = list(map(str.lower, bw["partial"]))

        randomuser = (prefix + suffix + random_util.random_fake_username()).lower()
        if any(_w in randomuser for _w in bw_partial):
            logger.info(
                f"Username {randomuser!r} contains partial banned words. Removing ..."
            )
            invalid_words = [_w for _w in bw_partial if _w in randomuser]
            for word in invalid_words:
                randomuser = randomuser.replace(word, "")
        if randomuser[0].isdigit() or randomuser[0] in "_.-":
            logger.info(
                f"Username {randomuser!r} starts with invalid character. Removing ..."
            )
            randomuser = randomuser.replace(randomuser[0], "", 1)
        randomuser = randomuser[:32]
        if randomuser[-1] == "_":
            logger.info(
                f"Username {randomuser!r} ends with invalid character. Removing ..."
            )
            randomuser = randomuser[:-1]

        return f"{randomuser[:32]}{domain}"

    return random_user_handler


@pytest.fixture(scope="session")
def public_key(data, runtime_profile, logger):
    """get public_key use for OAuth2"""
    public_key = None
    path = RESOURCES_PEM_DIR / f"{runtime_profile['env']}.pem"

    with suppress(FileNotFoundError):
        with path.open("r+") as _r:
            public_key = _r.readline()

    if not public_key:
        with path.open("w+") as _f:
            resp = XRequests.get(
                url=data.url.dynamic_key,
                headers=dict(device_uid=data["device_uid"], app_id=data["app_id"]),
            )
            public_key = resp.json().get("pkey", None)
            _f.writelines(public_key)

    if not public_key:
        pytest.fail(f"Public key is empty in {runtime_profile['env']}")

    logger.debug(f"\n{string_util.decode_base64(public_key)}")
    ProjectInfo.data.public_key = string_util.decode_base64(public_key)
    return ProjectInfo.data.public_key


@pytest.fixture(scope="session")
def load_file():
    def load_file_handler(*, directory, filename, binary=False, yamlfile=False):
        path = directory / filename
        readmode = "rb" if binary else "r"
        if yamlfile and binary:
            raise ValueError("Yaml file is supported binary reading mode!")
        with path.open(readmode) as _f:
            if yamlfile:
                return yaml.full_load(_f)
            return _f.read()

    return load_file_handler


@pytest.fixture(scope="session")
def data_dav(config):
    """Sabre/dav required data"""

    def _handler_data(username="", password=""):
        username = username or config.user
        password = password or config.password
        return dict(
            username=username,
            auth=HTTPDigestAuth(username, password),
            url_sabredav=config.url.sabredav,
        )

    return _handler_data


# ---------------- #
# SPECIAL FIXTURES #
# ---------------- #


@pytest.fixture(scope="session", autouse=True, name=str(uuid.uuid1()).split("-")[0])
def patch(data, logger, runtime_profile):
    """Use auto log for debugging and attach log"""

    def patch(f):
        @check_common_data
        @show_requests_log(runtime_profile["curl"])
        @catch_server_error(runtime_profile["encoding"])
        @functools.wraps(f)
        def wrapper(*args, **kwargs):
            __tracebackhide__ = True
            result = f(*args, **kwargs)
            return result

        return wrapper

    requests.Session.request = patch(requests.Session.request)


# @pytest.fixture(scope="session", autouse=True, name=str(uuid.uuid1()).split('-')[0])
def avoid_timeout():
    """Avoid connection timeout"""

    def patch(f):
        @functools.wraps(f)
        def _handler(*args, **kwargs):
            retries = 12
            polling = 5

            for retry in range(retries):
                try:
                    return f(*args, **kwargs)
                except (
                        requests.exceptions.ConnectTimeout,
                        requests.exceptions.ReadTimeout,
                        requests.exceptions.ConnectionError,
                ):
                    time.sleep(polling)

            return f(*args, **kwargs)

        return _handler

    requests.Session.request = patch(requests.Session.request)


@pytest.fixture(scope="session", autouse=True, name=str(uuid.uuid1()).split("-")[0])
def health_check_server(runtime_profile, config, path_url, logger):
    """
    Health check server
    """
    if not runtime_profile["healthcheck"]:  # Avoid health check server
        logger.debug("Avoid health check server")
        return

    """ Health check server """
    retries = config["retries"]
    polling = config["polling"]

    health_check_server = [
        ("[OAuth2 Raw]", config["url"]["oauth2_raw"], False),
        ("[OAuth2]", config["url"]["oauth2"], True),
        ("[V4 Raw]", config["url"]["v4_raw"], False),
        ("[v4]", config["url"]["v4"], True),
    ]

    status_server = False
    resp = None
    for _name, _url, _must_alive in health_check_server:
        _url = _url + path_url["service_status"]
        logger.debug(f"Checking {_name!r} service status ...")

        for retry in range(retries):
            resp = XRequests.get(url=_url)

            if resp.ok:
                status_server = resp.ok
                break

            time.sleep(polling)

        if not status_server and _must_alive:
            pytest.exit(
                msg=f"{_name} server [{_url!r}] status {resp.status_code} after {mul(retries, polling)}s.",
                returncode=pytest.ExitCode.INTERNAL_ERROR,
            )

        logger.debug(
            f"Checked {_name!r} service status is {'ok' if status_server else 'not ok'}"
        )


# --------- #
# USER DATA #
# --------- #


@pytest.fixture(scope="package")
def user_col(user_test):
    col_item = dict(id=0)

    def _handler(user_sv=None, amount=1, data_del=False, create_params=None, modified_gte=0, **kwargs):
        user_sv = user_sv or user_test
        create_params = create_params or dict(type=0, parent_id=0, is_trashed=0)
        col_data = user_sv.collections.create_data(
            create_params=create_params, amount=amount, data_del=data_del, modified_gte=modified_gte, **kwargs
        )["data"]

        is_exist = any(col_item["id"] == item["id"] for item in col_data)
        if not is_exist:
            col_item.update(col_data[-1])

        return col_item

    return _handler


@pytest.fixture(scope="session")
def create_3rd_party_accounts(
        logger, data, user_test, request):
    def _handler(user_sv=None, amount=1):
        user_sv = user_sv or user_test
        # Third party accounts
        resp_3rd = user_sv.third_party_account.create(amount=amount)

        request.addfinalizer(
            lambda: user_sv.third_party_account.post_delete(
                item_id=resp_3rd.json()["data"][0]["id"], step=CLEAN)
        )

        return resp_3rd

    return _handler


@pytest.fixture(scope="session")
def account_3rd_party(create_3rd_party_accounts):
    return create_3rd_party_accounts()["data"][0]


# --------------- #
# CLIENT BEHAVIOR #
# --------------- #


@pytest.fixture(scope="session")
def get_default_folder(data, data_dav, headers, logger):
    def _handler(user_headers=headers, user_sv=None):
        user_headers = user_headers or headers
        user_sv = user_sv or Services(user_headers)
        resp_setting = user_sv.setting.get(
            dict(fields="default_folder, default_cal"),
            step=PREREQUISITE,
            check_code=200,
        )["data"]

        col_id = resp_setting["default_folder"]
        cal_uri = (
                resp_setting["default_cal"]
                or user_sv.setting.put(
            dict(data=dict(default_folder=col_id)),
            step=PREREQUISITE,
            check_code=200,
        )["data"]["default_cal"]
        )

        global exist_calendar_uri
        exist_calendar_uri.append(cal_uri)

        logger.info(f"- [{user_sv.email}] Default collection: {col_id} - {cal_uri!r}")
        return col_id, cal_uri

    return _handler


@pytest.fixture(scope="session")
def get_init_collections_of_user(logger, data, headers, res_yaml):
    def _handler(user_headers=headers, user_sv=None):
        user_headers = user_headers or headers
        user_sv = user_sv or Services(user_headers)
        query_params = dict(page_size=15, min_id=0)

        resp = user_sv.collections.get(query_params, step=PREREQUISITE)

        default_collections = [
            item
            for item in resp.json()["data"]
            if item["name"]
               in [def_col["name"] for def_col in res_yaml["initial_data"]["collections"]]
        ]

        logger.info(
            f"- [{user_sv.email}] has {len(default_collections)} default collections"
        )

        return default_collections

    return _handler


@pytest.fixture(scope="session")
def get_init_collections(get_init_collections_of_user):
    return get_init_collections_of_user()


@pytest.fixture(scope="session")
def get_cal_uri_by_col_id(
        data, data_dav, res_yaml, headers, logger, get_default_folder, get_omni_calendar_uri
):
    # get_calendar_uri_by_collection_id
    def _handler(collection_id, /, *, user_headers=headers, user_sv: Services = None, **kwargs):
        user_headers = user_headers or headers
        user_sv = user_sv or Services(user_headers)
        is_member = kwargs.get("is_member") if kwargs.get("is_member") is not None else user_sv.is_member
        match collection_id:
            case 0:
                col_id, cal_uri = collection_id, get_omni_calendar_uri(user_headers, user_sv)
            case None:
                col_id, cal_uri = get_default_folder(user_headers, user_sv=user_sv)
            case _:
                if is_member:
                    sv_collections = user_sv.collections_member
                else:
                    sv_collections = user_sv.collections
                resp_data = sv_collections.get(
                    dict(page_size=10, ids=collection_id),
                    step=PREREQUISITE,
                    check_code=200,
                )["data"]
                col_id, cal_uri, col_name = next(
                    (
                        (col["id"], col["calendar_uri"], col["name"])
                        for col in resp_data
                        if col["id"] == collection_id
                    ),
                    (
                        resp_data[0]["id"],
                        resp_data[0]["calendar_uri"],
                        resp_data[0]["name"],
                    ),
                )
                logger.info(
                    f"- [{user_sv.email}] {col_name!r} collection: {col_id} - {cal_uri!r}"
                )
        return col_id, cal_uri

    return _handler


@pytest.fixture(scope="session")
def get_omni_calendar_uri(data, data_dav, res_yaml, headers, logger):
    exist_omni = {}

    def _handler(user_headers=None, user_sv=None):
        user_headers = user_headers or headers
        user_sv = user_sv or Services(user_headers)
        cal_uri = exist_omni.get(user_sv.email, None)

        cal_uri = cal_uri or user_sv.setting.get(
            dict(fields="omni_cal_id"), step=PREREQUISITE, check_code=200
        )["data"]["omni_cal_id"]
        exist_omni[user_sv.email] = cal_uri
        logger.info(f"- [{user_sv.email}] 'Omni' collection: 0 - {cal_uri!r}")
        return cal_uri

    return _handler


@pytest.fixture(scope="session")
def create_objects(
        data,
        data_dav,
        headers,
        request,
        delete_objects,
        logger,
        get_cal_uri_by_col_id,
        fake_user,
        runtime_profile,
):
    """
    Creates objects of a specified type and amount for testing purposes.

    This function supports creating various types of objects, including CalDAV objects (events, tasks)
    and API objects (bookmarks, files, chats). It allows specifying parameters such as the amount of objects
    to create, whether the objects are for a member or not, and additional object-specific parameters.

    Parameters:
    - object_type (str): The type of object to create.
    - calendar_uri (str, optional): The calendar URI for CalDAV objects. If not provided, it will be determined based on the collection ID.
    - amount (int, optional): The number of objects to create. Defaults to 1.
    - user_sv (Services, optional): The service instance to use for API calls. If not provided, a new instance is created.
    - **kwargs: Additional keyword arguments for object creation, such as 'user_headers' for custom headers or 'payload' for custom request payloads.

    Returns:
    - dict: A dictionary containing the created objects, with keys for 'object_type' and 'calendar_uri' among others.
    """

    def _handler(object_type, calendar_uri=None, amount=1, user_sv: Services = None, **kwargs):
        # Determine headers and service instance to use for API calls
        user_headers = kwargs.get("user_headers", None) or headers
        user_sv = user_sv or Services(user_headers)
        # Determine if the object is for a member and get the username
        is_member = kwargs.get("is_member") if kwargs.get("is_member") is not None else user_sv.is_member
        username = kwargs.get(
            "username",
            user_sv.email if not is_member else f"{data.username_share}{data.domain}",
        )
        # Get collection ID and convert object type to its corresponding value
        collection_id = kwargs.get("collection_id", 0)
        object_type = ObjectsModel.convert_to_object_value(object_type)
        # Prepare object UIDs for creation
        object_uid = kwargs.pop("object_uid", None)
        object_uid = object_uid if isinstance(object_uid, list) else [object_uid]
        object_uid = object_uid + [None for _ in range(amount - len(object_uid))]
        # Prepare DAV-specific data
        dav = data_dav(username=username, password=kwargs.get("password", "")) | dict(
            object_uid=object_uid, sabre_object=kwargs.get("sabre_object", None)
        )

        # Handle CalDAV objects creation
        if object_type in ObjectsModel.caldav().list_mix + [ObjectsModel.SCHEDULE_CALL]:
            calendar_uri = (
                    calendar_uri
                    or get_cal_uri_by_col_id(collection_id, user_sv=user_sv, is_member=is_member)[1]
            )

            dav |= dict(calendar_uri=calendar_uri)
            global exist_calendar_uri
            if calendar_uri not in exist_calendar_uri and kwargs.get(
                    "real_objects", True
            ):
                dav_util.create_calendar(
                    **dav,
                    title=kwargs.get("collection_name", None),
                    color=kwargs.get("collection_color", None)
                )
                exist_calendar_uri.append(calendar_uri)

        logger.info(f"+ Create {ObjectsModel.convert_to_object_key(object_type)!r} objects")

        # Inner function to handle API object creation
        def _create_items(_api_func, _payload, _object_type=None):
            _resp_json_data = _api_func(
                _payload,
                step=PREREQUISITE,
                check_code=201,
            )["data"]
            match _object_type:
                case _object_type if _object_type in ObjectsModel.metadata_emails().list_key:
                    return dict(
                        data=[
                            item | dict(object_id=item["id"])
                            for item in _resp_json_data
                        ]
                    )
                case data.object_types.api.CHAT:
                    return dict(
                        data=[
                            item | dict(
                                object_id=item["id"],
                                object_uid=item["message_uid"],
                                object_type=_object_type,
                            )
                            for item in _resp_json_data
                        ]
                    )
                case data.object_types.api.CONFERENCE_HISTORY:
                    return dict(
                        data=_resp_json_data | dict(
                            object_id=_resp_json_data["Meeting"]["MeetingId"],
                            object_uid=_resp_json_data["Meeting"]["MeetingId"],
                            object_type=_object_type,
                        )
                    )
                case _:
                    return dict(
                        data=[
                            item | dict(
                                object_id=item["id"],
                                object_uid=item.get("uid", None),
                                object_type=_object_type,
                            )
                            for item in _resp_json_data
                        ]
                    )

        # Initialize objects data dictionary and payload
        objects_data = dict()
        payload = kwargs.get("payload", None)

        # Match statement to handle different object types creation
        match object_type:
            case _ if object_type in (
                    ObjectsModel.dav().list_mix + [ObjectsModel.SCHEDULE_CALL]
            ):
                # Handle CalDAV objects creation
                contact_avatar = dict(
                    photo=kwargs.get("photo"), photo_type=kwargs.get("photo_type")
                )
                objects_data = dav_util.create_multiple_objects(
                    object_type,
                    amount,
                    title=f"[OBJ] {random_util.random_title()}",
                    **dav,
                    **contact_avatar,
                    real_objects=kwargs.get("real_objects", True),
                )
            case data.object_types.api.BOOKMARK:
                # Handle bookmark objects creation
                dict_collection = (
                    dict(collection_id=collection_id) if is_member else dict()
                )
                objects_data = _create_items(
                    user_sv.urls.post if not is_member else user_sv.url_members.post,
                    payload or dict(
                        data=[
                            user_sv.urls.model.required(
                                title=f"[OBJ] {random_util.random_title()} {i + 1}",
                                url=f"https://www.{random_util.random_fake_username()}.com/{i + 1}",
                            ) | dict_collection
                            for i in range(amount)
                        ]
                    ),
                    object_type,
                )
            case data.object_types.api.FILE:
                objects_data = _create_items(
                    user_sv.clouds.post,
                    payload
                    or dict(
                        data=[
                            user_sv.clouds.model.required(
                                real_filename=f"[OBJ] {random_util.random_title()} {i + 1}",
                            )
                            for i in range(amount)
                        ]
                    ),
                    object_type,
                )
            case data.object_types.api.CONFERENCING:
                objects_data = _create_items(
                    user_sv.conference.post,
                    payload
                    or dict(
                        data=[
                            dict(
                                title=f"[OBJ] {random_util.random_title()} {i + 1}",
                            )
                            for i in range(amount)
                        ]
                    ),
                    object_type,
                )
            case data.object_types.api.CHAT:
                conference = user_sv.conference.create(
                    payload=kwargs.get("payload_conference", None),
                    share_title=f"[OBJ] Chat {random_util.random_title()}",
                )
                objects_data = _create_items(
                    user_sv.conference_chat.post,
                    payload
                    or dict(
                        data=[
                            dict(
                                channel_id=conference["data"][0]["channel_id"],
                                message_uid=str(uuid.uuid1()),
                                message_text=f"[OBJ] {random_util.random_sentence()} {i + 1}",
                                message_type=0,
                            )
                            for i in range(amount)
                        ]
                    ),
                    object_type,
                )
            case data.object_types.api.CONFERENCE_HISTORY:
                objects_data = dict(data=[])
                for _ in range(amount):
                    _object = _create_items(
                        user_sv.meetings.post,
                        payload
                        or dict(
                            data=dict(
                                Organizer=user_sv.email,
                                Attendees=[
                                    user_sv.email,
                                    (
                                        f"{data.username_share}{data.domain}"
                                        if user_sv.email == f"{data.username}{data.domain}"
                                        else f"{data.username}{data.domain}"
                                    )
                                ],
                                ExternalMeetingId=str(uuid.uuid4()),
                            )
                        ),
                        object_type,
                    )
                    objects_data["data"].append(_object["data"])
            case _ if object_type in ObjectsModel.metadata_emails().list_key:
                objects_data = _create_items(
                    user_sv.metadata_emails.post,
                    payload
                    or dict(
                        data=[
                            user_sv.metadata_emails.model.required(object_type=object_type)
                            for _ in range(amount)
                        ]
                    ),
                    object_type,
                )
            case object_type if object_type == ObjectsModel().COLLECTION:
                objects_data = _create_items(
                    user_sv.collections.post,
                    dict(
                        data=[
                            user_sv.collections.model.required(
                                name=f"[OBJ] {random_util.random_title()} {i + 1}",
                            )
                            for i in range(amount)
                        ]
                    ),
                    object_type,
                )
            case object_type if object_type == ObjectsModel().SYSTEM_COLLECTION:
                objects_data = _create_items(
                    user_sv.system_collections.post,
                    dict(
                        data=[
                            user_sv.system_collections.model.required(
                                name=f"[OBJ] {random_util.random_title()} {i + 1}",
                            )
                            for i in range(amount)
                        ]
                    ),
                    object_type,
                )
            case _:
                assert object_type in ObjectsModel.linked_collection_objects(env=runtime_profile["env"]).list_val
            # Finalize object creation and cleanup
        clean_data = kwargs.get("clean_data", runtime_profile["clean_data"])
        not clean_data or request.addfinalizer(
            lambda: delete_objects(object_type, objects_data, **dav)
        )
        # Return the created objects data
        objects_data = dict(
            data=[
                item | dict(object_type=object_type, calendar_uri=calendar_uri)
                for item in objects_data["data"]
            ]
        )
        return objects_data

    return _handler


@pytest.fixture(scope="session")
def create_objects_by_list(create_objects):
    """
    Creates a specified number of objects of various types for testing purposes.

    This function allows for the creation of multiple objects of specified types in bulk. If the desired
    amount of objects exceeds the number of specified object types, it randomly selects additional types
    from a provided list or a default list to meet the requested amount. It leverages the `create_objects`
    fixture to create each object.

    Parameters:
    - object_types (list): A list of object types to create. Each type corresponds to a specific kind of object.
    - amount (int, optional): The total number of objects to create. Defaults to 1.
    - random_list (list, optional): A list of object types to randomly select from if the `amount` exceeds
      the number of `object_types` specified. If not provided, a default list is used.
    - **kwargs: Additional keyword arguments passed to the `create_objects` fixture for object creation.

    Returns:
    - dict: A dictionary containing a list of the created objects under the key 'data'. Each entry in the list
      is a dictionary representing an object, including its type and other relevant data.
    """

    def _handler(object_types: list = None, amount: int = 1, random_list: list = None, **kwargs) -> dict:
        object_types = json_util.convert_data_to_list(object_types) or []
        if amount > len(object_types):
            random_list = random_list or ObjectsModel.kanban_cards().list_val
            object_types += random.choices(
                random_list, k=(amount - len(object_types))
            )

        object_amount_list = [[obj, object_types.count(obj)] for obj in set(object_types)]

        objects_data = dict(data=[])
        for obj, am in object_amount_list:
            objects_data["data"] += create_objects(obj, amount=am, **kwargs)["data"]
        return objects_data

    return _handler


@pytest.fixture(scope="session")
def delete_objects(logger, data, data_dav, headers, delete_trash_objects):
    """
    Handles the deletion of objects based on their type and associated data.

    This function is responsible for deleting objects of a specified type. It supports deletion for both
    CalDAV objects (like events and tasks) and API objects (like bookmarks, files, and chats). The function
    determines the appropriate deletion process based on the object type and executes the deletion accordingly.
    It also supports additional configurations through keyword arguments, such as specifying custom headers
    or indicating whether the object is associated with a member.

    Parameters:
    - object_type (str): The type of object to delete.
    - objects_data (dict | list): Data representing the objects to be deleted. Can be a single dictionary
                                  for one object or a list of dictionaries for multiple objects.
    - user_sv (Services, optional): The service instance to use for API calls. If not provided, a new instance
                                    is created based on provided headers.
    - step (str): The step in the test process this deletion is associated with, typically CLEAN.
    - **kwargs: Additional keyword arguments for deletion, such as 'user_headers' for custom headers,
                'is_member' to indicate if the object is associated with a member, 'calendar_uri' for
                CalDAV objects, and 'collection_id' for objects associated with a specific collection.

    Returns:
    None
    """

    def _handler(object_type, objects_data, user_sv: Services = None, step=CLEAN, **kwargs):
        user_headers = kwargs.get("user_headers", None) or headers
        user_sv = user_sv or Services(user_headers)
        is_member = kwargs.get("is_member") if kwargs.get("is_member") is not None else user_sv.is_member
        username = kwargs.get(
            "username",
            user_sv.email if not is_member else f"{data.username_share}{data.domain}",
        )
        owner_headers = kwargs.get("owner_headers", None) or headers
        owner_sv = kwargs.get("owner_sv", None) or Services(owner_headers)
        object_type = ObjectsModel.convert_to_object_value(object_type)
        calendar_uri = kwargs.get("calendar_uri", "")
        collection_id = kwargs.get("collection_id", None)

        objects_data = (
            objects_data.get("data", [objects_data])
            if not isinstance(objects_data, list)
            else objects_data
        )
        dav = data_dav(username=username, password=kwargs.get("password", "")) | dict(
            calendar_uri=calendar_uri
        )

        if (not kwargs.get("not_trash", False)) and (
                object_type in ObjectsModel.trashes().list_val
        ):
            logger.info(f"- Trash and delete trash object {object_type!r} items")
            delete_trash_objects(
                object_type,
                objects_data,
                user_sv=user_sv,
                owner_sv=owner_sv,
                is_member=is_member,
                step=step,
            )

        logger.info(f"- Delete {ObjectsModel.convert_to_object_key(object_type)!r} objects")

        def _delete_items(_api_url, _user_headers=None):
            XRequests.post(
                url=_api_url,
                headers=_user_headers or user_sv.headers,
                json=dict(
                    data=[
                        dict(
                            id=item.get("id", None),
                            **(
                                dict(
                                    collection_id=collection_id
                                                  or item["linked_collection"]["collection_id"]
                                )
                                if _api_url == data.url.url_members_delete
                                else dict()
                            ),
                        )
                        for item in objects_data
                    ]
                ),
                step=step,
                check_code=200,
            )

        match object_type:
            case _ if object_type in (
                    ObjectsModel.dav().list_mix + [ObjectsModel.SCHEDULE_CALL]
            ):
                dav_util.delete_multiple_objects(objects_data, **dav)
            case data.object_types.api.BOOKMARK:
                # _delete_items(data.url.urls_delete if not is_member else data.url.url_members_delete)
                _delete_items(data.url.urls_delete, owner_sv.headers)
            case data.object_types.api.FILE:
                _delete_items(data.url.clouds_delete)
            case data.object_types.api.CONFERENCING:
                _delete_items(data.url.conference_delete)
            case data.object_types.api.CHAT:
                _delete_items(data.url.conference_chat_delete)
            case data.object_types.api.CONFERENCE_HISTORY:
                meeting_ids = [item["object_id"] for item in objects_data]
                for _id in meeting_ids:
                    user_sv.meetings.delete(item_id=_id, step=CLEAN)
            case (
            data.object_types.api.EMAIL
            | data.object_types.api.GMAIL
            | data.object_types.api.EMAIL365
            ):
                _delete_items(data.url.metadata_emails_delete)
            case object_type if object_type == ObjectsModel().COLLECTION:
                _delete_items(data.url.collections_delete)
            case object_type if object_type == ObjectsModel().SYSTEM_COLLECTION:
                _delete_items(data.url.system_collections_delete)
            case _:
                assert object_type in ObjectsModel.linked_collection_objects().list_val

    return _handler


@pytest.fixture(scope="session")
def random_objects_data(data):
    def _handler(object_type=None, object_uid=None, **kwargs):
        return ObjectsModel.random_objects_data(
            object_type=object_type, object_uid=object_uid, **kwargs
        )

    return _handler


@pytest.fixture(scope="session")
def create_linked_collection(logger, data, headers, random_objects_data):
    def _handler(object_type, collection_id=None, amount=1, user_sv: Services = None, **kwargs):
        if collection_id == 0:
            return dict(data=[dict(collection_id=0)])
        user_headers = kwargs.get("user_headers", None) or headers
        user_sv = user_sv or Services(user_headers)
        is_member = kwargs.get("is_member") if kwargs.get("is_member") is not None else user_sv.is_member
        if not is_member:
            user_linked = user_sv.linked_collection_objects
        else:
            user_linked = user_sv.linked_collection_object_members

        logger.info(f"- Link object {object_type!r} with collection '{collection_id}'")
        return user_linked.post(
            payload=dict(
                data=[
                    dict(
                        collection_id=collection_id,
                        account_id=kwargs.get("account_id", 0),
                    )
                    | random_objects_data(
                        object_type=object_type,
                        object_uid=kwargs.get("object_uid", None),
                        object_href=kwargs.get("object_href", None),
                    )
                    for _ in range(amount)
                ]
            ),
            step=PREREQUISITE,
        )

    return _handler


@pytest.fixture(scope="session")
def create_objects_linked_collection(
        logger,
        data,
        headers,
        create_objects_by_list,
        get_default_folder,
        get_cal_uri_by_col_id,
        runtime_profile,
):
    def _handler(object_type=None, collection_id=None, amount=1, user_sv: Services = None, **kwargs):
        user_headers = kwargs.pop("user_headers", None) or headers
        user_sv = user_sv or Services(user_headers)
        is_member = kwargs.get("is_member") if kwargs.get("is_member") is not None else user_sv.is_member
        kwargs_calendar_uri = kwargs.pop("calendar_uri", None)
        collection = (
            (collection_id, kwargs_calendar_uri)
            if collection_id is not None
            else get_default_folder(user_headers)
        )
        collection_id = collection[0]
        calendar_uri = collection[1]

        random_list = kwargs.pop("random_list", None) or [object_type]

        objects_data = create_objects_by_list(
            object_type,
            collection_id=collection_id,
            calendar_uri=calendar_uri,
            user_sv=user_sv,
            amount=amount,
            random_list=random_list,
            **kwargs,
        )

        user_linked = (
            user_sv.linked_collection_objects
            if not is_member
            else user_sv.linked_collection_object_members
        )

        if collection_id == 0:
            for i in range(len(objects_data["data"])):
                objects_data["data"][i] |= dict(linked_collection=dict(collection_id=0))
            return objects_data

        object_name = objects_data["data"][0]["object_type"] if len(objects_data["data"]) == 1 else "multiple"
        logger.info(f"- Link {object_name} object with collection '{collection_id}'")

        resp_linked = user_linked.post(
            payload=dict(
                data=[
                    dict(
                        collection_id=collection_id,
                        object_type=item["object_type"],
                        object_uid=item["object_uid"],
                        object_href=item.get("object_href", ""),
                        account_id=kwargs.get("account_id", 0),
                    )
                    for item in objects_data["data"]
                ]
            ),
            step=PREREQUISITE,
        )

        for i in range(len(objects_data["data"])):
            objects_data["data"][i] |= dict(linked_collection=resp_linked["data"][i])

        return objects_data

    return _handler


@pytest.fixture(scope="session")
def get_default_kanban(logger, data, headers):
    def _handler(object_type, collection_id=None, user_headers=headers):
        kanban_name = "Recently Added"
        match object_type:
            case data.object_types.dav.NOTE:
                kanban_name = "Notes"
            case data.object_types.dav.TODO:
                kanban_name = "ToDo's"
            case data.object_types.dav.EVENT:
                kanban_name = "Events"
            case data.object_types.dav.CONTACT:
                kanban_name = "Contacts"
            case data.object_types.api.BOOKMARK:
                kanban_name = "Websites"
            case data.object_types.api.FILE:
                kanban_name = "Files"
            case data.object_types.api.EMAIL:
                kanban_name = "Email"
            case data.object_types.api.GMAIL:
                kanban_name = "Email"

        resp_kanban_data = Services(user_headers).kanbans.get(
            payload=dict(page_size=250, min_id=0, collection_id=collection_id),
            step=PREREQUISITE,
        )["data"]

        system_kanban = [
            item
            for item in resp_kanban_data
            if item["collection_id"] == collection_id and item["kanban_type"] == 1
        ]

        kanban_id = [
            item["id"] for item in system_kanban if item["name"] == kanban_name
        ][0]
        logger.info(f"- Default kanban: {kanban_id} - {kanban_name!r}")
        return kanban_id

    return _handler


@pytest.fixture(scope="session")
def create_objects_kanban_card(
        logger,
        data,
        headers,
        create_objects_linked_collection,
        get_default_kanban,
):
    def _handler(
            object_type,
            collection_id=None,
            kanban_id=None,
            amount=1,
            user_sv: Services = None,
            **kwargs,
    ):
        user_headers = kwargs.pop("user_headers", None) or headers
        user_sv = user_sv or Services(user_headers)
        is_member = kwargs.get("is_member") if kwargs.get("is_member") is not None else user_sv.is_member

        objects_data = create_objects_linked_collection(
            object_type,
            collection_id=collection_id,
            user_sv=user_sv,
            amount=amount,
            **kwargs,
        )

        collection_id = objects_data["data"][0]["linked_collection"]["collection_id"]

        if collection_id == 0:
            return objects_data

        if not kanban_id:
            kanban_data = user_sv.kanbans.create(
                collection_id=collection_id, is_member=is_member
            )["data"]
            kanban_name = kanban_data[0]["name"]
            kanban_id = kanban_data[0]["id"]
            logger.info(f"- Kanban: {kanban_id} - {kanban_name!r}")

        object_name = objects_data["data"][0]["object_type"] if len(objects_data["data"]) == 1 else "multiple"
        logger.info(
            f"- Create {object_name} kanban card in kanban '{kanban_id}'"
        )
        resp_card = user_sv.kanban_cards.post(
            payload=dict(
                data=[
                    dict(
                        kanban_id=kanban_id,
                        object_type=item["object_type"],
                        object_uid=item["object_uid"],
                        object_href=item.get("object_href", ""),
                        account_id=kwargs.get("account_id", 0),
                    )
                    for item in objects_data["data"]
                ]
            ),
            step=PREREQUISITE,
        )

        for i in range(len(objects_data["data"])):
            objects_data["data"][i] |= dict(kanban_card=resp_card["data"][i])

        return objects_data

    return _handler


@pytest.fixture(scope="session")
def trash_objects(logger, data, headers):
    """post_trashes"""

    def _handler(
            object_type,
            objects_data,
            /,
            user_headers=None,
            user_sv=None,
            step=CLEAN,
            **kwargs,
    ):
        objects_data = (
            objects_data.get("data", [objects_data])
            if not isinstance(objects_data, list)
            else objects_data
        )
        user_headers = user_headers or headers
        user_sv = user_sv or Services(user_headers)
        is_member = kwargs.get("is_member") if kwargs.get("is_member") is not None else user_sv.is_member
        user_trash = user_sv.trashes
        if is_member:
            user_trash = user_sv.trash_members
            username = kwargs.get("username", f"{data.username_share}{data.domain}")
            calendar_uri = kwargs.get("calendar_uri", "")
            for item in objects_data:
                item["object_href"] = (
                    ObjectsModel.object_href_string(
                        object_type,
                        email=username,
                        calendar_uri=calendar_uri,
                        object_uid=item.get("object_uid", ""),
                    )
                    if item.get("object_href", "")
                    else None
                )

        return user_trash.post(
            payload=dict(
                data=[
                    dict(
                        object_type=object_type,
                        object_id=item.get("object_id", None) or item.get("id", None),
                        **(
                            dict(object_uid=item["object_uid"])
                            if item.get("object_uid", "")
                            else dict()
                        ),
                        object_href=item.get("object_href", ""),
                    )
                    for item in objects_data
                ]
            ),
            step=step,
        )

    return _handler


@pytest.fixture(scope="session")
def recover_objects(logger, data, headers):
    """post_trashes_recover"""

    def _handler(payload=None, /, user_headers=headers, user_sv=None, step=CLEAN, item_id=None):
        user_headers = user_headers or headers
        user_services = user_sv or Services(user_headers)
        return user_services.trashes.post_recover(
            payload=payload, item_id=item_id, step=step
        )

    return _handler


@pytest.fixture(scope="session")
def delete_trash_objects(logger, data, headers, trash_objects):
    """post_delete_trashes"""

    def _handler(
            object_type,
            objects_data,
            trash_data=None,
            user_headers=headers,
            user_sv=None,
            owner_headers=headers,
            owner_sv=None,
            step=CLEAN,
            **kwargs
    ):
        objects_data = (
            objects_data.get("data", [objects_data])
            if not isinstance(objects_data, list)
            else objects_data
        )
        user_headers = user_headers or headers
        user_sv = user_sv or Services(user_headers)
        is_member = kwargs.get("is_member") if kwargs.get("is_member") is not None else user_sv.is_member
        trash_data = (
                trash_data
                or trash_objects(
            object_type,
            objects_data,
            user_sv=user_sv,
            is_member=is_member,
            step=step,
        )["data"]
        )

        owner_headers = owner_headers or headers
        owner_services = owner_sv or Services(owner_headers)
        return owner_services.trashes.post_delete(
            payload=dict(data=[dict(id=item["id"]) for item in trash_data]), step=step
        )

    return _handler


@pytest.fixture(scope="session")
def add_objects_to_collections(headers):
    def _handler(objects_data, new_collections, user_sv: Services = None, **kwargs):
        """
        * Add objects logic:
        1. Create links with new collections
        Note: Do not remove old links
        """
        user_headers = kwargs.get("user_headers", None) or headers
        user_sv = user_sv or Services(user_headers)
        is_member = kwargs.get("is_member") if kwargs.get("is_member") is not None else user_sv.is_member
        objects_data = (
            objects_data.get("data", [objects_data])
            if not isinstance(objects_data, list)
            else objects_data
        )

        user_linked = (
            user_sv.linked_collection_objects
            if not is_member
            else user_sv.linked_collection_object_members
        )

        payload_add = dict(
            data=[
                user_linked.model.required(
                    collection_id=col_id,
                    object_type=obj["object_type"],
                    object_uid=obj["object_uid"],
                    object_href=obj.get("object_href", ""),
                    account_id=kwargs.get("account_id", 0),
                )
                for obj in objects_data
                for col_id in new_collections
            ]
        )
        resp_add = user_linked(payload_add, step=PREREQUISITE)

        return resp_add

    return _handler


@pytest.fixture(scope="session")
def move_object_to_collection(
        logger,
        data,
        headers,
        create_objects,
        delete_objects,
        create_linked_collection,
        get_cal_uri_by_col_id,
):
    def _handler(
            object_type,
            old_objects_data,
            new_collection_id,
            new_object_data=None,
            put_activities=False,
            collection_activity_id=None,
            **kwargs,
    ):
        """
        * This function only support move 1 object at a time, if you want to move more please do loop in the test case
        * Move CalDAV objects logic:
        1. Delete the objects if object is CalDAV object
        2. Delete links of old collections
        3. Create new objects with same data if object is CalDAV object
        4. Create link with new collection
        5. If move objects in shared collection:
            Call API [PUT /collection-activities]
                - Only Owner can move object to other collection
                - Need to input 'collection_activity_id' param
            -> The server will generate records for API [GET /collection-notifications]
        """
        user_headers = kwargs.get("user_headers", None) or headers
        user_services = kwargs.get("user_sv", None) or Services(user_headers)
        username = kwargs.get("username", user_services.email)

        old_objects_data = (
            old_objects_data.get("data", [old_objects_data])
            if not isinstance(old_objects_data, list)
            else old_objects_data
        )

        old_object_uid = old_objects_data[0]["object_uid"]

        logger.info(f"- Moving {object_type!r} object has uid {old_object_uid!r}")
        # 1. Delete the objects
        if object_type in ObjectsModel.caldav().list_val:
            delete_objects(
                object_type,
                old_objects_data[0],
                user_headers=user_headers,
                username=username,
                calendar_uri=old_objects_data[0]["calendar_uri"],
                not_trash=True,
            )
        else:
            old_objects_data[0].pop("collection_id", None)
            old_objects_data[0].pop("linked_collection", None)
            new_object_data = old_objects_data

        user_linked = user_services.linked_collection_objects

        # 2. Delete links of old collections
        #    - Get all links of objects
        old_links = user_linked.get(
            payload=dict(
                page_size=50,
                object_type=object_type,
                object_uid=old_object_uid,
                modified_lt=datetime_util.timestamp(3),
            ),
            step=PREREQUISITE,
        )["data"]
        #    - Delete old links
        old_links_item = [
            item["id"] for item in old_links if item["object_uid"] == old_object_uid
        ]
        (
            user_linked.post_delete(item_id=old_links_item, step=PREREQUISITE)
            if old_links_item
            else None
        )

        # 3. Create new objects with same data
        if not new_object_data:
            new_calendar_uri = (
                    kwargs.get("new_calendar_uri", None)
                    or get_cal_uri_by_col_id(new_collection_id, user_headers=user_headers)[
                        1
                    ]
            )
            new_object_uid = str(uuid.uuid4())
            new_object_data = create_objects(
                object_type,
                collection_id=new_collection_id,
                calendar_uri=new_calendar_uri,
                user_headers=user_headers,
                username=username,
                object_uid=new_object_uid,
                sabre_object=old_objects_data[0]
                .get("sabre_object", None)
                .replace(old_object_uid, new_object_uid),
            )["data"]

        # 4. Create link with new collection
        linked_collection = (
            new_object_data[0].pop("linked_collection", None)
            if new_object_data[0].get("linked_collection")
            else create_linked_collection(
                collection_id=new_collection_id,
                user_headers=user_headers,
                **new_object_data[0],
            )["data"][0]
        )

        # 5. If move objects in shared collection: Call API [PUT /collection-activities]
        resp_move = None
        if put_activities:
            payload_move = dict(
                data=[
                    user_services.collection_activities.required(
                        collection_activity_id=collection_activity_id,
                        collection_id=new_collection_id,
                        object_uid=new_object_data[0]["object_uid"],
                        action_time=round(time.time(), ndigits=3)
                    )
                ]
            )

            not kwargs.get("content") or payload_move["data"][0].update(
                {"content": kwargs.get("content")}
            )

            resp_move = user_services.collection_activities.put(
                payload_move, step=PREREQUISITE
            )

        logger.info(f"- Moved {object_type!r} object to new collection")
        logger.info(f"  . Collection id: {new_collection_id}")
        logger.info(f"  . Calendar uri : {new_object_data[0]['calendar_uri']}")
        logger.info(f"  . Object uid : {new_object_data[0]['object_uid']}")

        return dict(
            data=[
                dict(
                    **new_object_data[0],
                    linked_collection=linked_collection,
                )
                | dict(moved_collection=resp_move)
            ]
        )

    return _handler


@pytest.fixture(scope="session")
def get_paging_modified_gte(data, logger, headers):
    def _handler(
            endpoint=data.endpoints.v4.collections,
            query_params=None,
            current_modified=None,
            last_modified=None,
            paging_step=0.0001,
            user_headers=headers,
            step=TEST,
            check_code=200,
            api_sv=None,
            user_sv=None,
            **kwargs,
    ):
        user_sv = user_sv or Services(user_headers)  # Don't remove, use for eval
        api_sv = api_sv or eval(f"user_sv.{endpoint}")
        sub_api = kwargs.get("sub_api", None)
        api_func = eval(f"api_sv.get_{sub_api}") if sub_api else api_sv.get
        paging_param = "modified_gte"
        paging_field = "updated_date"
        _query_params = {
                            "page_size": 1100,
                            paging_param: current_modified,
                        } | (query_params or dict())
        current_modified = _query_params.get(paging_param) or datetime_util.timestamp(3)
        last_modified = (
                last_modified
                or user_sv.api_last_modified.get(
            dict(api_name=api_sv.endpoint().last_modified), step=PREREQUISITE
        )["data"][0]["updated_date"]
        )
        _full_data = []
        _full_data_del = []
        _username = user_sv.username if not api_sv else Services(api_sv.headers).username
        logger.info(f"- [{_username}] Get {api_sv.model.api_name}")
        count = 0
        while current_modified < last_modified:
            count -= -1
            resp_get = api_func(
                _query_params,
                step=step,
                check_code=check_code,
            )
            resp_data = resp_get.json().get("data", resp_get.json())
            resp_data = [[resp_data], resp_data][isinstance(resp_data, list)]
            resp_data_del = resp_get.json().get("data_del", [])
            resp_data_del = [[resp_data_del], resp_data_del][
                isinstance(resp_data_del, list)
            ]

            if paging_field not in (
                    (str(resp_data) and str(resp_data_del))
                    if _query_params.get("has_del")
                    else str(resp_data)
            ):
                _full_data.extend(resp_data)
                _full_data_del.extend(resp_data_del)
                break

            data_sorted = (
                sorted(resp_data, key=lambda k: k[paging_field])
                if not _query_params.get("has_del")
                else sorted(resp_data_del, key=lambda k: k[paging_field])
            )
            _full_data.extend(resp_data)
            _full_data_del.extend(resp_data_del)

            if len(data_sorted) < _query_params["page_size"]:
                break

            _query_params[paging_param] = (
                                              data_sorted[-1][paging_field]
                                              if paging_param != "page_no"
                                              else _query_params[paging_param]
                                          ) + paging_step
            current_modified = data_sorted[-1][paging_field]
        logger.info(f"- data: {len(_full_data)} items | data_del: {len(_full_data_del)} items [{count} pages]")

        return dict(data=_full_data, data_del=_full_data_del)

    return _handler


# ------------- #
# EMAIL ACTIONS #
# ------------- #


@pytest.fixture(scope="session")
def mail_server(data):
    return dict(
        imap_server=(
            data.imap_host,
            data.imap_port,
        ),
        smtp_server=(
            data.smtp_host,
            data.smtp_port,
        ),
    )


@pytest.fixture(scope="function")
def send_email(logger, data, user_send_mail):
    def _handler(smtp_sv, *, subject, content, receiver_email=""):
        _, user_email = user_send_mail["receiver"]
        email_info = EmailInfo(
            smtp_sv.email,
            receiver_email or user_email,
            subject=subject,
            content=content,
        )
        email_data = smtp_sv.send(email_info)
        return email_data

    return _handler


@pytest.fixture(scope="function")
def get_email_list(logger, data):
    def _handler(imap_sv, mail_box, amount=1, last_email=None, contains=True, **kwargs):
        email_list = None

        last_email = [last_email] if not isinstance(last_email, list) else last_email
        last_email_list = sorted(last_email, reverse=True)

        retries = kwargs.get("retries", data.retries)
        sleep = kwargs.get("sleep", 3)
        imap_sv.mailbox = mail_box

        compare = response_util.check_data_greater_or_equals
        cond_2 = False

        logger.info(f"- Opening mailbox {mail_box!r} ...")
        # Verify email in mailbox
        for i in range(retries):
            datetime_util.wait_for_worker(
                sleep, i + 1, retries, "for sending email process"
            )  # Wait until email is sent
            email_list = imap_sv.get_mail_list()[-amount:]
            subject_list = sorted(
                [item["subject"] for item in email_list], reverse=True
            )
            if contains:
                cond_1 = len(email_list) >= amount
                cond_2 = (
                    all([(email in subject_list) for email in last_email_list])
                    if last_email[0]
                    else True
                )
            else:
                compare = response_util.check_data_less_or_equals
                cond_1 = len(email_list) <= amount
                cond_2 = (
                    all([(email not in subject_list) for email in last_email_list])
                    if last_email[0]
                    else True
                )
            if all((cond_1, cond_2)):
                break

        compare(len(email_list), amount)
        response_util.check_data_equals(cond_2, True)

        return email_list

    return _handler


@pytest.fixture(scope="function")
def trash_email(data):
    def _handler(imap_sv, subjects, *, from_folder=MailBoxes.INBOX):
        if not isinstance(subjects, list):
            subjects = [subjects]
        mail_list = list()
        imap_sv.mailbox = from_folder
        for subject in subjects:
            mail_info = imap_sv.move_email_to_folder(MailBoxes.TRASH, subject=subject)
            mail_list.extend(mail_info)
        return mail_list

    return _handler


@pytest.fixture(scope="function")
def delete_email(data):
    def _handler(imap_sv, subjects):
        if not isinstance(subjects, list):
            subjects = [subjects]
        for subject in subjects:
            imap_sv.delete_email_by_subjects(subjects=subject)

    return _handler


@pytest.fixture(scope="function")
def clear_email(data):
    def _handler(imap_sv, mail_box_list):
        if not isinstance(mail_box_list, list):
            mail_box_list = [mail_box_list]
        for mail_box in mail_box_list:
            imap_sv.mailbox = mail_box
            imap_sv.delete_emails_in_mailbox()

    return _handler


@pytest.fixture(scope="function")
def delete_mailbox(data):
    def _handler(imap_sv, mail_box):
        imap_sv.mailbox = mail_box
        imap_sv.delete_mailbox()

    return _handler


# ---------- #
# CLEAN DATA #
# ---------- #


@pytest.fixture(scope="session")
def get_all_data_api(data, logger, headers):
    def _handler(
            query_params=None,
            endpoint=data.endpoints.v4.collections,
            user_headers=headers,
            paging_param=None,
            paging_field=None,
            paging_step=None,
            step=CLEAN,
            check_code=None,
            api_sv=None,
            user_sv=None,
            **kwargs,
    ):
        user_sv = user_sv or Services(user_headers)  # Don't remove, use for eval
        api_sv = api_sv or eval(f"user_sv.{endpoint}")
        sub_api = kwargs.get("sub_api", None)
        api_func = eval(f"api_sv.get_{sub_api}") if sub_api else api_sv.get
        paging_param = paging_param or "modified_gte"
        match paging_param:
            case "min_id":
                paging_field = paging_field or "id"
                paging_step = paging_step or 0
            case "page_no":
                paging_step = paging_step or 1
            case _:
                paging_field = paging_field or "updated_date"
                paging_step = paging_step or 0.0001
        _query_params = {
                            "page_size": 1100,
                            f"{paging_param}": paging_step,
                        } | (query_params or dict())
        _full_data = []
        _full_data_del = []
        _username = user_sv.username if not api_sv else Services(api_sv.headers).username
        logger.info(f"- [{_username}] Get {api_sv.model.api_name}")
        count = 0
        while len(_full_data) < 1000000:
            count -= -1
            resp_get = api_func(
                _query_params,
                step=step,
                check_code=check_code,
            )
            resp_data = resp_get.json().get("data", resp_get.json())
            resp_data = [[resp_data], resp_data][isinstance(resp_data, list)]
            resp_data_del = resp_get.json().get("data_del", [])
            resp_data_del = [[resp_data_del], resp_data_del][
                isinstance(resp_data_del, list)
            ]

            if paging_field not in (
                    (str(resp_data) and str(resp_data_del))
                    if _query_params.get("has_del")
                    else str(resp_data)
            ):
                _full_data.extend(resp_data)
                _full_data_del.extend(resp_data_del)
                break

            data_sorted = (
                sorted(resp_data, key=lambda k: k[paging_field])
                if not _query_params.get("has_del")
                else sorted(resp_data_del, key=lambda k: k[paging_field])
            )
            _full_data.extend(resp_data)
            _full_data_del.extend(resp_data_del)

            if len(data_sorted) < _query_params["page_size"]:
                break

            _query_params[paging_param] = (
                                              data_sorted[-1][paging_field]
                                              if paging_param != "page_no"
                                              else _query_params[paging_param]
                                          ) + paging_step
        logger.info(f"- data: {len(_full_data)} items | data_del: {len(_full_data_del)} items [{count} pages]")

        return dict(data=_full_data, data_del=_full_data_del)

    return _handler


@pytest.fixture(scope="session")
def clean_data_api(data, logger, runtime_profile, headers, res_yaml, get_all_data_api):
    def _handler(endpoint=data.endpoints.v4.collections, user_headers=headers):
        """
        Clean data:
        All data of api based on endpoints passed in
        """
        api_url_v41 = [
            data.url.manual_rules,
            data.url.suggested_collections,
            data.url.collection_histories,
            data.url.collection_comments,
            data.url.url_members,
            data.url.linked_collection_object_members,
        ]

        api_url = data.url[endpoint]
        if "40" in runtime_profile["env"] and api_url in api_url_v41:
            logger.info(f"Delete 0 items of API {api_url!r}")
            return False
        page_size = 1100
        query_params = dict(
            page_size=page_size,
            modified_gte=0,
            fields="id,name,kanban_type,url,updated_date",
        )
        full_data = get_all_data_api(query_params, endpoint, user_headers)["data"]

        match api_url:
            case data.url.collections:
                id_list = [
                    item["id"]
                    for item in full_data
                    if item["name"]
                       not in [
                           init["name"] for init in res_yaml["initial_data"]["collections"]
                       ]
                ]
            case data.url.kanbans:
                id_list = [item["id"] for item in full_data if item["kanban_type"] != 1]
            case data.url.urls:
                id_list = [
                    item["id"]
                    for item in full_data
                    if item["url"]
                       not in [
                           init["url"]
                           for init in res_yaml["initial_data"]["urls_bookmark"]
                       ]
                ]
            case data.url.system_collections:
                id_list = [
                    item["id"]
                    for item in full_data
                    if item["name"]
                       not in [
                           init["name"]
                           for init in res_yaml["initial_data"]["system_collections"]
                       ]
                ]
            case _:
                id_list = [item["id"] for item in full_data]

        delete_items = len(id_list)

        logger.info(f"- Delete {delete_items} items of API {endpoint!r}")
        # Split the list up to 50 items in each part
        chunk_size = 50
        id_list_chunked = (
            id_list[i: i + chunk_size] for i in range(0, delete_items, chunk_size)
        )

        # Clean all collected data
        for ids in id_list_chunked:
            payload = dict(data=[dict(id=item_id) for item_id in ids])
            XRequests.post(
                url=(
                    (api_url + "/delete")
                    if endpoint != "todos_order"
                    else data.url.todos_delete_order
                ),
                headers=user_headers,
                json=payload,
                step=CLEAN,
                check_code=200,
            )

        return True

    return _handler


@pytest.fixture(scope="session")
def clean_data_api_single_object(
        data, logger, runtime_profile, headers, res_yaml, get_all_data_api
):
    def _handler(
            endpoint=data.endpoints.v4.device_token,
            param="device_token",
            user_headers=headers,
    ):
        """
        Clean data:
        All data of api based on endpoints passed in
        """
        api_url = data.url[endpoint]
        page_size = 1100
        query_params = dict(
            page_size=page_size, modified_gte=0, fields=f"{param},updated_date"
        )
        full_data = get_all_data_api(query_params, endpoint, user_headers)["data"]

        device_token_list = [item["device_token"] for item in full_data]
        delete_items = len(device_token_list)
        logger.info(f"- Delete {delete_items} items of API {endpoint!r}")
        # Clean all collected data
        for device_token in device_token_list:
            payload = dict(
                data={
                    f"{param}": device_token,
                }
            )
            XRequests.post(
                url=(api_url + "/delete"),
                headers=user_headers,
                json=payload,
                step=CLEAN,
                check_code=200,
            )

        return True

    return _handler


@pytest.fixture(scope="session")
def clean_data_api_admin(data, headers_po):
    def _handler(endpoints, keyword=None):
        """
        Clean data:
        All data of api admin based on endpoints passed in
        """
        keyword_obj = dict(keyword=keyword) if keyword else dict()

        api_url = data.url_admin[endpoints]

        def _get_all_item(page=1, max_rows=200):
            return XRequests.get(
                url=api_url,
                headers=headers_po,
                params=dict(page=page, max_rows=max_rows) | keyword_obj,
                check_code=200,
            )

        def _delete_item(item_id):
            return XRequests.delete(
                url=f"{api_url}/{item_id}", headers=headers_po, check_code=204
            )

        all_items = _get_all_item().json().get("data", [])
        if all_items:
            id_list = [item["id"] for item in all_items]
            for _item_id in id_list:
                _delete_item(_item_id)

        return True

    return _handler


@pytest.fixture(scope="session")
def clean_data_caldav_objects(data, data_dav, logger, headers, res_yaml):
    def _handler(user_headers=headers, user_email=data.user):
        """
        Clean data:
        All caldav objects of a user
        """
        dav = data_dav(username=user_email)
        resp_setting = XRequests.get(
            url=data.url.global_setting,
            headers=user_headers,
            params=dict(fields="omni_cal_id"),
            step=PREREQUISITE,
            check_code=200,
        )

        query_params = dict(page_size=15, min_id=0)
        resp = XRequests.get(
            url=data.url.collections,
            headers=user_headers,
            params=query_params,
            step=PREREQUISITE,
            check_code=200,
        )
        default_collections = [
            item["calendar_uri"]
            for item in resp.json()["data"]
            if item["name"]
               in [def_col["name"] for def_col in res_yaml["initial_data"]["collections"]]
        ]

        logger.info(
            f"User {user_email!r} has {len(default_collections)} default collections"
        )

        calendar_list = [
                            resp_setting.json()["data"]["omni_cal_id"]
                        ] + default_collections
        obj_list = []
        for calendar_uri in calendar_list:
            resp_report = dav_util.report_all_calendar_objects(calendar_uri, **dav)
            obj_list += string_util.get_content_from_xml(
                resp_report.content, "{DAV:}href"
            )

        logger.info(f"Delete {len(obj_list)} CalDav objects")
        # Clean all collected data
        for obj in obj_list:
            dav_util.delete_calendar_object(**dav, object_href=obj)

        return True

    return _handler


@pytest.fixture(scope="session")
def clean_data_carddav_objects(data, data_dav, logger):
    def _handler(user_email=data.user):
        """
        Clean data:
        All carddav objects of a user
        """
        dav = data_dav(username=user_email)
        resp_report = dav_util.report_all_contact_objects(**dav)
        obj_list = string_util.get_content_from_xml(resp_report.content, "{DAV:}href")

        obj_list = [item for item in obj_list if ".vcf" in item]

        logger.info(f"Delete {len(obj_list)} CardDav objects")
        # Clean all collected data
        for obj in obj_list:
            dav_util.delete_calendar_object(**dav, object_href=obj)

        return True

    return _handler


@pytest.fixture(scope="session")
def get_list_all_users(logger, data, headers_po):
    def _handler(prefixes: list = None, group_ids="", is_internals=None):

        max_rows = 200
        prefixes = prefixes or [
            data.admin_signup_prefix,
            data.signup_prefix,
            "763e90auto",
            "floauto."
        ]
        prefixes = prefixes if isinstance(prefixes, list) else [prefixes]
        is_internals = is_internals if is_internals is not None else [0, 1]
        is_internals = is_internals if isinstance(is_internals, list) else [is_internals]

        email_data = []
        js_exp = "$.data[*].email"

        for prefix in prefixes:
            email_list = []
            query_params = dict(
                max_rows=max_rows,
                page=1,
                keyword=prefix,
                is_disabled=0,
                group_ids=group_ids,
            )
            for is_internal in is_internals:

                logger.info(f"Getting users with is_internal: {is_internal!r} ...")
                int_query_params = query_params | dict(is_internal=is_internal)
                resp = AdminServices().users.get(
                    int_query_params, step=PREREQUISITE, check_code=0
                )
                # collect user
                email_list.extend(JsonPath(resp.json(), js_exp).load())

                total_user = int(resp.headers["x-total-count"])
                number_of_pages = math.ceil(total_user / max_rows)

                # collect user in page 2 if anys
                for i in range(1, number_of_pages):
                    resp = AdminServices().users.get(
                        int_query_params | dict(page=i + 1), step=PREREQUISITE
                    )
                    email_list.extend(JsonPath(resp.json(), js_exp).load())

            # Emails
            email_data += [
                email
                for email in email_list
                if email.startswith(
                    tuple(
                        [prefix]
                        + [
                            data.internal_user[group]["prefix"]
                            for group in data.internal_user
                        ]
                    )
                )
            ]

        return email_data

    return _handler


@pytest.fixture(scope="session")
def clean_data_users(logger, data, headers_po, get_list_all_users):
    def _handler(prefixes: list = None, group_ids="", is_internals=None):
        """
        Clean data:
        All created users of auto team
        """
        email_data = get_list_all_users(prefixes, group_ids, is_internals=is_internals)

        # Delete emails
        logger.info(f"Deleting total {len(email_data)} users")
        logger.info(str(email_data))
        deleted_groups = math.ceil(len(email_data) / 50)
        for _ in trange(deleted_groups):
            deleted_emails = email_data[:50]
            resp_delete = XRequests.delete(
                url=data.url_admin.users,
                headers=headers_po,
                json=dict(emails=deleted_emails),
                step=CLEAN,
                check_code=200,
                schema="",
            )
            logger.info(f"Deleted {len(resp_delete.json()['data']['items'])} users")
            deleted_emails.clear()
            del email_data[:50]

        return True

    return _handler


@pytest.fixture(scope="session")
def clean_users(data, logger, access_token):
    def _handler():
        deleting_users = ProjectData.pre_data.signed_up_users
        number_of_emails = len(deleting_users)
        if number_of_emails == 0:
            return

        headers_po, _ = access_token(user=data.user_po)
        logger.info(f"Deleting {number_of_emails} new users after testing")
        retries = 3
        sleep = 5
        chunk_size = 50

        for i in range(retries):
            list_chunked = (
                deleting_users[i: i + chunk_size]
                for i in range(0, number_of_emails, chunk_size)
            )
            for email_list in list_chunked:
                resp = AdminServices(headers_po).users.delete(
                    dict(emails=email_list),
                    step=CLEAN,
                    check_code=200,
                    schema="",
                )
                resp_data = resp.json().get("data", None) if isinstance(resp, Response) else resp.get("data", None)
                logger.info(
                    f"[Try {i + 1}] "
                    + f"Deleted {len(resp_data['items'])} new users"
                    if resp_data
                    else "Deleted 0 new users"
                )
                deleting_users = (
                    [
                        item
                        for item in deleting_users
                        if item not in resp_data["items"]
                    ]
                    if resp_data
                    else deleting_users
                )

            if len(deleting_users) == 0:
                break

            logger.info(f"- Users remain: {len(deleting_users)}")
            datetime_util.wait_for_worker(
                sleep, i + 1, retries, "for worker 'report cache user'"
            )

        logger.info(
            f"Deleted {number_of_emails - len(deleting_users)} new users after testing"
        )

    return _handler


@pytest.fixture(scope="function", autouse=True, name=str(uuid.uuid1()).split("-")[0])
def close_opened_files(logger) -> None:
    """
    Close all opened files
    :return: No return
    """
    yield
    for _f in ProjectData.pre_data.opened_files:
        logger.debug(f"- Close file: {_f}")
        _f.close()
