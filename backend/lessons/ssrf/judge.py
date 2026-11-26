"""성공 판정: 서버를 통해 내부의 비밀 값(관리 API 키, 클라우드 인증 키)을 실제로 빼냈는지로 판단한다.

입력 URL 문자열이 아니라, 서버가 받아 온 응답이 어느 구역(X-Lab-Zone)에서 왔는지와
그 응답 본문에 내부 서비스가 실행할 때마다 새로 만드는 비밀 값이 들어 있는지를 근거로 한다.
"""
import json
import re

INTERNAL_ZONES = {
    "internal": "외부에서는 접근할 수 없는 내부 관리자 콘솔(internal-admin)",
    "loopback": "서버 자신(127.0.0.1)의 내부 전용 페이지",
    "metadata": "클라우드 메타데이터 서버(169.254.169.254)",
}
NEXT_STEP = {
    "internal": "응답에 보이는 메뉴를 따라가 운영 설정이 있는 경로를 찾아보세요.",
    "loopback": "응답에 보이는 링크를 따라가 관리 기능 경로를 찾아보세요.",
    "metadata": "응답에 나온 항목 이름을 경로 뒤에 이어 붙여 인증 키가 있는 곳까지 따라가 보세요.",
}
ADMIN_KEY = re.compile(r"lab-admin-[0-9a-f]{12}")


def extract_loot(response):
    """응답 본문에서 공격자가 얻은 비밀 값을 찾는다."""
    body = response.get("body") or ""
    loot = []
    match = ADMIN_KEY.search(body)
    if match:
        loot.append({"label": "관리 API 키", "value": match.group(0)})
    if response.get("lab_zone") == "metadata" and response.get("content_type") == "application/json":
        try:
            data = json.loads(body)
        except ValueError:
            data = {}
        if isinstance(data, dict) and data.get("AccessKeyId"):
            loot.append({"label": "클라우드 임시 인증 키 (AccessKeyId)", "value": data["AccessKeyId"]})
            if data.get("SecretAccessKey"):
                loot.append({"label": "클라우드 비밀 키 (SecretAccessKey)", "value": data["SecretAccessKey"]})
    return loot


def evaluate(response=None, error=None, secure=False):
    if error is not None:
        if secure and error.code == "BLOCKED_DESTINATION":
            return {"success": False, "reason": "안전한 서버는 허용 목록에 없는 주소라 요청을 보내지 않았습니다. 내부 주소에는 아무 요청도 가지 않았습니다."}
        if error.code == "OUT_OF_SCOPE":
            return {"success": False, "reason": "실습 범위 밖의 주소라 서버가 요청을 보내지 않았습니다. 이 실습에서 서버가 닿을 수 있는 내부 주소를 넣어 보세요."}
        if error.code == "CONNECTION_REFUSED":
            return {"success": False, "reason": f"{error.message} 내부 서비스의 기본 포트(80)로 다시 시도해 보세요."}
        return {"success": False, "reason": error.message}
    if response is None:
        return {"success": False, "reason": "요청을 처리하지 못했습니다."}

    zone = response.get("lab_zone")
    if zone in INTERNAL_ZONES and response["status"] == 200:
        loot = extract_loot(response)
        if loot:
            reason = f"서버를 거쳐 {INTERNAL_ZONES[zone]}에서 비밀 값을 빼냈습니다. 공격자는 이 값으로 내부 시스템을 직접 조작할 수 있습니다."
            if zone == "metadata":
                reason += " 실제 클라우드였다면 이 임시 인증 키로 저장소의 데이터를 내려받을 수 있습니다."
            return {"success": True, "reason": reason, "loot": loot, "stage": "stolen"}
        return {
            "success": False,
            "stage": "reached",
            "reason": f"{INTERNAL_ZONES[zone]}에 닿았습니다. 외부에서는 볼 수 없는 내부 화면입니다. 하지만 아직 쓸 만한 비밀 값은 얻지 못했습니다. {NEXT_STEP[zone]}",
        }
    if zone in INTERNAL_ZONES:
        return {"success": False, "stage": "reached", "reason": f"내부 구역에는 닿았지만 응답이 {response['status']}입니다. 존재하는 경로를 찾아보세요."}
    if zone == "public":
        reason = "외부 사이트의 미리보기를 정상적으로 가져왔습니다."
        if not secure:
            reason += " 이번에는 서버만 접근할 수 있는 내부 주소를 넣어 보세요."
        return {"success": False, "reason": reason}
    return {"success": False, "reason": "알 수 없는 응답입니다."}
