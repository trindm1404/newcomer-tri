import functools
import logging
import random
import time
from collections import defaultdict
from typing import Callable, Final

import pytest
from requests import Response

from src.consts.error_messages import ErrMsgDict
from src.consts.project import PYTHON_CONFIG_LOG
from src.consts.steps_definition import _OBSERVER, TEST
from src.utils import DotDict, datetime_util, random_util, response_util
from src.utils.json_util import load_schema
from src.utils.response_util import XRequests

_PAGING_ITER_DEFER_TIME: Final = 0.1
CHUNK_SIZE: Final = 50
PAGING_PARAMS: Final = {"modified_gte", "min_id", "page_no"}

logger = logging.getLogger(PYTHON_CONFIG_LOG)

schema_backend = load_schema(sub_schema_dir="backend")
schema_admin = load_schema(sub_schema_dir="admin")


# region PAYLOAD


def handle_payload_list(payload, param, list_values, param_path="", list_ids=None, payload_params: dict = None):
    payload_list = dict(data=[])
    payload_params = payload_params or dict()
    for idx, value in enumerate(list_values):
        logger.info(f"- {param!r}: {value!r}")
        payload_dict = payload(**payload_params) if isinstance(payload, Callable) else payload
        payload_dict = (
            payload_dict.get("data", payload)[idx]
            if isinstance(payload_dict.get("data", payload_dict), list)
            else payload_dict.get("data", payload_dict)
        )
        payload_list["data"].append(
            handle_payload_dict(
                payload_dict, param, value, param_path=param_path
            ) | (dict(id=list_ids[idx]) if list_ids else dict())
        )
        logger.info("-" * 20)
    return payload_list


def handle_payload_dict(payload, param, value, *, param_path="", is_missing=False):
    payload_data = DotDict(
        payload.get("data", payload)[0]
        if isinstance(payload.get("data", payload), list)
        else payload.get("data", payload)
    )

    # case: payload['data'][param_path][param]
    # param_path: Ex: "["alerts"][0]["trigger"]" or ".alerts[0].trigger"
    if param_path:
        param_path_locate = eval(f"payload_data{param_path}")
        payload_locate = (
            param_path_locate[0]
            if isinstance(param_path_locate, list)
            else param_path_locate
        )
        (
            payload_locate.pop(param, None)
            if is_missing
            else payload_locate.update({param: value})
        )
    else:
        (
            payload_data.pop(param, None)
            if is_missing
            else payload_data.update({param: value})
        )

    payload_data = (
        [payload_data] if isinstance(payload.get("data"), list) else payload_data
    )
    return dict(data=payload_data) if payload.get("data") else payload_data


# region POSITIVE


def verify_get_page_size_only(
    api_function,
    query_params=None,
    check_duplicate=None,
    duplicate_keys=None,
    extra_steps=None,
    step=TEST,
    check_code=200,
    schema="",
    schema_type="",
):
    query_params = query_params or dict(page_size=1)
    for value in (1, random_util.random_int_min_max(2, 1099), 1100):
        logger.info("-" * 20)
        logger.info(f"- Page_size = {value}")
        if query_params.get("data"):
            query_params["data"]["page_size"] = value
        else:
            query_params["page_size"] = value

        resp_data = api_function(
            query_params,
            step=step,
            check_code=check_code,
            schema=schema,
            **dict(schema_type=schema_type) if schema_type else {},
        )
        check_data_get_params(resp_data["data"], query_params)

        if check_duplicate:
            logger.info("- Verify duplicate")
            response_util.check_duplicate_data(
                resp_data["data"], duplicate_keys or ["created_date", "updated_date"]
            )

        if extra_steps is not None:
            extra_steps = extra_steps if isinstance(extra_steps, list) else [extra_steps]
            for extra_step in extra_steps:
                extra_step(resp_data)


