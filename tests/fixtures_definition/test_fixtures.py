import json

import pytest

from src.consts.project import ROOT_DIR

example_path = ROOT_DIR / "tests" / "sample"
msg = "[Example]"


@pytest.mark.fixtures_definition
def test_data(data, logger):
    logger.info(f"{msg}[data]:\n{json.dumps(data, indent=2)}")


@pytest.mark.fixtures_definition
def test_config(config, logger):
    logger.info(f"{msg}[config]:\n{json.dumps(config, indent=2)}")


@pytest.mark.fixtures_definition
def test_resource_yaml(res_yaml, logger):
    logger.info(f"{msg}[res_yaml]:\n{json.dumps(res_yaml, indent=2)}")


@pytest.mark.fixtures_definition
def test_runtime_profile(runtime_profile, logger):
    logger.info(f"{msg}[runtime_profile]:\n{runtime_profile}")


@pytest.mark.fixtures_definition
def test_json_schema(json_schema_load, logger):
    msg_fixtures = "json_schema"
    logger.info(f"{msg}[{msg_fixtures}]:\n{json.dumps(json_schema_load(), indent=2)}")
    logger.info(
        f"{msg}[{msg_fixtures}][sub_schema_dir]:\n"
        f"{json.dumps(json_schema_load(sub_schema_dir='example_schemas'), indent=2)}"
    )


@pytest.mark.fixtures_definition
def test_public_key(public_key, logger):
    logger.info(f"{msg}[public_key]:\n{public_key}")


@pytest.mark.fixtures_definition
def test_path_url(path_url, logger):
    logger.info(f"{msg}[path_url]:\n{json.dumps(path_url, indent=2)}")


@pytest.mark.fixtures_definition
def test_access_token(access_token, logger):
    logger.info(f"{msg}[access_token]:\n{json.dumps(access_token(user='floauto.api_test_01'), indent=2)}")


@pytest.mark.fixtures_definition
def test_fake_user(fake_user, logger):
    logger.info(f"{msg}[fake_user]: {fake_user(suffix='test_')!r}")


@pytest.mark.fixtures_definition
def test_new_user_access_token(access_token, logger):
    logger.info(f"{msg}[access_token]:\n{json.dumps(access_token(fake=False), indent=2)}")


@pytest.mark.fixtures_definition
def test_headers(headers, logger):
    logger.info(f"{msg}[headers]:\n{json.dumps(headers, indent=2)}")
