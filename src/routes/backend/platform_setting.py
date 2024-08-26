from src.models.backend import platform_setting_model
from src.obj.project_data import ProjectInfo


class PlatformSetting:
    def __init__(self, headers=None):
        self.headers = headers or ProjectInfo.data.headers
        self.model = platform_setting_model
        self.endpoint = self.model.endpoint()
