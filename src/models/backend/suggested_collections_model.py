import random
import time

from src.obj.project_data import ProjectInfo
from src.utils import random_util, DotDict

api_name = "suggested_collections"


def endpoint():
    return DotDict(dict(
        url=ProjectInfo.data.url.suggested_collections,
        url_delete=ProjectInfo.data.url.suggested_collections_delete,
        last_modified=ProjectInfo.data.last_modified.suggested_collection
    ))


def criterion_list():
    return dict(
        VTODO=[dict(type=4, value="Auto ToDo")],
        VJOURNAL=[dict(type=2, value="Auto Note")],
        VEVENT=[
            dict(type=8, value="Auto Event"),
            dict(type=16, value=[dict(email="a16@gmail.com"), dict(email="b16@gmail.com")]),
            dict(type=32, value="Auto Event Location"),
        ],
        VCARD=[
            dict(type=128, value="Auto Contact Company"),
            dict(type=256, value=[dict(email="a256@gmail.com"), dict(email="b256@gmail.com")]),
        ],
        EMAIL=[
            dict(type=1, value="Auto Email"),
            dict(type=8192, value=[dict(email="a8192@gmail.com"), dict(email="b8192@gmail.com")]),
            dict(type=16384, value="Auto Email Body"),
        ],
        CSFILE=[dict(type=512, value="Auto Cloud File")],
        URL=[dict(type=64, value="Auto URL")],
        LOCAL_FILTER=[dict(type=2048, value="Auto Local Filter")],
        CALENDAR=[dict(type=32768, value="Auto Calendar 3rd Account")],
        TAB_BAR=[dict(type=4096, value="Auto Tab Bar")],
        IMAP_FOLDER=[dict(type=65536, value="Auto IMAP 3rd Account")],
    )


def criterion_array_list():
    result = {k: v for k in ("VEVENT", "VCARD", "EMAIL") for v in criterion_list()[k] if isinstance(v["value"], list)}
    return result


def normal_criterion_list():
    normal_list = {
        key: [v for v in value if not isinstance(v['value'], list)]
        for key, value in criterion_list().items()
    }
    return normal_list


def required(collection_id="", criterion_type="", criterion_value="", object_type="", **kwargs):
    cri_type = criterion_type or random.choice(
        list(item["type"] for sublist in normal_criterion_list().values() for item in sublist)
    )
    cri_value = [
        item["value"] for sub in criterion_list().values() for item in sub if item["type"] == cri_type][-1]
    obj_type = [k for k, v in criterion_list().items() if any(item['type'] == cri_type for item in v)][-1]

    payload = dict(
        collection_id=collection_id if collection_id == 0 else (collection_id or random_util.random_int_by_len(6)),
        criterion_type=cri_type,
        criterion_value=criterion_value or cri_value,
        object_type=object_type or obj_type,
        group_id=random_util.random_int_by_len(3),
        frequency_used=random_util.random_int_min_max(0, 1000)
    ) | kwargs

    return payload


def full_params(**kwargs):
    payload = dict(
        third_object_uid="",
        third_object_type=0,
        account_id=0,
        action_time=round(time.time(), ndigits=3)
    )
    return payload | required(**kwargs)
