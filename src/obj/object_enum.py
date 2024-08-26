import random
import uuid
from typing import Final, Any

from src.obj.project_data import ProjectInfo
from src.utils import DotDict, random_util
from src.utils.random_util import random_fake_username, random_int_min_max


class ObjectsModel:
    OBJ_KEY_TODO: Final = "TODO"
    OBJ_KEY_EVENT: Final = "EVENT"
    OBJ_KEY_NOTE: Final = "NOTE"
    OBJ_KEY_CONTACT: Final = "CONTACT"
    OBJ_KEY_BOOKMARK: Final = "BOOKMARK"
    OBJ_KEY_FILE: Final = "FILE"
    OBJ_KEY_COLLECTION: Final = "COLLECTION"
    OBJ_KEY_blank: Final = "blank"

    TODO = "VTODO"
    EVENT = "VEVENT"
    NOTE = "VJOURNAL"
    CONTACT = "VCARD"
    BOOKMARK = "URL"
    FILE = "CSFILE"
    EMAIL = "EMAIL"
    GMAIL = "GMAIL"
    EMAIL365 = "EMAIL365"
    CONFERENCING = "CONFERENCING"
    CHAT = "CHAT"
    SCHEDULE_CALL = "SCHEDULE_CALL"
    CONFERENCE_HISTORY = "CONFERENCE_HISTORY"
    COLLECTION = "FOLDER"
    SYSTEM_COLLECTION = "SYSTEM_COLLECTION"
    blank = ""
    RECEIVER = "RECEIVER"
    SENDER = "SENDER"
    INVITEE = "INVITEE"

    def __iter__(self):
        # first start by grabbing the Class items
        iters = dict(
            (x, y) for x, y in ObjectsModel.__dict__.items()
            if (not callable(y) and not x.startswith('_') and str(x).isupper() and not x.startswith('OBJ_KEY_'))
            or x == "blank"
        )

        # then update the class items with the instance items
        iters.update(self.__dict__)

        # now 'yield' through the items
        for x, y in iters.items():
            yield x, y

    @classmethod
    def get_dict(cls):
        return DotDict(dict(ObjectsModel()))

    @classmethod
    def __make_outcome(cls, income) -> DotDict[str, dict]:
        if not isinstance(income, list):
            income = [income]
        outcome_dict = {k: v for x in income for k, v in cls.get_dict().items() if x in (k, v)}
        return DotDict(
            dict=outcome_dict,
            list_key=list(outcome_dict.keys()),
            list_val=list(outcome_dict.values()),
            list_mix=list(outcome_dict.keys()) + list(outcome_dict.values())
        )

    @classmethod
    def custom(cls, income=None):
        return cls.__make_outcome(income)

    @classmethod
    def histories(cls, source_income=None, destination_income=None):
        list_default_source = [
            cls.CONTACT, cls.RECEIVER, cls.SENDER, cls.INVITEE
        ]
        list_default_destination = [
            cls.EVENT, cls.EMAIL, cls.GMAIL, cls.EMAIL365, cls.blank
        ]
        return DotDict(
            source=cls.__make_outcome(source_income or list_default_source),
            destination=cls.__make_outcome(destination_income or list_default_destination)
        )

    @classmethod
    def dav(cls, income=None):
        list_default = [cls.TODO, cls.EVENT, cls.NOTE, cls.CONTACT]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def caldav(cls, income=None):
        list_default = [cls.TODO, cls.EVENT, cls.NOTE]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def carddav(cls, income=None):
        list_default = [cls.CONTACT]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def api(cls, income=None, env=""):
        list_default = [
            item for item in cls.linked_collection_objects(income=income, env=env).list_key if
            item not in cls.dav().list_key
        ]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def collections(cls, income=None):
        list_default = [cls.COLLECTION, cls.SYSTEM_COLLECTION]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def call_event(cls, income=None):
        list_default = [cls.SCHEDULE_CALL, cls.CONFERENCE_HISTORY]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def v41(cls, income=None):
        list_default = [cls.CHAT, cls.SCHEDULE_CALL, cls.CONFERENCE_HISTORY]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def api_object_id(cls, income=None):
        list_default = cls.collections().list_key + [cls.BOOKMARK, cls.FILE]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def linked_collection_objects(cls, income=None, env=""):
        list_default = [
            cls.TODO, cls.EVENT, cls.NOTE, cls.CONTACT, cls.BOOKMARK,
            cls.FILE, cls.EMAIL, cls.GMAIL, cls.EMAIL365, cls.CONFERENCING
        ]
        if "40" not in env:
            list_default = list_default + cls.v41().list_key
        return cls.__make_outcome(income or list_default)

    @classmethod
    def linked_collection_object_members(cls, income=None):
        return cls.linked_collection_objects(income)

    @classmethod
    def kanban_cards(cls, income=None):
        list_default = [
            cls.TODO, cls.EVENT, cls.NOTE, cls.CONTACT, cls.BOOKMARK,
            cls.FILE, cls.EMAIL, cls.GMAIL, cls.EMAIL365
        ]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def kanban_cards_shared_col(cls, income=None):
        list_default = [
            cls.TODO, cls.EVENT, cls.NOTE, cls.CONTACT, cls.BOOKMARK,
            cls.FILE, cls.EMAIL, cls.GMAIL
        ]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def linked_objects(cls, income=None, env=""):
        return cls.linked_collection_objects(income, env)

    @classmethod
    def share(cls, income=None) -> DotDict:
        list_default = [cls.BOOKMARK, cls.EVENT, cls.NOTE, cls.TODO]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def collection_comments(cls, income=None) -> DotDict:
        return cls.share(income)

    @classmethod
    def collection_histories(cls, income=None):
        return cls.share(income)

    @classmethod
    def metadata_emails(cls, income=None):
        list_default = [cls.EMAIL, cls.GMAIL, cls.EMAIL365]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def trackings(cls, income=None):
        list_default = [cls.EMAIL, cls.GMAIL, cls.EMAIL365]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def trashes(cls, income=None):
        list_default = [
            cls.EMAIL, cls.FILE, cls.COLLECTION, cls.BOOKMARK, cls.CONTACT,
            cls.EVENT, cls.NOTE, cls.TODO, cls.SYSTEM_COLLECTION

        ]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def trash_members(cls, income=None):
        list_default = [cls.BOOKMARK, cls.EVENT, cls.NOTE, cls.TODO]
        return cls.__make_outcome(income or list_default)

    @classmethod
    def recent_objects(cls, income=None):
        list_default = [cls.CONTACT, cls.NOTE]
        return cls.__make_outcome(income or list_default)

    # FUNCTIONS #

    @classmethod
    def pick_random_object_type(cls, src_dict: DotDict[str, Any], excl_list: list = None) -> str:
        """
        Pick a random ObjectType item value from a source
        :param src_dict: The DotDict which is result of ObjectsModel#__make_outcome
        :param excl_list: The list of ObjectType item values to exclude
        """
        return random_util.pick_random_item(src_dict.list_val, excl_list=excl_list)

    @classmethod
    def random_share_object_type(cls, excl_list: list = None) -> str:
        """
        Pick a random ObjectType item value for share collection
        """
        return cls.pick_random_object_type(cls.share(), excl_list=excl_list)

    @classmethod
    def get_object_key_by_value(cls, obj_type_val: str) -> str:
        """
        Find ObjectType item name associated with value
        """
        objects_dict = cls.get_dict()
        matched_obj_names = [k for k, v in objects_dict.items() if v == obj_type_val]
        return matched_obj_names[0] if matched_obj_names else ""

    @classmethod
    def get_object_value_by_key(cls, obj_type_name: str) -> str:
        """
        Get ObjectType item value associated with key name
        """
        return cls.get_dict()[obj_type_name]

    @classmethod
    def convert_to_object_key(cls, obj_type_val: str) -> str:
        """
        Convert ObjectType to value
        """
        objects_dict = cls.get_dict()
        matched_obj_names = [k for k, v in objects_dict.items() if obj_type_val in (k, v)]
        return matched_obj_names[0] if matched_obj_names else None

    @classmethod
    def convert_to_object_value(cls, obj_type_val: str) -> str:
        """
        Convert ObjectType to value
        """
        objects_dict = cls.get_dict()
        matched_obj_names = [v for k, v in objects_dict.items() if obj_type_val in (k, v)]
        return matched_obj_names[0] if matched_obj_names else None

    @classmethod
    def is_object_todo(cls, obj_type_val) -> bool:
        """
        Check if the object type with 'obj_type_val' is a to-do item
        """
        todo_obj_val = cls.TODO
        if obj_type_val not in list(cls.get_dict().values()):
            raise ValueError(f"{obj_type_val} is invalid")
        return todo_obj_val == obj_type_val

    @classmethod
    def object_href_string(cls, object_type: str, *, email=None, calendar_uri=None, object_uid=None) -> str:
        caldav_list = (
                cls.caldav().list_key + cls.caldav().list_val + [cls.SCHEDULE_CALL]
        )
        match object_type:
            case _ if object_type in [cls.OBJ_KEY_COLLECTION, cls.COLLECTION]:
                return (
                    f"{ProjectInfo.data.url.dir_calendarserver}"
                    f"{email or ProjectInfo.data.user}/"
                    f"{calendar_uri or str(uuid.uuid1())}"
                )
            case _ if object_type in caldav_list:
                return (
                    f"{ProjectInfo.data.url.dir_calendarserver}"
                    f"{email or ProjectInfo.data.user}/"
                    f"{calendar_uri or str(uuid.uuid1())}/"
                    f"{object_uid or str(uuid.uuid4())}.ics"
                )
            case _ if object_type in [cls.OBJ_KEY_CONTACT, cls.CONTACT]:
                return (
                    f"{ProjectInfo.data.url.dir_addressbookserver}"
                    f"{email or ProjectInfo.data.user}/"
                    f"{email or ProjectInfo.data.user}/"
                    f"{object_uid or str(uuid.uuid4())}.vcf"
                )
            case _:
                return ""

    @classmethod
    def random_objects_data(cls, object_type=None, object_uid=None, **kwargs):
        object_type = object_type if object_type is not None else random.choice(
            cls.linked_collection_objects().list_val
        )
        payload = dict(
            object_type=object_type,
            object_uid=object_uid or str(uuid.uuid4())
        )

        match object_type:
            case object_type if object_type in (ObjectsModel.dav().list_mix + [ObjectsModel.SCHEDULE_CALL]):
                payload |= dict(
                    object_href=kwargs.get("object_href") or cls.object_href_string(
                        object_type,
                        email=kwargs.get("email") or ProjectInfo.data.user,
                        calendar_uri=kwargs.get("calendar_uri") or str(uuid.uuid1()),
                        object_uid=payload['object_uid'])
                )
            case object_type if object_type in ("RECEIVER", "SENDER", "INVITEE"):
                payload |= dict(
                    object_uid=kwargs.get("email") or f"{random_fake_username()}{ProjectInfo.data.domain}"
                )
            case "EMAIL":
                payload |= dict(
                    object_uid=object_uid or dict(
                        uid=random_int_min_max(1, 4999999) + random_int_min_max(0, 5000000),
                        path=random.choice([path for path in ProjectInfo.data.mail_boxes if path != 'Trash'])
                    )
                )

        return payload

    @classmethod
    def object_href_replace(
            cls, _object_data, *, owner_email=None, member_email=None,
            owner_calendar_uri=None, member_calendar_uri=None, is_member=True
    ) -> list:
        _object_data = [_object_data] if not isinstance(_object_data, list) else _object_data
        for item in _object_data:
            if item.get("object_href", None) in (None, ""):
                continue
            if is_member:
                item["object_href"].replace(owner_email, member_email).replace(owner_calendar_uri, member_calendar_uri)
            else:
                item["object_href"].replace(member_email, owner_email).replace(member_calendar_uri, owner_calendar_uri)
        return _object_data

    @classmethod
    def objects_input(cls, objects_data: dict | list) -> list:
        _objects_data = objects_data.get("data", objects_data) if isinstance(objects_data, dict) else objects_data
        _objects_data = [_objects_data] if not isinstance(_objects_data, list) else _objects_data

        result = []
        for item in objects_data:
            if item.get("object_id", None):
                result.append(
                    dict(
                        object_id=item.get("object_id", None),
                        object_type=item.get("object_type", None),
                    ))
            else:
                result.append(
                    dict(
                        object_uid=item.get("object_uid", None),
                        object_type=item.get("object_type", None),
                        object_href=item.get("object_href", None),
                    ))
        return dict(data=result) if isinstance(objects_data, dict) and objects_data.get("data") else result


if __name__ == '__main__':
    print(ObjectsModel().COLLECTION)
    print(ObjectsModel.get_dict())
    print(ObjectsModel.collection_histories(["BOOKMARK"]).dict)
    print(ObjectsModel.collection_histories(["EVENT", "TODO", "NOTE"]).list_key)
    print(ObjectsModel.collection_histories(["BOOKMARK", "TODO", "EVENT", "NOTE"]).list_val)
    print(', '.join(ObjectsModel.histories().source.list_val))
