# Follow the below document to create the corresponding device token
# https://floware.atlassian.net/wiki/spaces/FA4/pages/2454651047/API+Device+Token+-+V4.1
# https://floware.atlassian.net/wiki/spaces/FA4/pages/2477228033/iPhone+Certificates+-+V4.x
# https://floware.atlassian.net/wiki/spaces/FA4/pages/2477260801/iPad+Certificates+-+V4.x
import random
import time
from dataclasses import dataclass

from src.models.dataclass_model import DataClassModel
from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util

api_name = "devicetoken"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.devicetoken,
        url_delete=ProjectInfo.data.url.devicetoken_delete,
    ))


def required(device_token="", device_type=None, **kwargs):
    device_type_list = DeviceOptions.DeviceType().get_list_by_cert_env(kwargs.get('cert_env'))

    payload = dict(
        device_token=device_token or random_util.random_str_by_len(64),
        device_type=device_type if device_type is not None else random.choice(device_type_list),
    ) | kwargs
    return payload


def full_params(device_token="", device_type="", **kwargs):
    current_time = round(time.time(), ndigits=3)
    payload = dict(
        status_app_run=DeviceOptions.StatusAppRun().random_value(),
        device_env=DeviceOptions.DeviceEnv().random_value(),
        env_silent=DeviceOptions.EnvSilent().random_value(),
        cert_env=0,
        time_sent_silent=current_time,
        time_received_silent=current_time
    ) | kwargs
    return required(device_token, device_type) | payload


def put_full_params(device_token="", **kwargs):
    current_time = round(time.time(), ndigits=3)
    payload = dict(
        device_token=device_token or random_util.random_str_by_len(64),
        status_app_run=DeviceOptions.StatusAppRun().random_value(),
        device_env=DeviceOptions.DeviceEnv().random_value(),
        env_silent=DeviceOptions.EnvSilent().random_value(),
        cert_env=random.choice(DeviceOptions.CertEnv().get_list_by_device_type(kwargs.get('device_type'))),
        time_sent_silent=current_time,
        time_received_silent=current_time,
        replied=random.choice((0, 1))
    ) | kwargs

    return payload


def devicetoken_list_for_apns():
    return dict(
        dev=dict(
            ios=dict(device_type=4, cert_env=0, device_env=1),
            ipad=dict(device_type=1, cert_env=1, device_env=1),
            mac=dict(device_type=6, cert_env=0, device_env=1),
            mac_internal=dict(device_type=6, cert_env=1, device_env=1),
        ),
        qa=dict(
            ios=dict(device_type=3, cert_env=0, device_env=1),
            ipad=dict(device_type=1, cert_env=0, device_env=1),
            mac=dict(device_type=6, cert_env=0, device_env=1),
            mac_internal=dict(device_type=6, cert_env=1, device_env=1),
        ),
        staging=dict(
            ios=dict(device_type=0, cert_env=0, device_env=0),
            ipad=dict(device_type=2, cert_env=0, device_env=0),
            mac=dict(device_type=6, cert_env=0, device_env=0),
            mac_internal=dict(device_type=6, cert_env=1, device_env=0),
        ),
        prod=dict(
            ios=dict(device_type=0, cert_env=0, device_env=0),
            ipad=dict(device_type=2, cert_env=0, device_env=0),
            mac=dict(device_type=5, cert_env=0, device_env=0),
            mac_internal=dict(device_type=5, cert_env=1, device_env=0),
        ),
    )


def devicetoken_list_for_voip():
    return dict(
        dev=dict(
            ios=dict(device_type=4, cert_env=3, device_env=1),
            ipad=dict(device_type=1, cert_env=3, device_env=1),
        ),
        qa=dict(
            ios=dict(device_type=3, cert_env=3, device_env=1),
            ipad=dict(device_type=1, cert_env=3, device_env=1),
        ),
        staging=dict(
            ios=dict(device_type=0, cert_env=2, device_env=0),
            ipad=dict(device_type=2, cert_env=2, device_env=0),
        ),
        prod=dict(
            ios=dict(device_type=0, cert_env=2, device_env=0),
            ipad=dict(device_type=2, cert_env=2, device_env=0),
        ),
    )


def devicetoken_type():
    return dict(
        apns="apns",
        voip="voip"
    )


class DeviceOptions:
    @dataclass
    class DeviceType(DataClassModel):
        ios: int = 0  # FloInternal or FloExternal iphone
        ipad: int = 1  # Flo iPad QC
        ipad_prod: int = 2  # Flo iPad Production
        ios_qa: int = 3  # FloQC iphone
        ios_dev: int = 4  # FloDEV iphone
        mac_prod: int = 5  # FloMac Production
        mac_qa: int = 6  # FloMac QC

        IOS_TYPES = [0, 3, 4]
        IPAD_TYPES = [1, 2]
        MAC_TYPES = [5, 6]

        @classmethod
        def get_list_by_cert_env(cls, cert_env):
            return (
                cls().list_value() if cert_env in DeviceOptions.CertEnv.MAC_CERTS else cls.IOS_TYPES + cls.IPAD_TYPES
            )

    @dataclass
    class StatusAppRun(DataClassModel):
        not_running: int = 0  # default
        active: int = 1
        background: int = 2  # need to push silent notification to wake-up app

    @dataclass
    class EnvSilent(DataClassModel):
        # This field just for dev frontend to debug and check silent push notification from server side
        silent: int = 0  # it will silent (default)
        alert: int = 1  # has alert + sound

    @dataclass
    class DeviceEnv(DataClassModel):
        beta: int = 0  # beta flo app (default)
        test: int = 1  # for dev, QC app

    @dataclass
    class CertEnv(DataClassModel):
        # Push mail and silent push (support iPhone/iPad/Mac)
        prod: int = 0
        dev: int = 1
        # Call video/audio (support iPad/iPhone - only) >> VoIP certificate
        voip_prod: int = 2
        voip_dev: int = 3

        IOS_IPAD_CERTS = [0, 1, 2, 3]
        MAC_CERTS = [0, 1]

        def get_list_by_device_type(self, device_type):
            return self.IOS_IPAD_CERTS if device_type not in DeviceOptions.DeviceType.MAC_TYPES else self.MAC_CERTS


if __name__ == '__main__':
    print(DeviceOptions.DeviceType().MAC_TYPES)
    print(DeviceOptions.CertEnv().MAC_CERTS)
