import builtins
import functools
import gzip
import json
import logging
import operator
import re
import time
import urllib.parse
import uuid
import zlib
from contextlib import suppress
from urllib.request import Request

import allure
import jsonschema
import pytest_check.check_log
import requests
from requests import Response

from src.consts.project import PYTHON_CONFIG_LOG
from src.consts.steps_definition import _LOGIN, CLEAN, PREREQUISITE
from src.utils import DotDict, datetime_util

logger = logging.getLogger(PYTHON_CONFIG_LOG)
_request_icon = "📨"
_passed_icon = "✓"
_failed_icon = "✘"
_warning_icon = "⚠"

test_steps = "test tests".split()

msg_status_code = "Check status code"
msg_response_time = "Check response time"
msg_schema = "Check response JSON schema"

error_status_code = "Failed status code!"
error_response_time = "Failed response time!"
error_schema = "Failed schema!"
error_data_compare = "Failed data compare!"
error_duplicate_data = "Failed duplicate data!"
error_fields_in_data = "Failed fields in data!"


def _assertion(cond, msg):
    assert cond, msg


# _softassertion = pytest_check.check_func(_assertion)


def _check_func(func):
    @functools.wraps(func)
    def wrapper(*args, **kwds):
        __tracebackhide__ = True
        log_all_failures = True
        try:
            func(*args, **kwds)
            return True
        except AssertionError as e:
            if not pytest_check.check_log._failures or log_all_failures:
                pytest_check.check_log.log_failure(e)
                return False

            if (
                error_response_time in pytest_check.check_log._failures[0]
                and str(e) != error_response_time
            ):
                pytest_check.check_log._failures = []
                pytest_check.check_log._num_failures = 0
                pytest_check.check_log.log_failure(e)
            return False

    return wrapper


_softassertion = _check_func(_assertion)


# __abcxyz__ -> Private function same as (__init__) in cls
def catch_result_failed(f):
    # Log curl when the result is failed
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        if not args:
            # Use closure in function
            resp = f.__closure__
            for _resp in resp:
                cell = _resp.cell_contents
                if isinstance(cell, Response):
                    resp = cell
                    break

            for _resp in kwargs.values():
                if (isinstance(_resp, dict) and _resp.get("curl")) or isinstance(
                    _resp, Response
                ):
                    resp = _resp
                    break
        else:
            resp = None
            for _resp in args:
                if (isinstance(_resp, dict) and _resp.get("curl")) or isinstance(
                    _resp, Response
                ):
                    resp = _resp
                    break

        # Function must return Boolean
        __result__ = f(*args, **kwargs)

        if not __result__:
            if isinstance(resp, dict) and resp.get("curl"):
                _log_curl(resp.get("curl"))

            if isinstance(resp, Response):
                curl_dict = (
                    dict(
                        json=(
                            ""
                            if not resp.request.body
                            or "form-data" in str(resp.request.body)
                            or isinstance(resp.request.body, str)
                            else json.loads(resp.request.body.decode("utf8"))
                        )
                    )
                    if "dav" not in resp.request.url
                    else dict(data=resp.request.body)
                )
                # Output (result)
                _log_curl(convert_requests_to_curl(resp, **curl_dict))

            if kwargs.get("step") not in test_steps:
                __tracebackhide__ = True
                # assert __result__

    return wrapper


def _sort_dict_data(dict_data):
    if not isinstance(dict_data, (dict, list)):
        return dict_data

    if isinstance(dict_data, list):
        for idx, gld in enumerate(dict_data):
            dict_data[idx] = _sort_dict_data(gld)
        return dict_data

    id_keys = "id item_id parent_id channel_id uid message_uid parent_uid".split()
    error_keys = "code message".split()
    null_vals = [None, 0, ""]

    def _handle_sort(org_dict):
        _dict_data = dict(sorted(org_dict.items()))
        # Separating the dictionary into prioritized and non-prioritized
        id_fields = {k: v for k, v in _dict_data.items() if k in id_keys}
        error_fields = {k: v for k, v in _dict_data.items() if k in error_keys}
        null_fields = {k: v for k, v in _dict_data.items() if v in null_vals}
        time_fields = {k: v for k, v in _dict_data.items() if "time" in k}
        date_fields = {k: v for k, v in _dict_data.items() if "date" in k}
        sorted_dict_1 = {
            **id_fields,
            **error_fields,
            **null_fields,
            **time_fields,
            **date_fields,
        }
        prioritized_fields = {
            k: v
            for k, v in _dict_data.items()
            if k not in sorted_dict_1.keys()
        }

        # Merging them back together, prioritized fields first
        sorted_dict_final = {
            **id_fields,
            **error_fields,
            **prioritized_fields,
            **null_fields,
            **time_fields,
            **date_fields,
        }

        return sorted_dict_final

    result = _handle_sort(
        {
            k: _sort_dict_data(v)
            for k, v in dict_data.items()
        }
    )

    return result


