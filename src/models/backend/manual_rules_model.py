import random
from dataclasses import dataclass

from src.models.dataclass_model import DataClassModel
from src.obj.email_info import MailBoxes
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util, string_util

api_name = "manual_rules"


def endpoint():
    return DotDict(
        dict(
            url=ProjectInfo.data.url.manual_rules,
            url_delete=ProjectInfo.data.url.manual_rules_delete,
            last_modified=ProjectInfo.data.last_modified.manual_rules,
        )
    )


def required(
    name="",
    match_type=None,
    order_number=None,
    conditions=None,
    destinations=None,
    **kwargs,
):
    if not conditions:
        condition_id = MailRuleEnum.Condition().random_value()
        operator_id = random.choice(
            MailRuleEnum.Condition().condition_operators(condition_id)
        )
        conditions = [
            dict(
                condition=condition_id,
                operator=operator_id,
                value=random_util.random_word(),
            )
        ]
    destinations = destinations or [
        random.choice(
            list(action_list(collection_id=kwargs.pop("collection_id", 0)).values())
        )
    ]
    condition_name = MailRuleEnum.Condition().get_key(conditions[0]["condition"])
    operator_name = MailRuleEnum.Operator().get_key(conditions[0]["operator"])
    value_name = conditions[0]["value"]
    default_name = f"[FUNC] Rule {condition_name} {operator_name} {value_name} {random_util.random_fake_username()}"

    payload = dict(
        name=name or default_name,
        match_type=match_type or random.choice((0, 1)),
        order_number=(
            order_number
            or random_util.random_float_min_max(-9999999999.99999, 9999999999.99999)
        ),
        conditions=conditions,
        destinations=destinations,
    )

    return payload | kwargs


def full_params(
    name="",
    match_type=None,
    order_number=None,
    conditions=None,
    destinations=None,
    **kwargs,
):
    payload = dict(
        is_enable=random_util.random_int_min_max(0, 1),
        account_id=0,
        apply_all=random_util.random_int_min_max(0, 1),
        is_trashed=0,
    ) | required(name, match_type, order_number, conditions, destinations, **kwargs)

    return payload


class MailRuleEnum:
    @dataclass
    class Condition(DataClassModel):
        Subject: int = 1
        From: int = 2
        Body: int = 3
        Date: int = 4
        Priority: int = 5
        Status: int = 6
        To: int = 7
        Cc: int = 8

        @staticmethod
        def condition_operators(condition_value=1):
            match condition_value:
                case 3:
                    return [1, 2, 3, 4]
                case 4:
                    return [3, 7, 8]
                case 6:
                    return [3, 4]
                case _:
                    return [1, 2, 3, 4, 5, 6]

    @dataclass
    class Operator(DataClassModel):
        Contains: int = 1
        Does_not_contain: int = 2
        Is: int = 3
        Is_not: int = 4
        Is_empty: int = 5
        Is_not_empty: int = 6
        Is_less_than: int = 7
        Is_greater_than: int = 8


def action_list(value=None, collection_id=None):
    return {
        "Move mail to IMAP folder": {
            "action": 1, "value": value or MailBoxes.OMNI
        },
        "Set Priority": {
            "action": 2,
            "value": value or str(random_util.random_int_min_max(0, 2)),
        },
        "Forward mail": {
            "action": 3,
            "value": value or (string_util.unique_uuid1() + ProjectInfo.data.domain),
            # "value": value or (string_util.unique_uuid1() + "domain"),
        },
        "Copy mail": {"action": 4, "value": value or MailBoxes.OMNI},
        "Delete mail": {"action": 5, "value": value or MailBoxes.OMNI},
        "Move mail to Collection": {
            "action": 60,
            "value": value or MailBoxes.OMNI,
            "collection_id": collection_id,
        },
        "Add mail to Collection": {
            "action": 61,
            "value": value or MailBoxes.INBOX,
            "collection_id": collection_id,
        },
        "Move mail to Trash collection": {"action": 62},
    }
