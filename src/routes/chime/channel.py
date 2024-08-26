from src.consts.steps_definition import PREREQUISITE
from src.models.chime import channel_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class Channel:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers
        self.url_status = channel_model.endpoint().url_status

    def get_channel_status(self, query_params=None, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.get(
            url=self.url_status, headers=self.headers, params=query_params,
            step=step, check_code=check_code, schema=schema
        )