def _handle_log_data(log_data):
    if not isinstance(log_data, (dict, list, set)):
        return log_data

    return json.dumps(_sort_dict_data(log_data), indent=2, default=list)


def _handle_show_error(actual_data, exp_dict, check_ops=None) -> dict:
    actual_data = actual_data if isinstance(actual_data, list) else [actual_data]
    expected_list = []
    for actual_item in actual_data:
        exp_result = {}
        for exp_key, exp_val in exp_dict.items():
            if exp_key not in actual_item:
                exp_result |= {exp_key: "Missing field"}
                continue
            if isinstance(exp_val, (dict, list)):
                item_result = _return_wrong_expected(actual_item[exp_key], exp_val)
                exp_result |= {
                    exp_key: item_result
                } if item_result else {}
                continue
            if type(exp_val) is not type(actual_item[exp_key]):
                exp_result |= {exp_key: "Wrong data type"}
                continue
            if exp_val != actual_item.get(exp_key, exp_val):
                exp_result |= {exp_key: "Wrong value"}
                continue
        if check_ops == operator.eq:
            for act_key in actual_item:
                if act_key not in exp_dict:
                    exp_result |= {act_key: "Redundant field"}
                    continue
        expected_list.append(exp_result)

    min_keys = min([len(str(item)) for item in expected_list])
    return [item for item in expected_list if len(str(item)) == min_keys][0]


def _return_wrong_expected(actual, expected, check_ops=None):
    if not isinstance(expected, (dict, list, set)):
        return expected

    if (actual != expected) and (not actual or not expected):
        return "Data is empty" if expected else "Data is not empty"

    if any(not isinstance(item, (dict, list)) for item in [expected, actual]) and type(expected) is not type(actual):
        return "Wrong data type"

    if isinstance(expected, dict):
        return _handle_show_error(actual, expected, check_ops)

    expected_result = []
    for exp_idx, exp_item in enumerate(expected):
        if len(actual) < exp_idx:
            expected_result.append(f"Item actual {exp_idx + 1} is missing")
            continue
        if isinstance(exp_item, dict):
            failed_fields = _handle_show_error(actual, exp_item, check_ops)
            failed_result = failed_fields or f"Item {exp_idx + 1} is correct"
            (not failed_fields and len(expected) <= 1) or expected_result.append(failed_result)

        if check_ops == operator.eq and exp_idx == len(expected) - 1 and len(actual) > len(expected):
            expected_result.append(f"Item actual is redundant")

    if all(item == f"Item {idx + 1} is correct" for idx, item in enumerate(expected_result)):
        return []

    # if all(expected_result[0] == item for item in expected_result):
    #     return "Data is not sorted"

    return expected_result


def _log(*, actual: any, expected: any, msg, result, timeunit="", api_info=None):
    api_info_msg = f"{api_info} " if api_info else ""
    custom_actual = _handle_log_data(actual)
    custom_expected = _handle_log_data(expected)
    if result:
        printlog = logger.info
        icon = _passed_icon
        msg = f"{icon} {api_info_msg}{msg} : {custom_actual}{timeunit}"
        printlog(msg)
    else:
        printlog = logger.critical
        icon = _failed_icon
        extra_msg = f"\tActual:  {custom_actual}{timeunit}\n\t\t\t\tExpected:  {custom_expected}{timeunit}"

        msg = f"{icon} {api_info_msg}{msg} : {custom_actual}{timeunit}"
        printlog(msg)
        printlog(extra_msg)


def _log_payload(*, actual: any, expected: any, msg, result, api_info=None, check_ops=None):
    api_info_msg = f"{api_info} " if api_info else ""
    custom_actual = _handle_log_data(actual)
    custom_expected = _handle_log_data(expected)
    if result:
        printlog = logger.info
        icon = _passed_icon
        msg = f"{icon} {api_info_msg}{msg} : {custom_expected}"
        printlog(msg)
    else:
        printlog = logger.critical
        icon = _failed_icon
        extra_msg = f"\tActual:  {custom_actual}\n\t\t\t\tExpected:  {custom_expected}"

        msg = f"{icon} {api_info_msg}{msg} : "
        printlog(msg)
        printlog(extra_msg)

        if isinstance(expected, (dict, list)):
            failed_by = _return_wrong_expected(actual, expected, check_ops=check_ops)
            printlog(f"{icon} Error reason: {_handle_log_data(failed_by)}")


def _log_curl(curl, *, log_type=None):
    log_type = log_type or logger.critical
    icon = _failed_icon if log_type == logger.critical else _warning_icon
    log_type(f"{icon} Error cURL:\n{curl}")


