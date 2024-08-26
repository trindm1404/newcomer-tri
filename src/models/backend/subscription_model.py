import random
import uuid

from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

api_name = "subscription"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.subscription,
        last_modified=ProjectInfo.data.last_modified.subscription
    ))


def subscription_type():
    return {
        "Standard": {
            "name": "Standard",
            "subs_type": 0
        },
        "Premium": {
            "name": "Premium",
            "subs_type": 1
        },
        "Pro": {
            "name": "Pro",
            "subs_type": 2
        }
    }


def subscription_period():
    return {
        "Standard": {
            "period_name": "",
            "period": 0
        },
        "Monthly": {
            "period_name": "Monthly",
            "period": 30
        },
        "Yearly": {
            "period_name": "Yearly",
            "period": 365
        }
    }


def subscription_list():
    return {
        # "com.floware.flo.product.standard":
        #     subscription_type()["Standard"] | subscription_period()["Standard"],
        "com.floware.flo.product.yearlypremium":
            subscription_type()["Premium"] | subscription_period()["Yearly"],
        "com.floware.flo.product.monthlypremium":
            subscription_type()["Premium"] | subscription_period()["Monthly"],
        "com.floware.flo.product.yearlypro":
            subscription_type()["Pro"] | subscription_period()["Yearly"],
        "com.floware.flo.product.monthlypro":
            subscription_type()["Pro"] | subscription_period()["Monthly"]
    }


def subscription_default():
    standard = (
            dict(
                sub_id="ea0f0fa86f3320eac0a8155a4cc0b8e563dd"
            ) | subscription_type()["Standard"] | subscription_period()["Standard"]
    )
    sub_id = list(subscription_list().keys())[0]
    premium = dict(sub_id=sub_id) | subscription_list()[sub_id]
    return dict(
        dev=standard,
        qa=standard,
        staging=premium,
        prod=premium
    )


def subscription_default_params():
    return dict(
        sub_id=list(subscription_list().keys())[0],
        receipt_data="",
        transaction_id=str(uuid.uuid1()),
        description="",
        purchase_type=0,
        purchase_status=1
    )


def full_params(sub_id=None, **kwargs):
    payload = dict(
        sub_id=sub_id or random.choice(list(subscription_list().keys())),
        receipt_data=random_util.random_base64_string(length=24),
        transaction_id=str(uuid.uuid1()),
        description=random_util.random_sentence(),
        purchase_type=random.choice((0, 1, 2)),
        purchase_status=random.choice((0, 1))
    ) | kwargs
    return payload
