# Error messages for the API
from src.utils import DotDict


class ErrMsgDict(dict):
    """
    This class will help generate appropriate error data (Ex: code, message, attributes)
    to compare with the response error data
    """

    def __init__(self, param="", code="", message="", attributes=None, value=None):
        super().__init__()
        self.param = param
        self.code = code
        self.message = message
        self.attributes = attributes
        self.value = value

    # Support get attribute of class like a dict
    def __getattr__(self, key):
        return self[key]

    # Support set attribute of class like a dict
    def __setattr__(self, key, value):
        self[key] = value

    # Support operator add between 2 classes
    # This will combine messages of classes based on the param of the first item
    def __add__(self, other):
        _new_obj = ErrMsgDict(**self)
        _new_obj.message = _new_obj.__add_string(other.message, param_val=self.param)
        return _new_obj

    # Add string to message attribute
    def __add_string(self, error_str, value="", param_val=None):
        if param_val in [None, ""]:
            param_val = "{param}" if self.param == "" else self.param
        _msg_str = error_str.replace("{param}", str(param_val)).replace(
            "{value}", str(value)
        )
        _msg = _msg_str if self.message == "" else f", {_msg_str}"
        self.message += _msg
        return self.message

    # Set string of message attribute
    def __set_string(self, error_str, value="", param_val=None):
        if param_val in [None, ""]:
            param_val = "{param}" if self.param == "" else self.param
        _msg_str = error_str.replace("{param}", str(param_val)).replace(
            "{value}", str(value)
        )
        self.message = _msg_str
        return self.message

    # Update param of object
    def set_param(self, value):
        _param = self.param or "{param}"
        self.message.replace(_param, value)
        self.param = value
        return self

    # Update attributes of object
    def set_attributes(self, value):
        self.attributes = value
        return self

    # Update value of object
    def set_value(self, value):
        self.value = value
        return self

    def get_custom(self, include=None):
        include = include or ["param", "code", "message", "attributes", "value"]
        return {k: v for k, v in self.items() if k in include}

    def get_value_and_message(self):
        return self.get_custom(["value", "message"])

    # Support input other attributes for expansion if necessary
    def custom(self, **kwargs):
        return DotDict(self | kwargs)

    # Return the format of error dict
    def error_dict(self, **kwargs):
        if kwargs.pop("admin", False):
            return self.admin_error_dict(**kwargs)

        _code = kwargs.pop("code", self.code) or "validationFailed"

        _message = kwargs.pop("message", self.message)
        _param = kwargs.pop("param", None)
        if _param is not None:
            _message = (
                _message.replace(self.param, _param)
                if self.param != "" and "{param}" not in _message
                else _message.replace("{param}", _param)
            )

        _value = kwargs.pop("value", "None")
        if _value != "None":
            self.attributes = {_param or self.param: _value}

        _attributes = kwargs.pop("attributes", "None")
        if _attributes != "None":
            self.attributes = _attributes
        self.attributes = {} if self.attributes is None else self.attributes

        return (
            dict(
                code=_code,
                message=_message,
            )
            | (
                dict(attributes=self.attributes)
                if self.attributes is not False
                else dict()
            )
            | kwargs
        )

    # Return the format of admin error dict
    def admin_error_dict(self, is_single=False, **kwargs):
        _code = kwargs.pop("code", "None")
        _message = kwargs.pop("message", "None")
        _message = self.message if _message == "None" else _message
        return (
            dict(
                code=self.code if _code == "None" else _code,
                error=dict(message=_message if is_single else [_message]),
            )
            | kwargs
        )

    # Return the format of chime error dict
    def chime_error_dict(self, **kwargs):
        _code = kwargs.pop("code", "None")
        _message = kwargs.pop("message", "None")
        _message = self.message if _message == "None" else _message
        return (
            dict(
                statusCode=self.code if _code == "None" else _code,
                message=_message,
            )
            | kwargs
        )

    # Input appropriate value to remove attributes field from error dict
    def no_attributes(self):
        self.attributes = False
        return self

    # Input empty value ({}) to attributes field
    def attributes_empty(self):
        self.attributes = {}
        return self

    # Input field value ({param: value}) to attributes field
    def attributes_param(self, value=None):
        value = value if value is not None else self.value
        if isinstance(value, dict):
            value = value.get(self.param, None)
        self.attributes = (
            {self.param: value} if self.attributes is None else self.attributes
        )
        return self

    # Return error dict without input param
    def pop_param(self, param="param"):
        return {k: v for k, v in self.items() if k != param}

    # Get then empty the message attribute string
    def pop_message(self):
        msg, self.message = self.message, ""
        return msg

    def validationFailed(self):
        self.code = "validationFailed"
        return self

    def badRequest(self):
        self.code = "badRequest"
        return self

    # - validationFailed
    def string(self):
        self.__add_string("{param} must be a string")
        return self

    def each_string(self):
        self.__add_string("each value in {param} must be a string")
        return self

    def value_must_be_string(self):
        self.__add_string("the value must be a string")
        return self

    def integer(self):
        self.__add_string("{param} must be an integer number")
        return self

    def each_integer(self):
        self.__add_string("each value in {param} must be an integer number")
        return self

    def positive(self):
        self.__add_string("{param} must be a positive number")
        return self

    def positive_integer(self):
        self.__add_string("must be an positive integer number")
        return self

    def integer_and_positive(self):
        self.integer().positive()
        return self

    def number(self):
        self.__add_string(
            "{param} must be a number conforming to the specified constraints"
        )
        return self

    def boolean(self):
        self.__add_string("{param} must be a boolean value")
        return self

    def email(self):
        self.__add_string("{param} must be an email")
        return self

    def hexa_color_code(self):
        self.__add_string("{param} must be a hexa color code")
        return self

    def hexadecimal_color(self):
        self.__add_string("{param} must be a hexadecimal color")
        return self

    def url_address(self):
        self.__add_string("{param} must be a URL address")
        return self

    def json_object(self):
        self.__add_string("{param} must be a JSON object")
        return self

    def array(self):
        self.__add_string("{param} must be an array")
        return self

    def object_or_array(self):
        self.__add_string(
            "each value in nested property {param} must be either object or array"
        )
        return self

    def property_object_or_array(self):
        self.__add_string("nested property {param} must be either object or array")
        return self

    def uuid(self):
        self.__add_string("{param} must be a UUID")
        return self

    def uuid_or_fqdn(self):
        self.__add_string("{param} is an invalid UUID or with invalid FQDN")
        return self

    def email_regular_expression(self):
        self.__add_string(
            "{param} must match ^((([\\w._]+)@([\\w-]+.)+[\\w]{2,6}),?)+$ regular expression"
        )
        return self

    def uuid_regular_expression(self):
        self.__add_string(
            "{param} must match /[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}/u regular expression"
        )
        return self

    def phone_regular_expression(self):
        self.__add_string(
            "{param} must match /^\\s*(?:\\+?(\\d{1,3}))?[-. (]*(\\d{3})[-. )]*(\\d{3})[-. ]*(\\d{4})\\s*$/u "
            "regular expression"
        )
        return self

    def invalid(self):
        self.__add_string("{param} is invalid")
        return self

    def is_not_empty(self):
        self.__add_string("{param} is not empty")
        return self

    def not_be_empty(self):
        self.__add_string("{param} should not be empty")
        return self

    def not_be_null_or_undefined(self):
        self.__add_string("{param} should not be null or undefined")
        return self

    def each_value_not_be_empty(self):
        self.__add_string("each value in {param} should not be empty")
        return self

    def required_and_an_invalid_String(self):
        self.__add_string("{param} is required and an invalid String")
        return self

    def timezone_list(self):
        self.__add_string(
            "{param} must be one of the following values in Timezone List"
        )
        return self

    def wrong_format(self):
        self.__add_string("{param} is wrong format")
        return self

    def api_not_support(self, value):
        if isinstance(value, list):
            value = ", ".join(str(value))
        self.__set_string("{param} is wrong format", param_val=value)
        return self

    def access_denied(self, value="collection"):
        self.__set_string("Access denied. Please contact to the {value} owner.", value)
        self.badRequest()
        return self

    def enum(self, value):
        self.__add_string("{param} must be one of the following values: {value}", value)
        return self

    def each_value_enum(self, value):
        self.__add_string(
            "each value in {param} must be one of the following values: {value}", value
        )
        return self

    def is_not_equal(self, value):
        self.__add_string("{param} is not equal {value}", value)
        return self

    def equal(self, value):
        self.__add_string("{param} must be equal to {value}", value)
        return self

    def not_be_less_than(self, value):
        self.__add_string("{param} must not be less than {value}", value)
        return self

    def not_be_greater_than(self, value):
        self.__add_string("{param} must not be greater than {value}", value)
        return self

    def larger_than(self, value):
        self.__add_string("{param} must be larger than {value}", value)
        return self

    def min_chars(self, value):
        self.__add_string(
            "{param} must be longer than or equal to {value} characters", value
        )
        return self

    def max_chars(self, value):
        self.__add_string(
            "{param} must be shorter than or equal to {value} characters", value
        )
        return self

    def required(self, value=None):
        self.__add_string("{param} is required", param_val=value)
        return self

    def isInvalid(self):
        self.__add_string("{param} is invalid.")
        return self

    def invalid_authorization(self):
        self.__add_string("Invalid authorization")
        return self

    def invalid_app_id(self):
        self.__add_string("Invalid app_id")
        return self

    def must_be_number(self):
        self.__add_string("{param} must be a number")
        return self

    def must_be_integer(self):
        self.__add_string("{param} must be an integer")
        return self

    def must_be_object(self):
        self.__add_string("{param} must be of type object")
        return self

    def not_allowed(self, value=None):
        self.__add_string("{param} is not allowed", param_val=value)
        return self

    def not_allowed_empty(self, value=None):
        self.__add_string("{param} is not allowed to be empty", param_val=value)
        return self

    def id_provided_not_found(self):
        self.__add_string("The ID you provided could not be found")
        return self

    def not_allowed_perform(self):
        self.__add_string("Not allowed to perform actions on your own account")
        return self

    def greater_than_or_equal(self, value, param_val=None):
        self.__add_string(
            "{param} must be greater than or equal to {value}", value, param_val
        )
        return self

    def less_than_or_equal(self, value, param_val=None):
        self.__add_string(
            "{param} must be less than or equal to {value}", value, param_val
        )
        return self

    # - badRequest
    def min_elements(self, value="1", param_val=None):
        self.__add_string(
            "{param} must contain at least {value} elements", value, param_val
        )
        return self

    def max_elements(self, value="50", param_val=None):
        self.__add_string(
            "{param} must contain no more than {value} elements", value, param_val
        )
        return self

    def must_not_be_less_than(self, value="1", param_val=None):
        self.__add_string("{param} must not be less than {value}", value, param_val)
        return self

    def must_not_be_greater_than(self, value="1100", param_val=None):
        self.__add_string("{param} must not be greater than {value}", value, param_val)
        return self

    def min_page_size(self):
        self.must_not_be_less_than(param_val="page_size")
        return self

    def max_page_size(self):
        self.must_not_be_greater_than(param_val="page_size")
        return self

    def must_match_field_regular_expression(self, value="start_time", param_val=None):
        self.__add_string(
            "{param} must match ^[+-]?({value})$ regular expression", value, param_val
        )
        return self

    def sort_must_match(self, value="start_time"):
        self.must_match_field_regular_expression(value)
        return self

    def select_file(self):
        self.__add_string("Please select file")
        return self

    def can_not_download(self):
        self.__add_string("The item can not download")
        return self

    def can_not_upload(self):
        self.__add_string("The item can not upload")
        return self

    def file_id_not_exist(self):
        self.__add_string("File id does not exist")
        return self

    def maximum_file_count(self, value="10"):
        self.__add_string(
            "Maximum file count exceeded. Only {value} files are allowed.", value
        )
        return self

    def join_the_collection(self):
        self.__add_string(
            "Please join the collection or contact to the collection owner."
        )
        return self

    def comment_not_found(self):
        self.__add_string("Comment not found")
        return self

    def trashed_or_deleted_object(self):
        self.__add_string("This object was trashed or deleted")
        return self

    def the_trashed_or_deleted_collection(self):
        self.__add_string("The collection was trashed or deleted")
        return self

    def trashed_or_deleted_collection(self):
        self.__add_string("This collection was trashed or deleted")
        return self

    def trashed_collection(self):
        self.__add_string("This collection was trashed")
        return self

    def file_too_large(self):
        self.__add_string("File too large")
        return self

    def file_not_allow(self, value=None):
        self.__set_string("{param} is not allowed!", param_val=value or self.param)
        return self

    def not_allow_delete_or_update(self, value=None):
        self.__add_string(
            "Do not allow delete or update {param} from the other",
            param_val=value or self.param,
        )
        return self

    def not_allow_update(self, value=None):
        self.__add_string(
            "Do not allow update {param} from the other", param_val=value or self.param
        )
        return self

    def not_have_sufficient_access(self):
        self.__set_string("You do not have sufficient access to perform this action.")
        return self

    def conflict_request(self):
        self.__set_string(
            "There was a conflict processing the request. Try your request again."
        )
        return self

    def createFailed(self):
        self.code = "createFailed"
        self.__set_string("Create failed")
        return self

    def updateFailed(self):
        self.code = "updateFailed"
        self.__set_string("Update failed")
        return self

    def deleteFailed(self):
        self.code = "deleteFailed"
        self.__set_string("Delete failed")
        return self

    def moveFailed(self):
        self.code = "moveFailed"
        self.__set_string("Move failed")
        return self

    def duplicateEntry(self):
        self.code = "duplicateEntry"
        self.__set_string("The item is existed.")
        return self

    def duplicate_entry(self):
        self.code = "duplicateEntry"
        self.__set_string("Duplicate entry")
        return self

    def objectDuplicated(self):
        self.duplicate_entry()
        self.code = "objectDuplicated"
        return self

    # invalid data
    def invalidData(self):
        self.code = "invalidData"
        self.__set_string("Data invalid")
        return self

    def field_invalid(self):
        self.__add_string("Field {param} invalid")
        return self

    def data_is_invalid(self):
        self.__add_string("data is invalid")
        return self

    def data_array(self):
        self.__add_string("data must be an array")
        return self

    def data_object(self):
        self.__add_string("data must be an object")
        return self

    def min_data(self):
        self.min_elements(value="1", param_val="data")
        return self

    def max_data(self):
        self.max_elements(value="50", param_val="data")
        return self

    # - collection
    def collectionNotFound(self):
        self.code = "collectionNotFound"
        self.__set_string("Collection not found")
        return self

    def collectionNotExist(self):
        self.code = "collectionNotExist"
        self.__set_string("Collection does not exist.")
        return self

    def Collection_does_not_exist(self):
        self.__set_string("Collection does not exist.")
        return self

    def collectionParentNotFound(self):
        self.code = "collectionParentNotFound"
        self.__set_string("Parent collection is not found")
        return self

    def collectionLevelExceeded(self):
        self.code = "collectionLevelExceeded"
        self.__set_string("The collection exceeds 7 levels")
        return self

    def collectionCalendarUriAlreadyExists(self):
        self.code = "collectionCalendarUriAlreadyExists"
        self.__set_string("Collection having this calendar_uri already exists")
        return self

    def collectionDuplicatedCalendarUriBatch(self):
        self.code = "collectionDuplicatedCalendarUriBatch"
        self.__set_string("Duplicated calendar_uri in batch request")
        return self

    def collectionNothingToUpdate(self):
        self.code = "collectionNothingToUpdate"
        self.__set_string("Nothing to update")
        return self

    def collectionParentItself(self):
        self.code = "collectionNothingToUpdate"
        self.__set_string("Could not set itself as the parent collection")
        return self

    def collectionCouldNotTrashDefaultCollection(self):
        self.code = "collectionCouldNotTrashDefaultCollection"
        self.__set_string("Collection default can not move to trash")
        return self

    def collectionCouldNotDeleteDefaultCollection(self):
        self.code = "collectionCouldNotDeleteDefaultCollection"
        self.__set_string(
            "Could not delete default collection or collection linked to the default calendar"
        )
        return self

    def collectionAlreadyDeleted(self):
        self.code = "collectionAlreadyDeleted"
        self.__set_string("This collection has already been deleted")
        return self

    def collectionCircularReference(self):
        self.code = "collectionCircularReference"
        self.__set_string("Collection tree could not have a circular reference")
        return self

    def collectionDuplicatedEntry(self):
        self.code = "collectionCircularReference"
        self.__set_string("Duplicated collection entry")
        return self

    def collectionDuplicatedName(self):
        self.code = "collectionDuplicatedName"
        self.__set_string("Duplicated collection name at the same level")
        return self

    def collectionTrashed(self):
        self.code = "collectionTrashed"
        self.__set_string("Collection is trashed")
        return self

    def unableToSetParent(self):
        self.code = "unableToSetParent"
        self.__set_string("Unable to set parent level for collection")
        return self

    def unableToSetDefaultFolderParent(self):
        self.code = "unableToSetDefaultFolderParent"
        self.__set_string("Unable to set parent for default folder")
        return self

    def collectionIconNotFound(self):
        self.code = "collectionIconNotFound"
        self.__set_string("Collection icon not found")
        return self

    def collectionDefaultIsNotRoot(self):
        self.code = "collectionDefaultIsNotRoot"
        self.__set_string("Collection default is not root")
        return self

    def collectionIDInvalid(self):
        self.code = "collectionIDInvalid"
        self.__set_string("Type of collection is invalid")
        return self

    def calendarUriNotFound(self):
        self.code = "calendarUriNotFound"
        self.__set_string("calendar_uri is invalid or not existed.")
        return self

    def LinkIsTrashed(self):
        self.code = "LinkIsTrashed"
        self.__set_string("Link is trashed.")
        return self

    def suggestedCollectionNotFound(self):
        self.does_not_exist()
        self.code = "suggestedCollectionNotFound"
        return self

    # - kanban
    def kanbanNotFound(self):
        self.code = "kanbanNotFound"
        self.__set_string("Kanban not found")
        return self

    def kanbanCollectionNotFound(self):
        self.code = "kanbanCollectionNotFound"
        self.__set_string("The collection contains this kanban is not found")
        return self

    def kanbanNothingToUpdate(self):
        self.code = "kanbanNothingToUpdate"
        self.__set_string("Nothing to update")
        return self

    def kanbanUpdateSystemKanban(self):
        self.code = "kanbanUpdateSystemKanban"
        self.__set_string("Could not update system kanban")
        return self

    def kanbanDeleteSystemKanban(self):
        self.code = "kanbanDeleteSystemKanban"
        self.__set_string("Could not delete system kanban")
        return self

    def kanbanAlreadyDeleted(self):
        self.code = "kanbanAlreadyDeleted"
        self.__set_string("This kanban has already been deleted")
        return self

    # - kanban card
    def kanbanCardNotFound(self):
        self.code = "kanbanCardNotFound"
        self.__set_string("Kanban card not found")
        return self

    def kanbanCardKanbanNotFound(self):
        self.code = "kanbanCardKanbanNotFound"
        self.__set_string("The kanban contains this card is not found")
        return self

    def kanbanCardNothingToUpdate(self):
        self.code = "kanbanCardNothingToUpdate"
        self.__set_string("Nothing to update")
        return self

    def kanbanCardThirdPartyAccountNotFound(self):
        self.code = "kanbanCardThirdPartyAccountNotFound"
        self.__set_string("Third party account is not found")
        return self

    def kanbanCardObjectNotLinkedToCollection(self):
        self.code = "kanbanCardObjectNotLinkedToCollection"
        self.__set_string("Object is not linked to the collection of this kanban")
        return self

    def kanbanCardDuplicatedEntry(self):
        self.code = "kanbanCardDuplicatedEntry"
        self.__set_string("Duplicated kanban card entry")
        return self

    # - share
    def memberNotFound(self):
        self.code = "memberNotFound"
        self.__set_string("Not found member")
        return self

    def can_not_update_notification(self):
        self.__set_string("Can not update the notification status.")
        return self

    def can_not_delete_notification(self):
        self.__set_string("Can not delete the notification.")
        return self

    # - conference
    def the_conference_not_existed(self):
        self.__set_string("The conference not existed.")
        return self

    def conferenceNotExist(self):
        self.the_conference_not_existed()
        self.code = "conferenceNotExist"
        return self

    def channelIdNotFound(self):
        self.code = "channelIdNotFound"
        self.__set_string("Channel id not found")
        return self

    def channelIsNotFound(self):
        self.code = "channelIsNotFound"
        self.__set_string("Channel is not found")
        return self

    def memberIsNotInChannel(self):
        self.code = "memberIsNotInChannel"
        self.__set_string("Member is not existed in this channel")
        return self

    def cannot_conference(self, value):
        self.__set_string("Can not {value} conference channel", value)
        return self

    def missing_chime_required_key(self, value):
        self.__set_string("Missing required key '{param}' in params", param_val=value)
        return self

    # - Not exist
    def does_not_exist(self, value="The item"):
        self.__set_string("{param} does not exist", param_val=value)
        return self

    def metadataEmailDoesNotExist(self):
        self.does_not_exist()
        self.code = "metadataEmailDoesNotExist"
        return self

    def trackingDoesNotExist(self):
        self.does_not_exist()
        self.code = "trackingDoesNotExist"
        return self

    def fileNotExist(self):
        self.does_not_exist("File id")
        self.code = "fileNotExist"
        return self

    def deviceTokenDoesNotExist(self):
        self.is_not_found("Device token")
        self.code = "deviceTokenDoesNotExist"
        return self

    def link_does_not_exist(self):
        self.__set_string("Link does not exist.")
        return self

    # - Contact avatar
    def contact_avatar_not_exist(self):
        self.does_not_exist("Contact avatar image")
        self.code = 422
        return self

    # - Not Found
    def not_found(self, value="The item"):
        self.__set_string("{param} not found", param_val=value)
        return self

    def Not_found(self, value=None):
        self.__set_string("{param} Not found", param_val=value)
        return self

    def is_not_found(self, value):
        self.__set_string("{param} is not found", param_val=value)
        return self

    def user_with_id_not_found(self, value):
        self.__set_string("User with ID {param} Not found", param_val=value)
        return self

    def systemNotFound(self):
        self.does_not_exist()
        self.code = "systemNotFound"
        return self

    def credentialNotFound(self):
        self.does_not_exist()
        self.code = "credentialNotFound"
        return self

    def cloudNotFound(self):
        self.not_found("Cloud")
        self.code = "cloudNotFound"
        return self

    def fileNotFound(self):
        self.not_found()
        self.code = "fileNotFound"
        return self

    def historyNotFound(self):
        self.not_found()
        self.code = "historyNotFound"
        return self

    def linkNotFound(self):
        self.code = "linkNotFound"
        self.__set_string("Link does not exist.")
        return self

    def todoNotFound(self):
        self.code = "todoNotFound"
        self.__set_string("Todo does not exist.")
        return self

    def eventNotFound(self):
        self.code = "eventNotFound"
        self.__set_string("Event does not exist.")
        return self

    def InviteeNotFound(self):
        self.does_not_exist()
        self.code = "InviteeNotFound"
        return self

    # - invalid
    def invalidAppUid(self):
        self.code = "invalidAppUid"
        self.__set_string("Your application registry is invalid.")
        return self

    def invalidAccountId(self):
        self.code = "invalidAccountId"
        self.__set_string("This account does not exist on our system")
        return self

    def invalidDesAccountId(self):
        self.code = "invalidDesAccountId"
        self.__set_string("Invalid Destination Account Id")
        return self

    def invalidSrcAccountId(self):
        self.code = "invalidSrcAccountId"
        self.__set_string("Invalid Source Account Id")
        return self

    def app_reg_has_been_taken(self):
        self.code = "badRequest"
        self.__set_string("App reg has already been taken")
        return self

    # 401
    def unauthorizedRequest(self):
        self.code = "unauthorizedRequest"
        self.__set_string(
            "Unauthorized. Authorization info is undefined or the wrong format."
        )
        return self

    # 403
    def forbidden(self):
        self.code = "forbidden"
        self.__set_string(
            "Authentication was provided, "
            "but the authenticated user is not permitted to perform the requested operation"
        )
        return self

    # 404
    def accountNotFound(self):
        self.code = "accountNotFound"
        self.__set_string("Account is not existed in third party table")
        return self

    def platformReleaseNotFound(self):
        self.code = "platformReleaseNotFound"
        self.__set_string("Platform release not found")
        return self

    # Chime
    def meeting_not_found(self, value):
        self.badRequest()
        self.__set_string("Meeting <{value}> not found", value=value)
        return self

    def meeting_has_ended(self):
        self.badRequest()
        self.__set_string("The meeting has ended")
        return self

    def attendee_already_deleted(self):
        self.badRequest()
        self.__set_string("Attendee already deleted")
        return self

    def attendee_not_in_meeting(self, attendee_id, meeting_id):
        self.code = 403
        self.__set_string(
            f"Attendee <{attendee_id}> is not in the meeting <{meeting_id}>"
        )
        return self

    # Chat
    def message_not_found(self, value=""):
        self.__set_string("Message {value} Not found", value)
        return self

    def invalid_mention(self):
        self.__add_string("Invalid mention in message")
        return self

    def origin_message_not_found(self):
        self.__add_string("Origin message is not found")
        return self

    def message_deleted_before(self, value=""):
        self.__set_string("Message {value} was deleted before!", value)
        return self

    def message_size_too_large(self):
        self.__set_string("Message size too large !")
        return self

    def original_message_must_contain(self):
        self.__set_string("The original message must contain the {param}")
        return self

    def length_must_be_character_long(self, value):
        self.__add_string(
            "{param} length must be {value} characters long", value
        )
        return self

    def do_not_allow_email_and_phone_number(self):
        self.code = "conferencePhoneRuleInvalid"
        self.__set_string("Do not allow to add a member to have phone numbers and emails at the same time")
        return self

    def do_not_allow_add_participant_existed_one_phone_number(self):
        self.code = "conferencePhoneRuleInvalid"
        self.__set_string("Adding new participants to a channel where only one phone number exists is not allowed")
        return self

    def do_not_allow_add_participant_existed_other_participant(self):
        self.code = "conferencePhoneRuleInvalid"
        self.__set_string("Adding new phone numbers to a channel where other participants exists is not allowed")
        return self

    def do_not_allow_add_phone_number_is_owner_or_temporary(self):
        self.code = "conferencePhoneRuleInvalid"
        self.__set_string("Adding new phone numbers to become owner or a temporary participant is not allowed")
        return self

    def cannot_update_last_seen(self):
        self.__set_string("Can not update last seen for the conference channel")
        return self


if __name__ == "__main__":
    print(ErrMsgDict("type").positive().larger_than(0).attributes_param().error_dict())

    a_msg = ErrMsgDict("type")
    msg_1 = a_msg.enum("1, 2").pop_message()
    msg_2 = a_msg.positive().pop_message()
    msg_3 = ", ".join([msg_1, msg_2])
    print(msg_1)
    print(msg_2)
    print(msg_3)

    a_msg = ErrMsgDict("type")
    msg_1 = a_msg + ErrMsgDict().positive()
    msg_2 = msg_1 + ErrMsgDict().enum("1, 2")
    print(a_msg)
    print(msg_1)
    print(msg_2.badRequest())