def check_response(
        resp: Response | dict, /, step: str, check_code: int | list, schema=None, is_assert=False, username="", **kwargs
):
    # Avoid resp go through response_common_data function
    if isinstance(resp, dict):
        resp = resp["response"]

    normal_test_steps = "observer".split()
    not_test_steps = "prerequisite precondition verify clean clear login".split()

    strict_step = not_test_steps + test_steps + normal_test_steps

    if step not in strict_step:
        __tracebackhide__ = True
        raise ValueError(f"{step} is not define, only support {strict_step}")

    api_url = f"[{resp.request.method} {resp.request.path_url}]"
    api_info = f"[{step.capitalize().replace('_', ' ')}] [{username}] {api_url}"
    resp_curl = kwargs.get("curl") or convert_requests_to_curl(resp)
    is_warning = False

    # @catch_result_failed
    def _check_status_code():
        actual_status_code = resp.status_code
        check_code_list = check_code if isinstance(check_code, list) else [check_code]

        _result = (
            actual_status_code in check_code_list if step not in [CLEAN, _LOGIN] else True
        )
        _log(
            actual=actual_status_code,
            expected=" or ".join(map(str, check_code_list)),
            # api_info=api_info,
            msg=msg_status_code,
            result=_result,
        )
        _failed_msg = f"{_failed_icon} Error reason: "
        try:
            not (
                _result is False
                and (step in "prerequisite precondition clean clear".split())
                and actual_status_code >= 400
            ) or logger.warning(
                _failed_msg + _handle_log_data(resp.json().get("error", resp.json()))
            )
        except requests.exceptions.JSONDecodeError:
            logger.warning(f"{_failed_msg}{resp.text}")

        _softassertion(_result, error_status_code)

        return _result

    # @catch_result_failed
    def _check_response_time():
        status_res_time = getattr(builtins, "flo_benchmark") or (step in test_steps)

        avg_res_time = getattr(builtins, "flo_avg_res_time")
        max_res_time = getattr(builtins, "flo_max_res_time") / 1000
        max_res_time = int(max_res_time) if max_res_time.is_integer() else max_res_time
        max_res_unit = (
            ("second", "s") if max_res_time >= 1000 else ("millisecond", "ms")
        )
        actual_res_time = round(resp.elapsed.total_seconds(), ndigits=3)

        if actual_res_time < max_res_time:
            actual_res_time = int(actual_res_time * 1000)
            _res_time = avg_res_time
            _res_unit = "millisecond"
            _timeunit = "ms"
        else:
            actual_res_time = (
                int(actual_res_time * 1000)
                if max_res_unit[1] == "ms"
                else actual_res_time
            )
            max_res_time = (
                int(max_res_time * 1000) if max_res_unit[1] == "ms" else max_res_time
            )
            _res_time = max_res_time
            _res_unit = max_res_unit[0]
            _timeunit = max_res_unit[1]

        result_res_time = actual_res_time <= _res_time
        _show_curl_time = 1000
        _return_result = (
            result_res_time
            if _res_time >= _show_curl_time
            else (actual_res_time <= _show_curl_time)
        )
        if not status_res_time:
            if not _return_result:
                logger.warning(
                    f"{_warning_icon} {msg_response_time} (max: {_res_time} {_res_unit}): "
                    f"{actual_res_time}{_timeunit}"
                )
                nonlocal is_warning
                is_warning = True
            return True

        _log(
            actual=actual_res_time,
            expected=avg_res_time,
            # api_info=api_info,
            msg=f"{msg_response_time} (max: {_res_time} {_res_unit})",
            # result=_softassertion(
            #     result_res_time,
            #     error_response_time
            # ),
            result=result_res_time,
            timeunit=_timeunit,
        )
        return result_res_time

    def _check_payload_schema():
        try:
            return check_payload_schema(resp.json(), schema)
        except json.decoder.JSONDecodeError:
            return check_payload_schema(resp, schema)

    _check_time = _check_response_time()
    _check_code = _check_status_code()
    _check_schema = _check_payload_schema()
    _check_result = all([_check_time, _check_code, _check_schema])

    not (_check_result and is_warning) or _log_curl(resp_curl, log_type=logger.warning)
    _check_result or _log_curl(resp_curl)

    if is_assert or (step in "prerequisite precondition".split()):
        assert _check_code, f"Failed Prerequisite data! {api_info} failed\n"

    return _check_result


