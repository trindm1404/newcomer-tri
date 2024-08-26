import random
import uuid
from dataclasses import dataclass

from src.models.dataclass_model import DataClassModel
from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict, string_util

api_name = "third_party_account"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.third_party_account,
        url_delete=ProjectInfo.data.url.third_party_account_delete,
        last_modified=ProjectInfo.data.last_modified.third_party_accounts
    ))


class ThirdAccountOpts:
    def __init__(self, email=""):
        self.email = email

    @dataclass
    class Domain(DataClassModel):
        google: str = "@gmail.com"
        yahoo: str = "@yahoo.com"
        other_email: str = "@zoho.com"
        other_caldav: str = "@caldav.com"
        icloud: str = "@icloud.com"
        # smartday: str = "@mysmartday.com"  # Not use for now
        other_account: str = "@hcm.edu.vn"
        ms365: str = "@outlook.com"

    @dataclass
    class AccountType(DataClassModel):
        google: int = 1
        yahoo: int = 2
        other_email: int = 3
        other_caldav: int = 4
        icloud: int = 5
        # smartday: int = 6  # Not use for now
        other_account: int = 7
        ms365: int = 8

    class AuthType:
        OTHER_AUTH_TYPE = 0
        YAHOO_AUTH_TYPE = 0
        GMAIL_AUTH_TYPE = 256
        MS365_AUTH_TYPE = 256
        ICLOUD_AUTH_TYPE = 0

        def list_value(self):
            return [self.OTHER_AUTH_TYPE, self.YAHOO_AUTH_TYPE, self.GMAIL_AUTH_TYPE, self.MS365_AUTH_TYPE, self.ICLOUD_AUTH_TYPE]

        def string_list_value(self) -> str:
            return string_util.join_list_as_str(self.list_value())

    @property
    def account_type(self):
        domain = self.email.split("@")[1]
        domain = domain if "@" in domain else f"@{domain}"
        try:
            key_3rd = self.Domain().get_key(domain)
        except ValueError:
            key_3rd = "other_account"

        return self.AccountType().get_value(key_3rd)

    @property
    def auth_type(self):
        domain = self.email.split("@")[1]
        match domain:
            case "gmail.com":
                return self.AuthType.GMAIL_AUTH_TYPE
            case "yahoo.com":
                return self.AuthType.YAHOO_AUTH_TYPE
            case "icloud.com":
                return self.AuthType.ICLOUD_AUTH_TYPE
            case "outlook.com":
                return self.AuthType.MS365_AUTH_TYPE
            case _:
                return self.AuthType.OTHER_AUTH_TYPE


def required(user_income="", account_type=None, auth_type=None, port_smtp="", **kwargs):
    domain = ThirdAccountOpts.Domain().random_value()
    if not user_income:
        randomuser = (ProjectInfo.data.get("user_prefix", "auto763e90") + random_util.random_fake_username()).lower()
        user_income = f"{randomuser[:32]}{domain}"
    account_type = account_type or ThirdAccountOpts(user_income).account_type
    auth_type = auth_type or ThirdAccountOpts(user_income).auth_type
    payload = dict(
        user_income=user_income,
        account_type=account_type,
        auth_type=auth_type,
        port_smtp=port_smtp or str(random_util.random_int_min_max(0, 65535))
    ) | kwargs
    return payload


def full_params(user_income="", account_type=None, auth_type=None, **kwargs):
    domain = ThirdAccountOpts.Domain().random_value()
    randomuser = (ProjectInfo.data["user_prefix"] + random_util.random_fake_username()).lower()
    if not user_income:
        user_income = f"{randomuser[:32]}{domain}"
    account_type = account_type or ThirdAccountOpts(user_income).account_type
    auth_type = auth_type or ThirdAccountOpts(user_income).auth_type
    payload = dict(
        server_income=f"imap.{domain.split('@')[1]}",
        port_income=str(random_util.random_int_min_max(0, 65535)),
        use_ssl_income=random.choice((0, 1)),
        type_income=random_util.random_int_by_len(3),
        server_smtp=f"smtp.{domain.split('@')[1]}",
        user_smtp=user_income,
        use_ssl_smtp=random.choice((0, 1)),
        auth_type_smtp=auth_type,
        server_caldav=f"dav.{domain.split('@')[1]}",
        server_path_caldav=f"/dav.{domain.split('@')[1]}{ProjectInfo.data.url.dir_calendarserver}",
        port_caldav=f"{random_util.random_int_min_max(0, 65535)}",
        use_ssl_caldav=random.choice((0, 1)),
        account_sync=dict(
            Email=random.choice((0, 1)),
            Calendar=random.choice((0, 1)),
            Contact=random.choice((0, 1)),
        ),
        full_name=randomuser[:32],
        description=random_util.random_sentence(),
        icloud_user_id=str(uuid.uuid1()),
        user_caldav=user_income,
        email_address=user_income,
        signature=f"Signature {randomuser[:32]}",
    )
    return payload | required(
        user_income=user_income,
        account_type=account_type,
        auth_type=auth_type,
        **kwargs
    )