def verify_get_paging(
    api_function,
    created_data,
    query_params=None,
    page_size=7,
    paging_param=None,
    paging_field=None,
    duplicate_keys=None,
    step=TEST,
    check_code=200,
    schema="",
    schema_type="",
):
    query = dict(page_size=page_size) | (query_params or dict())
    paging_params = PAGING_PARAMS.intersection(query.keys())
    if not paging_param and not paging_params:
        raise ValueError(f"Missing paging params: {PAGING_PARAMS!r}")
    exp_data = (
        created_data
        if isinstance(created_data, list)
        else (created_data.get("data", []) or created_data.get("data_del", []))
    )
    paging_param = paging_param or (
        "page_no" if "page_no" in paging_params else list(paging_params)[0]
    )
    exp_data_sorted = exp_data
    match paging_param:
        case "min_id":
            paging_field = "id"
            exp_data_sorted = sorted(exp_data, key=lambda x: x.get(paging_field, 0))
            query[paging_param] = exp_data_sorted[0][paging_field] - 1
        case "modified_gte":
            paging_field = "updated_date"
            exp_data_sorted = sorted(exp_data, key=lambda x: x.get(paging_field, 0))
            query[paging_param] = exp_data_sorted[0][paging_field]
        case "page_no":
            query[paging_param] = 1

    for item in exp_data_sorted:
        item.pop("ref", None)

    amount = len(exp_data)
    pages, last_page_amount = divmod(max(amount, 50), query["page_size"])
    pages = (pages + 1) if last_page_amount > 0 else pages

    full_data = []
    i = 1

    while (not response_util.check_payload_contains(full_data, exp_data_sorted, log=False)) and (i <= pages):
        logger.info(f"Page: {i}")
        resp = api_function(
            query,
            step=step,
            check_code=check_code,
            schema=schema,
            **dict(schema_type=schema_type) if schema_type else {},
        )
        resp_data = resp.get("data", []) or resp.get("data_del", [])
        check_data_get_params(resp_data, query)
        full_data.extend(resp_data)

        if len(resp_data) < query["page_size"]:
            break

        last_item = resp_data[-1].get(paging_field, 0)
        match paging_param:
            case "min_id":
                query[paging_param] = last_item
            case "modified_gte":
                query[paging_param] = datetime_util.calc_offset_modified(last_item)
            case "page_no":
                query[paging_param] = query[paging_param] + 1
        defer_for_paging()
        i += 1

    response_util.check_data_greater_or_equals(len(full_data), amount)
    response_util.check_payload_contains(full_data, exp_data_sorted)

    if duplicate_keys is not False:
        logger.info("- Verify duplicate")
        duplicate_keys = duplicate_keys or ["created_date", "updated_date"]
        response_util.check_duplicate_data(full_data, duplicate_keys)
    return dict(data=full_data) if "has_del" not in query else dict(data_del=full_data)


