from dataclasses import dataclass

from src.models.dataclass_model import DataClassModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util, datetime_util, json_util

DAY_BY_SECS = 86400
api_name = "collection_notifications"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.collection_notifications,
        url_status=ProjectInfo.data.url.collection_notifications_status,
        url_delete=ProjectInfo.data.url.collection_notifications_delete
    ))


def put_status_required_params(
        id: int = None,
        status: int = None,
        **kwargs
) -> dict:
    # Be careful when choosing a larger range to randomize, it might affect the real test data
    use_notify_id = id if id is not None else random_util.random_int_by_len(2)
    use_read_status = status if status is not None else NotiOps.StatusActions().random_value()
    return dict(
        id=use_notify_id,
        status=use_read_status
    ) | kwargs


def put_status_full_params(
        id: int = None,
        status: int = None,
        **kwargs
) -> dict:
    return dict(
        action_time=datetime_util.generate_action_time()
    ) | put_status_required_params(
        id=id,
        status=status,
        **kwargs
    )


def handle_filter_params(param_val: list | str) -> list:
    param_val = [] if param_val is None else param_val
    param_val = param_val.split(",") if isinstance(param_val, str) else param_val
    param_val = json_util.convert_data_to_list(param_val)
    if param_val == [""]:
        return []

    custom_param = []
    for item in param_val:
        if isinstance(item, str):
            item = item.strip()
            item = int(item) if item.isdigit() else item
        custom_param.append(item)

    return custom_param


class NotiOps:
    @dataclass
    class CleanDate(DataClassModel):
        one_week: int = 7
        one_month: int = 30
        three_months: int = 3 * 30
        six_months: int = 6 * 30
        ONE_DAY = 1

    @dataclass
    class CleanOptions(DataClassModel):
        end_of_day: int = 1
        hours_24: int = 1 * DAY_BY_SECS
        hours_48: int = 2 * DAY_BY_SECS
        days_7: int = 7 * DAY_BY_SECS
        days_30: int = 30 * DAY_BY_SECS

    @dataclass
    class FilterOptions(DataClassModel):
        action: str = "action"
        status: str = "status"
        object_type: str = "object_type"
        assignment: str = "assignment"

    @dataclass
    class StatusActions(DataClassModel):
        unread: int = 0
        read: int = 1
        closed: int = 2

        def get_by_filter(self, value):
            action_key = NotiOps.FilterStatus().get_key(value)
            return self.get_value(action_key)

    @dataclass
    class FilterStatus(DataClassModel):
        all: int = 0
        new: int = 1
        read: int = 2
        unread: int = 3
        closed: int = 4
        NO_ACTIONS = [0, 1]
        STATUS_ACTIONS = [2, 4]

    @dataclass
    class FilterAssignment(DataClassModel):
        all: int = 0
        not_assigned: int = 1
        assigned_to_me: int = 2
        assigned_by_me: int = 3
        all_todo_noti: int = 4
        ASSIGN_ACTIONS = [2, 3]
