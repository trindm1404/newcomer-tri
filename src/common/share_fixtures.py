import uuid

import pytest
import requests

from src.consts.steps_definition import PREREQUISITE, VERIFY, TEST
from src.routes.base import Services
from src.utils import random_util
from src.utils.response_util import XRequests

CODE_CREATED = requests.status_codes.codes.created
CODE_OK = requests.status_codes.codes.ok


@pytest.fixture(scope="package")
def share_collections_to_member(
        share_collection_req_params,
        post_collections,
        post_share_members,
        put_answer_share_members,
        get_collections,
):
    def _handler(
            owner_headers,
            owner_email,
            member_headers,
            member_email,
            /,
            *,
            share=True,
            access=2,
            shared_status=1,
            item_amount=1,
            collection_id=None,
            collection_name_prefix="auto763e90.col_share",
    ):
        if not collection_id:
            payload_post = dict(
                data=[
                    share_collection_req_params(
                        name=f"{collection_name_prefix} {random_util.random_fake_username()} {i + 1}"
                    )
                    for i in range(item_amount)
                ]
            )
            shared_collections = post_collections(owner_headers, payload_post)["data"]
        else:
            collection_id = (
                [collection_id]
                if not isinstance(collection_id, list)
                else collection_id
            )
            ids = ",".join(str(item) for item in collection_id)
            shared_collections = get_collections(
                owner_headers, dict(page_size=len(collection_id), ids=ids)
            )["data"]
        collection_id_list = [item["id"] for item in shared_collections]

        shared_members = None
        shared_members_answer = None
        if share:
            shared_members = post_share_members(
                owner_headers, collection_id_list, member_email, access=access
            )["data"]
            shared_members_answer = (
                put_answer_share_members(
                    member_headers, collection_id_list, shared_status=shared_status
                )["data"]
                if shared_status
                else shared_members_answer
            )

        return dict(
            owner_headers=owner_headers,
            owner_email=owner_email,
            member_headers=member_headers,
            member_email=member_email,
            shared_collections=shared_collections,
            shared_members=shared_members,
            shared_members_answer=shared_members_answer,
        )

    return _handler


@pytest.fixture(scope="package")
def share_collection_req_params():
    # share_collections_required_params
    def _handler(*, name=None, color=None, col_type=3):
        payload = Services().collections.model.required(
            name=name or f"auto763e90.col_share_{random_util.random_fake_username()}",
            color=color or random_util.random_hex_color(),
            type=col_type,
        )
        return payload

    return _handler


@pytest.fixture(scope="package")
def get_collections(logger, data):
    def _handler(
            headers, query_params, /, *, step=PREREQUISITE, check_code=200, schema=""
    ):
        # logger.info("- [GET] Get collections")
        return Services(headers).collections.get(
            query_params, step=step, check_code=check_code, schema=schema
        )

    return _handler


@pytest.fixture(scope="package")
def post_collections(logger, data):
    def _handler(headers, payload, /, *, step=PREREQUISITE, check_code=201, schema=""):
        # logger.info("- [POST] Create collections")
        return Services(headers).collections.post(
            payload, step=step, check_code=check_code, schema=schema
        )

    return _handler


@pytest.fixture(scope="package")
def put_collections(logger, data):
    def _handler(headers, payload, /, *, step=PREREQUISITE, check_code=200, schema=""):
        # logger.info("- [PUT] Update collections")
        return Services(headers).collections.put(
            payload, step=step, check_code=check_code, schema=schema
        )

    return _handler


@pytest.fixture(scope="package")
def post_delete_collections(logger, data):
    def _handler(
            headers, collection_id, /, *, step=PREREQUISITE, check_code=200, schema=""
    ):
        # logger.info("- [POST] Delete collections")
        return Services(headers).collections.post_delete(
            item_id=collection_id, step=step, check_code=check_code, schema=schema
        )

    return _handler


@pytest.fixture(scope="package")
def post_trash_collections(logger, data):
    def _handler(
            headers, object_id, /, *, step=PREREQUISITE, check_code=201, schema=""
    ):
        if not isinstance(object_id, list):
            object_id = [object_id]
        payload = dict(
            data=[
                dict(object_id=item_id, object_type="FOLDER") for item_id in object_id
            ]
        )
        # logger.info("- [POST] Trash collections")
        return Services(headers).trashes.post(
            payload, step=step, check_code=check_code, schema=schema
        )

    return _handler


