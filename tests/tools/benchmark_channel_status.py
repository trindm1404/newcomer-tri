import random
import time
from datetime import datetime

import allure
import pytest

from src.consts.steps_definition import PREREQUISITE, CLEAN
from src.routes.base import Services, ChimeServices
from src.utils import random_util

pytestmark = [
    allure.parent_suite("Benchmark"),
    allure.suite("GET /channel/status")
]

flo_app = "ipad"

created_data = dict(meeting_ids=[], conference_ids=[], owner="", member="")


@pytest.fixture(scope="package")
def user_conf(access_token, data, headers):
    user_data = dict(
        owner=access_token(app_id=flo_app),
        member=access_token(user=data.username_conf, app_id=flo_app)
    )
    created_data["owner"] = user_data["owner"][0]
    created_data["member"] = user_data["member"][0]
    return user_data


@pytest.fixture(scope="package")
def create_conference(logger):
    def _handler(owner_headers: dict, member_list: list):
        conference = Services(owner_headers).conference.create()["data"][0]
        created_data["conference_ids"].append(conference["id"])
        # add participants
        Services(owner_headers).conference_members.post(
            dict(data=[
                Services().conference_members.model.required(conference["channel_id"], member)
                for member in member_list
            ]),
            step=PREREQUISITE
        )
        return conference

    return _handler


@pytest.fixture(scope="package")
def create_channels(user_conf, logger, create_conference, request):
    users = ["owner", "member"]

    def _handler(amount=1):
        channel_ids = []
        for _ in range(amount):
            random.shuffle(users)
            owner, owner_email = user_conf[users[0]]
            member, member_email = user_conf[users[-1]]
            logger.info(f"- Organizer is {owner_email!r} ({users[0]})")
            logger.info(f"  - Create conference number {len(created_data['conference_ids']) + 1}")
            channel_id = create_conference(owner, [member_email])["channel_id"]
            channel_ids.append(channel_id)
            # create meeting
            meeting = ChimeServices(owner).meetings.post(
                dict(data=ChimeServices().meetings.required(
                    owner_email, attendees=[owner_email, member_email])
                ), step=PREREQUISITE
            )["data"]["Meeting"]
            created_data["meeting_ids"].append(meeting["MeetingId"])
            # send invite
            pl_invite = Services().conference.invite_send_required(
                owner_email, member_email,
                meeting_id=meeting["MeetingId"],
                meeting_url=meeting["MediaPlacement"]["SignalingUrl"],
                external_meeting_id=meeting["ExternalMeetingId"],
                channel_id=channel_id
            )
            Services(owner).conference.post_send_invite(dict(data=pl_invite), step=PREREQUISITE)
            # create history
            current_time = round(time.time(), ndigits=3)
            pl_history = Services().conference_history.model.required(
                owner_email, channel_id,
                start_time=current_time,
                action_time=current_time,
                status=13,
                type=pl_invite["call_type"],
                meeting_id=meeting["MeetingId"],
                external_meeting_id=meeting["ExternalMeetingId"],
                attendees=[dict(email=_mail) for _mail in [owner_email, member_email]]
            )
            Services(owner).conference_history.create(dict(data=[pl_history]))

        return channel_ids

    return _handler


def test_benchmark_channel_status_full_flow(logger, data, user_conf, create_channels):
    retries = data.retries
    sleep = data.sleep
    amount = random_util.random_int_min_max(1, 3)
    create_channels(amount=amount)
    start_time = time.time()

    for counter in range(retries):
        iter_start_time = time.time()
        logger.info(f"- Try {counter + 1}: After {round(iter_start_time - start_time)} seconds")
        for user_headers, user_email in (user_conf["owner"], user_conf["member"]):
            logger.info(f"+ {datetime.today().strftime('%H:%M:%S')} - User:  {user_email}")
            resp = ChimeServices(user_headers).channel.get_channel_status()
            if resp.status_code != 200:
                continue

            resp_data = resp["data"]
            channel_ids = [item["channel_id"] for item in resp_data] or create_channels(amount=amount)
            ChimeServices(user_headers).channel.get_channel_status(dict(channel_id=channel_ids[0]))

        if counter < retries - 1:
            iter_time_diff = sleep - (time.time() - iter_start_time)
            time.sleep(iter_time_diff if iter_time_diff > 0 else 0)

    logger.info(f"{'-' * 15} Result {'-' * 15}")
    logger.info(f"- Duration: <b>{round(time.time() - start_time)}</b> seconds")
    logger.info(f"- Number of conferences: <b>{len(created_data['conference_ids'])}</b>")
    logger.info(f"- Number of meetings: <b>{len(created_data['meeting_ids'])}</b>")


def test_benchmark_channel_status_create_more_channels(logger, data, user_conf, create_channels):
    retries = data.retries
    sleep = data.sleep
    amount = random_util.random_int_min_max(1, 3)
    create_channels(amount=amount)
    start_time = time.time()

    for counter in range(retries):
        iter_start_time = time.time()
        logger.info(f"- Try {counter + 1}: After {round(iter_start_time - start_time)} seconds")
        for user_headers, user_email in (user_conf["owner"], user_conf["member"]):
            logger.info(f"+ {datetime.today().strftime('%H:%M:%S')} - User:  {user_email}")
            resp = ChimeServices(user_headers).channel.get_channel_status()
            if resp.status_code != 200:
                continue

            resp_data = resp["data"]
            channel_ids = [item["channel_id"] for item in resp_data]
            ChimeServices(user_headers).channel.get_channel_status(dict(channel_id=channel_ids[0]))
            create_channels(amount=amount)

        if counter < retries - 1:
            iter_time_diff = sleep - (time.time() - iter_start_time)
            time.sleep(iter_time_diff if iter_time_diff > 0 else 0)

    logger.info(f"{'-' * 15} Result {'-' * 15}")
    logger.info(f"- Duration: <b>{round(time.time() - start_time)}</b> seconds")
    logger.info(f"- Number of conferences: <b>{len(created_data['conference_ids'])}</b>")
    logger.info(f"- Number of meetings: <b>{len(created_data['meeting_ids'])}</b>")


