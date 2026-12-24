"""Check repository layout, JSON and release version consistency."""
import argparse
import ast
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--release", help="Expected tag, e.g. v0.1.0")
args = parser.parse_args()
folders = [p for p in (root / "custom_components").iterdir() if p.is_dir() and not p.name.startswith(".")]
assert len(folders) == 1, "Exactly one integration per repository"
folder = folders[0]
for path in root.rglob("*.json"):
    if "node_modules" not in path.parts and ".git" not in path.parts and ".venv" not in path.parts:
        json.loads(path.read_text(encoding="utf-8"))
for path in folder.rglob("*.py"):
    ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
assert manifest["domain"] == folder.name
assert manifest["config_flow"] is True
assert (folder / "frontend/frontend.js").is_file()
if args.release:
    assert args.release.lstrip("v") == manifest["version"], "Release tag and manifest version differ"
    assert ("YOUR_GITHUB_" + "USER") not in json.dumps(manifest), "Customize the repository first"
translations = folder / "translations"
strings = json.loads((folder / "strings.json").read_text(encoding="utf-8"))


def keys(data, prefix=""):
    for key, value in data.items():
        if isinstance(value, dict):
            yield from keys(value, prefix + key + ".")
        else:
            yield prefix + key


for language in ("en", "de", "fr", "it"):
    translated = json.loads((translations / f"{language}.json").read_text(encoding="utf-8"))
    assert set(keys(strings)) == set(keys(translated)), f"Incomplete {language} translations"
assert "frontend" in manifest["dependencies"]
assert folder.name.replace("_", "-") + "-card" in (folder / "frontend/frontend.js").read_text(encoding="utf-8")
print(f"Validated {folder.name} {manifest['version']}")
