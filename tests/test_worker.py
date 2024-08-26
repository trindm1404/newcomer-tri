import datetime
import functools
import json
import operator
from pathlib import Path

from src.consts.project import ROOT_DIR
from src.utils import datetime_util, response_util

path = ROOT_DIR


def duration_format(total_seconds):
    hours = total_seconds // 3600
    minutes = total_seconds // 60
    seconds = total_seconds - (minutes * 60)
    if hours:
        duration = f"{hours}h {minutes}m {seconds}s"
    elif not hours and minutes:
        duration = f"{minutes}m {seconds}s"
    else:
        duration = f"{seconds}s"
    return duration


def test_worker(logger, request):
    retries = float(request.config.getoption("--retries"))
    sleep = request.config.getoption("--sleep")
    percentile = request.config.getoption("--percentile") or "300, 80"
    benchmark = percentile.split(",")[0] or 300
    benchmark = int(benchmark)
    waiting = sleep * retries
    lines = get_allure_link(logger)
    statistic = get_data_from_allure_report()
    total = int(functools.reduce(operator.add, [item["total"] for item in statistic]))
    passed = int(functools.reduce(
        operator.add,
        [item["passed"] + item["unknown"] + item["skipped"] for item in statistic],
    ))

    logger.info(f"- Worker: {' '.join(lines[0].split('_')).strip().capitalize()}")
    now = datetime_util.get_current_date('%d-%m-%Y', datetime.timezone(datetime.timedelta(hours=7)))
    logger.info(f"- Date: {now}")
    timeline = get_timeline(logger)
    if timeline:
        start_time = datetime.datetime.strptime(timeline[0].strip(), "%a %b %d %H:%M:%S UTC %Y") + datetime.timedelta(
            hours=7)
        end_time = datetime.datetime.strptime(timeline[1].strip(), "%a %b %d %H:%M:%S UTC %Y") + datetime.timedelta(
            hours=7)
        duration = datetime_util.pretty_time((end_time - start_time).seconds)
        logger.info(f"- Timeline: {start_time.strftime('%H:%M:%S')} - {end_time.strftime('%H:%M:%S')} ({duration})")

    logger.info(f"- Total test cases: {statistic[0]['total']}")
    logger.info(f"- Run times: {len(lines) - 2}")
    logger.info(
        f"- Waiting for worker: {int(waiting) if float(waiting).is_integer() else waiting}s"
    )
    pass_rates = round(passed / total * 100, ndigits=2)
    if pass_rates == 100:
        logger.info(f"  ✅ Pass Rates: <b>{pass_rates}%</b>")
    else:
        logger.info(f"  ❌ Pass Rates: <b>{pass_rates}%</b>")
    response_util.check_data_equals(pass_rates, 100)
    logger.info("-" * 20)
    logger.info(f"Please see the allure result link for {len(lines) - 2} runs below:")
    statistic = sorted(statistic, key=lambda k: k["index"])
    lines = lines[2:]
    for i in range(len(lines)):
        allure = statistic[i]
        line = repr(lines[i]).replace("'", "").replace("\\n", "")
        logger.info(
            rf'{i + 1}/ <a href="{line}">{line}</a> (Passed: {allure["passed"]} - Failed: '
            rf'{allure["failed"] + allure["broken"]} - {benchmark}ms: {allure["skipped"] + allure["unknown"]})'
        )


def get_timeline(logger):
    try:
        with open(path / "allure-info.txt") as f:
            return f.readlines()
    except FileNotFoundError:
        logger.info("Running with run times mode")
        return ""


def get_data_from_allure_report():
    statistic = []
    for file in Path(path).glob("allure-report-*"):
        for file_json in Path(f"{path}/{file.name}/widgets").glob("summary.json"):
            with open(file_json) as f:
                data_json = json.load(f)
            index = file.name.split("-")[-1].strip()
            data_json["statistic"]["index"] = int(index)
            statistic.append(data_json["statistic"])

    return statistic


def get_allure_link(logger):
    logger.info("-" * 20)
    with open(path / "allure-link.txt") as f:
        return f.readlines()