def check_payload_schema(resp_data, schema):
    _result = True
    if schema in ("", None):
        return _result

    schema_required = {
        "data", "data_del", "error", "code", "statusCode",
        "pkey",
        "payload"
    }

    match schema:
        case _ if not schema:
            raise ValueError("The schema is empty!")
        case _ if not schema_required.intersection(schema.get("required", [])):
            raise ValueError("The schema is invalid! Missing required!")

    try:
        jsonschema.validate(instance=resp_data, schema=schema)
        logger.info(f"{_passed_icon} {msg_schema}")
    except (
        jsonschema.ValidationError,
        jsonschema.exceptions.UndefinedTypeCheck,
    ) as e:
        _result = False
        error_msg = (
            e.schema.get("error_msg", e.message)
            if type(e) is not jsonschema.exceptions.UndefinedTypeCheck
            else "Response wrong field type"
        )
        _log_payload(
            actual=resp_data,
            expected=error_msg,
            # api_info=api_info,
            msg=msg_schema,
            result=_softassertion(_result, error_schema),
        )

    return _result


def __check_correct_data__(
    actual, expect, /, *, ops, method, log=True, api_info=None, reverse_compare=False
):
    actual, expect = (expect, actual) if reverse_compare else (actual, expect)
    result = ops(actual, expect)
    if ops == operator.contains and all((isinstance(d, list) for d in [actual, expect])) and not result:
        result = all([item in actual for item in expect])
    if log:
        _log_payload(
            actual=actual,
            expected=expect,
            result=_softassertion(result, error_data_compare),
            msg=f"[{method.upper()}] Verify data",
            api_info=f"[{api_info!r}]" if api_info else None,
            check_ops=ops
        )
    return result


check_data_equals = functools.partial(
    __check_correct_data__, method="equals", ops=operator.eq
)
check_data_not_equals = functools.partial(
    __check_correct_data__, method="not equals", ops=operator.ne
)
check_data_greater_than = functools.partial(
    __check_correct_data__, method="greater than", ops=operator.gt
)
check_data_greater_or_equals = functools.partial(
    __check_correct_data__,
    method="greater than or equals",
    ops=operator.ge,
)
check_data_less_than = functools.partial(
    __check_correct_data__, method="less than", ops=operator.lt
)
check_data_less_or_equals = functools.partial(
    __check_correct_data__, method="less than or equals", ops=operator.le
)
check_data_contains = functools.partial(
    __check_correct_data__, method="contains", ops=operator.contains
)
check_data_not_contains = functools.partial(
    __check_correct_data__,
    method="not contains",
    ops=lambda a, b: b not in a,
)

del __check_correct_data__


def check_duplicate_data(data, keys, /):
    keys = keys if isinstance(keys, list) else [keys]
    results = []
    for key in keys:
        if key not in str(data):
            break
        item_list = sorted([item[key] for item in data])
        actual = list(set(item_list[::2]) & set(item_list[1::2]))
        result = operator.eq(len(actual), 0)
        results.append(result)

        _log_payload(
            actual=actual,
            expected=0,
            result=_softassertion(result, error_duplicate_data),
            msg="Check data duplicate",
        )

    return all(results)


def check_fields_in_data(
    data: list | dict, expect: list, *, required_fields: list = None
):
    # Check fields in response data when using method GET with param 'fields'
    # required_fields is list of fields which are always returned in response data
    if required_fields:
        expect.extend(required_fields)
    expect = sorted(set(expect))

    if isinstance(data, dict):
        actual = sorted(data.keys())
        result = operator.eq(actual, expect)
    else:
        # Compare fields of each item with expected result
        res_list = []
        for item in data:
            actual = sorted(item.keys())
            res_list.append(operator.eq(actual, expect))
        result = all(res_list)

    _log_payload(
        actual=data,
        expected=expect,
        result=_softassertion(result, error_fields_in_data),
        msg="Check fields in data",
    )

    return result


def __check_json_contains__(actual: list | dict, expected: list | dict) -> bool:
    """
    Check if the actual data contains the expected data
    This function is used to check if the actual data contains the expected data

    :param actual: can be a list of dictionaries or a dictionary
    :param expected: can be a list of dictionaries or a dictionary
    :return:
    - True if the actual data contains the expected data
    - False if the actual data does not contain the expected data
    """
    actual = [actual] if not isinstance(actual, list) else actual
    expected = [expected] if not isinstance(expected, list) else expected
    result = 0

    def _remove_json_key(dict_item):
        if not isinstance(dict_item, dict):
            return dict_item
        return {k: v for k, v in dict_item.items() if not isinstance(v, (dict, list))}

    processed_act = []
    processed_exp = []
    for i, exp_item in enumerate(expected):
        if exp_item in processed_exp:
            continue
        for j, act_item in enumerate(actual):
            if act_item in processed_act:
                continue
            json_child = []
            if any(isinstance(value, (dict, list)) for value in act_item.values()):
                json_child = [
                    __check_json_contains__(
                        act_item.get(key, {}), exp_item.get(key, {})
                    )
                    for key, value in act_item.items()
                    if isinstance(value, dict)
                ] + [
                    __check_json_contains__(
                        act_item.get(key, {}), exp_item.get(key, {})
                    )
                    for key, value in act_item.items()
                    if isinstance(value, list) and value and isinstance(value[0], dict)
                ]
            res_child = all(json_child)
            custom_act = _remove_json_key(act_item)
            custom_exp = _remove_json_key(exp_item)
            res = (
                custom_act.items() >= custom_exp.items()
                if all([isinstance(i, dict) for i in [custom_act, custom_exp]])
                else False
            )
            if all([res, res_child]):
                result += 1
                processed_act.append(act_item)
                break

        processed_exp.append(exp_item)

    return result >= len(processed_exp)


