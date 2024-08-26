import random

from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

api_name = "setting"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.global_setting,
        last_modified=ProjectInfo.data.last_modified.setting
    ))


def day_list():
    return ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def calendar_flag_list():
    return dict(
        CALENDAR_FLAG_ADE=1,
        CALENDAR_FLAG_EVENT=2,
        CALENDAR_FLAG_SCHEDULED_TASK=4,
        CALENDAR_FLAG_DONE_TASK=8,
        CALENDAR_FLAG_DUE_TASK=16,
        CALENDAR_FLAG_NOTE=32,
    )


def generate_working_time(day="", imin="", imax=""):
    imin = imin or random_util.random_int_min_max(0, 86399)
    imax = imax or random_util.random_int_min_max(imin + 1, 86400)
    return dict(day=day or random.choice(day_list()), iMax=imax, iMin=imin)


def full_params(id=None, **kwargs):
    working_time = [generate_working_time(day) for day in day_list()]
    payload = dict(
        id=id or random_util.random_int_by_len(15),
        timezone=random.choice(ProjectInfo.data["timezones"]),
        working_time=working_time,
        event_duration=random.choice([900, 1800, 3600, 5400, 7200, 10800]),
        alert_default=random_util.random_int_min_max(0, 2592000),
        snooze_default=random.choice([300, 900, 1800, 3600]),
        task_duration=random.choice([0, 1800, 7200, 18000]),
        deadline=random.choice([-1, 0, 1, 2, 3]),
        due_task=random_util.random_int_min_max(0, 2592000),
        number_stask=random_util.random_int_min_max(1, 10),
        total_duration=random_util.random_int_min_max(0, 2592000),
        buffer_time=random.choice([0, 15, 30, 60]),
        hide_stask=random_util.random_int_min_max(0, 1),
        contact_display_name=random_util.random_int_min_max(0, 2),
        contact_display_inlist=random_util.random_int_min_max(0, 2),
        del_warning=random_util.random_int_min_max(0, 1),
        hide_future_task=random_util.random_int_min_max(0, 1),
        mail_auto_download_check=random_util.random_int_min_max(0, 2592000),
        mail_num_time_dont_auto_download=random_util.random_int_min_max(0, 2592000),
        mail_time_dont_auto_download=random_util.random_int_min_max(0, 2592000),
        mail_display_act_button=random_util.random_int_min_max(0, 2592000),
        number_mail_lines_preview=random_util.random_int_min_max(0, 7),
        mail_moving_check=random_util.random_int_min_max(0, 1),
        mail_size_dont_download=random_util.random_int_min_max(0, 2592000),
        show_nutshell=random_util.random_int_min_max(0, 1),
        week_start=random_util.random_int_min_max(0, 1),
        alert_before=random.choice([-1, 0, -900, -1800, -3600]),
        send_invite=random_util.random_int_min_max(0, 1),
        from_email=ProjectInfo.data["user"],
        default_alert_ade=random.choice([-1, 0, -86400, -172800, -259200, -604800, -2592000]),
        default_alert_todo=random.choice([-1, 0, -86400, -172800, -259200, -604800, -2592000]),
        avatar=random_util.random_base64_string(),
        m_show=random_util.random_int_min_max(0, 63),
        dw_show=random_util.random_int_min_max(0, 63),
        agenda_show=random_util.random_int_min_max(0, 31),
        signature='<div class="FLO_d944424393cf309e125cbfaf0e70f1ba">Best Regards, Flo Team</div>',
        filing_email=random_util.random_int_min_max(0, 4),
        theme_mode=random_util.random_int_min_max(0, 1),
        scroll_24h=random_util.random_int_min_max(0, 1),
        indicate_done_todo=random_util.random_int_min_max(0, 1),
        hide_done_todo=random_util.random_int_min_max(0, 3),
        todo_ask=random_util.random_int_min_max(0, 1),
        note_ask=random_util.random_int_min_max(0, 1),
        notification_clean_date=30 * 24 * 60 * 60,  # 1 Month by seconds
        clean_after_opening=random.choice([0, 1])
    ) | kwargs
    return payload
