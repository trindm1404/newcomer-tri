import datetime
import sys
from pathlib import Path

import pytest

from src.obj.email_info import EmailInfo
from src.utils import DotDict, datetime_util, file_util, json_util, string_util
from src.utils.email_util import SmtpServer

PROJECT_ROOT = str(Path(__file__).parent.parent)
EMAIL_ROOT = f"{PROJECT_ROOT}/tests"
PYTEST_RESULT_FILE = "summary.json"
JENKINS_RESULT_PATH = "/allure-report/source/%s/"


@pytest.fixture(scope="session")
def statistics():
    allure_summary_dir = f"{PROJECT_ROOT}/allure-report/widgets"
    statistic = {}
    for file in Path(allure_summary_dir).glob(PYTEST_RESULT_FILE):
        file_data = json_util.load(file)
        statistic = file_data["statistic"]
        statistic["duration"] = file_data["time"].get("duration", 0) / 1000
        statistic["start_time"] = file_data["time"].get("start", 0) / 1000
        statistic["stop_time"] = file_data["time"].get("stop", 0) / 1000

    return DotDict(statistic)


def test_send_allure_email(data, logger, runtime_profile, statistics):
    if statistics.failed == statistics.broken == statistics.unknown == 0:
        sign = "✅"
    elif statistics.failed == statistics.broken == 0 and (statistics.unknown > 0 or statistics.skipped > 0):
        sign = "⚠️"
    else:
        sign = "❌"
    env_conf = dict(conf.split("=") for conf in sys.argv if "=" in conf)  # parse env arguments
    allure_link = env_conf["--allure_link"] if "--allure_link" in env_conf else ""
    timezone = datetime.timezone(datetime.timedelta(hours=7))
    report_date_subject = datetime_util.convert_timestamp_to_local_time(
        statistics.start_time, timezone=timezone, output_format="%b %-d"
    )
    report_date = datetime_util.convert_timestamp_to_local_time(
        statistics.start_time, timezone=timezone, output_format="%b %-d, %Y"
    )
    start_time = datetime_util.convert_timestamp_to_local_time(statistics.start_time, timezone=timezone)
    stop_time = datetime_util.convert_timestamp_to_local_time(statistics.stop_time, timezone=timezone)
    pass_rate = round((statistics.passed / statistics.total) * 100, 2)
    skipped_rate = round((statistics.skipped / statistics.total) * 100, 2)
    unknown_rate = round((statistics.unknown / statistics.total) * 100, 2)
    broken_rate = round((statistics.broken / statistics.total) * 100, 2)
    pass_deg = pass_rate / 100 * 360
    skipped_deg = (pass_rate + skipped_rate) / 100 * 360
    unknown_deg = (pass_rate + skipped_rate + unknown_rate) / 100 * 360
    broken_deg = (pass_rate + skipped_rate + unknown_rate + broken_rate) / 100 * 360
    pass_rate_str = (str(pass_rate).replace(".0", "") if str(pass_rate).endswith(".0") else str(pass_rate))
    email_subject = (runtime_profile["subject"] if runtime_profile["subject"] else data.subject)
    email_subject = f"{sign} {email_subject % report_date_subject} [{pass_rate_str}%]"
    report_to = runtime_profile["report_to"]
    template = file_util.read_file_html(f"{PROJECT_ROOT}/resources/template/body_content_pie.html")
    html = template.format(
        report_date=report_date,
        start_time=start_time,
        stop_time=stop_time,
        duration=datetime_util.pretty_time(statistics.duration),
        total_tests=statistics.total,
        pass_rate=pass_rate_str,
        num_pass=statistics.passed,
        num_fail_total=(statistics.failed + statistics.broken + statistics.skipped + statistics.unknown),
        num_failed_by_function=statistics.failed,
        num_failed_by_broken=statistics.broken,
        num_failed_by_perf=statistics.unknown,
        num_failed_by_known_bug=statistics.skipped,
        pass_deg=pass_deg,
        skipped_deg=skipped_deg,
        unknown_deg=unknown_deg,
        broken_deg=broken_deg,
        allure_link=allure_link,
    )

    smtp_info = (
        data.sender_email,
        string_util.decode_base64(data.sender_password),
        data.outgoing_server_smtp,
        data.outgoing_server_port,
    )
    email_info = EmailInfo(smtp_info[0], report_to, subject=email_subject, content=html)

    with SmtpServer(*smtp_info) as _smtp:
        _smtp.send(email_info, multipart="html")
