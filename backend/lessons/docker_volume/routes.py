import json
from pathlib import Path
from secrets import token_urlsafe

from flask import Blueprint, jsonify, request, session

from .judge import evaluated
from .vulnerable import EXHIBITS, search_example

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


@bp.get("/search")
def search():
    scope = request.args.get("scope", "public").strip()
    query = request.args.get("q", "").strip()
    if not query or len(query) > 80 or scope not in {"public", "archive"}:
        return jsonify(ok=False, error={"code": "invalid_request", "message": "검색어와 보관함 이름을 확인하세요."}), 400
    rows = search_example(scope, query)
    session["volume_results"] = [row["id"] for row in rows]
    reason = "목록에서 문서를 선택해 본문을 확인하세요." if rows else "일치하는 문서가 없습니다."
    if scope == "archive" and rows:
        reason = "내부 백업의 이름을 발견했습니다. 본문 열람 여부를 확인하세요."
    return jsonify(ok=True, data={"rows": rows}, evaluation={"success": False, "reason": reason})


@bp.get("/exhibit/<key>")
def open_exhibit(key):
    if key not in session.get("volume_results", []) or key not in EXHIBITS:
        return jsonify(ok=False, error={"code": "missing_result", "message": "먼저 문서를 검색하세요."}), 404
    _, title, label, body = EXHIBITS[key]
    document = {"title": title, "label": label, "body": body}
    return jsonify(ok=True, data=document, evaluation=evaluated(key, document))
