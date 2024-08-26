import datetime
import sys
from pathlib import Path

from src.consts.project import ROOT_DIR
from src.obj.email_info import EmailInfo
from src.utils import DotDict, datetime_util, file_util, json_util, string_util
from src.utils.email_util import SmtpServer

PROJECT_ROOT = str(Path(__file__).parent.parent)
EMAIL_ROOT = f"{PROJECT_ROOT}/tests"
PYTEST_RESULT_FILE = "summary.json"

worker_html = """
    <a class="table__row" href="{link}"
       style="display: flex; border-bottom: 1px solid #eceff1; text-decoration: none; color: #000;">
        <div class="table__col" style="font-size: 13px; line-height: 1.5em; padding: 10px 15px; flex: 1;
        word-break: break-word;">
            {name}
        </div>
        <div class="table__col" style="line-height: 1.5em; padding: 10px 15px; flex: 2;">
            <div class="bar"
            style="height: 18px;
            overflow: hidden;
            border-radius: 3px;
            background: #eee;
            display: inline-flex;
            width: 100%;">
                <div class="bar__fill bar__fill_status_failed"
                     style="background: #fd5a3e;
                     height: 18px;
                     overflow: hidden;
                     display: inline-block;
                     text-align: center;
                     color: #fff;
                     font-size: 12px;
                     line-height: 18px;
                     width: 0;
                     flex-grow: {failed};">
                    {failed}
                </div>
                <div class="bar__fill bar__fill_status_broken"
                     style="background: #ffd050;
                     height: 18px;
                     overflow: hidden;
                     display: inline-block;
                     text-align: center;
                     color: #fff;
                     font-size: 12px;
                     line-height: 18px;
                     width: 0;
                     flex-grow: {broken};">
                    {broken}
                </div>
                <div class="bar__fill bar__fill_status_passed"
                     style="background: #97cc64;
                     height: 18px;
                     overflow: hidden;
                     display: inline-block;
                     text-align: center;
                     color: #fff;
                     font-size: 12px;
                     line-height: 18px;
                     width: 0;
                     flex-grow: {passed};">
                    {passed}
                </div>
                <div class="bar__fill bar__fill_status_skipped"
                     style="background: #aaa;
                     height: 18px;
                     overflow: hidden;
                     display: inline-block;
                     text-align: center;
                     color: #fff;
                     font-size: 12px;
                     line-height: 18px;
                     width: 0;
                     flex-grow: {skipped};">
                    {skipped}
                </div>
                <div class="bar__fill bar__fill_status_unknown"
                     style="background: #d35ebe;
                     height: 18px;
                     overflow: hidden;
                     display: inline-block;
                     text-align: center;
                     color: #fff;
                     font-size: 12px;
                     line-height: 18px;
                     width: 0;
                     flex-grow: {unknown};">
                    {unknown}
                </div>
            </div>
        </div>
    </a>
"""


def get_allure_link(logger):
    logger.info("-" * 20)
    with open(ROOT_DIR / "allure-link.txt") as f:
        return f.readlines()


def statistics(allure_name="allure-report"):
    statistic = {}
    allure_summary_dir = f"{PROJECT_ROOT}/{allure_name}/widgets"
    for file in Path(allure_summary_dir).glob(PYTEST_RESULT_FILE):
        file_data = json_util.load(file)
        statistic = file_data["statistic"]
        statistic["duration"] = file_data["time"].get("duration", 0) / 1000
        statistic["start_time"] = file_data["time"]["start"] / 1000
        statistic["stop_time"] = file_data["time"]["stop"] / 1000

    return DotDict(statistic)