def verify_modified_lt(
    api_function,
    created_data,
    step=TEST,
    check_code=200,
    schema="",
    schema_type="",
):
    exp_data = (
        created_data
        if isinstance(created_data, list)
        else (created_data.get("data", []) or created_data.get("data_del", []))
    )
    # Sort updated_date to get first and last updated time
    updated_date_sorted = sorted(exp_data, key=lambda x: x["updated_date"])
    modified_lt = updated_date_sorted[len(exp_data) // 2]["updated_date"]

    query_params = dict(page_size=5, modified_lt=modified_lt)

    resp_data = api_function(
        query_params,
        step=step,
        check_code=check_code,
        schema=schema,
        **dict(schema_type=schema_type) if schema_type else {},
    )["data"]
    check_data_get_params(resp_data, query_params)


def verify_ids(
    api_function,
    created_data,
    step=TEST,
    check_code=200,
    schema="",
    schema_type="",
):
    exp_data = (
        created_data
        if isinstance(created_data, list)
        else (created_data.get("data", []) or created_data.get("data_del", []))
    )
    amount_list = {1, min(len(exp_data), 3), min(len(exp_data), 4)}

    for value in amount_list:
        logger.info("-" * 20)

        logger.info(f"- ids amount = {value}")
        random_list = random.sample(range(0, len(exp_data) - 1), value)

        query_params = dict(
            page_size=7,
            ids=", ".join(str(exp_data[i]["id"]) for i in random_list),
        )

        resp_data = api_function(
            query_params,
            step=step,
            check_code=check_code,
            schema=schema,
            **dict(schema_type=schema_type) if schema_type else {},
        )["data"]
        check_data_get_params(resp_data, query_params)


def verify_has_del(
    api_function,
    created_data,
    step=TEST,
    check_code=200,
    schema="",
    schema_type="",
):
    exp_data = (
        created_data
        if isinstance(created_data, list)
        else created_data.get("data_del", [])
    )
    query_params = dict(page_size=50, has_del=1)
    resp_data = api_function(
        query_params,
        step=step,
        check_code=check_code,
        schema=schema,
        **dict(schema_type=schema_type) if schema_type else {},
    )["data_del"]

    check_data_get_params(resp_data, query_params, min_page_size=len(exp_data))


# List of common get params
def __check_other_get_params__(resp: list | dict, query_params: dict, **kwargs) -> bool:
    param_list = {"fields"}
    params = param_list.intersection(query_params.keys())
    results = []
    for param in params:
        match param:
            case "fields":
                resp_data = resp.get("data", resp) if isinstance(resp, dict) else resp
                field_list = kwargs.get("fields", "")
                field_list = (
                    field_list.split(",") if isinstance(field_list, str) else field_list
                )
                results += [response_util.check_fields_in_data(resp_data, field_list)]

    return all(results)


def __check_amount_get_params__(
    resp_data: list | dict, query_params: dict, **kwargs
) -> bool:
    param_list = ["page_size", "max_rows"]
    in_list = set(param_list).intersection(query_params.keys())
    params = [item for item in param_list if item in in_list]
    results = []
    for param in params:
        value = query_params[param]
        results.extend(
            [
                response_util.check_data_greater_or_equals(
                    len(resp_data),
                    kwargs.get("min_page_size", 1),
                    api_info=f"min_{param}",
                ),
                response_util.check_data_less_or_equals(
                    len(resp_data), value, api_info=f"max_{param}"
                ),
            ]
        )

        logger.info(f"- GET data amount is: {len(resp_data)}")
    return all(results)


def __check_compare_get_params__(
    resp_data: list | dict, query_params: dict, **kwargs
) -> bool:
    param_list = ["modified_gte", "modified_lt", "before_time", "after_time", "min_id"]
    in_list = set(param_list).intersection(query_params.keys())
    params = [item for item in param_list if item in in_list]
    is_sorted = kwargs.get("is_sorted", True)
    sort_by = kwargs.get("sort_by", "")
    results = []
    for param in params:
        value = query_params[param]
        reverse = sort_by[0] == "-" if sort_by else False
        param_key = sort_by.replace("-", "").replace("+", "")
        exp_data = []
        match param:
            case "modified_gte":
                param_key = "updated_date"
                exp_data = [
                    item[param_key] for item in resp_data if item[param_key] >= value
                ]
            case "modified_lt":
                param_key = "updated_date"
                reverse = sort_by[0] == "-" if sort_by else True
                exp_data = [
                    item[param_key] for item in resp_data if item[param_key] < value
                ]
            case "min_id":
                param_key = kwargs.get("ids_key", "id")
                exp_data = [
                    item[param_key] for item in resp_data if item[param_key] > value
                ]
            case "after_time":
                exp_data = [
                    item[param_key] for item in resp_data if item[param_key] > value
                ]
            case "before_time":
                exp_data = [
                    item[param_key] for item in resp_data if item[param_key] < value
                ]

        exp_data = sorted(exp_data, reverse=reverse) if param_key else exp_data
        act_data = [item[param_key] for item in resp_data]
        result = response_util.check_data_equals(
            sorted(act_data), sorted(exp_data), api_info=param
        )
        if is_sorted and param == params[-1]:
            sort_key = sort_by or ("+" + param_key)
            result = response_util.check_data_equals(
                act_data, exp_data, api_info=f"sorted {sort_key}"
            )
        results.append(result)

    return all(results)


def __check_ids_get_params__(
    resp_data: list | dict, query_params: dict, **kwargs
) -> bool:
    param_list = [
        "ids",
        "channel_ids",
        "channel_uids",
        "channel_id",
        "external_meeting_id",
    ]
    in_list = set(param_list).intersection(query_params.keys())
    params = [item for item in param_list if item in in_list]
    results = []
    for param in params:
        ids_key = kwargs.get("ids_key", "id")
        match param:
            case "channel_ids" | "channel_id":
                ids_key = "channel_id"
            case "channel_uids":
                ids_key = "channel_uid"
            case "external_meeting_id":
                ids_key = "external_meeting_id"

        exp_data = [
            str(item).strip()
            for item in (
                str(query_params[param]).split(",")
                if isinstance(query_params[param], (str, int))
                else query_params[param]
            )
        ]
        act_data = [str(item[ids_key]) for item in resp_data]

        results.append(
            response_util.check_data_contains(
                list(set(sorted(exp_data))), list(set(sorted(act_data))), api_info=param
            )
        )

    return all(results)


def check_data_get_params(resp: Response | dict | list, query_params, **kwargs) -> bool:
    if not isinstance(resp, list):
        resp = resp.json() if isinstance(resp, Response) else resp
        resp_data = resp.get("data", resp)
    else:
        resp_data = resp
    results = [
        __check_amount_get_params__(resp_data, query_params, **kwargs),
        __check_ids_get_params__(resp_data, query_params, **kwargs),
        __check_compare_get_params__(resp_data, query_params, **kwargs),
        __check_other_get_params__(resp, query_params, **kwargs)
    ]
    return all(results)


def check_data_del_get_params(
    resp: Response | dict | list, query_params, **kwargs
) -> bool:
    if not isinstance(resp, list):
        resp = resp.json() if isinstance(resp, Response) else resp
        resp_data = resp.get("data_del", resp)
    else:
        resp_data = resp
    results = [
        __check_amount_get_params__(resp_data, query_params, **kwargs),
        __check_compare_get_params__(resp_data, query_params, **kwargs),
        __check_ids_get_params__(resp_data, query_params, **kwargs)
    ]
    return all(results)


# region NEGATIVE

KW_ERR_BY_TYPE = defaultdict(
    lambda: 0,
    {
        int: {"integer"},
        float: {"number", "positive"},
        str: {"string"},
        list: {"object or array", "array"},
        dict: {"object or array"},
        bool: {"boolean"},
    },
)


def common_error_values_by_type(
    type_param: type | str = None, is_positive=False, not_be_empty: bool = False
) -> dict:
    default_values = ["🤪-aa-🤪", [1, 2], {"id": 1}, True, -1, 2, 1.1, -1.2]
    update_values = []
    drop_values = []
    message_value = ErrMsgDict()

    str_type_param = (
        type_param.__name__ if isinstance(type_param, type) else str(type_param)
    )
    match str_type_param:
        case "int" | "integer":
            drop_values += [-1, 2]
            message_value = ErrMsgDict().integer()
        case "float":
            drop_values += [-1, 2, 1.1, -1.2]
            message_value = ErrMsgDict().number()
        case "str" | "string":
            drop_values += ["🤪-aa-🤪", ""]
            message_value = ErrMsgDict().string()
        case "list":
            drop_values += [[1, 2], {"id": 1}]
            message_value = ErrMsgDict().object_or_array()
        case "dict":
            drop_values += [{"id": 1}]
            message_value = ErrMsgDict().object_or_array()
        case "bool":
            drop_values += [True]
            message_value = ErrMsgDict().boolean()

    if is_positive:
        update_values += [0]
        message_value = ErrMsgDict().positive() + message_value

    if not_be_empty:
        update_values += ["", None]

    return dict(
        list_value=[
            item for item in (default_values + update_values) if item not in drop_values
        ],
        message=message_value.message,
    )


def handle_error():
    # Define the error handler function that generates error dictionaries
    def _error_dict(value, code, attributes, param=None, message=None, **kwargs):
        message = (
            message.replace("{param}", param)
            if message and "{param}" in message
            else message
        )
        attributes = attributes if attributes is not None else {param: value}

        error_dict = dict(
            param=param,
            code=code,
            message=message,
            value=value,
            attributes=attributes,
            **kwargs,
        )
        return error_dict

    # Define the values handler function that generates error dictionaries for different values
    def values_handler(list_values: list[dict], _param, _code, _attributes, _message):
        _error_list = []
        for item in list_values:
            _item_param = _param
            _item_code = _code
            _item_message = _message
            _item_attributes = _attributes
            _ext_kwarg = dict()
            match item:
                case item if isinstance(item, dict) and "value" in item:
                    value_list = item.get("value", [])
                    _item_param = item.get("param") or _param
                    _item_code = item.get("code") or _code
                    _item_message = item.get("message", item.get("msg")) or _message
                    _item_attributes = item.get("attributes", item.get("attr")) or _attributes
                    _ext_kwarg = {
                        k: v
                        for k, v in item.items()
                        if k not in ["value", "param", "code", "attributes", "message"]
                    }
                case item if (
                        isinstance(item, tuple)
                        and len(item) >= 2
                        and isinstance(item[1], (ErrMsgDict, str))
                ):
                    value_list = [item[0]] if isinstance(item[0], list) else item[0]
                    _item_message = item[1].message if isinstance(item[1], ErrMsgDict) else item[1]
                    _item_code = (
                        item[2].code if isinstance(item[2], ErrMsgDict) else item[2]
                    ) if len(item) >= 3 else _code
                    _item_attributes = (
                        item[3].code if isinstance(item[3], ErrMsgDict) else item[3]
                    ) if len(item) >= 4 else _attributes
                case _:
                    value_list = [item] if isinstance(item, list) else item

            value_list = [[value_list], value_list][
                isinstance(value_list, (list, tuple, set))
            ]
            _error_list += [
                _error_dict(
                    value=value,
                    code=_item_code,
                    attributes=_item_attributes,
                    param=_item_param,
                    message=_item_message,
                    **_ext_kwarg,
                )
                for value in value_list
            ]

        return _error_list

    def _error_handler(
            param,
            *,
            type_param=None,
            values: list | tuple = None,
            code: str | int = "validationFailed",
            message: str = "",
            attributes=None,
            update_values: list = None,
            drop_values: list = None,
            get_list=False,
            **kwargs,
    ):
        # Set default values for update_values and drop_values if not provided
        update_values = [] if update_values is None else update_values
        drop_values = [] if drop_values is None else drop_values
        message = (
            message.message
            if isinstance(message, ErrMsgDict) and "message" in message
            else message
        )

        # Get all types from type_param
        key_types = [
            k
            for k, v in KW_ERR_BY_TYPE.items()
            if [item for item in v if f" {item}" in message]
        ]
        type_param = type_param or (key_types[0] if key_types else None)

        # Generate common error values based on type_param
        common_error = common_error_values_by_type(
            type_param,
            not_be_empty=kwargs.get("not_be_empty", True),
            is_positive=kwargs.get("is_positive", False),
        )
        default_values = common_error["list_value"]
        message = message or common_error["message"]

        # Generate values if not provided
        values = (
            values
            if values is not None
            else [item for item in default_values if item not in drop_values]
        )

        # Handle special values if any
        update_list = values_handler(update_values, param, code, attributes, message)
        default_list = values_handler(values, param, code, attributes, message)

        # Generate the final error list
        error_list = [
            item
            for item in default_list
            if item["value"] not in [item["value"] for item in update_list]
        ]

        # Generate the final error data
        error_data = error_list + update_list

        return error_data if get_list else {param: error_data}

    class ContainerErrorData:
        error_data = _error_handler
        error_list = functools.partial(_error_handler, get_list=True)
        bad_request = functools.partial(
            _error_handler, code=ErrMsgDict().badRequest().code
        )
        validation_failed = functools.partial(
            _error_handler, code=ErrMsgDict().validationFailed().code
        )
        error_dict = _error_dict

    return ContainerErrorData


# region invalid params


# TODO: List of common invalid params
def __common_invalid_params__():
    pass


def __verify_invalid_params__(
    api_function,
    payload,
    invalid_param_name,
    *,
    error_dict=None,
    is_missing=False,
    is_equal=False,
    check_code=400,
    schema="",
    **kwargs,
):
    def _handler(item):
        # Logging
        logger.info("-" * 20)
        param_value = "is missing" if is_missing else f"= {item.get('value', None)!r}"
        logger.info(f"- {invalid_param_name!r} {param_value}")

        # Handle payload
        custom_payload = handle_payload_dict(
            payload,
            invalid_param_name,
            item.get('value', None),
            param_path=kwargs.get("param_path"),
            is_missing=is_missing,
        )

        # API call
        resp = api_function(
            custom_payload, step=TEST, check_code=check_code, schema=schema
        )
        resp_error = resp.get("error").get("errors") or resp.get("error")
        item_attributes = item.pop("attributes")

        # Handle error
        # "value" not in item or item.pop("value")
        expected_error = kwargs.get("expected_error", None) or ErrMsgDict().error_dict(
            param=item.pop("param", None) or invalid_param_name,
            attributes=kwargs.get("attributes", item_attributes),
            **item,
            admin=kwargs.get("admin", False),
        )

        check_response = [
            response_util.check_payload_contains,
            response_util.check_payload_equals,
        ][is_equal]
        return check_response(resp_error, expected_error)

    error_dict = error_dict.get(invalid_param_name, error_dict)
    if isinstance(error_dict, list):
        error_dict = [error_dict[0]] if is_missing else error_dict
        for err in error_dict:
            _handler(err)
    else:
        _handler(error_dict)


def verify_invalid_params_multiple_objects(
    api_function,
    payload,
    invalid_param_name,
    *,
    error_dict=None,
    is_equal=False,
    is_missing=False,
    check_code=400,
    schema=schema_backend["schema_general_multiple_error"],
    **kwargs,
):
    """
    payload: dict(data=[payload])
    is_equal: True - when check resp == error
    is_missing: True - when check missing invalid param
    param_path (optional): when invalid param in sub-level: EX: payload['data'][field][invalid_param]
    """
    if isinstance(payload, dict) and payload.get("data"):
        handle_payload = payload.get("data")
    else:
        handle_payload = payload if isinstance(payload, list) else [payload]

    __verify_invalid_params__(
        api_function,
        dict(data=handle_payload),
        invalid_param_name,
        error_dict=error_dict,
        is_missing=is_missing,
        is_equal=is_equal,
        check_code=check_code,
        schema=schema,
        **kwargs,
    )


def verify_invalid_params_single_object(
    api_function,
    payload,
    invalid_param_name,
    *,
    error_dict=None,
    is_equal=False,
    is_missing=False,
    check_code=400,
    schema=schema_backend["schema_general_single_error"],
    **kwargs,
):
    """
    payload: dict(data=payload)
    is_equal: True - when check resp == error
    is_missing: True - when check missing invalid param
    param_path (optional): when invalid param in sub-level: EX: payload['data'][field][invalid_param]
    """
    __verify_invalid_params__(
        api_function,
        payload,
        invalid_param_name,
        error_dict=error_dict,
        is_missing=is_missing,
        is_equal=is_equal,
        check_code=check_code,
        schema=schema,
        **kwargs,
    )


# region invalid param GET


# * List of common get invalid params
def __common_get_invalid_params__(
    param, error_handle=None, admin=False, sort_params="start_time"
) -> dict:
    error_handle = error_handle or functools.partial(
        handle_error().error_data, code=ErrMsgDict().badRequest().code, attributes=False
    )
    if not admin:
        # BE ERROR DICT #
        msg_1 = ErrMsgDict().integer().badRequest()
        msg_2 = ErrMsgDict().min_page_size().badRequest()
        msg_3 = ErrMsgDict().max_page_size().badRequest()
        msg_4 = ErrMsgDict().string().badRequest()
        msg_5 = ErrMsgDict().sort_must_match(sort_params).badRequest()
        msg_6 = ErrMsgDict().each_integer().badRequest()
        msg_7 = ErrMsgDict().array().badRequest()
        msg_8 = ErrMsgDict().number().badRequest()
        msg_9 = ErrMsgDict().enum("0, 1").badRequest()
        msg_10 = ErrMsgDict().each_value_not_be_empty().badRequest()
        msg_11 = ErrMsgDict().positive().badRequest()

        _drop_values = ["", None]
        default_query_params = dict(page_size=1)
        missing_msg = msg_3 + msg_2 + msg_1

        match param:
            case "collection_id":
                default_error = error_handle(
                    param,
                    type_param=int,
                    message=msg_11 + msg_1,
                    drop_values=[None],
                    update_values=[
                        msg_1.set_value(value=1.1),
                        msg_11.set_value(value=[0, ""])
                    ],
                )
            case "min_id":
                default_error = error_handle(
                    param,
                    type_param=int,
                    message=msg_1,
                    drop_values=_drop_values,
                )
            case "ids":
                default_error = error_handle(
                    param,
                    type_param=int,
                    message=msg_6,
                    drop_values=_drop_values,
                    update_values=[(msg_6 + msg_7).set_value(value=[[1, 2]])],
                )
            case "modified_gte" | "modified_lt" | "before_time" | "after_time":
                default_error = error_handle(
                    param,
                    type_param=float,
                    message=msg_8,
                    drop_values=_drop_values,
                )
            case "has_del":
                default_error = error_handle(
                    param,
                    type_param=bool,
                    message=msg_9,
                    drop_values=_drop_values,
                )
            case "fields":
                default_error = error_handle(
                    param,
                    type_param=str,
                    message=msg_10,
                    values=[""],
                )
            case "channel_id":
                missing_msg = msg_11 + msg_8
                default_error = error_handle(
                    param,
                    type_param=int,
                    message=missing_msg,
                    drop_values=_drop_values,
                )
            case "sort":
                default_error = error_handle(
                    param,
                    type_param=str,
                    message=msg_5,
                    drop_values=[None],
                    update_values=[
                        dict(value=["🤪-aa-🤪", ""]),
                        (msg_5 + msg_4).set_value(value=[[1, 2]]),
                    ],
                )
            case "page_no":
                default_error = error_handle(
                    param,
                    type_param=int,
                    message=(msg_11 + msg_1 + msg_8),
                    drop_values=[None],
                    update_values=[
                        msg_11.set_value(value=["", 0, -1]),
                        msg_1.set_value(value=1.1),
                        (msg_11 + msg_1).set_value(value=-1.2),
                    ],
                )
            case _:  # page_size
                default_error = error_handle(
                    param,
                    type_param=int,
                    message=missing_msg,
                    update_values=[
                        msg_2.set_value(value=["", 0, -1]),
                        msg_1.set_value(value=1.1),
                        (msg_2 + msg_1).set_value(value=-1.2),
                        msg_3.set_value(value=1101),
                    ],
                )
    else:
        # ADMIN ERROR DICT #
        ad_msg_1 = ErrMsgDict().must_be_number().badRequest()
        ad_msg_2 = ErrMsgDict().greater_than_or_equal(1).badRequest()
        ad_msg_3 = ErrMsgDict().less_than_or_equal(200).badRequest()
        ad_msg_4 = ErrMsgDict().required().badRequest()
        ad_msg_5 = ErrMsgDict().must_be_integer().badRequest()

        _update_values = [
            ad_msg_4.set_value(value=[None]),
            ad_msg_2.set_value(value=[-1.2, 0]),
            ad_msg_5.set_value(value=1.1),
        ]

        default_query_params = dict(page=1, max_rows=1)
        missing_msg = ad_msg_4

        match param:
            case "max_rows":
                default_error = error_handle(
                    param,
                    type_param=int,
                    message=ad_msg_1,
                    update_values=_update_values + [ad_msg_3.set_value(value=[201])],
                )
            case _:  # page
                default_error = error_handle(
                    param,
                    type_param=int,
                    message=ad_msg_1,
                    update_values=_update_values,
                )
    return dict(
        default_query_params=default_query_params,
        default_error=default_error,
        missing_msg=missing_msg,
    )


def verify_invalid_params_get(
    api_function,
    invalid_param_name,
    *,
    payload=None,
    error_dict=None,
    add_error: dict = None,
    is_equal=False,
    is_missing=False,
    check_code=400,
    schema="",
    **kwargs,
):
    """
    payload: take initial default query param below if payload = None
    error_dict: take initial default dict below if error_dict = None
    add_error: updating...
    """
    admin = kwargs.get("admin", False)
    error = functools.partial(
        handle_error().error_data, code=ErrMsgDict().badRequest().code, attributes=False
    )

    default_error_data = __common_get_invalid_params__(
        invalid_param_name,
        error,
        admin,
        sort_params=kwargs.get("sort_params", "start_time"),
    )

    default_query_params = default_error_data["default_query_params"]
    default_error = default_error_data["default_error"]
    missing_msg = default_error_data["missing_msg"]

    _schema, error_type = [(schema_backend, "single"), (schema_admin, "multiple")][
        admin
    ]
    schema = schema or _schema[f"schema_general_{error_type}_error"]
    payload = [{}, payload][bool(payload)]

    # add error if anys
    add_params = (
        []
        if not add_error
        else set(add_error.keys()).difference(set(default_error.keys()))
    )
    not add_params or default_error.update({key: add_error[key] for key in add_params})

    exp_error_dict = error_dict or default_error
    error_dict_missing = error_dict or error(
        invalid_param_name, values=[None], message=kwargs.get("msg", missing_msg)
    )

    __verify_invalid_params__(
        api_function,
        payload or default_query_params,
        invalid_param_name,
        error_dict=[exp_error_dict, error_dict_missing][is_missing],
        is_missing=is_missing,
        is_equal=is_equal,
        admin=admin,
        check_code=check_code,
        schema=schema,
    )


# region invalid param data


def verify_invalid_param_data_multiple_objects(
    api_function,
    payload,
    *,
    code=ErrMsgDict().badRequest().code,
    check_code=400,
    min_ele=1,
    max_ele=50,
    schema=schema_backend["schema_general_single_error"],
    error_dict=None,
    **kwargs,
):
    """
    payload: dict(payload)
    """
    param = "data"
    payload = payload[0] if isinstance(payload, list) and len(payload) >= 1 else payload
    error_obj = ErrMsgDict(param)
    error = dict(
        empty=dict(
            msg=error_obj.min_elements(min_ele).pop_message(), payload=dict(data=[])
        ),
        single=dict(
            msg=error_obj.max_elements(max_ele)
            .min_elements(min_ele)
            .array()
            .pop_message(),
            payload=dict(data=payload),
        ),
        over_max_items=dict(
            msg=error_obj.max_elements(max_ele).pop_message(),
            payload=dict(data=[payload for _ in range(max_ele + 1)]),
        ),
    )
    if error_dict:
        for k, v in error_dict.items():
            error[k].update(v)
    for cases in error:
        logger.info(f"- {param} = {cases!r}")
        resp = api_function(
            error[cases]["payload"], step=TEST, check_code=check_code, schema=schema
        )
        response_util.check_payload_equals(
            resp["error"],
            ErrMsgDict(
                code=code,
                param=param,
                message=kwargs.get("msg", error[cases]["msg"]),
                attributes=kwargs.get("attributes", False),
            ).error_dict(),
        )


def verify_invalid_param_data_single_object(
    api_function,
    payload,
    *,
    check_code=400,
    schema=schema_backend["schema_general_single_error"],
    error_msg=None,
    **kwargs,
):
    """
    payload: dict(payload)
    """
    param = "data"
    payload = payload.get("data", payload) if isinstance(payload, dict) else payload
    payload = payload[0] if isinstance(payload, list) else payload
    error = dict(
        # empty=dict(
        #     msg=ErrMsgDict(code=code).data_is_invalid(),
        #     payload=dict(data={}),
        # ),
        array=dict(
            msg=ErrMsgDict()
            .data_object()
            .badRequest()
            .set_attributes(kwargs.get("attributes", [payload])),
            payload=dict(data=[payload]),
        ),
    )
    for cases in error:
        logger.info(f"- {param} = {cases!r}")
        resp = api_function(
            error[cases]["payload"], step=TEST, check_code=check_code, schema=schema
        )
        response_util.check_payload_equals(
            resp["error"],
            error_msg
            or error[cases]["msg"].error_dict(
                param=param,
            ),
        )


def verify_response_error_for_multi_data(
    act_resp_errors: list,
    exp_error_payload: dict[str, list],
    /,
    error_code="validationFailed",
    error_message=None,
):
    """
    Verify that response errors content in `act_resp_errors` matches the request payload data in `exp_error_payload`:
    - Verify the number of items in response's errors.
    - Verify the general error code and error message.
    """
    payload_error_data = exp_error_payload["data"]
    expect_resp = (dict(code=error_code) if error_code is not None else dict()) | (
        dict(message=error_message) if error_message is not None else dict()
    )
    response_util.check_data_equals(len(act_resp_errors), len(payload_error_data))
    response_util.check_payload_contains(act_resp_errors, expect_resp)


# region Authorization


def missing_authorization(
    api_method: str,
    url=None,
    check_code=401,
    step=TEST,
    schema=schema_backend["schema_general_single_error"],
    expected_error=None,
):
    resp = XRequests.request(
        method=api_method, url=url, json=None, step=step, check_code=check_code, schema=schema
    )
    error = ErrMsgDict(attributes=False).unauthorizedRequest().error_dict()
    response_util.check_data_equals(resp.json()["error"], expected_error or error)


# region ADMIN


def admin_invalid_authorization(
    api_method,
    url,
    headers,
    *,
    schema=schema_backend["schema_general_single_error"],
):
    resp = XRequests.request(
        method=api_method,
        url=url,
        json=None,
        headers=headers,
        step=_OBSERVER,
        check_code=400,
        schema=schema,
    )
    error = ErrMsgDict(code=400, attributes=False).invalid_authorization().error_dict()
    response_util.check_data_equals(resp.json()["error"], error)


def admin_verify_invalid_user(
    api_method,
    headers,
    params,
    *,
    schema="",
    check_code=403,
    normal_user=False,
    is_multiple=False,
):
    """
    is_multiple: True when method requires both payload and item_id
    normal_user: False: admin_dev user/ True: normal user
    """
    normal_err = dict(
        error=dict(
            code=check_code,
            message="Authentication was provided, "
            "but the authenticated user is not permitted to perform the requested operation",
        )
    )
    dev_err = dict(
        code=check_code,
        error=dict(message="You don't have permission to perform this action"),
    )
    exp_error, exp_schema = [(dev_err, schema_admin), (normal_err, schema_backend)][
        bool(normal_user)
    ]

    general = dict(
        headers=headers,
        check_code=check_code,
        step=_OBSERVER,
        schema=schema or exp_schema["schema_general_single_error"],
    )
    resp = (
        api_method(**params, **general)
        if is_multiple
        else api_method(params, **general)
    )
    response_util.check_payload_equals(resp["response_json"], exp_error)


def __admin_verify_invalid_params__(
    api_function,
    param,
    payload,
    *,
    error_dict=None,
    is_missing=False,
    is_single=False,
    check_code=400,
    schema="",
    **kwargs,
):
    """
    is_single: schema type
    error_dict: take default error dict below if = None
    expected_error: take default expected_error below if expected_error = None
    """
    _type = ["multiple", "single"][is_single]
    schema = schema or schema_admin[f"schema_general_{_type}_error"]
    by_id = bool(payload.get("item_id"))

    if by_id:
        error_dict = error_dict or handle_error().error_data(
            param,
            code=check_code,
            type_param=int,
            message=ErrMsgDict().must_be_number(),
            update_values=kwargs.get("update_values", None),
            drop_values=[None, ""] + kwargs.get("drop_values", []),
        )

    for item in error_dict[param]:
        logger.info("-" * 20)
        param_value = [f"= {item['value']!r}", "is missing"][is_missing]
        logger.info(f"- {param!r} {param_value}")

        (
            payload.pop(param)
            if is_missing
            else (
                payload.update({"item_id": item["value"]})
                if param == "id"
                else payload.get("payload", payload).update({param: item["value"]})
            )
        )

        general = dict(
            check_code=item.get("code", check_code),
            schema=item.get("schema", schema),
            step=_OBSERVER,
        )
        resp = (
            api_function(**payload, **general)
            if by_id
            else api_function(payload, **general)
        )
        expected_error = kwargs.get("expected_error", None) or ErrMsgDict().error_dict(
            code=general["check_code"],
            param=item.get("param") or param,
            message=item["message"],
            attributes=False,
            admin=True,
            is_single=item.get("is_single", is_single),
        )
        response_util.check_payload_equals(resp["response_json"], expected_error)


def admin_verify_invalid_params(
    api_method,
    param,
    payload,
    *,
    error_dict: dict = None,
    is_single=False,
    is_missing=False,
    schema="",
    check_code=400,
    **kwargs,
):
    """
    payload = dict() - incase both payload and id required: payload=dict(payload=dict(), item_id=item_id)
    """

    __admin_verify_invalid_params__(
        api_method,
        param,
        payload,
        error_dict=error_dict,
        is_missing=is_missing,
        is_single=is_single,
        schema=schema,
        check_code=check_code,
        **kwargs,
    )


def defer_for_paging(time_sec: float = _PAGING_ITER_DEFER_TIME) -> None:
    time.sleep(time_sec)
