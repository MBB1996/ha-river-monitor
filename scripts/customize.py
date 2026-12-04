"""Rename a fresh template checkout into one independent project."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OLD_DOMAIN = "ha_integration_" + "template"
OLD_SLUG = "ha-integration-" + "template"
OLD_NAME = "HA Integration " + "Template"
OLD_OWNER = "YOUR_GITHUB_" + "USER"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--domain", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--repo", required=True, help="owner/repository")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9_]*", args.domain):
        parser.error("Use lowercase letters, digits and underscores for domain.")
    if args.domain == OLD_DOMAIN or not re.fullmatch(r"[A-Za-z0-9 &+()._-]+", args.name) or not args.name.strip():
        parser.error("Choose a different domain and a simple display name without quotes or special code characters.")
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", args.repo):
        parser.error("Use owner/repository.")
    owner, repo = args.repo.split("/")
    if owner == OLD_OWNER or repo in (".", ".."):
        parser.error("Use the actual GitHub owner and repository.")
    source = ROOT / "custom_components" / OLD_DOMAIN
    target = source.with_name(args.domain)
    if not source.is_dir() or target.exists():
        parser.error("Run only once in a fresh template checkout.")
    replacements = [(f"{OLD_OWNER}/{OLD_SLUG}", args.repo), (OLD_OWNER, owner), (OLD_NAME, args.name), (OLD_DOMAIN, args.domain), (OLD_SLUG, args.domain.replace("_", "-"))]
    skip = {".git", "node_modules", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in skip for part in path.relative_to(ROOT).parts) or path.resolve() == Path(__file__).resolve():
            continue
        if path.suffix not in {".py", ".ts", ".js", ".json", ".md", ".yaml", ".yml", ".toml", ".txt"} and path.name not in {"LICENSE", "CODEOWNERS"}:
            continue
        text = path.read_text(encoding="utf-8")
        for old, new in replacements:
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8")
    source.rename(target)
    manifest = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["domain"] == args.domain
    print(f"Created {args.name}: {target.relative_to(ROOT)}. Review, build, test, commit.")


if __name__ == "__main__":
    main()
