import inspect
import random
from typing import Final

from src.obj.project_data import ProjectInfo
from src.routes.admin.admin import Admin
from src.routes.admin.email_groups import EmailGroup
from src.routes.admin.features import Features
from src.routes.admin.groups import Groups
from src.routes.admin.permissions import Permissions
from src.routes.admin.roles import Roles
from src.routes.admin.users import Users
from src.routes.backend.analytics import Analytics
from src.routes.backend.api_last_modified import ApiLastModified
from src.routes.backend.call_history import CallHistory
from src.routes.backend.chat import Chat
from src.routes.backend.client_report_error_realtime import ClientReportErrorRealtime
from src.routes.backend.clouds import Clouds
from src.routes.backend.collection_activities import CollectionActivities
from src.routes.backend.collection_comments import CollectionComments
from src.routes.backend.collection_histories import CollectionHistories
from src.routes.backend.collection_icons import CollectionIcons
from src.routes.backend.collection_notifications import CollectionNotifications
from src.routes.backend.collections import Collections
from src.routes.backend.collections_instance_member import CollectionsInstanceMember
from src.routes.backend.collections_member import CollectionsMember
from src.routes.backend.conference import Conference
from src.routes.backend.conference_chat import ConferenceChat
from src.routes.backend.conference_history import ConferenceHistory
from src.routes.backend.conference_members import ConferenceMembers
from src.routes.backend.contact import Contact
from src.routes.backend.contact_avatar import ContactAvatar
from src.routes.backend.credential import Credential
from src.routes.backend.devicetoken import DeviceToken
from src.routes.backend.file_member import FileMember
from src.routes.backend.files import Files
from src.routes.backend.files_comment import FilesComment
from src.routes.backend.histories import Histories
from src.routes.backend.kanban_cards import KanbanCards
from src.routes.backend.kanbans import Kanbans
from src.routes.backend.linked_collection_object_members import (
    LinkedCollectionObjectMembers,
)
from src.routes.backend.linked_collection_objects import LinkedCollectionObjects
from src.routes.backend.linked_objects import LinkedObjects
from src.routes.backend.manual_rules import ManualRules
from src.routes.backend.metadata_emails import MetadataEmails
from src.routes.backend.object_orders import ObjectOrders
from src.routes.backend.platform_setting import PlatformSetting
from src.routes.backend.real_time import RealTime
from src.routes.backend.recent_objects import RecentObjects
from src.routes.backend.setting import Setting
from src.routes.backend.share_members import ShareMembers
from src.routes.backend.subscription import Subscription
from src.routes.backend.suggested_collections import SuggestedCollections
from src.routes.backend.system_collections import SystemCollections
from src.routes.backend.third_party_account import ThirdPartyAccount
from src.routes.backend.todos import Todos
from src.routes.backend.trackings import Trackings
from src.routes.backend.trash_members import TrashMembers
from src.routes.backend.trashes import Trashes
from src.routes.backend.url_members import UrlMembers
from src.routes.backend.urls import Urls
from src.routes.backend.user import User
from src.routes.chime.attendees import Attendees
from src.routes.chime.channel import Channel
from src.routes.chime.chatting import Chatting
from src.routes.chime.meetings import Meetings
from src.routes.oauth2.signup import SignUp
from src.routes.oauth2.token import Token


def freeze_args(init_args):
    """
    Freeze arguments for SingletonMeta
    :param init_args: object init arguments to freeze
    :return: frozen arguments
    """
    if isinstance(init_args, dict):
        return frozenset((key, freeze_args(value)) for key, value in init_args.items())
    elif isinstance(init_args, list):
        return tuple(freeze_args(value) for value in init_args)
    return init_args


