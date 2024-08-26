import math
import time

import pytest

from src.consts.steps_definition import _OBSERVER, PREREQUISITE, TEST
from src.obj.project_data import ProjectData
from src.utils import DotDict, response_util, encrypt_util, random_util, json_util
from src.utils.response_util import XRequests


# Sign up and migrate user32
@pytest.fixture(scope='package')
def new_user32_migrated(data, signup_user32, v4_migrate_user, fake_user):
    def handler(username=None):
        domain = data.domain
        if not username:
            username = fake_user(prefix=data.signup_prefix)
        if domain not in username:
            username = f"{username}{domain}"
        signup_user32(username=username)
        time.sleep(1)
        v4_migrate_user(username)
        return username

    return handler


@pytest.fixture(scope="package")
def signup_user32(logger, data, runtime_profile, public_key):
    env = runtime_profile["env"]
    match env:
        case env if "staging" in env:
            api_v32 = "https://api.flostage.com"
        case env if "qa" in env:
            api_v32 = "https://api.flouat.net"
        case _:
            api_v32 = "https://api.flodev.net"

    signup32 = api_v32 + "/v3.2.0/node/oauth2/signup"
    domain = data["user"].partition("@")[-1]

    def get_access_token(response):
        _data = DotDict(response.json())

        if response.status_code == 401 or response.status_code == 422:
            logger.info(_data.error.message)
            return _data

        response_util.check_response(response, check_code=200, step=_OBSERVER)

        access_token = _data.data.access_token
        token_type = _data.data.token_type
        return f"{token_type} {access_token}"

    def new_access_token32(username):
        payload = {
            "username": username,
            "password": encrypt_util.encrypt_rsa_base64(data["password"], public_key),
            "app_id": data["app_id"],
            "grant_type": "password",
        }

        _md5email = encrypt_util.hash_md5(username)
        _datetime = str(math.floor(time.time() * 1000))
        _rand_number = str(random_util.random_int_min_max(1, 9999))

        _otr = f"{_md5email}-{_datetime}-{_rand_number}"  # Initial OTR (One-time Request)
        _signature = encrypt_util.hash_md5(signup32 + json_util.stringify(payload) + _otr + data['alias']['web'])

        headers = {
            "otr": _otr,
            "signature": _signature,
            "content-type": "application/json",
            "accept": "application/json",
        }
        resp = XRequests.post(url=signup32, headers=headers, data=json_util.stringify(payload))
        if resp.status_code == 200:
            ProjectData.pre_data.signed_up_users.append(payload["username"])  # Collect users to clean up after testing
        return get_access_token(resp)

    def wrapper(*, username):
        _username = f"{username}@{domain}" if domain not in username else username

        return new_access_token32(_username)

    return wrapper


@pytest.fixture(scope="package")
def token_user32(logger, data, runtime_profile):
    env = runtime_profile["env"]
    match env:
        case env if "staging" in env:
            api_v32 = "https://api.flostage.com"
        case env if "qa" in env:
            api_v32 = "https://api.flouat.net"
        case _:
            api_v32 = "https://api.flodev.net"

    token32 = api_v32 + "/v3.2.0/node/oauth2/token"

    def get_access_token(response):
        _data = DotDict(response.json())

        if response.status_code == 401:
            logger.critical(_data.error.message)

        response_util.check_response(response, check_code=200, step=_OBSERVER)

        access_token = _data.data.access_token
        token_type = _data.data.token_type
        return f"{token_type} {access_token}", _data.data

    def access_token32(username):
        hash_string = "%s:LeftCoastLogic:%s" % (username, data["password"])

        payload = {
            "username": username,
            "password": encrypt_util.hash_md5(encrypt_util.hash_md5(hash_string) + data["app_id"]),
            "app_id": data["app_id"],
            "grant_type": "password",
        }

        _md5email = encrypt_util.hash_md5(username)
        _datetime = str(math.floor(time.time() * 1000))
        _rand_number = str(random_util.random_int_min_max(1, 9999))

        _otr = f"{_md5email}-{_datetime}-{_rand_number}"  # Initial OTR (One-time Request)
        _signature = encrypt_util.hash_md5(token32 + json_util.stringify(payload) + _otr + data['alias']['web'])

        headers = {
            "otr": _otr,
            "signature": _signature,
            "content-type": "application/json",
            "accept": "application/json",
        }

        resp = XRequests.post(url=token32, headers=headers, data=json_util.stringify(payload))
        return get_access_token(resp)

    def wrapper(*, username=data["user"]):
        domain = data["user"].partition("@")[-1]
        _username = f"{username}@{domain}" if domain not in username else username

        return access_token32(_username)

    return wrapper


@pytest.fixture(scope="package")
def v4_migrate_user(logger, data, headers_app, token_req_params, post_token):
    start_migrate = data["url"]["start_migrate"]
    migrate_status = data["url"]["migrate_status"]

    def _handler(user=None):
        headers = headers_app()
        payload = token_req_params(user=user)
        resp_token = post_token(payload, step=PREREQUISITE)["data"]

        token = resp_token["access_token"]
        token_type = resp_token["token_type"]
        headers["authorization"] = f"{token_type} {token}"

        start_migrate_time = time.time()
        resp = XRequests.post(url=start_migrate, headers=headers, step=TEST, check_code=200)
        migrate_data = DotDict(resp.json()["data"])

        if migrate_data.migrate_status == 2:
            logger.debug(f">>>> {migrate_data.message}")
            logger.info(f"🕒️ Execution time for migration: {round(time.time() - start_migrate_time, ndigits=3)}s")
            return

        _status = False
        while not _status:
            resp = XRequests.get(migrate_status, headers=headers)

            _data = DotDict(resp.json()["data"])
            _migrate_status = _data.migrate_status

            if _migrate_status == -1:
                assert False, _data.message
            elif _migrate_status == 2:
                logger.info(f"> {_data.message} \n Response payload: {resp.json()}")
                logger.info(f"🕒️ Execution time for migration: {round(time.time() - start_migrate_time, ndigits=3)}s")
                return
            else:
                time.sleep(1)
                logger.info("-" * 10)
                logger.info(f"> {_data.message} has percent {_data.percent}% \n Response payload: {resp.json()}")

    return _handler
