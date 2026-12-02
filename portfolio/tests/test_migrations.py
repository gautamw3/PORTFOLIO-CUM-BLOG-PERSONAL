import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


@pytest.mark.django_db(transaction=True)
def test_legacy_reviews_move_to_services_without_data_loss():
    legacy_target = ("portfolio", "0040_remove_review_and_new_client")
    executor = MigrationExecutor(connection)
    executor.migrate([legacy_target])
    legacy_apps = executor.loader.project_state([legacy_target]).apps
    LegacyReview = legacy_apps.get_model("portfolio", "Review")
    legacy_review = LegacyReview.objects.create(
        reviewer_name="Legacy reviewer",
        reviewer_rating="4",
        review_description=None,
    )

    try:
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())
        current_apps = executor.loader.project_state(
            executor.loader.graph.leaf_nodes()
        ).apps
        Review = current_apps.get_model("services", "Review")
        migrated_review = Review.objects.get(pk=legacy_review.pk)

        assert migrated_review.reviewer_name == "Legacy reviewer"
        assert migrated_review.reviewer_rating == "4"
        assert migrated_review.review_description is None
        assert "is_sample" not in {field.name for field in Review._meta.get_fields()}
        assert "is_approved" not in {field.name for field in Review._meta.get_fields()}
        added_review = Review.objects.create(
            reviewer_name="New review",
            reviewer_rating="5",
            review_description="A new service review.",
        )
        assert added_review.pk > migrated_review.pk
    finally:
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())


@pytest.mark.django_db(transaction=True)
def test_missing_review_table_is_recreated_and_moved_to_services():
    legacy_target = ("portfolio", "0040_remove_review_and_new_client")
    executor = MigrationExecutor(connection)
    executor.migrate([legacy_target])
    legacy_apps = executor.loader.project_state([legacy_target]).apps
    LegacyReview = legacy_apps.get_model("portfolio", "Review")

    with connection.schema_editor() as schema_editor:
        schema_editor.delete_model(LegacyReview)

    try:
        executor = MigrationExecutor(connection)
        targets = executor.loader.graph.leaf_nodes()
        executor.migrate(targets)
        current_apps = executor.loader.project_state(targets).apps
        Review = current_apps.get_model("services", "Review")

        assert Review.objects.count() == 21
    finally:
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())
