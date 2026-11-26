from flask import Blueprint, request

from . import progress, secure
from .vulnerable import lookup

bp = Blueprint("traversal", __name__, url_prefix="/api/labs/traversal")


@bp.get("/progress")
def get_progress():
    lab_id, state = progress.get_state()
    return progress.respond({"ok": True, "data": {"progress": progress.view(state)}}, 200, lab_id)


def _run(lookup_fn, count_attempt):
    lab_id, state = progress.get_state()
    result = lookup_fn(request.args.get("path", "notice.txt"))
    success = result is not None and result["outside"]
    if result is None:
        body = {"error": "자료를 찾을 수 없습니다."}
        status = 404
        reason = "조회 가능한 자료가 반환되지 않았습니다. 입력 경로를 확인하세요."
    else:
        # The evidence comes from the resolved target and the actual file/directory result.
        body = result
        status = 200
        reason = ("실제 공개 범위 밖의 자료를 조회했습니다." if success
                  else "공개 자료가 반환되었습니다. 공개 범위를 벗어난 자료가 노출되는지 확인하세요.")
    if count_attempt:
        state = progress.record_attempt(lab_id, success)
    body["evaluation"] = {"success": success, "reason": reason}
    body["progress"] = progress.view(state)
    return progress.respond(body, status, lab_id)


@bp.get("")
def preview():
    return _run(lookup, count_attempt=True)


@bp.get("/secure")
def secure_preview():
    return _run(secure.lookup, count_attempt=False)
