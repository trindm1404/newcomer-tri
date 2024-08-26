import random
from dataclasses import dataclass

from src.models.dataclass_model import DataClassModel
from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

api_name = "system_collections"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.system_collections,
        url_delete=ProjectInfo.data.url.system_collections_delete,
        last_modified=ProjectInfo.data.last_modified.system_collections
    ))


def enum_list():
    return dict(
        type_list=[
            (1, dict(email=dict())),
            (2, dict(event=dict())),
            (3, dict(todo=dict())),
            (4, dict(contact=dict())),
            (5, dict(note=dict())),
            (6, dict(website=dict())),
            (7, dict(file=dict())),
            (8, {keys: dict() for keys in ("email", "event", "todo", "note", "contact", "website", "file")}),
            (10, dict(call=dict())),
        ],
        enable_mini_months=(0, 1),
        enable_quick_views=(0, 1),
        show_mini_months=(0, 1),
    )


def filter_params(scs_type=None):
    scs_type = scs_type or SysColOpts.Type().random_value()
    content_type = SysColOpts.Type().get_filter(scs_type)

    sub_filter_value = dict()
    local_filter_value = {
        "version": "v1",
        "activeBox": list(content_type)[0],
        "expanded": random.choice((False, True)),
    }

    for keys in list(content_type):
        random_sort_by = random_util.random_int_min_max(1, 10)
        random_filter = random_util.random_int_min_max(1, 10)

        sub_filter_value = sub_filter_value | content_type[keys]
        local_filter_value = local_filter_value | content_type[keys]

        sub_filter_value[keys] = dict(filter=random_filter, sort_by=random_sort_by)
        local_filter_value[keys] = {
            "sbSectionExpandedStates": {
                "collections": True,
                "accounts": True,
                "mailboxes": True,
                "suggestions": True
            },
            "accountGroupExpanded": [],
            "collectionGroupExpanded": list(range(random_sort_by, random_filter)),
            "filters": [],
            "suggestions": []
        }

    return dict(
        sub_filter=sub_filter_value,
        local_filter=local_filter_value,
    )


def required(name="", type=None, **kwargs):
    payload = dict(
        name=name or f"[FUNC] System Collection {random_util.random_fake_username()}",
        type=type or SysColOpts.Type().random_value()
    ) | kwargs
    return payload


def full_params(**kwargs):
    scs_type = kwargs.pop("type", None) or SysColOpts.Type().random_value()
    filters = filter_params(scs_type)
    payload = dict(
        enable_mini_month=random.choice((0, 1)),
        enable_quick_view=random.choice((0, 1)),
        show_mini_month=random.choice((0, 1)),
        sub_filter=filters["sub_filter"],
        local_filter=filters["local_filter"],
    )
    return payload | required(type=scs_type, **kwargs)


class SysColOpts:
    @dataclass
    class Type(DataClassModel):
        Email: int = 1
        Calendar: int = 2
        Todos: int = 3
        Contacts: int = 4
        Notes: int = 5
        Websites: int = 6
        Files: int = 7
        Organizer: int = 8
        Calls: int = 10

        @staticmethod
        def get_filter(value: int):
            match value:
                case 1:
                    return dict(email=dict())
                case 2:
                    return dict(event=dict())
                case 3:
                    return dict(todo=dict())
                case 4:
                    return dict(contact=dict())
                case 5:
                    return dict(note=dict())
                case 6:
                    return dict(website=dict())
                case 7:
                    return dict(file=dict())
                case 10:
                    return dict(call=dict())
                case _:
                    return {keys: dict() for keys in ("email", "event", "todo", "note", "contact", "website", "file")}


if __name__ == '__main__':
    print(SysColOpts.Type().list_key())
