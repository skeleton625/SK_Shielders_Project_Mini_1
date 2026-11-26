"""A visitor may read only public documents, regardless of search history."""
from . import vulnerable

# The lab has no login; every request is evaluated under the visitor policy.
PUBLIC_SCOPE = "public"


class AccessDenied(PermissionError):
    pass


def search_documents(scope, query):
    if scope != PUBLIC_SCOPE:
        raise AccessDenied("Visitor cannot read this document scope")
    return vulnerable.search_example(scope, query)


def read_exhibit(key):
    entry = vulnerable.EXHIBITS.get(key)
    if entry is None or entry[0] != PUBLIC_SCOPE:
        return None
    return vulnerable.read_exhibit(key)
