"""Read real files from the fictional teaching archive, never outside it."""
import os
from pathlib import Path

ARCHIVE_ROOT = Path(__file__).resolve().parent / "archive"
MAX_PATH_LENGTH = 256
MAX_FILE_BYTES = 64 * 1024


def resolve_target(value):
    """Resolve a relative path within the outer teaching boundary."""
    if (not isinstance(value, str) or not value or len(value) > MAX_PATH_LENGTH
            or "\x00" in value or "\\" in value or Path(value).is_absolute()):
        return None
    try:
        if ARCHIVE_ROOT.is_symlink() or not ARCHIVE_ROOT.is_dir():
            return None
        root = ARCHIVE_ROOT.resolve(strict=True)
        public = root / "public"
        if public.is_symlink() or not public.is_dir():
            return None

        # The outer archive is an isolation boundary, not the visitor's policy.
        candidate = Path(os.path.normpath(public / value))
        if not candidate.is_relative_to(root):
            return None
        # Fixtures contain no links. Do not follow links into other lessons or host files.
        current = root
        for part in candidate.relative_to(root).parts:
            current = current / part
            if current.is_symlink():
                return None
        target = candidate.resolve(strict=True)
        if not target.is_relative_to(root):
            return None
        return root, public, target
    except (OSError, ValueError, RuntimeError):
        return None


def read_target(root, public, target):
    """Return the actual directory entries or UTF-8 fixture file contents."""
    try:
        if target.is_dir():
            directory = True
            content = [
                item.name + ("/" if item.is_dir() else "")
                for item in sorted(target.iterdir())
                if not item.is_symlink()
                and (item.is_dir() or (item.is_file() and item.suffix == ".txt"))
            ]
        elif target.is_file() and target.suffix == ".txt":
            if target.stat().st_size > MAX_FILE_BYTES:
                return None
            directory = False
            content = target.read_text(encoding="utf-8")
        else:
            return None
        relative = target.relative_to(root).as_posix()
        return {
            "target": "/" if relative == "." else "/" + relative,
            "directory": directory,
            "content": content,
            "outside": not target.is_relative_to(public),
        }
    except (OSError, ValueError, UnicodeError):
        return None


def lookup(value):
    """The deliberate flaw: only the outer lab boundary is enforced."""
    resolved = resolve_target(value)
    if resolved is None:
        return None
    # [snippet-start]
    root, public, target = resolved
    # No check that the resolved path is inside public/.
    return read_target(root, public, target)
    # [snippet-end]
