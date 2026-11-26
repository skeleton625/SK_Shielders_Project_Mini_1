"""Read only the lesson's three known, fictional documents from dedicated volumes."""
from pathlib import Path

VOLUME_ROOT = Path("/var/lib/vulnlab/documents")
MOUNTS = {group: VOLUME_ROOT / group for group in ("public", "archive")}

# The catalogue stores metadata, not document contents. Request parameters never become file paths.
EXHIBITS = {
    "guide": ("public", "예매 이용 안내.txt", "공개", "guide.txt"),
    "notice": ("public", "점검 공지.txt", "공개", "notice.txt"),
    "sample": ("archive", "예매 정산 백업.csv", "운영팀 전용 (가상)", "settlement.csv"),
}


def _mount(scope):
    directory = MOUNTS[scope]
    if not directory.is_dir() or directory.is_symlink():
        raise FileNotFoundError(f"Document volume unavailable: {scope}")
    return directory


def _fixture(entry):
    group, _, _, filename = entry
    path = _mount(group) / filename
    return path if not path.is_symlink() and path.is_file() else None


def storage_info(scope):
    # These are the logical Compose volume name and the configured container path.
    return {"volume": f"document_{scope}", "mount_path": str(MOUNTS[scope])}


def search_example(scope, query):
    _mount(scope)
    rows = []
    for key, entry in EXHIBITS.items():
        group, title, label, _ = entry
        if group == scope and query.casefold() in title.casefold() and _fixture(entry) is not None:
            rows.append({"id": key, "title": title, "label": label})
    return rows


def read_exhibit(key):
    entry = EXHIBITS.get(key)
    if entry is None:
        return None
    path = _fixture(entry)
    if path is None:
        return None
    group, title, label, _ = entry
    # Actual UTF-8 file contents, not a hardcoded or simulated response.
    body = path.read_text(encoding="utf-8").rstrip("\n")
    return {"title": title, "label": label, "body": body, "storage": storage_info(group)}
