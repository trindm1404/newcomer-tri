import builtins
import functools
import logging
import re
import sys
import time
import uuid
from contextlib import contextmanager
from logging import Logger
from pathlib import Path

import allure
import allure_commons
import pytest
from tqdm import trange

from src.consts.project import PYTHON_CONFIG_LOG, ROOT_DIR
from src.utils import allure_util, file_util, json_util, response_util
from src.utils.logging_util import cli_logging_format

sys.path.append(f"{ROOT_DIR}/src/common")
pytest_plugins = [
    "oauth2_fixtures",
    "conferencing_fixtures",
    "real_time_fixtures",
    "chat_fixtures"
]

_logging = None
_loggingmsgs = []


# ------- #
# RUNTIME #
# ------- #


def pytest_configure(config):
    config.addinivalue_line("markers", "fixtures_definition: Mark test as debug to run")
    config.addinivalue_line("markers", "signup: Mark test will be signup")


def pytest_addoption(parser):
    general = parser.getgroup("General")
    general.addoption("--env", action="store", default="", help="Change config environment")
    general.addoption("--debuglog", action="store_true", default=False, help="Turn on debug log in cli")
    general.addoption("--user", action="store", default="", help="Support change user")
    general.addoption("--password", action="store", default="", help="Support generate password")

    benchmark = parser.getgroup("Benchmark")
    benchmark.addoption("--benchmark", action="store_true", default=False, help="Turn on benchmark response time")

    support = parser.getgroup("Support")
    support.addoption(
        "--device_uid",
        action="store",
        default=None,
        help="Config device_uid for testing",
    )
    support.addoption("--healthcheck", action="store_true", default=False, help="Health check server before testing")
    support.addoption("--fixtures_definition", action="store_true", help="Run fixtures_definition test")
    support.addoption("--clean_data", action="store_true", default=False, help="Turn on clean data")
    support.addoption("--clean_user", action="store_true", default=False, help="Turn on clean user")
    support.addoption("--time_clean", action="store", default=1, type=int, help="Days from now to clean data")
    support.addoption(
        "--percentile", action="store", default="300, 80", help="Config percentile values, k-th percentile(s)"
    )
    support.addoption("--flo_app", action="store", default="web", help="Config default app_id")
    support.addoption("--encoding", action="store", default="", help="Config encoding type in headers")
    support.addoption("--url_v4", action="store", default="", help="Config url v4 for framework")
    support.addoption("--url_admin", action="store", default="", help="Config url Admin for framework")
    support.addoption("--url_oauth2", action="store", default="", help="Config url Oauth2 for framework")
    support.addoption("--url_sabredav", action="store", default="", help="Config url Sabre dav for framework")
    support.addoption("--url_chime", action="store", default="", help="Config url Chime dav for framework")
    support.addoption("--curl", action="store_true", default=False, help="Log curl of requests")
    support.addoption("--send_mail", action="store_true", default=False, help="Turn on send email on dev environment")
    support.addoption("--amount", action="store", default=1, type=int, help="Amount of TCs")
    support.addoption("--real_objects", action="store_true", default=False, help="Create real object for TCs")
    support.addoption("--valid_objects", action="store_true", default=False, help="Create valid object for TCs")
    support.addoption("--user_prefix", action="store", default="auto763e90_", help="Prefix for get list user")

    worker = parser.getgroup("Worker")
    worker.addoption(
        "--retries", action="store", default=3, type=int, help="Retry to wait until worker's job is finished")
    worker.addoption(
        "--sleep", action="store", default=5, type=float, help="Time sleep in each retry")

    admin = parser.getgroup("Admin")
    admin.addoption("--gateway", action="store_true", default=False, help="Using admin_gateway url")

    email_report = parser.getgroup("Report")
    email_report.addoption("--report_to", action="store", help="List out emails to send report")
    email_report.addoption("--subject", action="store", help="Subject emails to send report")
    email_report.addoption("--allure_link", action="store", help="Link of allure report page")


@pytest.fixture(scope="session")
def runtime_profile(tmpdir_factory, request):
    """Runtime Profiles"""
    runtime_options = vars(request.config.option)
    runtime_options["private_directory"] = tmpdir_factory.getbasetemp()

    if not runtime_options["env"]:
        pytest.exit(r"Need to '--env=${config}' run tests")

    runtime_options["time_clean"] = (runtime_options["time_clean"] * 86400)

    runtimes = "user password".split()
    for runtime in runtimes:
        if not runtime_options[runtime]:
            del runtime_options[runtime]

    return dict(runtime_options)


