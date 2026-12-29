"""Focused retention tests with no dotenv, external target or network effects."""
from offline_suite import run


if __name__ == "__main__":
    raise SystemExit(run([
        "tests.test_source_retention.SQLiteRetentionTests",
        "tests.test_legacy_compatibility",
        "tests.test_production_integrations.ResendOutboxTests",
    ], [
        "tests.test_source_retention.PostgresRetentionTests",
    ]))