def test_send_allure_email(data, logger, runtime_profile):
    worker_link = {item.strip().split("/")[-1]: item.strip() for item in get_allure_link(logger)}
    worker_name = list(worker_link.keys())

    stats_root = statistics()
    if stats_root.failed == stats_root.broken == stats_root.unknown == 0:
        sign = "✅"
    elif stats_root.failed == stats_root.broken == 0 and (
            stats_root.unknown > 0 or stats_root.skipped > 0):
        sign = "⚠️"
    else:
        sign = "❌"
    report_to = runtime_profile["report_to"]
    env_conf = dict(conf.split("=") for conf in sys.argv if "=" in conf)  # parse env arguments
    allure_link = env_conf["--allure_link"] if "--allure_link" in env_conf else ""
    timezone = datetime.timezone(datetime.timedelta(hours=7))
    report_date_subject = datetime_util.convert_timestamp_to_local_time(
        stats_root.start_time, timezone=timezone, output_format="%b %-d"
    )
    report_date = datetime_util.convert_timestamp_to_local_time(
        stats_root.start_time, timezone=timezone, output_format="%b %-d, %Y"
    )
    start_time = datetime_util.convert_timestamp_to_local_time(
        stats_root.start_time, timezone=timezone
    )
    stop_time = datetime_util.convert_timestamp_to_local_time(
        stats_root.stop_time, timezone=timezone
    )
    total_tests = stats_root.total - 1
    num_pass = stats_root.passed - 1
    pass_rate = round((num_pass / total_tests) * 100, 2)
    skipped_rate = round((stats_root.skipped / total_tests) * 100, 2)
    unknown_rate = round((stats_root.unknown / total_tests) * 100, 2)
    broken_rate = round((stats_root.broken / total_tests) * 100, 2)
    pass_deg = pass_rate / 100 * 360
    skipped_deg = (pass_rate + skipped_rate) / 100 * 360
    unknown_deg = (pass_rate + skipped_rate + unknown_rate) / 100 * 360
    broken_deg = (pass_rate + skipped_rate + unknown_rate + broken_rate) / 100 * 360
    pass_rate_str = (
        str(pass_rate).replace(".0", "")
        if str(pass_rate).endswith(".0")
        else str(pass_rate)
    )
    email_subject = (
        runtime_profile["subject"] if runtime_profile["subject"] else data.subject
    )
    email_subject = f"{sign} {email_subject % report_date_subject} [{pass_rate_str}%]"

    template = file_util.read_file_html(
        f"{PROJECT_ROOT}/resources/template/body_content_worker_pie.html"
    )
    worker_list = ""
    for worker in worker_name:
        stats = statistics(f"allure-report-{worker}")
        worker_list += worker_html.format(
            link=worker_link[worker], name=' '.join([item.capitalize() for item in worker.split("_")]),
            failed=stats.failed, broken=stats.broken, passed=stats.passed, skipped=stats.skipped, unknown=stats.unknown,
        )

    html = template.format(
        report_date=report_date,
        start_time=start_time,
        stop_time=stop_time,
        duration=datetime_util.pretty_time(stats_root.duration),
        total_tests=total_tests,
        pass_rate=pass_rate_str,
        num_pass=num_pass,
        num_fail_total=(
                stats_root.failed
                + stats_root.broken
                + stats_root.skipped
                + stats_root.unknown
        ),
        num_failed_by_function=stats_root.failed,
        num_failed_by_broken=stats_root.broken,
        num_failed_by_perf=stats_root.unknown,
        num_failed_by_known_bug=stats_root.skipped,
        pass_deg=pass_deg,
        skipped_deg=skipped_deg,
        unknown_deg=unknown_deg,
        broken_deg=broken_deg,
        allure_link=allure_link,
        total_worker=len(worker_name),
        worker_list=worker_list,
    )

    smtp_info = (
        data.sender_email,
        string_util.decode_base64(data.sender_password),
        data.outgoing_server_smtp,
        data.outgoing_server_port
    )
    email_info = EmailInfo(smtp_info[0], report_to, subject=email_subject, content=html)

    with SmtpServer(*smtp_info) as _smtp:
        _smtp.send(email_info, multipart="html")