def __check_response_payload__(
    resp: Response | dict,
    payload: list | dict,
    /,
    *,
    key=None,
    ops,
    method,
    log=True,
    api_info=None,
    reverse_compare=False,
):
    msg = "Verify response data"
    resp = resp.json() if isinstance(resp, Response) else resp
    expected = payload

    if key:
        keys = re.split(r"[\[.\]]", key)
        key_item = [key for key in keys if key]

        def reduce_item(data):
            sequence = (int(_key) if _key.isdigit() else _key for _key in key_item)
            return functools.reduce(operator.getitem, sequence, data)

        reduce_resp = reduce_item(resp)
        actual = reduce_resp if not reduce_resp == "[" else []
    else:
        # Full payload
        actual = resp

    actual, expected = (expected, actual) if reverse_compare else (actual, expected)

    try:
        if ops == operator.contains:
            # Get data or error
            actual = (
                actual.get("data", actual.get("error", actual))
                if isinstance(actual, dict)
                else actual
            )
            expected = (
                expected.get("data", expected.get("error", expected))
                if isinstance(expected, dict)
                else expected
            )

            # Check contains
            res = __check_json_contains__(actual, expected)
            # if all(isinstance(i, list) for i in [actual, expected]):
            #     # Compare each item in both lists, return a list of True and False values
            #     res_matrix = [
            #         actual[j].items() >= expected[i].items()
            #         for i in range(len(expected))
            #         for j in range(len(actual))
            #     ]
            #     # Sum all True values to compare with the amount of expected items
            #     res = sum(res_matrix) >= len(expected)
            # elif isinstance(actual, list):
            #     res_matrix = [
            #         actual[i].items() >= expected.items() for i in range(len(actual))
            #     ]
            #
            #     res = sum(res_matrix) >= 1
            # else:
            #     res = actual.items() >= expected.items()
        else:
            actual = (
                actual.get("data", actual.get("error", actual))
                if isinstance(actual, dict)
                else actual
            )
            expected = (
                expected.get("data", expected.get("error", expected))
                if isinstance(expected, dict)
                else expected
            )
            res = ops(actual, expected)

    except Exception:
        res = False

    if method == "not contains":
        res = not res

    if log:
        _log_payload(
            actual=actual,
            expected=expected,
            result=_softassertion(res, error_data_compare),
            msg=f"[{method.upper()}] {msg}",
            api_info=f"[{api_info!r}]" if api_info else None,
            check_ops=ops,
        )

    return res


check_payload_equals = functools.partial(
    __check_response_payload__, ops=operator.eq, method="equals"
)
check_payload_not_equals = functools.partial(
    __check_response_payload__, ops=operator.ne, method="not equals"
)
check_payload_contains = functools.partial(
    __check_response_payload__, ops=operator.contains, method="contains"
)
check_payload_not_contains = functools.partial(
    __check_response_payload__,
    method="not contains",
    ops=operator.contains,
)

del __check_response_payload__


def response_common_data(response: Response, **kwargs) -> DotDict | Response:
    if not isinstance(response, Response):
        return response

    try:
        json_data = response.json() if response.content else dict()
    except json.decoder.JSONDecodeError:
        return response

    return DotDict(
        data=json_data.get("data", {}),
        data_del=json_data.get("data_del", {}),
        error=json_data.get("error", {}),
        response_json=json_data,
        response=response,
        curl=convert_requests_to_curl(response, **kwargs),
        **{key: getattr(response, key) for key in dir(response) if "__" not in key},
        # json=response.json,
        # **vars(response),
    )


def handle_params_string(params):
    params_string = "?"
    for index, item in enumerate(params.items()):
        params_string += (
            f"{item[0]}={item[1]}" if index == 0 else f"&{item[0]}={item[1]}"
        )
    return params_string


