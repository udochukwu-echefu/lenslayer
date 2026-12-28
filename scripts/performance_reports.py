"""Expected visual fixtures emitted by profile-startup-fixture.mjs."""

import json

ROUTES = ("/sample", "/signin", "/signup", "/auth/signed-out", "/invite/synthetic-token",
          "/shared/synthetic-token", "/settings/developers")
EXPECTED = {(route, width, theme) for route in ROUTES for width in (390, 1440) for theme in ("light", "dark")}


def style_reports(folder):
    visuals = json.loads((folder / "fixture-traces.json").read_bytes())["visuals"]
    observed = {(v["route"], v["width"], v["theme"]) for v in visuals}
    if len(visuals) != len(EXPECTED) or observed != EXPECTED or any(v["errors"] for v in visuals):
        raise ValueError(f"Incomplete or erroring browser visuals in {folder.name}")
    names = {f"{route[1:].replace('/', '-')}-{width}-{theme}.styles.json" for route, width, theme in EXPECTED}
    files = {path.name: path for path in folder.glob("*.styles.json")}
    if files.keys() != names or any(path.is_symlink() for path in files.values()):
        raise ValueError(f"Unexpected style inventory in {folder.name}")
    return files
