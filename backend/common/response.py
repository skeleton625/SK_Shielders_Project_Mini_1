from flask import jsonify


def ok(data=None, **extra):
    """표준 성공 응답: {"ok": true, "data": ..., ...}"""
    return jsonify(ok=True, data=data, **extra)


def fail(code, message, status=400, **extra):
    """표준 오류 응답: {"ok": false, "error": {"code", "message"}} 와 HTTP 상태 코드."""
    return jsonify(ok=False, error={"code": code, "message": message}, **extra), status
