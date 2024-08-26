from src.consts.steps_definition import PREREQUISITE
from src.models.backend import third_party_account_model
from src.obj.object_query import QueryParams
from src.routes.base_request import BaseRequests


class ThirdPartyAccount(BaseRequests):
    def __init__(self, headers=None):
        self.model = third_party_account_model
        super().__init__(self.model, headers)

    def required(self, user_income="", account_type=None, auth_type=None, port_smtp="", **kwargs):
        return third_party_account_model.required(user_income, account_type, auth_type, port_smtp, **kwargs)

    def full_params(self, **kwargs):
        return third_party_account_model.full_params(**kwargs)

    def create(self, payload=None, amount=1, step=PREREQUISITE, **kwargs):
        payload = payload or dict(data=[self.required() for _ in range(amount)])
        return self.post(payload, step=step, **kwargs)

    def get_all(self, step=PREREQUISITE):
        total_count = 0
        resp_data = []
        page_size = 1100
        query_params = QueryParams(page_size, min_id=0)

        status = False
        retries = 1
        while not status:
            if retries == 300:
                status = True
            resp = self.get(query_params.paging_with_min_id, step=step)
            count = len(resp["data"])
            total_count += count
            resp_data.extend(resp["data"])
            retries += 1

            if count < page_size:
                status = True
            else:
                query_params.min_id = resp["data"][-1]["id"]

        return dict(
            data=resp_data,
            total_count=total_count
        )
