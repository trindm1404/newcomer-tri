from typing import Final

from src.consts.steps_definition import PREREQUISITE
from src.models.backend import collection_activities_model
from src.obj.project_data import ProjectInfo
from src.utils.response_util import XRequests


class CollectionActivities:
    def __init__(self, headers=None):
        self.headers: Final = headers or ProjectInfo.data.headers
        self.model: Final = collection_activities_model
        self.endpoint: Final = self.model.endpoint()

    def required(self, collection_activity_id=None, collection_id=None, object_uid="", **kwargs):
        return self.model.required(collection_activity_id, collection_id, object_uid, **kwargs)

    @property
    def request_params(self):
        return dict(url=self.endpoint.url, headers=self.headers)

    def put(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        return XRequests.put(json=payload, **self.request_params, step=step, check_code=check_code, schema=schema)
