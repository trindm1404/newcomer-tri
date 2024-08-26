import json
import os
import pathlib
from pathlib import Path

import allure
import numpy
import pytest
import pytest_check

from src.consts.project import JENKINS_REPORTS

pytestmark = [
    allure.parent_suite("Tools"),
    allure.suite("Percentile")
]


def _assertion(cond, msg):
    assert cond, msg


_softassertion = pytest_check.check_func(_assertion)

path = JENKINS_REPORTS

agent_ip = dict(
    qa="13.215.71.87",
    staging=""
)

job_name = "benchmark-api-4.1-qa"
job_folder = f"jenkins-{job_name}"
job_dir = f"/var/www/allure/{job_name}"
build_start = "13"
build_end = "17"
build_string = "{" + f"{build_start}..{build_end}" + "}"


def test_download_allure_report_from_server(runtime_profile):
    if not pathlib.Path.is_dir(JENKINS_REPORTS):
        pathlib.Path.mkdir(JENKINS_REPORTS)
    command = f"rsync -avz 'jenkins@{agent_ip[runtime_profile['env']]}:{job_dir}-{build_string}' {JENKINS_REPORTS}"
    os.system(command)


def test_get_api_from_file(logger):
    statistic = get_data_from_allure_report(f"{job_folder}-*")
    suites = collect_response_time(statistic)
    api_list = []

    for suite, value in suites.items():
        my_keys = list(value.keys())
        my_keys.sort()
        sorted_dict = {i: value[i] for i in my_keys}
        for ep in sorted_dict.keys():
            api_list.append(f"{ep}")

    logger.info(f"{api_list}")


api_data = [
    'GET /collections', 'POST /collections', 'POST /collections/delete', 'PUT /collections', 'GET /histories',
    'POST /histories', 'POST /histories/delete', 'GET /kanban-cards', 'POST /kanban-cards', 'POST /kanban-cards/delete',
    'GET /kanbans', 'POST /kanbans', 'POST /kanbans/delete', 'PUT /kanbans', 'GET /linked-collection-objects',
    'POST /linked-collection-objects', 'POST /linked-collection-objects/delete', 'GET /linked-objects',
    'POST /linked-objects', 'POST /linked-objects/delete', 'GET /suggested-collections', 'POST /suggested-collections',
    'POST /suggested-collections/delete', 'PUT /suggested-collections', 'GET /system-collections',
    'POST /system-collections', 'POST /system-collections/delete', 'PUT /system-collections', 'GET /trashes',
    'POST /trashes', 'POST /trashes/delete', 'POST /trashes/recover', 'GET /call-history', 'POST /call-history',
    'POST /call-history/delete', 'GET /conference/valid-token', 'GET /conference', 'POST /conference',
    'POST /conference/delete', 'PUT /conference', 'GET /conference-history', 'POST /conference-history',
    'POST /conference-history/delete', 'POST /conference-history/reply', 'PUT /conference-history',
    'GET /conference-members', 'POST /conference-members', 'PUT /conference-members', 'PUT /conference-members/remove',
    'POST /conference/reply-invite', 'POST /conference/send-invite', 'GET /trackings', 'POST /trackings',
    'POST /trackings/delete', 'PUT /trackings', 'GET /manual-rules', 'Manual Rules Executes', 'POST /manual-rules',
    'POST /manual-rules/delete', 'PUT /manual-rules', 'GET /metadata-emails', 'POST /metadata-emails',
    'POST /metadata-emails/delete', 'PUT /metadata-emails', 'GET /collection-icons', 'GET /devicetoken',
    'POST /devicetoken', 'POST /devicetoken/delete', 'POST /devicetoken/send-invite', 'PUT /devicetoken',
    'GET /api-last-modified', 'PUT /api-last-modified', 'GET /dynamic-key', 'POST /changepass', 'POST /checkemail',
    'POST /refresh', 'POST /resetpass', 'POST /revoke', 'POST /signup', 'POST /token', 'GET /clouds', 'POST /clouds',
    'POST /clouds/delete', 'PUT /clouds', 'GET /credential', 'GET /credential/salt', 'POST /credential',
    'POST /credential/delete', 'PUT /credential', 'GET /urls', 'POST /urls', 'POST /urls/delete', 'PUT /urls',
    'GET /contact-avatar', 'GET /files', 'GET /files/download', 'POST /files', 'POST /files/delete',
    'GET /recent-objects', 'POST /recent-objects', 'POST /recent-objects/delete', 'GET /setting', 'PUT /setting',
    'GET /platform-setting', 'POST /platform-setting', 'PUT /platform-setting', 'GET /third-party-account',
    'POST /third-party-account', 'POST /third-party-account/delete', 'PUT /third-party-account', 'GET /user/profile',
    'POST /user/terminate', 'PUT /user/profile', 'GET /collections-member', 'PUT /collections-member/leave-share',
    'GET /collection-comments', 'POST /collection-comments', 'POST /collection-comments/delete',
    'PUT /collection-comments', 'GET /file-member', 'GET /file-member/download', 'GET /files-comment/download',
    'POST /files-comment/delete', 'POST /files-comment/upload', 'GET /collection-histories',
    'POST /collection-histories', 'POST /collection-histories/delete', 'GET /kanbans', 'POST /kanbans',
    'POST /kanbans/delete', 'PUT /kanbans', 'GET /linked-collection-object-members',
    'POST /linked-collection-object-members', 'POST /linked-collection-object-members/delete',
    'GET /collection-notifications', 'PUT /collection-activities', 'GET /share-members', 'GET /share-members/member',
    'POST /share-members', 'PUT /share-members', 'PUT /share-members/status', 'PUT /share-members/un-share',
    'GET /collections-instance-member', 'POST /collections-instance-member', 'POST /collections-instance-member/delete',
    'PUT /collections-instance-member', 'POST /trash-members', 'POST /trashes', 'GET /url-members', 'POST /url-members',
    'POST /url-members/delete', 'PUT /url-members', 'GET /object-orders/check-status',
    'GET /object-orders/reset-order-check-status', 'GET /todos/order', 'POST /todos/delete-order',
    'PUT /clouds/reset-order', 'PUT /clouds/sort', 'PUT /kanban_cards/reset-order', 'PUT /kanban_cards/sort',
    'PUT /kanbans/reset-order', 'PUT /kanbans/sort', 'PUT /todos/reset-order', 'PUT /todos/sort',
    'PUT /urls/reset-order', 'PUT /urls/sort', 'GET /subscription', 'POST /subscription'
]


