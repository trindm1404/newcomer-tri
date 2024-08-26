import json
import os
import pathlib

import pytest

from src.consts.project import INVALID_DIR
from src.consts.steps_definition import PREREQUISITE
from src.models.backend import collection_notifications_model
from src.routes.base import Services
from src.utils import datetime_util, response_util

"""
Author: Uyen Ho
"""

CLEAN_DATE = collection_notifications_model.NotiOps.CleanDate().dict()
username = [
    ("auto763e90_test_23_share1", CLEAN_DATE["one_month"]),
]

NOTI_DATA = dict(
    clean_date=0,
    current_amount=0,
    delete_noti=dict(amount=0, id_list=[]),
)


@pytest.fixture
def get_noti_with_clean_date(get_all_data_api, logger):
    """
    Get list of notification
    return:
    - list of notification with created < input notification_clean_date (as timestamp) - should = []
    """

    def _handler(noti_clean_date, user_headers):

        delete_noti = []
        fields = ["id", "created_date", "updated_date"]

        all_noti_data = get_all_data_api(
            query_params={"fields": ",".join(fields)},
            paging_field="id", paging_step=0, paging_param="min_id",
            user_headers=user_headers,
            endpoint="collection_notifications"
        )["data"]

        if not all_noti_data:
            NOTI_DATA["current_amount"] = 0

        else:

            # store info before delete
            NOTI_DATA["current_amount"] = len(all_noti_data)
            # noti should be deleted - noti created before clean_date
            delete_noti = [item for item in all_noti_data if item["created_date"] < noti_clean_date]
            id_list = [item['id'] for item in delete_noti] if delete_noti else []
            NOTI_DATA["delete_noti"].update({"id_list": id_list, "amount": len(delete_noti)})

        return delete_noti

    return _handler


def convert_clean_date(clean_date=7):
    date = datetime_util.move_date_by_number_of_days(clean_date, move_back=True).timestamp()
    return date


# ------------ TEST ------------------ #

# run this test first for storing data, update setting before worker delete triggered
def test_prerequisite(
        data, get_noti_with_clean_date, access_token, runtime_profile, logger
):
    env = data["env"]

    for name, date in username:
        user_headers, user_name = access_token(user=name)

        delete_time = convert_clean_date(date)

        get_noti_with_clean_date(delete_time, user_headers)

        # store noti information
        if NOTI_DATA["current_amount"]:
            datetime_now = datetime_util.current_date(by_format='%d%m%y_%H%M%S')

            file_path = INVALID_DIR / f"{env}_{user_name.split('@')[0]}_{datetime_now}.json"
            pathlib.Path(INVALID_DIR).mkdir(parents=True, exist_ok=True)

            with file_path.open("w") as _f:
                _f.writelines(json.dumps(NOTI_DATA))

            logger.info(f"- Update notification_clean_date to {date!r}")
            time_in_second = date * collection_notifications_model.DAY_BY_SECS
            Services(user_headers).setting.put(
                dict(data=dict(notification_clean_date=time_in_second)), step=PREREQUISITE
            )


def test_worker_delete_collection_noti(
        logger, access_token, get_noti_with_clean_date, get_all_data_api, load_file, clean_up
):
    for name, date in username:
        logger.info(f"... Processing with user {name!r}, date: {date!r} days")
        user_headers = access_token(user=name)[0]
        noti_info, file = load_file(name)

        # notification before delete
        all_noti = noti_info["current_amount"]
        delete_noti = noti_info["delete_noti"]

        # log info
        logger.info(f"{'-' * 50}")
        logger.info(f" ... Noti before worker delete: {all_noti}")
        logger.info(f" ... Noti need to be deleted: amount: {delete_noti['amount']}")
        logger.info(f"{'-' * 50}")

        # VERIFY
        delete_noti_data = get_noti_with_clean_date(convert_clean_date(date), user_headers)
        logger.info(f" ---- Notifications within {date} days are deleted")
        result = response_util.check_data_equals(delete_noti_data, [], api_info="delete notifications")

        if delete_noti["amount"]:
            logger.info(" ---- data_del after worker delete notifications")
            resp_del = get_all_data_api(
                query_params=dict(has_del=1), paging_step=0.001,
                endpoint="collection_notifications",
                user_headers=user_headers
            )["data_del"]

            actual_id_del = [item["item_id"] for item in resp_del if item["item_id"] in delete_noti["id_list"]]
            result &= response_util.check_data_equals(len(actual_id_del), delete_noti["amount"], api_info="data_del")

        # rename ok file:
        not result or rename_file(file)


# ------------------------------------------------------------------------

# file support

@pytest.fixture
def load_file(data, logger):
    def _handler(user_name):
        env = data["env"]
        noti_info = None
        file = None

        for file in pathlib.Path(INVALID_DIR).glob(f"{env}_{user_name}_*.json"):
            with open(file) as f:
                noti_info = json.load(f)

        return noti_info, file

    return _handler


def rename_file(file):
    old_name = file.name
    new_name = INVALID_DIR / f"{old_name.split('_')[0]}_1_{'_'.join(old_name.split('_')[2:])}"
    os.rename(file, new_name)


# ------------

@pytest.fixture(scope="package")
def clean_up(data, runtime_profile):
    env = data["env"]

    yield
    if runtime_profile["clean_data"]:
        for file in pathlib.Path(INVALID_DIR).glob(f"{env}_1_*.json"):
            os.remove(file)