class SingletonMeta(type):
    """ Singleton that keep single instance for single set of arguments. E.g.:
    assert SingletonArgs('spam') is not SingletonArgs('eggs')
    assert SingletonArgs('spam') is SingletonArgs('spam')
    """
    _instances = {}
    _init = {}

    def __init__(cls, name, bases, dct):
        cls._init[cls] = dct.get('__init__', None)

    def __call__(cls, *args, **kwargs):
        init = cls._init[cls]
        if init is not None:
            key = (
                cls,
                freeze_args(
                    inspect.getcallargs(init, None, *args, **kwargs)
                )
            )
        else:
            key = cls

        if key not in cls._instances:
            cls._instances[key] = super(SingletonMeta, cls).__call__(*args, **kwargs)
        return cls._instances[key]


class BaseServices(metaclass=SingletonMeta):
    def __init__(self, headers=None, email=None):
        self.headers = headers or ProjectInfo.data.headers
        self.email = (
                email
                or self.headers.get("auto_request_id", "").split("-floauto.")[-1] + ProjectInfo.data.domain
                or ProjectInfo.data.user
        )
        self.username = self.email.split("@")[0]
        self.role = RolesModel.ROLE_OWNER

    @property
    def is_member(self):
        return self.role == "member"

    @classmethod
    def get_by_role(cls, user_fixture: dict = None, user_role: str = None):
        """
        Get Services object for the specified actor by role.
        Possible values for col_role can be either or (following common convention in existing code):
        - owner: For the collection's owner
        - member: For the collection's member #1
        - other value: For other users which match key in user_fixture
        :return: Services object
        """
        if not user_fixture:
            return cls()
        match user_role:
            case "owner":
                get_key_name = "owner_user"
            case "member":
                get_key_name = "member_user_1"
            case _:
                get_key_name = user_role

        return cls(user_fixture[get_key_name][0])

    @classmethod
    def get_or_init(cls, service_obj: 'BaseServices', /) -> 'BaseServices':
        return service_obj or cls()


class ChimeServices(BaseServices):
    def __init__(self, headers=None, email=None):
        super().__init__(headers, email)
        self.meetings = Meetings(self.headers)
        self.attendees = Attendees(self.headers)
        self.chatting = Chatting(self.headers)
        self.channel = Channel(self.headers)


class Services(ChimeServices):
    def __init__(self, headers=None, email=None):
        super().__init__(headers, email)
        self.api_last_modified = ApiLastModified(self.headers, self.email)
        self.clouds = Clouds(self.headers)
        self.collection_icons = CollectionIcons(self.headers)
        self.collections = Collections(self.headers, self.email)
        self.linked_collection_objects = LinkedCollectionObjects(self.headers)
        self.linked_collection_object_members = LinkedCollectionObjectMembers(self.headers)
        self.linked_objects = LinkedObjects(self.headers)
        self.contact_avatar = ContactAvatar(self.headers)
        self.recent_objects = RecentObjects(self.headers)
        self.histories = Histories(self.headers)
        self.metadata_emails = MetadataEmails(self.headers, self.email)
        self.trackings = Trackings(self.headers)
        self.kanbans = Kanbans(self.headers, self.email)
        self.kanban_cards = KanbanCards(self.headers)
        self.third_party_account = ThirdPartyAccount(self.headers)
        self.system_collections = SystemCollections(self.headers, self.email)
        self.suggested_collections = SuggestedCollections(self.headers)
        self.share_members = ShareMembers(self.headers)
        self.collections_member = CollectionsMember(self.headers)
        self.collections_instance_member = CollectionsInstanceMember(self.headers)
        self.collection_comments = CollectionComments(self.headers)
        self.collection_histories = CollectionHistories(self.headers)
        self.collection_notifications = CollectionNotifications(self.headers)
        self.collection_activities = CollectionActivities(self.headers)
        self.file_member = FileMember(self.headers)
        self.files_comment = FilesComment(self.headers)
        self.manual_rules = ManualRules(self.headers)
        self.trashes = Trashes(self.headers)
        self.trash_members = TrashMembers(self.headers)
        self.setting = Setting(self.headers)
        self.contact = Contact(self.headers)
        self.subscription = Subscription(self.headers)
        self.call_history = CallHistory(self.headers, self.email)
        self.conference = Conference(self.headers, self.email)
        self.conference_members = ConferenceMembers(self.headers, self.email)
        self.conference_history = ConferenceHistory(self.headers, self.email)
        self.credential = Credential(self.headers, self.email)
        self.conference_chat = ConferenceChat(self.headers)
        self.urls = Urls(self.headers)
        self.url_members = UrlMembers(self.headers)
        self.user = User(self.headers)
        self.platform_setting = PlatformSetting(self.headers)
        self.devicetoken = DeviceToken(self.headers)
        self.files = Files(self.headers)
        self.real_time = RealTime(self.headers)
        self.chat = Chat(self.headers)
        self.object_orders = ObjectOrders(self.headers)
        self.todos = Todos(self.headers)
        self.analytics = Analytics()
        self.report_error_realtime = ClientReportErrorRealtime()