@pytest.mark.parametrize("api_name", api_data)
def test_get_api_response_time(logger, request, api_name):
    percentile = request.config.getoption("--percentile") or "300, 80"
    benchmark = percentile.split(",")[0] or 300
    percentile = percentile.split(",")[1] if "," in percentile else 80
    percentile = int(percentile)
    benchmark = int(benchmark)

    build_list = list(range(int(build_start), int(build_end) + 1))
    statistic = []
    for build in build_list:
        statistic += get_data_from_allure_report(f"{job_folder}-{build}")
    suites = collect_response_time(statistic)

    for suite, value in suites.items():
        my_keys = list(value.keys())
        my_keys.sort()
        sorted_dict = {i: value[i] for i in my_keys}
        for ep, res in sorted_dict.items():
            if ep != api_name:
                continue
            res = sorted(res)
            logger.info(f"{suite}")
            logger.info(f"<b>{ep}</b>")
            logger.info("")
            logger.info(f"  - Total item dataset = {len(res)}")
            logger.info(f"  - Dataset = {res}")
            percentile_result = numpy.percentile(a=res, q=percentile, method="nearest")
            logger.info(f"  - Position in dataset of {percentile_result}ms = {res.index(percentile_result) + 1}")
            logger.info(f"  - {percentile}th Percentile = <b>{percentile_result}ms</b>")
            logger.info("")
            assert_cond = _softassertion(percentile_result < benchmark, "Failed percentile!")
            assert_icon = "✓" if assert_cond else "✘"
            assert_content = (
                f"{assert_icon} [Test] [{ep}] Check response time (max: {benchmark} millisecond) : "
                f"{percentile_result}ms"
            )
            logger.info(assert_content) if assert_cond else logger.critical(assert_content)

            # assert_value = "PASSED" if assert_cond else "FAILED"
            # response_util.check_data_equals(assert_value, "PASSED")
            logger.info("-" * 20)


def test_get_all_api_response_time(logger, request):
    percentile = request.config.getoption("--percentile") or "300, 80"
    benchmark = percentile.split(",")[0] or 300
    percentile = percentile.split(",")[1] if "," in percentile else 80
    percentile = int(percentile)
    benchmark = int(benchmark)

    statistic = get_data_from_allure_report(f"{job_folder}-*")
    suites = collect_response_time(statistic)

    for suite, value in suites.items():
        logger.info(f"{suite}")
        logger.info("")
        my_keys = list(value.keys())
        my_keys.sort()
        sorted_dict = {i: value[i] for i in my_keys}
        for ep, res in sorted_dict.items():
            res = sorted(res)
            logger.info(f"<b>{ep}</b>")
            logger.info(f"  - Total item dataset = {len(res)}")
            logger.info(f"  - Dataset = {res}")
            percentile_result = numpy.percentile(a=res, q=percentile, method="nearest")
            logger.info(f"  - Position in dataset of {percentile_result}ms = {res.index(percentile_result) + 1}")
            logger.info(f"  - {percentile}th Percentile = <b>{percentile_result}ms</b>")
            logger.info("")
            assert_cond = _softassertion(percentile_result < benchmark, "Failed percentile!")
            assert_icon = "✓" if assert_cond else "✘"
            assert_content = (
                f"{assert_icon} [Test] [{ep}] Check response time (max: {benchmark} millisecond) : "
                f"{percentile_result}ms"
            )
            logger.info(assert_content) if assert_cond else logger.critical(assert_content)
        logger.info("-" * 20)


def get_data_from_allure_report(allure_file):
    statistic = []

    for file in Path(path).glob(allure_file):
        for file_json in Path(f"{path}/{file.name}/data").glob("suites.json"):
            with open(file_json) as f:
                data_json = json.load(f)
            statistic.append(data_json["children"])

    return statistic


def collect_response_time(statistic):
    max_time = 0
    suites = dict()
    for allure_stat in statistic:
        for suite in allure_stat:
            for endpoint in suite["children"]:
                response_time = [
                    item["time"]["duration"] for item in endpoint["children"]
                    if item["time"] and item["time"]["duration"] >= max_time
                ]

                if suite["name"] not in list(suites.keys()):
                    suites |= {f'{suite["name"]}': {}}

                if endpoint["name"] in list(suites[suite["name"]].keys()):
                    suites[suite["name"]][endpoint["name"]].extend(response_time)
                else:
                    suites_item = {f'{endpoint["name"]}': response_time} if response_time else {}
                    suites[suite["name"]] |= suites_item

    my_keys = list(suites.keys())
    my_keys.sort()
    sorted_dict = {i: suites[i] for i in my_keys}

    return sorted_dict
