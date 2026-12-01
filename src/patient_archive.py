import os
import re
import shutil


def ensure_archive_folder_column(connection):
    columns = {
        row[1]
        for row in connection.execute("PRAGMA table_info(patienten)")
    }
    if "archive_folder" not in columns:
        connection.execute(
            "ALTER TABLE patienten ADD COLUMN archive_folder TEXT NOT NULL DEFAULT ''"
        )


def archive_folder_destination(archive_root, folder_name):
    os.makedirs(archive_root, exist_ok=True)
    destination = os.path.join(archive_root, folder_name)
    if not os.path.exists(destination):
        return destination

    suffix = 2
    while True:
        destination = os.path.join(archive_root, f"{folder_name} ({suffix})")
        if not os.path.exists(destination):
            return destination
        suffix += 1


def _find_archived_folder(patient, archive_root):
    stored_name = os.path.basename(str(patient.get("archive_folder") or "").strip())
    if stored_name:
        stored_path = os.path.join(archive_root, stored_name)
        if os.path.isdir(stored_path):
            return stored_path

    folder_name = (
        f"{patient.get('nachname') or ''} {patient.get('vorname') or ''}".strip()
    )
    if not folder_name or not os.path.isdir(archive_root):
        return ""

    legacy_suffix = re.compile(
        rf"^{re.escape(folder_name)}(?: \(\d+\)|_\d{{8}}_\d{{6}})$"
    )
    candidates = []
    for entry in os.scandir(archive_root):
        if entry.is_dir() and (
            entry.name == folder_name or legacy_suffix.fullmatch(entry.name)
        ):
            candidates.append(entry.path)
    if not candidates:
        return ""
    if os.path.isdir(os.path.join(archive_root, folder_name)):
        return os.path.join(archive_root, folder_name)
    return max(candidates, key=os.path.getmtime)


def move_archived_patient_folder(
    patient,
    active_root,
    archive_root,
    if_active_missing=False,
    source_path="",
):
    if not archive_root or os.path.normcase(os.path.abspath(archive_root)) == os.path.normcase(
        os.path.abspath(active_root)
    ):
        return None

    source = source_path if source_path and os.path.isdir(source_path) else ""
    if not source:
        source = _find_archived_folder(patient, archive_root)
    if not source:
        return None

    folder_name = (
        f"{patient.get('nachname') or ''} {patient.get('vorname') or ''}".strip()
    )
    if not folder_name:
        raise ValueError("Für den Patientenordner fehlen Vor- oder Nachname.")
    destination = os.path.join(active_root, folder_name)
    if os.path.exists(destination):
        if if_active_missing:
            return None
        raise FileExistsError(
            f"Der aktive Patientenordner existiert bereits:\n{destination}"
        )

    os.makedirs(active_root, exist_ok=True)
    shutil.move(source, destination)
    return source, destination


def restore_moved_patient_folder(moved_folder):
    if not moved_folder:
        return
    source, destination = moved_folder
    if os.path.exists(destination) and not os.path.exists(source):
        os.makedirs(os.path.dirname(source), exist_ok=True)
        shutil.move(destination, source)
