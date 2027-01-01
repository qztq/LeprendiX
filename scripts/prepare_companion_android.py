import argparse
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path


ANDROID_NAMESPACE = "http://schemas.android.com/apk/res/android"
ANDROID = f"{{{ANDROID_NAMESPACE}}}"
WIDGET_TEMPLATE_ROOT = Path(__file__).resolve().parent / "android_widget"


def find_android_package(android_root):
    java_root = android_root / "app" / "src" / "main" / "java"
    main_activities = list(java_root.rglob("MainActivity.java"))
    if len(main_activities) != 1:
        raise RuntimeError(
            f"Expected one MainActivity.java under {java_root}; "
            f"found {len(main_activities)}"
        )

    source = main_activities[0].read_text(encoding="utf-8")
    package_match = re.search(r"(?m)^package\s+([\w.]+)\s*;", source)
    if package_match is None:
        raise RuntimeError(f"Could not find Java package in {main_activities[0]}")

    build_file = android_root / "app" / "build.gradle"
    gradle = build_file.read_text(encoding="utf-8")
    namespace_match = re.search(
        r"""(?m)^\s*namespace\s*(?:=\s*)?['"]([\w.]+)['"]""",
        gradle
    )
    if namespace_match is None:
        raise RuntimeError(f"Could not find Android namespace in {build_file}")
    return main_activities[0].parent, package_match.group(1), namespace_match.group(1)


def install_widget(android_root):
    java_directory, java_package, resource_package = find_android_package(android_root)
    widget_java_directory = android_root / "app" / "src" / "main" / "java"
    widget_java_directory = widget_java_directory.joinpath(*java_package.split("."))
    widget_java_directory.mkdir(parents=True, exist_ok=True)

    main_activity = (
        WIDGET_TEMPLATE_ROOT / "MainActivity.java.template"
    ).read_text(encoding="utf-8")
    main_activity = main_activity.replace("{{JAVA_PACKAGE}}", java_package)
    (java_directory / "MainActivity.java").write_text(
        main_activity, encoding="utf-8"
    )

    provider = (
        WIDGET_TEMPLATE_ROOT / "CreatePatientWidgetProvider.java.template"
    ).read_text(encoding="utf-8")
    provider = provider.replace("{{JAVA_PACKAGE}}", java_package)
    resource_import = (
        f"import {resource_package}.R;\n"
        if resource_package != java_package
        else ""
    )
    provider = provider.replace("{{RESOURCE_IMPORT}}", resource_import)
    (widget_java_directory / "CreatePatientWidgetProvider.java").write_text(
        provider, encoding="utf-8"
    )

    resource_root = android_root / "app" / "src" / "main" / "res"
    for relative_path in (
        "drawable/create_patient_widget_background.xml",
        "drawable/create_patient_widget_icon_background.xml",
        "layout/create_patient_widget.xml",
        "values/widget_strings.xml",
        "xml/create_patient_widget_info.xml",
    ):
        destination = resource_root / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(WIDGET_TEMPLATE_ROOT / relative_path, destination)

    return java_package


def set_manifest_attributes(manifest_path, java_package):
    ET.register_namespace("android", ANDROID_NAMESPACE)
    tree = ET.parse(manifest_path)
    root = tree.getroot()
    application = root.find("application")
    if application is None:
        raise RuntimeError(f"No application element in {manifest_path}")

    application.set(ANDROID + "usesCleartextTraffic", "true")
    permissions = {
        element.get(ANDROID + "name")
        for element in root.findall("uses-permission")
    }
    for permission in ("android.permission.INTERNET", "android.permission.CAMERA"):
        if permission not in permissions:
            ET.SubElement(
                root,
                "uses-permission",
                {ANDROID + "name": permission}
            )

    main_activity = next(
        (
            activity
            for activity in application.findall("activity")
            if activity.get(ANDROID + "name", "").endswith("MainActivity")
        ),
        None
    )
    if main_activity is None:
        raise RuntimeError(f"No MainActivity element in {manifest_path}")
    main_activity.set(ANDROID + "name", f"{java_package}.MainActivity")
    main_activity.set(ANDROID + "screenOrientation", "landscape")
    widget_provider = next(
        (
            receiver
            for receiver in application.findall("receiver")
            if receiver.get(ANDROID + "name", "").endswith(
                "CreatePatientWidgetProvider"
            )
        ),
        None
    )
    if widget_provider is None:
        widget_provider = ET.SubElement(application, "receiver")
    widget_provider.set(
        ANDROID + "name", f"{java_package}.CreatePatientWidgetProvider"
    )
    widget_provider.set(ANDROID + "exported", "true")
    widget_provider.set(
        ANDROID + "label", "@string/leprendix_widget_create_patient_title"
    )

    intent_filter = next(
        (
            element
            for element in widget_provider.findall("intent-filter")
            if any(
                action.get(ANDROID + "name")
                == "android.appwidget.action.APPWIDGET_UPDATE"
                for action in element.findall("action")
            )
        ),
        None
    )
    if intent_filter is None:
        intent_filter = ET.SubElement(widget_provider, "intent-filter")
    if not any(
        action.get(ANDROID + "name") == "android.appwidget.action.APPWIDGET_UPDATE"
        for action in intent_filter.findall("action")
    ):
        ET.SubElement(
            intent_filter,
            "action",
            {ANDROID + "name": "android.appwidget.action.APPWIDGET_UPDATE"}
        )

    widget_metadata = next(
        (
            element
            for element in widget_provider.findall("meta-data")
            if element.get(ANDROID + "name") == "android.appwidget.provider"
        ),
        None
    )
    if widget_metadata is None:
        widget_metadata = ET.SubElement(widget_provider, "meta-data")
    widget_metadata.set(ANDROID + "resource", "@xml/create_patient_widget_info")
    widget_metadata.set(ANDROID + "name", "android.appwidget.provider")

    tree.write(manifest_path, encoding="utf-8", xml_declaration=True)


def set_gradle_version(build_file, version_code, version_name):
    contents = build_file.read_text(encoding="utf-8")
    contents, code_count = re.subn(
        r"(?m)^(\s*versionCode\s+)\d+\s*$",
        rf"\g<1>{version_code}",
        contents
    )
    contents, name_count = re.subn(
        r"""(?m)^(\s*versionName\s+)['"][^'"]*['"]\s*$""",
        lambda match: f'{match.group(1)}"{version_name}"',
        contents
    )
    if code_count != 1 or name_count != 1:
        raise RuntimeError(
            f"Expected one versionCode and versionName in {build_file}; "
            f"found {code_count} and {name_count}"
        )
    build_file.write_text(contents, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version-code", type=int, required=True)
    parser.add_argument("--version-name")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    android_root = root / "android"
    manifest_path = android_root / "app" / "src" / "main" / "AndroidManifest.xml"
    build_file = android_root / "app" / "build.gradle"
    if not manifest_path.is_file() or not build_file.is_file():
        raise FileNotFoundError(
            "Android project is missing. Run 'npx cap add android' first."
        )

    java_package = install_widget(android_root)
    set_manifest_attributes(manifest_path, java_package)
    version_name = args.version_name
    if not version_name:
        version_file = root / "version.txt"
        if not version_file.is_file():
            raise FileNotFoundError(f"Application version is missing: {version_file}")
        version_name = version_file.read_text(encoding="utf-8").strip()
        if not version_name:
            raise ValueError(f"Application version is empty: {version_file}")
    set_gradle_version(build_file, args.version_code, version_name)


if __name__ == "__main__":
    main()