def sort_order_file(item_list):
    """
    Sort the test cases in the file suite
    :param item_list:
    :return:
    """
    reordered_items = []
    order = ["last_modified", "post", "get", "put", "delete"]

    for item in item_list:
        # Extract information from the test case
        # package_name = item.module.__name__
        module_name = item.parent.parent.name
        test_name = item.parent.name

        method = next((method for method in order if method in test_name), None)
        order_by_method = order.index(method) if method else len(order)

        match test_name:
            case test_name if "delete" in test_name:
                order_by_method = order.index("delete")
            case test_name if "last_modified" in test_name:
                order_by_method = order.index("last_modified")

        reordered_items.append((order_by_method, module_name, item))

        # # Preserve the original order for other cases
        # reordered_items.append((0, module_name, item))

    reordered_items.sort(key=lambda x: (x[1], x[0]))

    return reordered_items


# ----------- #
# PYTEST HOOK #
# ----------- #
def pytest_collection_modifyitems(items):
    items[:] = [item[-1] for item in sort_order_file(items)]

    for item in items:
        # Using second word of test case to add marker
        marker = item.originalname.split("_")[1] if "_" in item.name else None
        marker_list = (
            marker_name.split(":")[0] if ":" in marker_name else marker_name
            for marker_name in item.config.inicfg.get("markers", "").split("\n")
        )
        # marker must be defined in file pytest.ini
        if marker in marker_list:
            item.add_marker(marker)

        # set marker for new_feature depends on env

        not_dev = ["not_run", "PT_187217898"]
        not_qa = not_dev + []
        not_staging = not_qa + ["PT_186297861"]
        not_prod = not_staging + []

        # create a dict of env to get value more easily
        test_env = dict(
            dev=not_dev,
            qa=not_qa,
            staging=not_staging,
            prod=not_prod
        )

        # get environment to avoid add too many markers
        env_list = [en for en in ["dev", "qa", "staging", "prod"] if en in item.config.getoption("--env")] or ["qa"]
        env_name = env_list[0]

        # add marker based on PT ticket and environment
        for ticket in not_prod:
            if item.get_closest_marker(ticket) and ticket in test_env.get(env_name, "qa"):
                item.add_marker("new_ticket")


def pytest_runtest_setup(item):
    print("\x00")  # print a non-printable character to break a new line on console
    fullname_testcase = item.originalname.split("_")
    if len(fullname_testcase) < 2:
        return
    name_testcase = " ".join(fullname_testcase[2::])
    if name_testcase:
        name_testcase = fullname_testcase[1].capitalize() + " - " + name_testcase[0].upper() + name_testcase[1:]
    else:
        name_testcase = fullname_testcase[1].capitalize()

    param_msg = ""
    if "parametrize" in item.keywords and hasattr(item, "callspec"):
        # retrieve the index, keys and values of the test (if parametrize is used)
        param_index = tuple(item.callspec.indices.values())[0]
        param_keys = tuple(item.callspec.indices.keys())
        param_values = item.get_closest_marker("parametrize").args[1][param_index]

        param_values = [param_values] if not isinstance(param_values, (tuple, list)) else param_values

        param_list = [
            f"{keys} = {repr(values) if values == '' else ('null' if values is None else values)}"
            for keys, values in zip(param_keys, param_values)
        ]

        param_msg = f" ({', '.join(param_list)})"

    item.name = f"{name_testcase}{param_msg}"

    for env_name in ["dev", "qa", "staging", "prod"]:
        if env_name in item.config.getoption("--env") and item.get_closest_marker(f"not_{env_name}"):
            pytest.skip(f"- This case can not run on {env_name} env")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    global _loggingmsgs
    report = (yield).get_result()

    if report.when == "call":
        allure_util.append_js(_loggingmsgs)
        allure_commons.plugin_manager.hook.add_description_html(test_description_html="<br />".join(_loggingmsgs))
        del _loggingmsgs[:]


@pytest.fixture(scope="session", autouse=True, name=str(uuid.uuid1()).split('-')[0])
def print_process_bar_time_sleep():
    def patch(f):
        @functools.wraps(f)
        def wrapper(*args, **kwargs):
            sleep, *_ = args
            if sleep > 1:
                for _ in trange(int(sleep), colour='green'):
                    f(1)  # sleep action
                result = f(0, **kwargs)
            else:
                result = f(sleep, **kwargs)

            return result

        return wrapper

    time.sleep = patch(time.sleep)


# ---------------- #
# SPECIAL FIXTURES #
# ---------------- #


