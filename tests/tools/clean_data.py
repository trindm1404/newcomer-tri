import allure
import pytest

pytestmark = [allure.parent_suite("Tools"), allure.suite("Clean data")]


@pytest.mark.parametrize(
    "endpoints",
    (
            "manual_rules",
            "suggested_collections",
            "collection_histories",
            "collection_comments",
            "url_members",
            "linked_collection_object_members",
            "call_history",
            "conference_chat",
            "conference_history",
            "conference",
            "system_collections",
            "histories",
            "recent_objects",
            "linked_objects",
            "kanban_cards",
            "linked_collection_objects",
            "clouds",
            "urls",
            "trackings",
            "metadata_emails",
            "third_party_account",
            "kanbans",
            "collections",
            "trashes",
            "todos_order",
            "credential",
    ),
)
def test_positive_clean_api_multiple_objects(
        data, headers, access_token, clean_data_api, endpoints
):
    # user_headers, _ = access_token(user=f"{data.username_share}")
    user_headers, _ = (headers, data.user)
    clean_data_api(endpoint=endpoints, user_headers=user_headers)


def test_positive_clean_specific_api(data, headers, access_token, clean_data_api):
    # user_headers, _ = access_token(user=f"{data.username_share}")
    user_headers, _ = (headers, data.user)
    endpoint = "conference"
    clean_data_api(endpoint=endpoint, user_headers=user_headers)


@pytest.mark.parametrize("endpoints, params", [("devicetoken", "device_token")])
def test_positive_clean_api_single_object(
        data, headers, access_token, clean_data_api_single_object, endpoints, params
):
    # user_headers, _ = access_token(user=f"{data.username_share}")
    user_headers, _ = (headers, data.user)
    clean_data_api_single_object(
        endpoint=endpoints, param=params, user_headers=user_headers
    )


def test_positive_clean_caldav_objects(data, headers, clean_data_caldav_objects):
    user_headers, user_email = (headers, data.user)
    clean_data_caldav_objects(user_headers=user_headers, user_email=user_email)


def test_positive_clean_carddav_objects(data, clean_data_carddav_objects):
    clean_data_carddav_objects(user_email=data.user)


def test_positive_clean_admin_users(data, clean_data_users):
    clean_data_users()


@pytest.mark.parametrize(
    "endpoints",
    (
            "groups",
            # "filters",
            # "os_versions",
            # "platform_setting_defaults",
            # "releases",
    ),
)
def test_positive_clean_admin_api(clean_data_api_admin, endpoints):
    clean_data_api_admin(endpoints=endpoints, keyword="auto763e90")
