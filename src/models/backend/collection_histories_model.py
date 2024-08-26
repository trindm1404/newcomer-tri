import random
import time
import uuid
from dataclasses import dataclass, asdict

from src.obj.object_enum import ObjectsModel
from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

api_name = "collection_histories"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.collection_histories,
        url_delete=ProjectInfo.data.url.collection_histories_delete,
    ))


def required(
        collection_id=None, object_type=None, object_uid=None,
        **kwargs
) -> dict:
    payload = dict(
        collection_id=collection_id or random_util.random_int_by_len(15),
        object_type=object_type or ObjectsModel.random_share_object_type(),
        object_uid=object_uid or str(uuid.uuid4()),
    ) | additional_params(**kwargs) | kwargs

    return payload


def full_params(collection_id=None, object_type=None, object_uid=None, action=None, **kwargs) -> dict:
    object_type_val = object_type or ObjectsModel.random_share_object_type()
    obj_name = ObjectsModel.get_object_key_by_value(object_type_val).capitalize()

    # Should not use 'or' condition, because it treats action_val '0' as False
    action_val = ColHisActions.get_random_action_by_object(object_type_val) if action is None else action
    action_name = ColHisActions.get_action_name(action_val)

    payload = dict(
        action_time=round(time.time(), ndigits=3),
        content=kwargs.pop("content", "") or f"{action_name.capitalize()} this {obj_name}"
    ) | required(
        collection_id=collection_id,
        object_uid=object_uid,
        object_type=object_type_val,
        action=action_val,
        **kwargs
    )

    return payload


def notify_full_params(object_type=None, action=None, **kwargs) -> dict:
    # collection_notifications_full_params
    object_type_val = object_type or ObjectsModel.random_share_object_type()
    action_val = ColHisActions.get_random_notify_action_by_object(object_type_val) if action is None else action

    return full_params(
        object_type=object_type_val,
        action=action_val,
        **kwargs
    )


def additional_params(action=None, **kwargs):
    payload = dict()
    assignees_val = kwargs.get("assignees", None)
    if not assignees_val and action in ColHisActions.ASSIGN_ACTIONS:
        payload |= param_assignees()

    comment_id_val = kwargs.get("comment_id", None)
    if not comment_id_val and action in ColHisActions.COMMENT_ACTIONS:
        payload |= dict(comment_id=random_util.random_int_by_len(7))

    return payload


def param_assignees(amount: int = 1, emails=None) -> dict:
    assignees_list: list[dict] = []
    if emails:
        emails = emails if isinstance(emails, list) else [emails]
        assignees_list.extend([
            dict(
                email=em
            ) for em in emails
        ])
    else:
        username_share = ProjectInfo.data.username_share[:-1]
        api_domain = ProjectInfo.data.domain
        assignees_list.extend([
            dict(email=f"{username_share}{counter + 1}{api_domain}")
            for counter in range(amount)
        ])

    return dict(assignees=assignees_list)