def convert_requests_to_curl(*args, **kwargs):
    # Input: Response + Requests **kwargs
    _result, *_ = args if args else (dict(), None)
    _request_headers = dict()

    if args:
        _url = _result.request.url
        _method = _result.request.method
        _request_headers |= dict(_result.request.headers)
    else:
        _params = kwargs.get("params", dict())
        _url = kwargs.get("url", "") + (
            handle_params_string(_params) if _params else ""
        )
        _method = kwargs.get("method", "").upper()
        _request_headers |= kwargs.get("headers", dict()) or dict()

    if "dav" in _url:
        _request_headers["Content-Type"] = _request_headers.get("Content-Type", "") or "application/davsharing+xml"
    elif not kwargs.get("files", ""):
        _request_headers["Content-Type"] = _request_headers.get("Content-Type", "") or "application/json"

    cond_upload_file = ("file" in _url and _method == "POST")

    if not kwargs:
        if "dav" in _url:
            _kwargs = dict(data=_result.request.body)
        elif cond_upload_file:
            _request_body = (
                dict() if isinstance(_result.request.body, bytes)
                else _result.request.body
            )
            _kwargs = dict(
                data={item.split("=")[0]: item.split("=")[1] for item in _request_body.split("&")}
            ) if isinstance(_request_body, str) else dict(data=_request_body)
        else:
            _kwargs = dict(
                json=(
                    "" if not _result.request.body
                    else json.loads(_result.request.body.decode("utf8"))
                )
            )
    else:
        _kwargs = kwargs

    _request_body = (
        _kwargs.get("data", "")
        if "dav" in _url
        else json.dumps(_kwargs.get("json", dict()), indent=2)
    )
    _request_body = _request_body.decode("utf8") if isinstance(_request_body, bytes) else _request_body
    _data_raw = (
        "" if _request_body in ("", "{}") else f"\\\n --data-raw '{_request_body}'"
    )

    if _kwargs.get("files", "") or cond_upload_file:
        _form_list = [f"'{k}=\"{v}\"'" for k, v in _kwargs.get("data", "").items()] if _kwargs.get("data", "") else []
        _form_file = ""
        if _kwargs.get("files"):
            _file_dir = str(_kwargs["files"][0][1][1]).split("'")[1]
            _form_file = f"\\\n --form 'file=@\"{_file_dir}\"'"
        _form_info = "\\\n --form " + "\\\n --form ".join(_form_list)
        _data_raw = _form_file + (_form_info if _form_list else "")

    _curl_format = (
        "curl --location --request {method} '{url}'\\\n --header {headers} {data_raw}"
    )

    _headers_list = [
        f"'{k}: {v}'" for k, v in _request_headers.items() if k != "Content-Length"
    ]
    _headers = "\\\n --header ".join(_headers_list)
    _curl_result = _curl_format.format(
        method=_method, url=_url, headers=_headers, data_raw=_data_raw
    )
    return _curl_result


def attach_allure_execution(result, curl, username=""):
    path_url = result.request.path_url
    status_code = result.status_code
    reason = result.reason
    response_time = int(round(result.elapsed.total_seconds(), ndigits=3) * 1000)

    try:
        response_payload = json.dumps(result.json(), indent=2)
    except json.decoder.JSONDecodeError:
        response_payload = ""
        with suppress(UnicodeDecodeError):
            response_payload = result.content.decode("UTF-8")
        if not response_payload:
            response_payload = "Empty payload"
    except AttributeError:
        response_payload = "Empty payload"

    allure.attach(
        name=f"Request [{username}] [{result.request.method} {path_url}]",
        body=curl,
    )

    status_code_msg = f"[status {status_code} - {reason}]"
    response_time_msg = (
        f" [time {response_time}ms]" if response_time else ""
    )
    allure.attach(
        name=f"Response {status_code_msg}{response_time_msg}",
        body=response_payload,
    )

    allure.attach("", f'{"_" * 50}', allure.attachment_type.TEXT)