@pytest.fixture(scope="session")
def logger() -> Logger:
    """Use log info to commandline"""
    global _loggingmsgs

    _logmsgs_icon = [response_util._passed_icon, response_util._warning_icon, response_util._failed_icon]
    _logmsgs_checking = ["check response", "check status", "check data"]
    _logmsgs_verify = ["verify data", "verify response data"]
    _logmsgs_error = ["error reason", "error curl"]
    _logmsgs_custom = _logmsgs_icon + _logmsgs_checking + _logmsgs_verify
    curl_icon = ""

    def _handle_log_custom(log_compare, logmsgs_custom, color="green", **kwargs):
        if [re_msgs := _v_msgs for _v_msgs in logmsgs_custom if _v_msgs in log_compare.lower()]:
            actual_title = log_compare.split(":", 1)[0] + (":" if ":" in log_compare else "")
            if re_msgs == "error curl":
                re_msgs = "error cURL"
            actual = " ".join(
                re.findall(f".*{re_msgs[0].upper() + re_msgs[1:]}[^$]+", log_compare)
            )
            actual = allure_util.custom_log_long_text(
                actual,
                actual_title,
                color=color,
                **kwargs
            )
            log_compare = f"{actual}"
        return log_compare

    def _handle_log_error(_logmsgs, _color):
        _logmsgs = _handle_log_custom(
            _logmsgs,
            _logmsgs_error,
            icon=curl_icon,
            max_chars=0,
            color=_color,
            icon_class="fa-angle-right",
        )
        return (
            "<div style='display: flex; flex-direction: row; margin-left: 25px'>"
            f"<div style='width: 100%;'>{_logmsgs}</div>"
            "</div>"
        )

    def patchlog(logmsgs_custom, color):
        def decorator(f):
            @functools.wraps(f)
            def wrapper(*args, **kwargs):
                *_, _logmsgs = args
                _color = color

                if _logmsgs is None:
                    return f(*args, **kwargs)

                if response_util._request_icon in str(_logmsgs).lower():
                    _loggingmsgs.append(
                        f'<div style="color:blue;margin-bottom:-12px;font-style:italic">{_logmsgs}</div>'
                    )
                    return f(*args, **kwargs)

                if any(_msgs in str(_logmsgs).lower() for _msgs in _logmsgs_error):
                    _logmsgs = _handle_log_error(_logmsgs, _color)
                    _loggingmsgs.append(
                        f'<div style="color:{_color};margin-bottom:-12px;">{_logmsgs}</div>'
                    )
                    return f(*args, **kwargs)

                if any(_msgs in str(_logmsgs).lower() for _msgs in logmsgs_custom):
                    _logmsgs = _handle_log_custom(
                        _logmsgs, logmsgs_custom, color=_color
                    )
                    _loggingmsgs.append(
                        f'<div style="color:{_color};margin-bottom:-12px;">{_logmsgs}</div>'
                    )
                    return f(*args, **kwargs)

                if "actual" in _logmsgs.lower():
                    expect_title = ". Expected:"
                    actual_title = ". Actual:"
                    expect = " ".join(re.findall("Expected[^$]+", _logmsgs))
                    actual = _logmsgs.replace(expect, "")
                    expect = (
                        (
                            allure_util.custom_log_long_text(
                                expect.replace("Expected:", expect_title),
                                expect_title,
                                "",
                                is_expand=False,
                                height="250px",
                                max_chars=50,
                                icon_class="fa-check",
                                color="green",
                            )
                        )
                        if expect
                        else ""
                    )
                    actual = allure_util.custom_log_long_text(
                        actual.replace("Actual:", actual_title),
                        actual_title,
                        "",
                        is_expand=False,
                        height="250px",
                        max_chars=50,
                        icon_class="fa-times",
                    )
                    _logmsgs = (
                        "<div class='textFailed' style='display: flex; flex-direction: row; margin-left: 25px'>"
                        f"<div style='width: 50%;'>{actual}</div>"
                        f"<div style='width: 50%;'>{expect}</div>"
                        "</div>"
                    )

                    _logmsgs_resp_time = ["ms", "millisecond"]
                    if any(
                        _msgs in str(_logmsgs).lower() for _msgs in _logmsgs_resp_time
                    ):
                        _loggingmsgs.append(
                            f'<div style="color:{_color};margin-bottom:-12px;">{_logmsgs}</div>'
                        )
                    else:
                        _loggingmsgs.append(
                            f'<div class="stepFailed" style="color:{_color};margin-bottom:-12px;">{_logmsgs}</div>'
                        )
                    return f(*args, **kwargs)

                _loggingmsgs.append(
                    f'<div style="margin-bottom:-12px;font-weight:700;">{_logmsgs}</div>'
                )
                return f(*args, **kwargs)

            return wrapper

        return decorator

    _logger = logging.getLogger(PYTHON_CONFIG_LOG)

    _logger.info = patchlog(
        _logmsgs_custom, "green"
    )(_logger.info)
    _logger.warning = patchlog(
        _logmsgs_custom + _logmsgs_error, "orange"
    )(_logger.warning)
    _logger.critical = patchlog(
        _logmsgs_custom + _logmsgs_error, "red"
    )(_logger.critical)

    return _logging


