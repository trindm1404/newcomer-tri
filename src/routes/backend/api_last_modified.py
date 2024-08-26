from src.models.backend import api_last_modified_model
from src.routes.base_request import BaseRequests


class ApiLastModified(BaseRequests):
    def __init__(self, headers=None, email=None):
        self.model = api_last_modified_model
        super().__init__(self.model, headers, email)
