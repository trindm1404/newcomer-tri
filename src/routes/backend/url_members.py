from src.models.backend import url_members_model
from src.routes.base_request import BaseRequests


class UrlMembers(BaseRequests):
    def __init__(self, headers=None):
        self.model = url_members_model
        super().__init__(self.model, headers)
