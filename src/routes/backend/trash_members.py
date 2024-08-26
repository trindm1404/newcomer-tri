from src.models.backend import trash_members_model
from src.routes.base_request import BaseRequests


class TrashMembers(BaseRequests):
    def __init__(self, headers=None):
        self.model = trash_members_model
        super().__init__(self.model, headers)