class AdminServices(BaseServices):
    def __init__(self, headers=None, email=None):
        super().__init__(headers or ProjectInfo.data.headers_po, email or ProjectInfo.data.user_po)
        self.groups = Groups(self.headers, self.email)
        self.users = Users(self.headers)
        self.email_group = EmailGroup(self.headers)
        self.admin = Admin(self.headers)
        self.roles = Roles(self.headers)
        self.permissions = Permissions(self.headers)
        self.features = Features(self.headers)


class OAuth2Services:
    def __init__(self, headers=None):
        self.signup = SignUp(headers)
        self.token = Token(headers)


class RolesModel:
    ROLE_OWNER: Final[str] = "owner"
    ROLE_MEMBER: Final[str] = "member"

    ACTOR_OWNER_USER: Final[str] = "owner_user"
    ACTOR_MEMBER_USER_1: Final[str] = "member_user_1"
    ACTOR_MEMBER_USER_2: Final[str] = "member_user_2"

    user_roles: Final[list] = [ROLE_OWNER, ROLE_MEMBER]
    member_actors: Final[list] = [ACTOR_MEMBER_USER_1, ACTOR_MEMBER_USER_2]
    all_actors: Final[list] = [ACTOR_OWNER_USER] + member_actors

    class Actor(dict):
        def __init__(
                self,
                owner: Services | dict = None,
                member: Services | dict = None,
                member_2: Services | dict = None
        ):
            super().__init__()
            self.owner = owner
            self.member = member
            self.member_2 = member_2

        # Support get attribute of class like a dict
        def __getattr__(self, key):
            if key:
                self[key].role = RolesModel.ROLE_OWNER if key == RolesModel.ROLE_OWNER.lower() else RolesModel.ROLE_MEMBER
            return self[key]

        # Support set attribute of class like a dict
        def __setattr__(self, key, value):
            self[key] = value

        def __getitem__(self, key):
            val = super().__getitem__(key)
            if isinstance(val, dict) and val.get("access_token"):
                try:
                    val_sv = val.pop("access_token")(**val)
                except TypeError:
                    val_sv = val
                self[key] = val_sv
                new_val = val_sv
            else:
                new_val = val
            return new_val

    @classmethod
    def get_random_role(cls) -> str:
        return random.choice(cls.user_roles)

    @classmethod
    def is_member_role(cls, user_role: str) -> bool:
        return user_role != cls.user_roles[0]

    @classmethod
    def get_other_role(cls, actor_role: str) -> str:
        """
        Checks the input role name and return the opposite one.
        Typically, input: 'member' -> output: 'owner', and vice versa
        """
        return [
            "", list(set(cls.user_roles) - {actor_role})[0]
        ][actor_role in cls.user_roles]

    @classmethod
    def get_actor_name(cls, role_name: str) -> str:
        """
        Checks the input role name and return the corresponding actor (2-actor contexts)
        """
        return cls.ACTOR_MEMBER_USER_1 if cls.is_member_role(role_name) else cls.ACTOR_OWNER_USER

    @classmethod
    def get_random_roles(cls):
        roles = cls.user_roles[:]
        random.shuffle(roles)
        return roles
