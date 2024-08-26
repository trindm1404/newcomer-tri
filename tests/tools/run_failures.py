import json
import os
from pathlib import Path

import allure

from src.consts.project import ROOT_DIR

pytestmark = [
    allure.parent_suite("Tools"),
    allure.suite("Run failures")
]

"""
* Usage *
1. Login Jenkins and download allure-report.zip of the build
2. Move and unzip allure-report into the project
3. Config path, allure_folder and allure_rerun (optional)
4. Run test_run_failures function
"""

path = ROOT_DIR  # path to allure-report folder
allure_folder = "allure-report-1"  # allure-report folder name
allure_rerun = allure_folder.replace("allure-report", "allure-results-retry")  # allure-results folder name when re-run


def test_run_failures(logger, runtime_profile):
    env = get_env_from_allure_report(allure_folder) or runtime_profile["env"]  # Get env from the report (or command)
    statistic = get_data_from_allure_report(allure_folder)
    failures = []
    for item in statistic:
        if item.get("status", None) == "failed":
            # test_target = item["fullName"].split("#")
            # test_dir = test_target[0].replace(".", "/") + ".py"
            # test_name = "::" + test_target[1]
            failures.append(str(path / item["fullName"].replace(".", "/").replace("#", ".py::")))
    if not failures:
        logger.info("There is no failure")
        return
    failures = set(failures)

    path_rerun = str(path / allure_rerun)

    # Remove old allure-results folder
    command_rm = f"rm -rf {str(path / allure_rerun)}"
    print(command_rm)
    os.system(command_rm)

    # Re-run all fail test cases (not include cases failed by response time)
    command = f"pytest {' '.join(failures)} --env={env.lower()} --alluredir={path_rerun}"
    print(command)
    os.system(command)

    # Open allure-results
    command_serve = f"allure serve {path_rerun}"
    print(command_serve)
    os.system(command_serve)


def get_env_from_allure_report(allure_file):
    env = ""

    for file in Path(path).glob(allure_file):
        for file_json in Path(f"{path}/{file.name}/widgets").glob("environment.json"):
            with open(file_json) as f:
                data_json = json.load(f)
            for item in data_json:
                if item["name"] == "Environment":
                    env = item["values"][0]

    return env


def get_data_from_allure_report(allure_file):
    statistic = []

    for file in Path(path).glob(allure_file):
        for file_json in Path(f"{path}/{file.name}/data/test-cases").glob("*.json"):
            with open(file_json) as f:
                data_json = json.load(f)
            statistic.append(data_json)

    return statistic
