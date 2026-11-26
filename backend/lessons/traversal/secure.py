"""Safe comparison: check the visitor's boundary before any content is read."""
from .vulnerable import read_target, resolve_target


def lookup(value):
    resolved = resolve_target(value)
    if resolved is None:
        return None
    # [snippet-start]
    root, public, target = resolved
    if not target.is_relative_to(public):
        return None
    return read_target(root, public, target)
    # [snippet-end]
