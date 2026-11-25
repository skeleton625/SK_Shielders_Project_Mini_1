"""가상 서비스 Vuln Bank의 계정 정보 API와, 피해자 브라우저가 만드는 요청을 흉내 낸다.

실제 네트워크 요청은 보내지 않는다. 공격 페이지의 실행 위치(출처)와 fetch 옵션으로
브라우저가 보낼 요청을 만들고, 가상 API 서버가 CORS 정책 함수에 따라 응답 헤더를 붙인다.
"""
import json
import re

API_HOST = "api.vuln-bank.local"
API_PATH = "/api/account/me"
API_URL = f"https://{API_HOST}{API_PATH}"
LEGIT_ORIGIN = "https://www.vuln-bank.local"
SERVICE_DOMAIN = "vuln-bank.local"
SESSION_COOKIE = "session=vb_sess_7f3a91c2d84e"
MAX_ORIGIN_LENGTH = 100
ORIGIN_PATTERN = re.compile(r"^https?://[a-z0-9-]+(\.[a-z0-9-]+)*(:\d{1,5})?$")

# 피해자(로그인한 회원)의 가상 계정 정보
VICTIM_ACCOUNT = {
    "name": "김민지",
    "email": "minji.kim@mail.example",
    "phone": "010-2847-1937",
    "account_number": "110-482-339201",
    "balance": 12480000,
    "api_token": "vbk_live_4Qm9xT2pL8sV1nR6",
}
LEAK_LABELS = {
    "name": "이름",
    "email": "이메일",
    "phone": "전화번호",
    "account_number": "계좌번호",
    "balance": "잔액",
    "api_token": "API 토큰",
}

ORIGIN_TYPES = ("legit", "attacker", "null")
CREDENTIAL_MODES = ("include", "omit")


class InputError(ValueError):
    """실습 화면에서 받은 값이 올바르지 않을 때."""


def resolve_origin(origin_type, attacker_origin):
    """공격 페이지가 실행되는 위치에 따라 브라우저가 자동으로 붙일 Origin 값을 정한다."""
    if origin_type not in ORIGIN_TYPES:
        raise InputError("실행 위치를 선택해 주세요.")
    if origin_type == "legit":
        return LEGIT_ORIGIN
    if origin_type == "null":
        # 공격자 사이트 안의 sandbox iframe 에서 실행된 스크립트는 Origin: null 로 요청한다.
        return "null"

    origin = (attacker_origin or "").strip().lower().rstrip("/")
    if not origin or len(origin) > MAX_ORIGIN_LENGTH:
        raise InputError(f"공격자 사이트 주소를 {MAX_ORIGIN_LENGTH}자 이하로 입력해 주세요.")
    if not ORIGIN_PATTERN.match(origin):
        raise InputError("출처는 https://도메인 또는 https://도메인:포트 형식이어야 합니다. 경로(/...)는 Origin에 포함되지 않습니다.")
    host = origin.split("://", 1)[1].split(":", 1)[0]
    if host == SERVICE_DOMAIN or host.endswith("." + SERVICE_DOMAIN):
        raise InputError(
            "공격자는 vuln-bank.local 도메인과 그 하위 도메인을 소유할 수 없습니다. "
            "공격자가 직접 등록할 수 있는 다른 도메인을 사용해 주세요."
        )
    return origin


def build_request(origin, origin_type, credentials):
    headers = [
        {"name": "Host", "value": API_HOST},
        {"name": "Origin", "value": origin},
        {"name": "Accept", "value": "application/json"},
        {"name": "Sec-Fetch-Mode", "value": "cors"},
        {"name": "Sec-Fetch-Site", "value": "same-site" if origin_type == "legit" else "cross-site"},
    ]
    if credentials == "include":
        # Vuln Bank의 세션 쿠키는 SameSite=None 이라 다른 사이트에서 보낸 요청에도 붙는다.
        headers.append({"name": "Cookie", "value": SESSION_COOKIE})
    return {"method": "GET", "url": API_URL, "path": API_PATH, "version": "HTTP/1.1", "headers": headers}


def handle(request, cors_headers):
    """가상 API 서버: 쿠키가 있으면 로그인한 회원의 정보를, 없으면 401을 돌려준다."""
    names = {h["name"]: h["value"] for h in request["headers"]}
    logged_in = names.get("Cookie") == SESSION_COOKIE
    if logged_in:
        status, reason, body = 200, "OK", VICTIM_ACCOUNT
    else:
        status, reason, body = 401, "Unauthorized", {"error": "로그인이 필요합니다."}

    headers = [{"name": "Content-Type", "value": "application/json; charset=utf-8"}]
    headers += [{"name": n, "value": v} for n, v in cors_headers(names.get("Origin")).items()]
    return {
        "version": "HTTP/1.1",
        "status": status,
        "reason": reason,
        "headers": headers,
        "body": json.dumps(body, ensure_ascii=False, indent=2),
        "logged_in": logged_in,
    }
