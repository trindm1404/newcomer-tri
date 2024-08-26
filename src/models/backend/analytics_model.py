from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util


def endpoint():
    return DotDict(dict(
        url_events=ProjectInfo.data.url.events,
        url_events_click=ProjectInfo.data.url.events_click,
    ))


def required_events(event_id=""):
    payload = dict(event_id=event_id or f"tracking_event_{random_util.random_int_by_len(5)}")
    return payload


def full_params_events(event_id="", event_desc="", event_category="", **kwargs):
    payload = dict(
        **required_events(event_id=event_id),
        event_desc=event_desc or f"Event desc - {random_util.random_sentence()}",
        event_category=event_category or f"Event category - {random_util.random_sentence()}"
    ) | kwargs
    return payload


def full_params_events_click(user_email="", build_number="", event_id="", platform="", env="", **kwargs):
    payload = dict(
        user_email=user_email or ProjectInfo.data.user,
        build_number=build_number or str(random_util.random_int_by_len(10)),
        event_id=event_id or f"tracking_event{random_util.random_int_by_len(5)}",
        platform=platform or random_util.generate_random_platform(),
        env=env,
    ) | kwargs

    return payload
