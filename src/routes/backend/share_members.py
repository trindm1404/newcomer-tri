import itertools
import time
import uuid

from src.consts.steps_definition import PREREQUISITE
from src.models.backend import collections_model
from src.models.backend import share_members_model
from src.routes.backend.collections import Collections
from src.routes.base_request import BaseRequests
from src.utils import random_util, datetime_util, json_util
from src.utils.response_util import XRequests


class ShareMembers(BaseRequests):
    def __init__(self, headers=None):
        self.model = share_members_model
        super().__init__(self.model, headers)
        self.collections = Collections(self.headers)

    def get_member(self, payload, step=PREREQUISITE, check_code=200, schema=""):
        rp = self.request_params
        rp['url'] = self.endpoint.url_member
        return XRequests.get(params=payload, **rp, step=step, check_code=check_code, schema=schema)

    def put_status(self, payload=None, *, step=PREREQUISITE, check_code=200, schema=""):
        resp = XRequests.put(
            url=self.endpoint.url_status, headers=self.headers,
            json=payload, step=step, check_code=check_code, schema=schema
        )
        if resp.status_code <= 400:
            time.sleep(1)  # Wait for the system to update the shared status
        return resp

    def put_un_share(self, payload=None, *, share_id=None, step=PREREQUISITE, check_code=200, schema=""):
        rp = self.request_params
        rp['url'] = self.endpoint.url_un_share

        payload = payload or dict(data=[
            dict(id=_id) for _id in (share_id if isinstance(share_id, list) else [share_id])
        ])

        resp = XRequests.put(json=payload, **rp, step=step, check_code=check_code, schema=schema)
        if resp.status_code <= 400:
            time.sleep(0.5)  # Wait for the system to update the shared status
        return resp

    def put_leave_share(self, payload=None, *, collection_id=None, step=PREREQUISITE, check_code=200, schema=""):
        rp = self.request_params
        rp['url'] = self.endpoint.url_leave_share

        payload = payload or dict(data=[
            dict(id=_id) for _id in (collection_id if isinstance(collection_id, list) else [collection_id])
        ])

        resp = XRequests.put(json=payload, **rp, step=step, check_code=check_code, schema=schema)
        if resp.status_code <= 400:
            time.sleep(0.5)  # Wait for the system to update the shared status
        return resp

    def create(
            self, payload=None, collection_id=None, calendar_uri=None, shared_email=None, access=2,
            step=PREREQUISITE, **kwargs
    ):
        if not payload:
            collection_id = [collection_id] if not isinstance(collection_id, list) else collection_id
            calendar_uri = [calendar_uri] if not isinstance(calendar_uri, list) else calendar_uri
            collection = [
                dict(
                    collection_id=col_id,
                    calendar_uri=(
                        calendar_uri[idx] if idx < len(calendar_uri) and calendar_uri[idx]
                        else str(uuid.uuid4())
                    )
                ) for idx, col_id in enumerate(collection_id)
            ]
            shared_email = [shared_email] if not isinstance(shared_email, list) else shared_email

            loop = itertools.product(collection, shared_email)
            payload = dict(
                data=[
                    self.model.required(
                        collection_id=col["collection_id"],
                        calendar_uri=str(uuid.uuid4()),
                        shared_email=email,
                        access=access,
                    )
                    for col, email in loop
                ]
            )
        return self.post(payload, step=step, **kwargs)

    def answer(self, payload=None, collection_id=None, shared_status=1, step=PREREQUISITE, **kwargs):
        if not payload:
            collection_id = [collection_id] if not isinstance(collection_id, list) else collection_id
            status_list = [shared_status] if not isinstance(shared_status, list) else shared_status
            status_inf = json_util.infinite_repeater(status_list)
            payload = dict(
                data=[dict(collection_id=item_id, shared_status=next(status_inf)) for item_id in collection_id]
            )
        resp = self.put_status(payload, step=step, **kwargs)
        return resp

    def update_role(self, payload=None, share_members_id=None, access=2, step=PREREQUISITE, **kwargs):
        if not payload:
            share_members_id = [share_members_id] if not isinstance(share_members_id, list) else share_members_id
            access_list = [access] if not isinstance(access, list) else access
            access_inf = json_util.infinite_repeater(access_list)
            payload = dict(
                data=[dict(id=item_id, access=next(access_inf)) for item_id in share_members_id]
            )
        resp = self.put(payload, step=step, **kwargs)
        return resp

    def share_collections_to_member(
            self, member_sv, *,
            shared_collections=None, share=True, answer=True, access=2, shared_status=1,
            name=None, collection_name_prefix=None, **kwargs
    ):
        """
        share multiple collections to a member
        share: False if only create shared collections
        """
        member_email = member_sv.email
        member_headers = member_sv.headers
        amount_col = kwargs.get("amount_col", 1)

        shared_collections = shared_collections or []
        shared_collections = shared_collections if isinstance(shared_collections, list) else [shared_collections]
        collection_ids = [(str(item["id"]) if isinstance(item, dict) else str(item)) for item in shared_collections]
        collection_name_prefix = collection_name_prefix or "[SHARE]"

        # shared collection
        if not collection_ids:
            random_title = random_util.random_fake_username()
            payload = dict(data=[
                collections_model.required(
                    name=name or (
                        f"{collection_name_prefix} {random_title} {datetime_util.format_datetime_now("%-d%b%H%M%S")} {i + 1}"
                    ),
                    type=3
                ) for i in range(amount_col)
            ])
            shared_collections = self.collections.create(payload)["data"]
        else:
            shared_collections = self.collections.get(
                dict(page_size=len(collection_ids), ids=", ".join(collection_ids))
            )["data"]

        collection_id_list = [item["id"] for item in shared_collections]

        resp_shared_members = None
        shared_members_answer = None

        if share:
            # shared member
            resp_shared_members = self.create(
                collection_id=collection_id_list,
                access=access,
                shared_email=member_email,
            )["data"]

            if answer and shared_status > self.model.SharedStatusEnum.pending:
                shared_members_answer = ShareMembers(member_headers).answer(
                    collection_id=collection_id_list, shared_status=shared_status
                )['data'] if shared_status else None

        return dict(
            shared_collections=shared_collections,
            collection_ids=collection_id_list[0] if amount_col == 1 else collection_id_list,
            shared_members=resp_shared_members,
            shared_members_answer=shared_members_answer
        )

    def share_collection_to_members(
            self, members_sv, *,
            collection_id=None, share=True, answer=True, access=2, shared_status=1,
            name=None, **kwargs
    ):
        """
        share multiple collections to a member
        share: False if only create shared collections
        """
        members_sv = members_sv if isinstance(members_sv, list) else [members_sv]

        # shared collection
        if not collection_id:
            payload = dict(
                data=[
                    collections_model.required(
                        name=name or f"[SHARE] {random_util.random_title()}",
                        type=3
                    )
                ])
            shared_collection = self.collections.create(payload)["data"]
        else:
            shared_collection = self.collections.get(
                dict(page_size=1, ids=collection_id)
            )["data"]

        collection_id_list = [item["id"] for item in shared_collection]

        resp_shared_members = None
        shared_members_answer = None

        if share:
            # shared member
            resp_shared_members = self.create(
                collection_id=collection_id_list,
                access=access,
                shared_email=[member_sv.email for member_sv in members_sv]
            )["data"]
            resp_shared_members.sort(key=lambda x: x["email"])

            if answer and shared_status > self.model.SharedStatusEnum.pending:
                for member_sv in members_sv:
                    member_headers = member_sv.headers
                    shared_members_answer = ShareMembers(member_headers).answer(
                        collection_id=collection_id_list, shared_status=shared_status
                    )['data'] if shared_status else None

        return dict(
            shared_collections=shared_collection,
            collection_id=collection_id_list[0],
            shared_members=resp_shared_members,
            shared_members_answer=shared_members_answer,
        )
