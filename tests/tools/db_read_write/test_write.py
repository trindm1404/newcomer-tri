import pytest


@pytest.mark.parametrize(
    "endpoint", (
            "api_last_modified",
            "call_history",
            "clouds",
            "conferencing",
            "conference",
            "conference_chat",
            "conference_history",
            "conference_members",
            "collections",
            "collections_instance_member",
            "collection_comments",
            "collection_histories",
            "conferencing",
            "device_token",
            "histories",
            "linked_collection_object_members",
            "linked_collection_objects",
            "linked_objects",
            "manual_rules",
            "metadata_emails",
            "platform_setting",
            "recent_objects",
            "share_members",
            "suggested_collections",
            "subscriptions",
            "system_collections",
            "third_party_account",
            "trackings",
            "trash_members",
            "trashes",
            "urls",
            "user_profile",
    )
)
def test_write_all(logger, endpoint, dynamic_fixture):
    dynamic_fixture(endpoint)
