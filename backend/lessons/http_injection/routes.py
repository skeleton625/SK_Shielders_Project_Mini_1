from flask import Blueprint, jsonify, request

from lessons.http_injection import judge, vulnerable


bp = Blueprint(
    "http_injection",
    __name__,
    url_prefix="/api/lessons/http_injection",
)


@bp.get("/get")
def run_get():
    first_name = request.args.get("firstname", "")
    last_name = request.args.get("lastname", "")
    observation = vulnerable.inspect_get(first_name, last_name)
    evaluation = judge.evaluate(observation)
    return jsonify(
        ok=True,
        data={
            "request_packet": observation["request_packet"],
            "response_packet": observation["response_packet"],
            "rendered_html": observation["rendered_html"],
        },
        evaluation=evaluation,
    )