def handle_requests_encoding(resp: Response, encoding=""):
    cond_1 = encoding != ""
    cond_2 = any([
        (item in resp.request.url) for item in [
            "oauth2", "dav", "chime", "cdn", "wasabi", "download", "contact-avatar"
        ]
    ])
    if not cond_1 or cond_2:
        return resp

    cond_3 = resp.headers.get("Content-Encoding", "") == encoding
    if cond_3:
        raw_data = resp.raw.read()

        check_data_equals(
            resp.headers.get("Content-Encoding", ""),
            resp.request.headers.get("Accept-Encoding", ""),
            api_info="Content-Encoding"
        )

        if encoding == "gzip":
            decompress_data = gzip.decompress(raw_data)

            # Extract the last 8 bytes (gzip footer)
            footer = raw_data[-8:]

            # Read CRC32 checksum and original size from the footer
            original_checksum = int.from_bytes(footer[:4], byteorder='little')
            original_size = int.from_bytes(footer[4:], byteorder='little')

            # Compute the CRC32 checksum of the decompressed data
            computed_checksum = zlib.crc32(decompress_data) & 0xffffffff  # Ensure unsigned 32-bit integer

            results = [
                check_data_equals(
                    hex(computed_checksum),
                    hex(original_checksum),
                    api_info="Checksum"
                ),
                check_data_equals(
                    len(decompress_data),
                    original_size,
                    api_info="Original size"
                ),
            ]
            if not all(results):
                return False
        else:
            decompress_data = zlib.decompress(raw_data)

        size_unit = "B"
        size_raw = len(raw_data)
        size_dec = len(decompress_data)
        check_data_less_or_equals(
            1024, size_dec, api_info=f"Size data >= 1024"
        )
        if size_raw >= 1024:
            size_unit = "KB"
            size_raw = round(size_raw / 1024, ndigits=2)
            size_dec = round(size_dec / 1024, ndigits=2)
        check_data_less_or_equals(
            size_raw, size_dec, api_info=f"Size raw {size_raw}{size_unit}"
        )
        resp._content = decompress_data
    else:
        size_dec = len(resp.content)
        check_data_greater_than(
            1024, size_dec, api_info="Size data < 1024"
        )

    return resp


def check_common_data(f):
    @functools.wraps(f)
    def wrapper(
            *args, check_code=None, schema="", is_assert=False, **kwargs
    ):
        _step = kwargs.get("step", PREREQUISITE)
        # _check_code = kwargs.pop("check_code", None)
        # _schema = kwargs.pop("schema", "")

        # - before
        resp = f(*args, **kwargs)
        # - after
        result = response_common_data(resp, **kwargs)

        # Avoid when you check outside the function
        if _step and check_code:
            _auto_request_id = resp.request.headers.get("auto_request_id", "")
            _username = _auto_request_id.split("-floauto.")[-1]

            curl = convert_requests_to_curl(result, **kwargs)
            check_response(
                result,
                step=_step,
                check_code=check_code or 0,
                schema=schema,
                is_assert=is_assert,
                username=_username,
                curl=curl,
            )

        if int(resp.headers.get("RateLimit-Remaining", 3)) <= 2:
            _wait_time = int(resp.headers.get("RateLimit-Reset", 0))
            logger.info(f"... Waiting for {_wait_time} seconds until RateLimit reset")
            time.sleep(_wait_time)
        return result

    return wrapper


def show_requests_log(show_curl):
    def decorator(f):
        @functools.wraps(f)
        def wrapper(*args, **kwargs):
            _username = (
                kwargs.get("headers", {})
                .get("auto_request_id", "")
                .split("-floauto.")[-1]
            )
            curl_request = convert_requests_to_curl(**kwargs)
            if show_curl:
                logger.warning(f"Request cURL:\n{curl_request}")

            result = f(*args, **kwargs)

            url = result.request.url
            if result.history and "dav" not in url:
                result.request.prepare_url(kwargs["url"], kwargs.get("params", ""))
                result.request.headers.update(kwargs["headers"])
            path_url = result.request.path_url
            method = result.request.method
            reason = result.reason
            status_code = result.status_code
            response_time = int(round(result.elapsed.total_seconds(), ndigits=3) * 1000)

            # _skip_url = ["/dynamic-key"]
            # if path_url in _skip_url:
            #     return result

            request_payload = kwargs.get("json", dict()) or kwargs.get("data", dict())

            try:
                request_payload = (
                    json.dumps(request_payload, indent=2)
                    if kwargs.get("json", dict())
                    else request_payload
                )
                response_payload = json.dumps(result.json(), indent=2)
            except json.decoder.JSONDecodeError:
                response_payload = ""
                with suppress(UnicodeDecodeError):
                    response_payload = result.content.decode("UTF-8")
                if not response_payload:
                    response_payload = "Empty payload"
            except AttributeError:
                response_payload = "Empty payload"

            curl_result = convert_requests_to_curl(result, **kwargs)

            attach_allure_execution(result, curl_result, _username)

            logger.debug("-" * 20)
            logger.debug("Request info:")
            logger.debug(f"- User: {_username}")
            logger.debug(f"- Method: {method}")
            logger.debug(f"- Base URL: {url.replace(path_url, '')}")
            logger.debug(f"- Path URL: {path_url}")
            logger.debug("Response info:")
            logger.debug(f"- Status: {status_code} - {reason}")
            logger.debug(f"- Response time: {response_time}ms")
            logger.debug(
                f"- Response Headers:\n{json.dumps(dict(result.headers), indent=2)}"
            )
            logger.debug("+" * 20)
            logger.debug(f"Request cURL:\n{curl_result}")
            # logger.debug(
            #     f"Request Headers:\n{json.dumps(dict(result.request.headers), indent=2)}"
            # )
            # logger.debug(f"Request Payload:\n{request_payload}")
            logger.debug(f"Response Body:\n{response_payload}")

            return result

        return wrapper

    return decorator


