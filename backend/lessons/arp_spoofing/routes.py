"""ARP Spoofing 실습의 HTTP 입출력 처리.

실습 화면은 '보낸 ARP 응답 목록'과 '피해자가 보낼 메시지·변조 내용'을 JSON으로 보내고,
서버는 가상 LAN의 ARP 캐시 오염과 트래픽 흐름을 계산해 돌려준다. 실제 네트워크는 쓰지 않는다.
취약한 동작은 vulnerable.py 에만 있고, 여기서는 입력 검사·판정 호출·힌트 상태 갱신만 한다.
"""
import json
from pathlib import Path

from flask import Blueprint, jsonify, make_response, request

from common.lab_support import extract_snippet
from lessons.arp_spoofing import judge, network, progress, secure, simulate, vulnerable

SLUG = "arp_spoofing"
bp = Blueprint(SLUG, __name__, url_prefix=f"/api/lessons/{SLUG}")

CONTENT = json.loads((Path(__file__).with_name("content.json")).read_text(encoding="utf-8"))
HINTS = CONTENT["hints"]
CODE_SNIPPETS = {
    "vulnerable": extract_snippet(vulnerable.apply_arp_reply),
    "secure": extract_snippet(secure.apply_arp_reply),
}
VALID_TARGETS = (network.VICTIM, network.GATEWAY)
MAC_LENGTH = len("00:00:00:00:00:00")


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
        view["code"] = dict(CODE_SNIPPETS)
        view["defense"] = CONTENT["defense"]
    return view


def _respond(body, status, lab_id):
    response = make_response(jsonify(body), status)
    response.set_cookie(progress.COOKIE_NAME, lab_id, httponly=True, samesite="Lax")
    return response


def _parse_replies(raw):
    if not isinstance(raw, list):
        raise ValueError("ARP 응답 목록 형식이 올바르지 않습니다.")
    if len(raw) > simulate.MAX_REPLIES:
        raise ValueError(f"ARP 응답은 최대 {simulate.MAX_REPLIES}개까지 보낼 수 있습니다.")
    replies = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("ARP 응답 항목 형식이 올바르지 않습니다.")
        target = item.get("target")
        claim_ip = item.get("claim_ip")
        claim_mac = item.get("claim_mac")
        if target not in VALID_TARGETS:
            raise ValueError("ARP 응답의 대상은 피해자 또는 게이트웨이여야 합니다.")
        if not isinstance(claim_ip, str) or network.ip_to_name(claim_ip) is None:
            raise ValueError("주장할 IP는 이 LAN에 존재하는 호스트의 IP여야 합니다.")
        if not isinstance(claim_mac, str) or len(claim_mac) != MAC_LENGTH:
            raise ValueError("MAC 주소 형식(aa:bb:cc:dd:ee:ff)이 올바르지 않습니다.")
        replies.append({"target": target, "claim_ip": claim_ip, "claim_mac": claim_mac.lower()})
    return replies


def _network_view(tables, log):
    return {
        "hosts": network.HOSTS,
        "tables": {name: tables[name] for name in tables},
        "reply_log": log,
    }


@bp.get("/state")
def get_state():
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    tables = network.baseline_tables()
    body = {
        "ok": True,
        "data": {
            "network": _network_view(tables, []),
            "external_server": network.EXTERNAL_SERVER,
            "base_message": simulate.BASE_MESSAGE,
            "tamperable": list(simulate.TAMPERABLE),
        },
        "progress": _progress_view(state),
    }
    return _respond(body, 200, lab_id)


def _run(apply_arp_reply, count_attempt):
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    payload = request.get_json(silent=True) or {}
    try:
        replies = _parse_replies(payload.get("replies", []))
    except ValueError as exc:
        body = {"ok": False, "error": {"code": "INVALID_INPUT", "message": str(exc)}, "progress": _progress_view(state)}
        return _respond(body, 400, lab_id)

    forwarding = bool(payload.get("forwarding", True))
    send_traffic = bool(payload.get("send_traffic"))
    tamper = payload.get("tamper") if isinstance(payload.get("tamper"), dict) else None

    tables, log = simulate.poisoned_tables(replies, apply_arp_reply)
    status = simulate.mitm_status(tables)
    traffic = simulate.simulate_traffic(tables, simulate.BASE_MESSAGE, tamper, forwarding) if send_traffic else None
    evaluation = judge.evaluate(status, traffic)

    if count_attempt:
        state = progress.record_attempt(lab_id, evaluation["success"], len(HINTS))

    body = {
        "ok": True,
        "data": {
            "network": _network_view(tables, log),
            "status": status,
            "forwarding": forwarding,
            "traffic": traffic,
        },
        "evaluation": evaluation,
        "progress": _progress_view(state),
    }
    return _respond(body, 200, lab_id)


@bp.post("/attack")
def attack():
    """취약한 LAN: 호스트가 ARP 응답을 검증 없이 받아들여 캐시가 오염된다."""
    return _run(vulnerable.apply_arp_reply, count_attempt=True)


@bp.post("/secure/attack")
def secure_attack():
    """같은 ARP 응답을 DAI(동적 ARP 검사)가 적용된 스위치에서 처리해 비교한다. 진행 상태에는 반영하지 않는다."""
    return _run(secure.apply_arp_reply, count_attempt=False)
