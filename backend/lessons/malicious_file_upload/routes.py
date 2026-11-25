"""악성 파일 업로드 실습의 HTTP 입출력 처리.

같은 업로드 파일을 취약한 서버(검증 없음, 스크립트 실행)와 안전한 서버(허용 목록 + 서명 검사)로 각각 처리해
두 결과를 함께 돌려준다. 힌트·성공 판정은 취약한 서버의 결과로만 정한다.
"""
import json
from pathlib import Path

from flask import Blueprint, jsonify, make_response, request

from common.lab_support import extract_snippet
from lessons.malicious_file_upload import judge, progress, runner, secure, vulnerable

SLUG = "malicious_file_upload"
bp = Blueprint(SLUG, __name__, url_prefix=f"/api/lessons/{SLUG}")

MAX_UPLOAD_BYTES = 1024 * 1024
CONTENT = json.loads((Path(__file__).with_name("content.json")).read_text(encoding="utf-8"))
HINTS = CONTENT["hints"]
CODE_SNIPPETS = {
    "vulnerable": extract_snippet(vulnerable.inspect_upload),
    "secure": extract_snippet(secure.validate_upload),
}


def _progress_view(state):
    view = {
        "failures": state["failures"],
        "solved": state["solved"],
        "hints": HINTS[: state["revealed"]],
        "total_hints": len(HINTS),
        "failures_per_hint": progress.FAILURES_PER_HINT,
        "next_hint_in": None,
    }
    if not state["solved"] and state["revealed"] < len(HINTS):
        view["next_hint_in"] = progress.FAILURES_PER_HINT - state["failures"] % progress.FAILURES_PER_HINT
    if state["solved"]:
        # 성공한 경우에만 취약 코드와 시큐어 코드를 공개한다.
        view["code"] = dict(CODE_SNIPPETS)
        view["defense"] = CONTENT["defense"]
    return view


def _respond(body, status, lab_id):
    response = make_response(jsonify(body), status)
    response.set_cookie(progress.COOKIE_NAME, lab_id, httponly=True, samesite="Lax")
    return response


def _fail(message, status, lab_id, state):
    body = {"ok": False, "error": {"message": message}, "progress": _progress_view(state)}
    return _respond(body, status, lab_id)


@bp.get("/progress")
def get_progress():
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    return _respond({"ok": True, "data": {"progress": _progress_view(state)}}, 200, lab_id)


def _vulnerable_server(filename, content_type, content):
    observation = vulnerable.inspect_upload(filename, content_type, content)
    if observation["executes"]:
        execution_result = runner.execute_uploaded_script(content, observation["extension"])
        execution_result["mode"] = "execute"
    else:
        execution_result = {
            "complete": True,
            "mode": "display",
            "results": [
                {
                    "command": "파일 내용",
                    "return_code": 0,
                    "output": content.decode("utf-8", errors="replace"),
                    "error_output": "",
                    "timed_out": False,
                }
            ],
            "error": None,
        }
    observation["source_executed"] = observation["executes"] and execution_result.get("complete", False)
    observation["storage_note"] = (
        "실습용 서버는 파일을 웹 루트에 저장한 것처럼 처리해 스크립트를 실행합니다. 실제 실행은 일회용 격리 컨테이너에서 하고 즉시 제거합니다."
        if execution_result["mode"] == "execute"
        else "스크립트 확장자가 아니어서 실행하지 않고 파일 내용만 표시했습니다. API 서버에는 저장하지 않습니다."
    )
    return {
        "upload_result": observation,
        "execution_result": execution_result,
        "evaluation": judge.evaluate(observation, execution_result),
    }


@bp.post("/upload")
def upload_file():
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    uploaded_file = request.files.get("file")
    if uploaded_file is None or not uploaded_file.filename:
        return _fail("업로드할 파일을 선택해 주세요.", 400, lab_id, state)

    content = uploaded_file.stream.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        return _fail("파일 크기는 1MB 이하여야 합니다.", 413, lab_id, state)
    if not content:
        return _fail("빈 파일은 업로드할 수 없습니다.", 400, lab_id, state)

    filename = uploaded_file.filename
    content_type = uploaded_file.mimetype or "application/octet-stream"
    vulnerable_result = _vulnerable_server(filename, content_type, content)
    secure_result = secure.validate_upload(filename, content_type, content)

    execution = vulnerable_result["execution_result"]
    # 격리 실행기 자체의 장애는 학습자의 실패가 아니므로 실패 횟수에 넣지 않는다.
    executor_failed = execution["mode"] == "execute" and not execution.get("complete")
    if not executor_failed:
        state = progress.record_attempt(lab_id, vulnerable_result["evaluation"]["success"], len(HINTS))

    body = {
        "ok": True,
        "data": {
            "request": {"filename": filename, "content_type": content_type, "size": len(content)},
            "vulnerable": vulnerable_result,
            "secure": secure_result,
        },
        "evaluation": vulnerable_result["evaluation"],
        "progress": _progress_view(state),
    }
    return _respond(body, 200, lab_id)
