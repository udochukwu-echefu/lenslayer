"""Combined reviewed release/lineage/legacy/retention tests, synthetic-only.

Uses installed private dependencies. No dotenv, inherited product settings,
DNS/TCP provider effects, existing-server target or cloud call. --postgres creates
and stops only the existing launcher's own temporary local cluster.
"""
from offline_suite import run


if __name__ == "__main__":
    raise SystemExit(run([
        "tests.test_migration_lineage.SQLiteLineageTests",
        "tests.test_migration_lineage.HistoricalIdentityTests",
        "tests.test_legacy_compatibility",
        "tests.test_source_retention.SQLiteRetentionTests",
        "tests.test_production_release",
        "tests.test_worker_deployment",
        "tests.test_model_session_migration",
        "tests.test_platform_migrations.SQLitePlatformMigrationTests",
        "tests.test_production_integrations.ResendOutboxTests",
    ], [
        "tests.test_migration_lineage.PostgresLineageTests",
        "tests.test_platform_migrations.PostgresPlatformMigrationTests",
        "tests.test_source_retention.PostgresRetentionTests",
    ]))
