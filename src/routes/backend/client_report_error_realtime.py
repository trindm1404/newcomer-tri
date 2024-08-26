from src.models.backend import client_report_error_realtime_model
from src.routes.base_request import BaseRequests


class ClientReportErrorRealtime(BaseRequests):
    def __init__(self, headers=None):
        self.model = client_report_error_realtime_model
        super().__init__(self.model, headers)
