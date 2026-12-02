import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VERSION_PATTERN = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")


def version_parts(version):
    normalized = version.removeprefix("v")
    if not VERSION_PATTERN.fullmatch(normalized):
        raise ValueError(f"Invalid release version: {version!r}; expected X.Y.Z.")
    return tuple(int(part) for part in normalized.split("."))


def read_version():
    version = (ROOT / "version.txt").read_text(encoding="utf-8").strip()
    version_parts(version)
    return version


def validate(latest_tag):
    version = read_version()
    version_code = int(version.replace(".", ""))
    if latest_tag and version_parts(version) <= version_parts(latest_tag):
        raise ValueError(
            f"version.txt is {version}, which is not newer than the latest "
            f"published version {latest_tag}."
        )
    if latest_tag and version_code <= int(latest_tag.removeprefix("v").replace(".", "")):
        raise ValueError(
            f"Android versionCode {version_code} must be higher than the "
            f"versionCode derived from the latest release {latest_tag}."
        )
    if version_code > 2_100_000_000:
        raise ValueError(f"Android versionCode is too large: {version_code}.")
    print(f"version={version}")
    print(f"version_code={version_code}")


def update_readme():
    version = read_version()
    readme_path = ROOT / "README.md"
    content = readme_path.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in content else "\n"

    content, badge_count = re.subn(
        r'(version-)[0-9]+\.[0-9]+\.[0-9]+(-blue" alt="Version )'
        r"[0-9]+\.[0-9]+\.[0-9]+",
        rf"\g<1>{version}\g<2>{version}",
        content,
        count=1,
    )
    content, snippet_count = re.subn(
        r'(?m)^(\$versionName = ")[^"]+(")\r?\n'
        r'(\$versionCode = )\d+\r?$',
        lambda match: (
            f"{match.group(1)}{version}{match.group(2)}{newline}"
            f"{match.group(3)}{version.replace('.', '')}"
        ),
        content,
        count=1,
    )
    if badge_count != 1 or snippet_count != 1:
        raise ValueError(
            "Expected one version badge and one Android version snippet in README.md; "
            f"found {badge_count} and {snippet_count}."
        )
    readme_path.write_bytes(content.encode("utf-8"))


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "update-readme":
        update_readme()
    elif len(sys.argv) == 3 and sys.argv[1] == "validate":
        validate(sys.argv[2])
    else:
        raise SystemExit(
            "Usage: release.py validate <latest-tag> | update-readme"
        )


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        print(f"Release error: {error}", file=sys.stderr)
        raise SystemExit(1) from error
