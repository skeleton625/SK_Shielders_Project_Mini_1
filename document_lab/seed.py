"""Initialize only the fixed, fictional lesson documents; preserve existing data."""
from pathlib import Path

FIXTURES = {
    "public": ("guide.txt", "notice.txt"),
    "archive": ("settlement.csv",),
}


def seed(source, volumes):
    for group, names in FIXTURES.items():
        directory = volumes / group
        if not directory.is_dir() or directory.is_symlink():
            raise RuntimeError(f"Expected document volume mount: {directory}")
        for name in names:
            target = directory / name
            if target.is_symlink() or (target.exists() and not target.is_file()):
                raise RuntimeError(f"Unexpected fixture type: {target}")
            if not target.exists():
                contents = (source / group / name).read_bytes()
                with target.open("xb") as output:
                    output.write(contents)
                print(f"Created {group}/{name}", flush=True)
            else:
                print(f"Kept {group}/{name}", flush=True)


if __name__ == "__main__":
    seed(Path(__file__).resolve().parent, Path("/volumes"))
