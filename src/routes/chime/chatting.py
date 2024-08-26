from src.consts.steps_definition import PREREQUISITE
from src.models.chime import chatting_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class Chatting:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers
        self.model = chatting_model
        self.endpoint = chatting_model.endpoint()

    def post_messages(
            self, payload=None, *, internal_channel_id=None, msg="", internal_channel_type=1,
            step=PREREQUISITE, check_code=201, schema=""
    ):
        """
        Send POST request for chatting messages.
        :param payload: Request payload (params).
        :param internal_channel_id: Internal channel ID field to build request params.
         - Only taken when `payload` is empty.
         - Can be conference ID or shared collection ID
        :param internal_channel_type: Internal channel type field to build request param.
         - Only taken when `payload` is empty.
         - Choices: 0: shared collection, 1: conferencing. Defaults to 1.
        :param msg: Chat message content.
        """
        if not payload:
            payload = dict(data=self.model.required_chatting_message(internal_channel_id, msg, internal_channel_type))

        return XRequests.post(
            url=self.endpoint.url_messages, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def get_messages(
            self, payload=None, *, internal_channel_id=None, internal_channel_type=1,
            step=PREREQUISITE, check_code=200, schema=""
    ):
        """
        Send GET request for chatting messages.

        :param payload: Request payload (params).
        :param internal_channel_id: Internal channel ID field to build request params.
         - Only taken when `payload` is empty.
         - Can be conference ID or shared collection ID
        :param internal_channel_type: Internal channel type field to build request param.
         - Only taken when `payload` is empty.
         - Choices: 0: shared collection, 1: conferencing. Defaults to 1.
        """
        if not payload:
            payload = dict(internal_channel_id=internal_channel_id, internal_channel_type=internal_channel_type)
        return XRequests.get(
            url=self.endpoint.url_messages, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def get_websocket(self, step=PREREQUISITE, check_code=200, schema=""):
        """
        Send GET request for listening to websocket.
        """
        return XRequests.get(
            url=self.endpoint.url_websocket, headers=self.headers, step=step, check_code=check_code, schema=schema
        )

    # ------- DEPRECATED ---------- #
    # def required_chatting(self, channel_id=None, **kwargs):
    #     return chatting_model.required_chatting(channel_id, **kwargs)
    #
    # def required_chatting_members(self, channel_id=None, **kwargs):
    #     return chatting_model.required_chatting_members(channel_id, **kwargs)
    #
    # def required_chatting_remove_members(self, channel_id=None, emails=None, **kwargs):
    #     return chatting_model.required_chatting_remove_members(channel_id, emails, **kwargs)

    # def post(self, payload, step=PREREQUISITE, check_code=201, schema=""):
    #     return XRequests.post(json=payload, **self.request_params, step=step, check_code=check_code, schema=schema)

    # def post_delete(self, payload=None, *, item_id=None, step=PREREQUISITE, check_code=201, schema=""):
    #     if not payload:
    #         item_id = [item_id] if not isinstance(item_id, list) else item_id
    #         payload = dict(data=[dict(id=id_item) for id_item in item_id])
    #
    #     return XRequests.post(
    #         url=self.url_delete, headers=self.headers,
    #         json=payload, step=step, check_code=check_code, schema=schema
    #     )

    # def post_members(self, payload=None, *, channel_id=None, step=PREREQUISITE, check_code=201, schema=""):
    #     if not payload:
    #         payload = dict(data=dict(channel_id=channel_id))
    #
    #     return XRequests.post(
    #         url=self.url_members, headers=self.headers,
    #         json=payload, step=step, check_code=check_code, schema=schema
    #     )
    #
    # def post_remove_members(self, payload=None, *, step=PREREQUISITE, check_code=201, schema=""):
    #     return XRequests.post(
    #         url=self.url_remove_members, headers=self.headers,
    #         json=payload, step=step, check_code=check_code, schema=schema
    #     )

    # def get_channels(self, payload, step=PREREQUISITE, check_code=200, schema=""):
    #     return XRequests.get(
    #         url=self.url_channels, headers=self.headers,
    #         params=payload, step=step, check_code=check_code, schema=schema
    #     )
