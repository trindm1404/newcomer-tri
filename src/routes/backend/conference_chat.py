import random

from src.consts.files import FILES
from src.consts.steps_definition import PREREQUISITE
from src.models.backend import conference_chat_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class ConferenceChat:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers
        self.model = conference_chat_model
        self.endpoint = conference_chat_model.endpoint()

    def required(self, channel_id=None, message_type=0, message_uid="", message_text="", **kwargs):
        return conference_chat_model.required(channel_id, message_type, message_uid, message_text, **kwargs)

    def required_put(self, item_id=None, message_text=None, **kwargs):
        return conference_chat_model.required_put(item_id, message_text, **kwargs)

    def required_file_upload(self, file=None, **kwargs):
        return conference_chat_model.required_file_upload(file=file, **kwargs)

    @property
    def request_params(self):
        return dict(url=self.endpoint.url, headers=self.headers)

    def get(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(params=payload, **self.request_params, step=step, check_code=check_code, schema=schema)

    def post(self, payload, step=PREREQUISITE, check_code=201, schema=""):
        return XRequests.post(json=payload, **self.request_params, step=step, check_code=check_code, schema=schema)

    def put(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.put(json=payload, **self.request_params, step=step, check_code=check_code, schema=schema)

    def post_delete(self, payload=None, *, item_id=None, step=PREREQUISITE, check_code=200, schema=""):
        if not payload:
            item_id = [item_id] if not isinstance(item_id, list) else item_id
            payload = dict(data=[dict(id=id_item) for id_item in item_id])

        return XRequests.post(
            url=self.endpoint.url_delete, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def create(
            self, payload=None, *, channel_id=None, message_type=0,
            message_uid="", message_text="", file_common_id=0, amount=1):

        if message_type and not file_common_id:
            payload_upload = self.required_file_upload(file=random.choice(list(FILES.values())))
            file_common_id = self.post_upload(payload_upload, step=PREREQUISITE)["data"]["id"]

        payload = payload or dict(data=[self.required(
            channel_id, message_type, message_uid, message_text, file_common_id=file_common_id) for _ in range(amount)]
        )
        resp = self.post(payload, step=PREREQUISITE)
        return resp

    def post_upload(self, payload=None, *, step=PREREQUISITE, check_code=201, schema="", **kwargs):
        file = payload.pop("file", None)
        return XRequests.post(
            url=self.endpoint.url_upload, headers=self.headers,
            data=payload, files=file, step=step, check_code=check_code, schema=schema, **kwargs
        )

    def get_download(self, payload=None, *, step=PREREQUISITE, check_code=200, schema=""):
        resp = XRequests.get(
            url=self.endpoint.url_download, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    def get_messages(
            self, payload=None, *, internal_channel_id=None, internal_channel_type=1, step=PREREQUISITE, check_code=200,
            schema=""
    ):
        if not payload:
            payload = dict(internal_channel_id=internal_channel_id, internal_channel_type=internal_channel_type)
        return XRequests.get(
            url=self.endpoint.url_messages, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def put_messages(
            self,
            payload,
            /, *,
            step=PREREQUISITE, check_code=200, schema=""
    ):
        """
        Send PUT request to edit chat message
        """
        return XRequests.put(
            url=self.endpoint.url_messages, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def post_messages_delete(
            self,
            payload: dict,
            /, *,
            step=PREREQUISITE, check_code=200, schema=""
    ):
        """
        Send POST request to delete chat message
        """
        return XRequests.post(
            url=self.endpoint.url_messages_delete, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
