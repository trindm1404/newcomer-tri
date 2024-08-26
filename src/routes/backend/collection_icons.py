from src.models.backend import collection_icons_model
from src.routes.base_request import BaseRequests


class CollectionIcons(BaseRequests):
    def __init__(self, headers=None):
        self.model = collection_icons_model
        super().__init__(self.model, headers)
