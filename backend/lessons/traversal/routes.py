from flask import Blueprint, jsonify, request

bp = Blueprint("traversal", __name__, url_prefix="/api/labs/traversal")

# This tree is the entire fictional archive. No host paths are used.
ARCHIVE = {
    "public": {"notice.txt": "공개 공지: 자료실 운영 시간은 09시부터 18시까지입니다."},
    "internal": {
        "schedule.txt": "내부 일정 초안: 교육 자료 검수는 금요일 14시입니다.",
        "reviews": {},
    },
}


def lookup(value):
    parts = ["public"]
    node = ARCHIVE["public"]
    if not value or value.startswith("/"):
        return None
    for part in value.split("/"):
        if not isinstance(node, dict):
            return None
        if part in ("", "."):
            continue
        if part == "..":
            if not parts:
                return None
            parts.pop()
            node = ARCHIVE
            for name in parts:
                node = node[name]
        elif part in node:
            parts.append(part)
            node = node[part]
        else:
            return None
    directory = isinstance(node, dict)
    content = [name + ("/" if isinstance(child, dict) else "")
               for name, child in node.items()] if directory else node
    return dict(target="/" + "/".join(parts), directory=directory,
                content=content, outside=parts[:1] != ["public"])


@bp.get("")
def preview():
    result = lookup(request.args.get("path", "notice.txt"))
    if result is None:
        return jsonify(error="가상 자료실에서 해당 경로를 열 수 없습니다."), 404
    return jsonify(result)
