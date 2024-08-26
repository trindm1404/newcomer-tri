import logging

import pytest

from src.consts.project import PYTHON_CONFIG_LOG
from src.consts.steps_definition import PREREQUISITE
from src.models.backend import chat_model
from src.models.backend.real_time_model import ChannelType, channel_type_value
from src.obj.project_data import ProjectInfo
from src.utils import file_util
from src.utils.response_util import XRequests

logger = logging.getLogger(PYTHON_CONFIG_LOG)


class Chat:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers
        self.model = chat_model
        self.endpoint = self.model.endpoint()

    def get_messages(self, payload, /, *, step=PREREQUISITE, check_code=200, schema=""):

        url = self.endpoint.url_messages
        if payload.get("message_uid"):
            url = f"{url}/{payload.pop('message_uid')}"

        return XRequests.get(
            url=url, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def post_messages(self, payload, /, *, step=PREREQUISITE, check_code=201, schema=""):
        """
        Send POST request to create chat message
        """
        return XRequests.post(
            url=self.endpoint.url_messages, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def put_messages(self, payload, /, *, step=PREREQUISITE, check_code=200, schema=""):
        """
        Send PUT request to edit chat message
        """
        return XRequests.put(
            url=self.endpoint.url_messages, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def post_delete(self, payload: dict, /, *, step=PREREQUISITE, check_code=200, schema=""):
        """
        Send POST request to delete chat message
        """
        return XRequests.post(
            url=self.endpoint.url_delete, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def get_attachments(self, payload: dict, /, *, step=PREREQUISITE, check_code=200, schema=""):
        """
        Send GET request to query for attachments in chat channel
        """
        return XRequests.get(
            url=self.endpoint.url_attachments, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )

    def put_last_seen(self, payload: dict, /, *, step=PREREQUISITE, check_code=200, schema=""):
        """
        Send PUT request to update last-seen status
        """
        return XRequests.put(
            url=self.endpoint.url_last_seen, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )

    def get_last_seen(
            self, payload=None, channel_id=None, channel_type=ChannelType.conference, *,
            step=PREREQUISITE, check_code=200, schema=""
    ):
        """
        Send GET request to update last-seen status
        """
        params = payload or dict(channel_id=channel_id, channel_type=channel_type_value[channel_type])
        return XRequests.get(
            url=self.endpoint.url_last_seen, headers=self.headers,
            params=params, step=step, check_code=check_code, schema=schema
        )

    def post_chat_upload(self, payload=None, *, step=PREREQUISITE, check_code=201, schema=""):
        file = payload.pop("file", None)
        return XRequests.post(
            url=self.endpoint.url_upload, headers=self.headers,
            data=payload, files=file, step=step, check_code=check_code, schema=schema
        )

    def get_chat_download(self, payload=None, *, step=PREREQUISITE, check_code=200, schema=""):
        resp = XRequests.get(
            url=self.endpoint.url_download, headers=self.headers,
            params=payload, step=step, check_code=check_code, schema=schema
        )
        return resp

    # ----- flow ------ #
    def post_message_with_attachments(
            self,
            channel_id,
            channel_type=channel_type_value[ChannelType.conference],
            message_text=None,
            mention=False,
            email_list=None,
            amount_file=1,  # use amount_file --> randomly select file_path
            file_paths=None,  # use this param when want to use specific file_paths
            get_all_data=False
    ):
        """
        This fixture is used for chat a message with files
        """

        logging.info("- [Pre-condition] Post message with attachments: Beginning")
        logger.info("- Step 1: post text message with file's information")
        file_paths = file_paths or file_util.random_file(amount=amount_file, get_list=True)
        payload_message = self.model.gen_metadata_payload_message(
            channel_id,
            channel_type=channel_type,
            file_paths=file_paths,
            mention=mention,
            email_list=email_list,
            message_text=message_text,
        )

        resp_post = self.post_messages(dict(data=payload_message))["data"]
        message_uid = resp_post["message_uid"]

        logger.info("- Step 2: upload file to message")
        file_data = self.post_chat_upload(
            self.model.full_params_upload(
                file_paths=file_paths, channel_id=channel_id, channel_type=channel_type, message_uid=message_uid
            )
        )["data"]

        logger.info("- Step 3: update message with uploaded attachments")
        payload_put = payload_message | dict(message_uid=message_uid)
        for item, file in zip(payload_put["metadata"]["attachments"], file_data):
            item.update(dict(file_uid=file["uid"], size=file["size"]))

        resp_put = self.put_messages(dict(data=payload_put))["data"]
        message_data = resp_post | resp_put
        logger.info("- [Pre-condition] Post message with attachments: Completed !")

        if not get_all_data:
            return message_data

        return dict(
            message=message_data,
            payload=payload_message,
            file_id=[item["id"] for item in file_data]
        )