@dataclass(frozen=True)  # Frozen value in class (can not update after init)
class ColHisActions:
    created: int = 0
    edited: int = 1
    moved: int = 2
    deleted: int = 3
    completed: int = 4
    un_done: int = 41
    completed_sub_task: int = 5
    undone_sub_task: int = 51
    commented: int = 6
    updated_comment: int = 61
    deleted_comment: int = 62
    approved: int = 7
    changed_date: int = 8
    changed_time: int = 9
    changed_location: int = 10
    rejected: int = 11
    started: int = 12
    trashed: int = 13
    recovered: int = 14
    added: int = 15
    removed: int = 16
    assigned: int = 17
    un_assigned: int = 18

    NOTIFY_ACTIONS = [0, 1, 4, 6, 41, 13, 14, 17, 18]
    COMMENT_ACTIONS = [6, 61, 62]
    MENTIONED_COMMENT = 63  # Belong to NOTIFY_ACTIONS, replace actions 6 and 61 when user is mentioned in comment
    TODO_ACTIONS = [4, 41, 5, 51, 17, 18]
    ASSIGN_ACTIONS = [17, 18]
    FILTER_ACTIONS = [0, 1, 4, 41, 6, 13]

    @classmethod
    def all_actions(cls) -> list:
        return list(asdict(cls()).values())

    @classmethod
    def make_dict(cls, total_list: list = None) -> dict:
        """
        Make a dict of actions which is in total_list
        """
        if not total_list:
            total_list = cls.all_actions()
        return {cls.get_action_name(v): v for v in total_list}

    @classmethod
    def non_todo_actions(cls) -> list:
        return cls.make_non_custom_actions(
            not_in_list=cls.TODO_ACTIONS
        )

    @classmethod
    def notify_todo_actions(cls) -> list:
        return cls.make_custom_actions(
            in_list=cls.TODO_ACTIONS,
            total_list=cls.NOTIFY_ACTIONS
        )

    @classmethod
    def notify_non_todo_actions(cls) -> list:
        return cls.make_non_custom_actions(
            not_in_list=cls.TODO_ACTIONS,
            total_list=cls.NOTIFY_ACTIONS
        )

    @classmethod
    def make_custom_actions(cls, in_list: list, total_list: list = None) -> list:
        """
        Make a list of actions which is in a custom list
        """
        if not total_list:
            total_list = cls.all_actions()
        return [item for item in total_list if item in in_list]

    @classmethod
    def make_non_custom_actions(cls, not_in_list: list, total_list: list = None) -> list:
        """
        Make a list of actions which is not in a custom list
        """
        if not total_list:
            total_list = cls.all_actions()
        return [item for item in total_list if item not in not_in_list]

    @classmethod
    def get_action_name(cls, action_value: int) -> str:
        """
        Get the name of the action
        """
        action_names = [k for k, v in asdict(cls()).items() if v == action_value]
        if not action_names:
            raise ValueError(f"There is no action with value {action_value!r}")
        action_name = action_names[0]
        replacements = {
            "un_done": "un-done",
            "sub_task": "sub-task",
            "un_assigned": "un-assigned"
        }
        [action_name.replace(k, v) for k, v in replacements.items() if k in action_name]
        return action_name.replace("_", " ")

    @classmethod
    def get_action_names(cls, action_values: list) -> list:
        """
        Get the list names of the list actions
        """
        action_names = [cls.get_action_name(v) for v in action_values]
        return action_names

    @classmethod
    def get_actions_by_object(cls, obj_type_val: str) -> list:
        """
        Get a list of all action values that works for specified object type.
        It won't return the todo_actions if the obj_type_val is not todo_object
        """
        is_todo_obj = ObjectsModel.is_object_todo(ObjectsModel.convert_to_object_value(obj_type_val))
        suitable_actions = cls.all_actions() if is_todo_obj else cls.non_todo_actions()
        return suitable_actions

    @classmethod
    def get_random_action_by_object(cls, obj_type_val: str) -> int:
        """
        Get a random action value that works for specified object type.
        It won't return the todo_actions if the obj_type_val is not todo_object
        """
        return random.choice(cls.get_actions_by_object(obj_type_val))

    @classmethod
    def get_notify_actions_by_object(cls, obj_type_val: str) -> list:
        """
        Get a list of notification action values that works for specified object type.
        It won't return the todo_actions if the obj_type_val is not todo_object
        """
        is_todo_obj = ObjectsModel.is_object_todo(ObjectsModel.convert_to_object_value(obj_type_val))
        suitable_actions = cls.NOTIFY_ACTIONS if is_todo_obj else cls.notify_non_todo_actions()
        return suitable_actions

    @classmethod
    def get_random_notify_action_by_object(cls, obj_type_val: str) -> int:
        """
        Get a random notification action value that works for specified object type.
        It won't return the todo_actions if the obj_type_val is not todo_object
        """
        return random.choice(cls.get_notify_actions_by_object(obj_type_val))
