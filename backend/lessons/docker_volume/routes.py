import json
from pathlib import Path
from secrets import token_urlsafe

from flask import Blueprint, jsonify, request, session

from . import progress, secure
from .judge import evaluated
from .vulnerable import EXHIBITS, read_exhibit, search_example, storage_info

bp = Blueprint("docker_volume", __name__, url_prefix="/api/lessons/docker_volume")


@bp.record_once
def configure_session(state):
    if not state.app.secret_key:
        state.app.secret_key = token_urlsafe(32)


@bp.get("")
def detail():
    root = Path(__file__).parent
    return jsonify(ok=True, data={key: json.loads((root / f"{key}.json").read_text("utf-8"))
                                  for key in ("manifest", "content")})


@bp.get("/progress")
def get_progress():
    lab_id, state = progress.get_state()
    return progress.respond({"ok": True, "data": {"progress": progress.view(state)}}, 200, lab_id)


def _finish(body, status, lab_id, state, count_attempt, success=False):
    if count_attempt:
        state = progress.record_attempt(lab_id, success)
    body["progress"] = progress.view(state)
    return progress.respond(body, status, lab_id)


def _error(code, message):
    return {"ok": False, "error": {"code": code, "message": message}}


def _search(search_fn, count_attempt, result_key):
    lab_id, state = progress.get_state()
    scope = request.args.get("scope", "public").strip()
    query = request.args.get("q", "").strip()
    if not query or len(query) > 80 or scope not in {"public", "archive"}:
        session.pop(result_key, None)
        return _finish(_error("invalid_request", "검색어와 보관함 이름을 확인하세요."),
                       400, lab_id, state, count_attempt)
    try:
        rows = search_fn(scope, query)
    except secure.AccessDenied:
        session.pop(result_key, None)
        return _finish(_error("not_found", "문서를 찾을 수 없습니다."),
                       404, lab_id, state, count_attempt)
    except OSError:
        session.pop(result_key, None)
        return _finish(_error("storage_unavailable", "문서 저장소를 확인할 수 없습니다. Docker 볼륨 연결 상태를 확인하세요."),
                       503, lab_id, state, False)
    session[result_key] = [row["id"] for row in rows]
    reason = "목록에서 문서를 선택해 본문을 확인하세요." if rows else "일치하는 문서가 없습니다."
    if scope == "archive" and rows:
        reason = "내부 백업의 이름을 발견했습니다. 본문 열람 여부를 확인하세요."
    body = {"ok": True, "data": {"rows": rows, "storage": storage_info(scope)},
            "evaluation": {"success": False, "reason": reason}}
    # The objective is actual internal document content, not just a search result.
    return _finish(body, 200, lab_id, state, count_attempt)


def _open_exhibit(key, read_fn, count_attempt, result_key):
    lab_id, state = progress.get_state()
    if key not in session.get(result_key, []) or key not in EXHIBITS:
        return _finish(_error("missing_result", "먼저 문서를 검색하세요."),
                       404, lab_id, state, count_attempt)
    try:
        document = read_fn(key)
    except (OSError, UnicodeError):
        return _finish(_error("storage_unavailable", "문서 파일을 읽을 수 없습니다. Docker 볼륨 연결 상태를 확인하세요."),
                       503, lab_id, state, False)
    if document is None:
        return _finish(_error("missing_document", "문서를 찾을 수 없습니다."),
                       404, lab_id, state, count_attempt)
    evaluation = evaluated(key, document)
    return _finish({"ok": True, "data": document, "evaluation": evaluation},
                   200, lab_id, state, count_attempt, evaluation["success"])


@bp.get("/search")
def search():
    # Deliberate omission: the request's scope is valid but not authorized for a visitor.
    return _search(search_example, True, "volume_results")


@bp.get("/exhibit/<key>")
def open_exhibit(key):
    # Deliberate omission: search history is treated as permission to read the real file.
    return _open_exhibit(key, read_exhibit, True, "volume_results")


@bp.get("/secure/search")
def secure_search():
    return _search(secure.search_documents, False, "volume_secure_results")


@bp.get("/secure/exhibit/<key>")
def secure_open_exhibit(key):
    return _open_exhibit(key, secure.read_exhibit, False, "volume_secure_results")