@pytest.fixture(scope="package")
def post_trashes_recover(data, logger, users_test, schema_trashes):
    """
    Post trashes/recover request to recover trashed collection.
    Authors: Quang Bui
    Moved from trashes/conftest.py
    """

    def handler(
            payload,
            /,
            *,
            user_headers=users_test.owner.headers,
            step=VERIFY,
            check_code=CODE_OK,
            schema="",
    ):
        if not schema and step == TEST:
            schema = schema_trashes[f"post_{check_code}"]
        # logger.info("- [POST] Recover collections")
        return XRequests.post(
            url=data.url.trashes_recover,
            headers=user_headers,
            json=payload,
            step=step,
            check_code=check_code,
            schema=schema,
        )

    return handler


@pytest.fixture(scope="package")
def get_share_members(logger, data, users_test):
    def _handler(
            query_params, headers=users_test.owner.headers, step=PREREQUISITE, check_code=200, schema=""
    ):
        # logger.info("- [GET] Get share members")
        return XRequests.get(
            url=data.url.share_members,
            headers=headers,
            params=query_params,
            step=step,
            check_code=check_code,
            schema=schema,
        )

    return _handler


@pytest.fixture(scope="package")
def post_share_members(logger, data):
    def _handler(
            headers,
            collection_id,
            shared_email,
            /,
            *,
            step=PREREQUISITE,
            check_code=201,
            schema="",
            access=2,
    ):
        # logger.info(f"- [POST] Create share members (access={access})")
        if not isinstance(collection_id, list):
            collection_id = [collection_id]
        if not isinstance(shared_email, list):
            shared_email = [shared_email]
        payload = dict(
            data=[
                dict(
                    collection_id=collection_id[i],
                    calendar_uri=str(uuid.uuid4()),
                    access=access,
                    shared_email=shared_email[j],
                )
                for i in range(len(collection_id))
                for j in range(len(shared_email))
            ]
        )
        return XRequests.post(
            url=data.url.share_members,
            headers=headers,
            json=payload,
            step=step,
            check_code=check_code,
            schema=schema,
        )

    return _handler


@pytest.fixture(scope="package")
def put_share_members(logger, data):
    def _handler(
            headers,
            share_members_id,
            /,
            *,
            step=PREREQUISITE,
            check_code=200,
            schema="",
            access=2,
            shared_status=None,
    ):
        # logger.info(
        #     f"- [PUT] Update member's permission (access={access}, shared_status={shared_status})"
        # )
        if not isinstance(share_members_id, list):
            share_members_id = [share_members_id]
        payload = dict(
            data=[
                dict(
                    dict(id=share_members_id[i], access=access)
                    | (dict(shared_status=shared_status) if shared_status else dict())
                )
                for i in range(len(share_members_id))
            ]
        )
        return XRequests.put(
            url=data.url.share_members,
            headers=headers,
            json=payload,
            step=step,
            check_code=check_code,
            schema=schema,
        )

    return _handler


@pytest.fixture(scope="package")
def put_share_members_un_share(logger, data):
    def _handler(headers, item_id, /, *, step=PREREQUISITE, check_code=200, schema=""):
        if not isinstance(item_id, list):
            item_id = [item_id]
        payload = dict(data=[dict(id=id_item) for id_item in item_id])
        return XRequests.put(
            url=data.url.share_members_un_share,
            headers=headers,
            json=payload,
            step=step,
            check_code=check_code,
            schema=schema,
        )

    return _handler


@pytest.fixture(scope="package")
def put_answer_share_members(logger, data):
    def _handler(
            headers,
            collection_id,
            /,
            *,
            step=PREREQUISITE,
            check_code=200,
            schema="",
            shared_status=1,
    ):
        # logger.info(f"- [PUT] Answer share members (shared_status={shared_status})")
        return Services(headers).share_members.answer(
            collection_id=collection_id,
            shared_status=shared_status,
            step=step,
            check_code=check_code,
            schema=schema,
        )

    return _handler


@pytest.fixture(scope="package")
def put_leave_collections_member(logger, data, schema_col_member):
    def _handler(
            headers, collection_id, /, *, step=PREREQUISITE, check_code=200, schema=""
    ):
        # logger.info("- [PUT] Leave share members (shared_status=4)")
        if not isinstance(collection_id, list):
            collection_id = [collection_id]
        payload = dict(
            data=[dict(id=collection_id[i]) for i in range(len(collection_id))]
        )
        if not schema and step == TEST:
            schema = schema_col_member[f"put_{check_code}_leave_share"]
        return XRequests.put(
            url=data.url.collections_member_leave_share,
            headers=headers,
            json=payload,
            step=step,
            check_code=check_code,
            schema=schema,
        )

    return _handler


@pytest.fixture(scope="package")
def member_accept_share_collection(put_answer_share_members):
    def _handler(headers, collection_id):
        return put_answer_share_members(headers, collection_id, shared_status=1)

    return _handler


@pytest.fixture(scope="package")
def member_decline_share_collection(put_answer_share_members):
    def _handler(headers, collection_id):
        return put_answer_share_members(headers, collection_id, shared_status=2)

    return _handler
