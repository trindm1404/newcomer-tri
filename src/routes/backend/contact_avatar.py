from src.models.backend import contact_avatar_model
from src.routes.base_request import BaseRequests


class ContactAvatar(BaseRequests):
    def __init__(self, headers=None):
        self.model = contact_avatar_model
        super().__init__(self.model, headers)
