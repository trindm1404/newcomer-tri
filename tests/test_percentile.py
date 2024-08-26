import builtins
import json
from pathlib import Path

import numpy
import pytest_check

from src.consts.project import ROOT_DIR

path = ROOT_DIR
_passed_icon = "✓"
_failed_icon = "✘"


def test_percentile(logger, request):
    percentile = request.config.getoption("--percentile") or "300, 80"
    benchmark = percentile.split(",")[0] or 300
    percentile = percentile.split(",")[1] if "," in percentile else 80
    percentile = int(percentile)
    benchmark = int(benchmark)

    label = ""
    data_set = []
    label, data_set, statistic = get_data_from_allure_report(label, data_set)

    data_set = sorted(data_set)
    logger.info(f"- Environment: {request.config.getoption('--env').upper()}")
    logger.info(f"- API: {label}")
    logger.info(f"- Total item dataset: {len(data_set)}")
    logger.info(f"- Dataset = {data_set}")
    percentile_result = numpy.percentile(a=data_set, q=percentile, method="nearest")
    logger.info(f"- Position in dataset: {data_set.index(percentile_result) + 1}")
    logger.info(f"- {percentile}th Percentile: <b>{percentile_result}ms</b>")

    if _softassertion(percentile_result < benchmark):
        printlog = logger.info
        icon = _passed_icon
    else:
        printlog = logger.warning
        icon = _failed_icon
    log = f"{icon} Verify {percentile}th Percentile (< {benchmark}ms): <b>{percentile_result}ms</b>"
    printlog(log)

    get_allure_link(logger, statistic)


def _assertion(cond):
    assert cond


_softassertion = pytest_check.check_func(_assertion)


def get_data_from_allure_report(label, data_set):
    statistic = []
    for file in Path(path).glob("allure-report-*"):
        for file_json in Path(f"{path}/{file.name}/widgets").glob("summary.json"):
            with open(file_json) as f:
                data_json = json.load(f)
            index = file.name.split("-")[-1].strip()
            data_json["statistic"]['index'] = int(index)
            statistic.append(data_json["statistic"])

        for file_json in Path(f"{path}/{file.name}/data/test-cases").glob("*.json"):
            with open(file_json) as f:
                data = json.load(f)

            if not label:
                label = [label_item["value"] for label_item in data["labels"] if label_item["name"] == "suite"][0]

            if data.get("time", ""):
                duration = data["time"]["duration"]
                data_set.append(duration)

    return label, data_set, statistic


def get_allure_link(logger, statistic):
    logger.info("-" * 20)
    with open(path / "allure-link.txt") as f:
        lines = f.readlines()

    logger.info(f"Please see the allure result link for {len(lines)} runs below:")
    statistic = sorted(statistic, key=lambda k: k['index'])
    for i in range(len(lines)):
        allure = statistic[i]
        line = repr(lines[i]).replace("'", "").replace("\\n", "")
        logger.info(
            rf'{i + 1}/ <a href="{line}">{line}</a> (Passed: {allure["passed"]} '
            rf'- Failed: {allure["failed"] + allure["broken"]} '
            rf'- {getattr(builtins, "flo_avg_res_time")}ms: {allure["skipped"] + allure["unknown"]})')
