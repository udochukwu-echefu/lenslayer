"""Focused offline tests: no dotenv, inherited product config or internet sockets.

--postgres creates/stops its own credential-free local cluster through the existing
local launcher. It never connects to a supplied production/cloud database URL.
"""
from offline_suite import run


if __name__ == "__main__":
    raise SystemExit(run([
        "tests.test_migration_lineage.SQLiteLineageTests",
        "tests.test_migration_lineage.HistoricalIdentityTests",
        "tests.test_legacy_compatibility",
        "tests.test_production_release",
        "tests.test_worker_deployment",
        "tests.test_model_session_migration",
        "tests.test_platform_migrations.SQLitePlatformMigrationTests",
        "tests.test_production_integrations.ResendOutboxTests",
    ], [
        "tests.test_migration_lineage.PostgresLineageTests",
        "tests.test_platform_migrations.PostgresPlatformMigrationTests",
    ]))
