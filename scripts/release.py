import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VERSION_PATTERN = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
RELEASE_VERSION_PATTERN = re.compile(
    r"^(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)"
    r"(?:-rc\.(?P<rc>\d+))?$"
)


def version_parts(version):
    normalized = version.removeprefix("v")
    if not VERSION_PATTERN.fullmatch(normalized):
        raise ValueError(f"Invalid release version: {version!r}; expected X.Y.Z.")
    return tuple(int(part) for part in normalized.split("."))


def read_version():
    version = (ROOT / "version.txt").read_text(encoding="utf-8").strip()
    version_parts(version)
    return version


def android_version_code(version):
    normalized = version.removeprefix("v")
    match = RELEASE_VERSION_PATTERN.fullmatch(normalized)
    if not match:
        raise ValueError(
            f"Invalid version: {version!r}; expected X.Y.Z or X.Y.Z-rc.N."
        )

    major, minor, patch = (
        int(match.group(name)) for name in ("major", "minor", "patch")
    )
    rc = match.group("rc")
    if major > 2099 or minor > 99 or patch > 99:
        raise ValueError(
            "Version components exceed the Android versionCode scheme limits "
            "(major <= 2099, minor <= 99, patch <= 99)."
        )
    if rc is not None and not 1 <= int(rc) <= 98:
        raise ValueError("RC number must be between 1 and 98.")

    release_slot = int(rc) if rc is not None else 99
    return major * 1_000_000 + minor * 10_000 + patch * 100 + release_slot


def validate(latest_tag):
    version = read_version()
    version_code = android_version_code(version)
    if latest_tag and version_parts(version) <= version_parts(latest_tag):
        raise ValueError(
            f"version.txt is {version}, which is not newer than the latest "
            f"published version {latest_tag}."
        )
    if latest_tag and version_code <= android_version_code(latest_tag):
        raise ValueError(
            f"Android versionCode {version_code} must be higher than the "
            f"versionCode derived from the latest release {latest_tag}."
        )
    print(f"version={version}")
    print(f"version_code={version_code}")


def validate_prerelease(version, latest_tag, latest_prerelease_tag):
    normalized = version.removeprefix("v")
    match = RELEASE_VERSION_PATTERN.fullmatch(normalized)
    if not match or match.group("rc") is None:
        raise ValueError("Pre-release version must use the format X.Y.Z-rc.N.")

    base_version = ".".join(
        match.group(name) for name in ("major", "minor", "patch")
    )
    if base_version != read_version():
        raise ValueError(
            f"Pre-release version {version} must match version.txt ({read_version()})."
        )
    if latest_tag and version_parts(base_version) <= version_parts(latest_tag):
        raise ValueError(
            f"Pre-release version {version} must be newer than the latest "
            f"stable release {latest_tag}."
        )

    version_code = android_version_code(normalized)
    if latest_prerelease_tag and version_code <= android_version_code(
        latest_prerelease_tag
    ):
        raise ValueError(
            f"Android versionCode {version_code} must be higher than the latest "
            f"pre-release {latest_prerelease_tag}."
        )
    print(f"version={normalized}")
    print(f"version_code={version_code}")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "validate":
        validate(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "version-code":
        print(android_version_code(sys.argv[2]))
    elif len(sys.argv) in (4, 5) and sys.argv[1] == "validate-prerelease":
        latest_prerelease_tag = sys.argv[4] if len(sys.argv) == 5 else ""
        validate_prerelease(sys.argv[2], sys.argv[3], latest_prerelease_tag)
    else:
        raise SystemExit(
            "Usage: release.py version-code <version> | "
            "validate <latest-tag> | "
            "validate-prerelease <version> <latest-tag> <latest-prerelease-tag>"
        )


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        print(f"Release error: {error}", file=sys.stderr)
        raise SystemExit(1) from error
