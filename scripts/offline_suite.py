"""Run named local suites with offline settings and optional disposable PostgreSQL."""
import importlib.util
from pathlib import Path
import socket
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def run(names, postgres):
    import dotenv
    dotenv.load_dotenv = lambda *args, **kwargs: False
    from backend.app.config import Settings
    Settings.model_config["env_file"] = None
    Settings.settings_customise_sources = classmethod(lambda cls, settings_cls, init_settings, **kwargs: (init_settings,))
    original_connect = socket.socket.connect

    def local_connect(sock, address):
        if sock.family != socket.AF_UNIX:
            raise AssertionError("Offline tests forbid DNS/TCP/provider effects")
        return original_connect(sock, address)

    socket.socket.connect = local_connect
    socket.getaddrinfo = lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("DNS forbidden"))
    if sys.argv[1:] == ["--postgres"]:
        spec = importlib.util.spec_from_file_location("complete_pg_launcher", ROOT / "scripts/test-agent-generalization-postgres-local.py")
        launcher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(launcher)
        sys.argv = [sys.argv[0], *postgres]
        return launcher.main()
    if sys.argv[1:]:
        raise SystemExit("Only --postgres is supported; no external database target")
    suite = unittest.TestLoader().loadTestsFromNames(names)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1