def test_benchmark_channel_status_get_list(logger, data, user_conf, create_channels):
    retries = data.retries
    sleep = data.sleep
    amount = random_util.random_int_min_max(1, 3)
    create_channels(amount=amount)
    start_time = time.time()

    for counter in range(retries):
        iter_start_time = time.time()
        logger.info(f"- Try {counter + 1}: After {round(iter_start_time - start_time)} seconds")
        for user_headers, user_email in (user_conf["owner"], user_conf["member"]):
            logger.info(f"+ {datetime.today().strftime('%H:%M:%S')} - User:  {user_email}")
            resp = ChimeServices(user_headers).channel.get_channel_status()
            if resp.status_code != 200:
                continue

            resp_data = resp["data"]
            [item["channel_id"] for item in resp_data] or create_channels(amount=amount)

        if counter < retries - 1:
            iter_time_diff = sleep - (time.time() - iter_start_time)
            time.sleep(iter_time_diff if iter_time_diff > 0 else 0)

    logger.info(f"{'-' * 15} Result {'-' * 15}")
    logger.info(f"- Duration: <b>{round(time.time() - start_time)}</b> seconds")
    logger.info(f"- Number of conferences: <b>{len(created_data['conference_ids'])}</b>")
    logger.info(f"- Number of meetings: <b>{len(created_data['meeting_ids'])}</b>")


def test_benchmark_channel_status_get_detail(logger, data, user_conf, create_channels):
    retries = data.retries
    sleep = data.sleep
    amount = random_util.random_int_min_max(1, 3)
    channel_ids = create_channels(amount=amount)
    start_time = time.time()

    for counter in range(retries):
        iter_start_time = time.time()
        logger.info(f"- Try {counter + 1}: After {round(iter_start_time - start_time)} seconds")
        for user_headers, user_email in (user_conf["owner"], user_conf["member"]):
            logger.info(f"+ {datetime.today().strftime('%H:%M:%S')} - User:  {user_email}")
            resp = ChimeServices(user_headers).channel.get_channel_status(dict(channel_id=channel_ids[0]))
            if resp.status_code != 200:
                continue

            resp_data = resp["data"]
            channel_ids = [item["channel_id"] for item in resp_data] or create_channels(amount=amount)

        if counter < retries - 1:
            iter_time_diff = sleep - (time.time() - iter_start_time)
            time.sleep(iter_time_diff if iter_time_diff > 0 else 0)

    logger.info(f"{'-' * 15} Result {'-' * 15}")
    logger.info(f"- Duration: <b>{round(time.time() - start_time)}</b> seconds")
    logger.info(f"- Number of conferences: <b>{len(created_data['conference_ids'])}</b>")
    logger.info(f"- Number of meetings: <b>{len(created_data['meeting_ids'])}</b>")


@pytest.fixture(scope="package", autouse=True)
def clean_created_channel_data(logger, clean_data_api, runtime_profile):
    yield
    if not runtime_profile['clean_data']:
        return
    logger.info("- CLEAN UP: Meetings")
    for meeting_id in created_data["meeting_ids"]:
        ChimeServices(created_data["owner"]).meetings.delete(meeting_id, step=CLEAN)

    logger.info("- CLEAN UP: Conferences")
    clean_data_api(endpoint="conference", user_headers=created_data["owner"])
    clean_data_api(endpoint="conference", user_headers=created_data["member"])


def _test_positive_call_multiple_users(
        headers, data, logger,
):
    owner_headers, owner_email = (headers, data.user)

    # member_list = [
    #     "auto763e90_stab_02_9@flostage.com"
    # ]
    member_list = [
        f"auto763e90_runs_{i + 1}@flostage.com" for i in range(15)
    ]

    logger.info("- [Organizer] Create conference")
    conference = Services(owner_headers).conference.create()["data"][0]
    created_data["conference_ids"].append(conference["id"])
    channel_id = conference["channel_id"]

    # channel_id = 783882
    logger.info("- [Organizer] Add participants")
    Services(owner_headers).conference_members.post(
        dict(data=[
            Services().conference_members.model.required(channel_id, member)
            for member in member_list
        ]),
        step=PREREQUISITE
    )

    logger.info("- [Organizer] Create meeting on Chime")
    meeting = ChimeServices(owner_headers).meetings.post(
        dict(data=ChimeServices().meetings.required(
            owner_email, attendees=[owner_email])
        ), step=PREREQUISITE
    )["data"]["Meeting"]
    created_data["meeting_ids"].append(meeting["MeetingId"])

    logger.info("- [Organizer] Add Attendees to meeting on Chime")
    ChimeServices(owner_headers).attendees.post(
        dict(data=ChimeServices().attendees.full_params(
            attendees=[owner_email],
            non_attendees=[],
            meeting_id=meeting["MeetingId"]
        )
        ), step=PREREQUISITE
    )

    logger.info("- [Organizer] Send invite")
    pl_invite = Services().conference.invite_send_required(
        owner_email, member_list,
        meeting_id=meeting["MeetingId"],
        meeting_url=meeting["MediaPlacement"]["SignalingUrl"],
        external_meeting_id=meeting["ExternalMeetingId"],
        channel_id=channel_id
    )
    Services(owner_headers).conference.post_send_invite(dict(data=pl_invite), step=PREREQUISITE)
