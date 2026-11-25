from flask import Blueprint, jsonify, request
from pathlib import PurePath

from lessons.malicious_file_upload import judge, runner, vulnerable


bp = Blueprint(
    "malicious_file_upload",
    __name__,
    url_prefix="/api/lessons/malicious_file_upload",
)

MAX_UPLOAD_BYTES = 1024 * 1024


@bp.post("/upload")
def upload_file():
    uploaded_file = request.files.get("file")
    if uploaded_file is None or not uploaded_file.filename:
        return jsonify(ok=False, error={"message": "업로드할 파일을 선택해 주세요."}), 400

    content = uploaded_file.stream.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        return jsonify(ok=False, error={"message": "파일 크기는 1MB 이하여야 합니다."}), 413

    observation = vulnerable.inspect_upload(
        uploaded_file.filename,
        uploaded_file.mimetype,
        content,
    )
    extension = PurePath(uploaded_file.filename).suffix.lower()
    if extension in (".php", ".sh"):
        execution_result = runner.execute_uploaded_script(content, extension)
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

    observation["executed_commands"] = (
        len(execution_result["results"]) if execution_result["mode"] == "execute" else 0
    )
    observation["source_executed"] = (
        extension in (".php", ".sh") and execution_result.get("complete", False)
    )
    observation["storage_note"] = (
        "파일은 API 서버에 저장되지 않고 일회용 격리 컨테이너에서 실행 후 제거됩니다."
        if execution_result["mode"] == "execute"
        else "파일은 실행하지 않고 내용을 표시하며, API 서버에 저장하지 않습니다."
    )
    evaluation = judge.evaluate(observation, execution_result)
    return jsonify(
        ok=True,
        data={
            "upload_result": observation,
            "execution_result": execution_result,
        },
        evaluation=evaluation,
    )
