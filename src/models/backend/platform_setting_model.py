from dataclasses import dataclass

from src.models.backend import setting_model
from src.models.dataclass_model import DataClassModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util

api_name = "platform_setting"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.platform_setting,
        last_modified=ProjectInfo.data.last_modified.platform_settings
    ))


def full_params(app_version=None, data_setting=None, **kwargs):
    payload = dict(
        app_version=app_version or f"0.{random_util.random_int_min_max(1, 100)}.{random_util.random_int_by_len(10)}",
        data_setting=data_setting or setting_model.full_params(),
    ) | kwargs
    return payload


class PlatformOpts:
    @dataclass
    class Devices(DataClassModel):
        mac: str = "mac"
        ios: str = "ios"
        ipad: str = "ipad"
        web: str = "web"

    @dataclass
    class AppIds(DataClassModel):
        mac: str = "mac_app_id"
        ios: str = "ios_app_id"
        ipad: str = "ipad_app_id"
        web: str = "web_app_id"