def catch_server_error(encoding):
    def decorator(f):
        @functools.wraps(f)
        def wrapper(*args, **kwargs):
            retries = 6
            polling = 5

            for retry in range(retries):
                try:
                    _timeout = kwargs.pop("timeout", 300)
                    _stream = kwargs.pop("stream", (encoding != ""))
                    _step = kwargs.pop("step", PREREQUISITE)

                    _uuid = str(uuid.uuid1()).split("-")[0]
                    _request_time = datetime_util.timestamp(3)
                    _timestamp = "-" + str(int(_request_time * 1000))  # Time in millisecond

                    kwargs["headers"] = kwargs.get("headers", dict())
                    old_auto_request_id = kwargs["headers"].get("auto_request_id", "")
                    old_auto_request_id_split = old_auto_request_id.split("-")

                    _username_headers = (
                        ("-" + old_auto_request_id_split[-2] + "-" + old_auto_request_id_split[-1])
                        if "-floauto." in old_auto_request_id
                        else ""
                    )
                    kwargs["headers"]["auto_request_id"] = f"{_uuid}{_timestamp}{_username_headers}"

                    _username = _username_headers.split("-floauto.")[-1]
                    _method = kwargs.get("method", "")
                    _path = kwargs.get("url", "")

                    api_url = f"[{_method.upper()} {urllib.parse.urlparse(_path).path}]"
                    api_info = f"[{_step.capitalize().replace('_', ' ')}] [{_username}] {api_url}"

                    logger.info(f"{_request_icon} {api_info} [{_request_time}]")

                    # - before
                    resp = f(*args, **kwargs, timeout=_timeout, stream=_stream)
                    # - after

                    _status_code = resp.status_code
                    _response_time = int(round(resp.elapsed.total_seconds(), ndigits=3) * 1000)
                    _response_time_msg = f" [Time {_response_time}ms]" if _response_time else ""
                    _response_msg = f"[Status {_status_code} - {resp.reason}]{_response_time_msg}"
                    failed_status_code = 500
                    if _status_code >= failed_status_code:
                        logger.critical(f"{_failed_icon} {_response_msg}")
                        curl = convert_requests_to_curl(resp, **kwargs)
                        _log_curl(curl)
                        attach_allure_execution(resp, curl)
                        _softassertion(_status_code < failed_status_code, "Server error!")
                        time.sleep(polling)
                        continue
                        # assert status_code < failed_status_code, code_message
                    else:
                        logger.info(f"{_request_icon} {_response_msg}")

                    if _status_code == 429:
                        _wait_time = int(resp.headers.get("RateLimit-Reset", polling))
                        logger.info(f"... Waiting for {_wait_time} seconds until RateLimit reset")
                        time.sleep(polling)
                        continue

                    resp = handle_requests_encoding(resp, encoding)
                    if resp is False:
                        continue
                    return resp
                except (requests.exceptions.ConnectionError,):
                    # logger.critical(
                    #     f"{_failed_icon} [{kwargs['method'].upper()} {kwargs['url']}] "
                    #     f"Check status : {e}"
                    # )
                    # curl = convert_requests_to_curl(**kwargs)
                    # _log_curl(curl)
                    # logger.warning(f"Connection error CURL:\n{curl}")
                    time.sleep(polling)
                except (
                        requests.exceptions.ConnectTimeout,
                        requests.exceptions.ReadTimeout,
                ) as e:
                    logger.critical(
                        f"{_failed_icon} [{kwargs['method'].upper()} {kwargs['url']}] "
                        f"Check status : {e}"
                    )
                    curl = convert_requests_to_curl(**kwargs)
                    _log_curl(curl)
                    assert False, "Timed out error!"

        return wrapper

    return decorator


class XRequests(Request):
    @classmethod
    def request(cls, *args, **kwargs):
        return requests.request(*args, **kwargs)

    @classmethod
    def get(cls, *args, **kwargs):
        return requests.get(*args, **kwargs)

    @classmethod
    def post(cls, *args, **kwargs):
        resp = requests.post(*args, **kwargs)
        if resp.status_code < 400:
            time.sleep(0.3)
        return resp

    @classmethod
    def put(cls, *args, **kwargs):
        return requests.put(*args, **kwargs)

    @classmethod
    def delete(cls, *args, **kwargs):
        return requests.delete(*args, **kwargs)


if __name__ == "__main__":
    pass