@pytest.fixture(scope="session", autouse=True, name=str(uuid.uuid1()).split('-')[0])
def allure_step():
    global _loggingmsgs

    def patch(f):
        @functools.wraps(f)
        @contextmanager
        def wrapper(*args, **kwargs):
            title = kwargs.get("title") or args[0]
            _loggingmsgs.append(
                f'''
                <div class="step descriptionStep">
                    <div class="step__title step__title_hasContent long-line">
                        <span class="step__arrow block__arrow">
                            <span class="fa fa-chevron-right fa-fw text_status_passed"></span>
                        </span>
                        <div class="step__name">{title}</div>
                        <span class="step-row__control">
                            <span class="fa fa-fw iconStatus fa-check text_status_passed"></span>
                        </span>
                    </div>
                    <div class="step__content">
                '''
            )
            _logger = logging.getLogger(PYTHON_CONFIG_LOG)
            _logger.info(title)
            with f(*args, **kwargs):
                yield
            _loggingmsgs.append("</div></div>")

        return wrapper

    allure.step = patch(allure.step)


@pytest.fixture(scope="session", autouse=True, name=str(uuid.uuid1()).split('-')[0])
def runtime_session(runtime_profile, config):
    """Runtime session handling"""
    global _logging
    setattr(builtins, "flo_benchmark", runtime_profile["benchmark"])
    flo_avg_res_time = int(config["avg_res_time"] * 1000)
    flo_max_res_time = int(config["max_res_time"] * 1000)
    setattr(builtins, "flo_avg_res_time", flo_avg_res_time)
    setattr(builtins, "flo_max_res_time", flo_max_res_time)
    _logging = cli_logging_format(runtime_profile["debuglog"])


# ------- #
# SESSION #
# ------- #


def pytest_sessionfinish(session):
    allurereport_dir = session.config.getoption("allure_report_dir")

    if not allurereport_dir:
        return

    single_test = ["percentile", "worker", "summary"]
    msg_response_time = ["Check response time", "Verify response time"]
    msg_error_ignore = ["Error reason", "Error cURL"]
    passed_attach_files = []
    failed_attach_files = []
    for file_path in Path(allurereport_dir).glob("*-result.json"):
        # Read each json object
        json_obj = json_util.load(file_path)

        # Customize parent suite and suite
        json_obj["labels"] = allure_util.cook_labels(
            json_obj.get("labels", []), json_obj["name"].lower(), single_test)

        # Remove attach log if status is passed
        allure_util.remove_passed_attach_log(json_obj, passed_attach_files, failed_attach_files)

        # This condition will be removed after all TCs are migrated
        if any(x in json_obj.get("descriptionHtml", "") for x in msg_response_time):
            highest_resp_time = allure_util.get_highest_response_time(
                json_obj.get("descriptionHtml", "")
            )

            # Change duration to the highest response time or None
            json_obj["start"] = json_obj["stop"] - highest_resp_time if highest_resp_time > 0 else None

            # Customize tests failed by response time to Allure Unknown status
            # Will not change status if test is failed by other reasons
            failed_by_others = [
                line
                for line in re.split("<br />", json_obj.get("descriptionHtml", ""))
                if "✘" in line and all([x not in line for x in msg_response_time + msg_error_ignore])
            ]

            flo_avg_res_time = getattr(builtins, "flo_avg_res_time")
            flo_max_res_time = getattr(builtins, "flo_max_res_time")
            if json_obj["status"] == "passed" and len(failed_by_others) == 0:
                match highest_resp_time:
                    case highest_resp_time if flo_avg_res_time <= highest_resp_time < flo_max_res_time:
                        json_obj["status"] = "skipped"
                    case _ if highest_resp_time >= flo_max_res_time:
                        json_obj["status"] = "unknown"
        else:
            json_obj["start"] = json_obj["stop"] = None

        # Write the modified json object
        json_util.dump(file_path, json_obj)

    for file in Path(allurereport_dir).glob("*"):
        if ("-result.json" in file.name) or (file.name in failed_attach_files):
            continue
        # if ("-container.json" in file.name) or (file.name in passed_attach_files):
        if ("-container.json" in file.name):
            file_util.delete_file(ROOT_DIR / file)

    print()  # empty line
    print("Customize Allure test results")
    print("‣ Remove unnecessary labels and logs in test result")
    print("‣ Change duration to highest response time")
    print("‣ Customize tests failed by response time")
    print("‣ Remove Set up & Tear down info in Execution")
