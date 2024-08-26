import json
import logging
from typing import Any, Generator

import pytest
import yaml

from src.consts.project import RESOURCES_SCHEMA_DIR, PYTHON_CONFIG_LOG
from src.utils import DotDict

logger = logging.getLogger(PYTHON_CONFIG_LOG)


def load(path):
    with open(path, encoding="utf8") as json_file:
        return json.load(json_file)


def dump(path, data, /, *, indent=None):
    with open(path, "w") as _f:
        return json.dump(data, _f, indent=indent)


def format_dict_to_string(data: dict, /, indent=0) -> str:
    # Convert a dict type to json type
    return json.dumps(data, indent=indent, ensure_ascii=False)


def format_string_to_dict(string: str) -> dict:
    # Format a string to a json dict data type
    return json.loads(string)


def stringify(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False).replace(": ", ":").replace(", ", ",")


def load_schema(schema_dir=RESOURCES_SCHEMA_DIR, sub_schema_dir=""):
    if not schema_dir:
        __tracebackhide__ = True
        pytest.fail(f"Wrong schema_dir: {schema_dir!r}, please check code again")

    res = []
    path = schema_dir / sub_schema_dir if sub_schema_dir else schema_dir
    logger.debug(f"Schema Directory: {schema_dir!r}")
    logger.debug(f"Sub Schema Directory: {sub_schema_dir!r}")
    logger.debug(f"Path Load Schema: {path!r}")

    for path_glob in path.glob("*.json"):
        with path_glob.open("r") as _f:
            res.append((path_glob.name.split(".")[0], yaml.full_load(_f)))

    return DotDict(res)


def get_key_from_value(dict_value: dict, value, get_all=False):
    keys = [k for k, v in dict_value.items() if v == value]

    if not keys:
        raise ValueError(f"There's no key for value: {value} !!!")
    return keys if get_all else keys[0]


def get_dict_key(dict_value: dict, value, get_all=False, default=None):
    keys = [k for k, v in dict_value.items() if value in (k, v)]

    if not keys:
        if default:
            return default
        raise ValueError(f"There's no key for value: {value} !!!")
    return keys if get_all else keys[0]


def get_dict_value(dict_value: dict, value):
    vals = [v for k, v in dict_value.items() if value in (k, v)]

    if not vals:
        raise ValueError(f"There's no value for value: {value} !!!")
    return vals[0]


def remove_fields_from_data(resp_data: list[dict], exclude_fields: list = None, include_fields: list = None):
    include_fields = [] if include_fields is None else include_fields
    exclude_fields = [] if exclude_fields is None else exclude_fields
    if include_fields:
        resp_data = [{
            key: value for key, value in item.items()
            if key in include_fields
        } for item in resp_data]
    result = [{
        key: value for key, value in item.items()
        if key not in exclude_fields
    } for item in resp_data]
    return result


def get_duplicate_by_key(data: list[dict], key: str):
    seen = []
    duplicate = []
    for d in data:
        t = d.get(key)
        if t not in seen:
            seen.append(t)
        else:
            duplicate.append(d)
    return duplicate


def remove_duplicate_dict_in_list(data: list[dict]):
    seen = []
    new_list = []
    for d in data:
        t = tuple(d.items())
        if t not in seen:
            seen.append(t)
            new_list.append(d)
    return new_list


def remove_duplicate_by_key(data: list[dict], key: str):
    seen = []
    new_list = []
    for d in data:
        t = d.get(key)
        if t not in seen:
            seen.append(t)
            new_list.append(d)
    return new_list


def sort_data_by_params(resp_data: list[dict] | dict, sort_by: str = None) -> list:
    resp_data = resp_data.get("data", resp_data) if isinstance(resp_data, dict) else resp_data
    sort = sort_by if sort_by not in [None, "default"] else "-start_time,last_used,created_date"
    reverse = sort[0] == "-"
    sort_params = sort.replace('-', '').replace('+', '')
    return sorted(
        resp_data,
        key=lambda x: max(
            [
                str(x.get(param.strip())) if x.get(param.strip()) is not None else str(0)
                for param in sort_params.split(',')
            ]
        ),
        reverse=reverse
    )


def convert_data_to_list(
        resp_data: list or dict, multi_resp=False,
):
    # check if resp is list or not, if not --> convert to [resp]
    # incase resp = None, {} -> return resp directly
    # incase wanting to convert multiple resp, set multi_resp=True -> convert to [[resp_1], [resp_2]]

    result = []

    if multi_resp:
        result = [
            item if isinstance(item, list) else [item] if item else item for item in resp_data
        ]

    else:
        result.append(
            resp_data if isinstance(resp_data, list) else [resp_data] if resp_data else resp_data
        )

    return result if multi_resp else result[0]


def infinite_repeater(sequence: list[Any]) -> Generator[Any, None, None]:
    while True:
        for item in sequence:
            yield item
