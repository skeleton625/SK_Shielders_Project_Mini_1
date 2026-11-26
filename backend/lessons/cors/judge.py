"""성공 판정: 공격자가 소유한 출처의 스크립트가 피해자의 로그인 정보가 담긴 응답을 실제로 읽었는지로 판단한다.

입력한 출처 문자열이 아니라, 가상 서버가 붙인 응답 헤더와 브라우저 CORS 검사 결과를 근거로 한다.
"""
from lessons.cors.service import LEAK_LABELS


def evaluate(origin_type, response, browser):
    if not browser["readable"]:
        return {
            "success": False,
            "reason": (
                "서버는 응답을 보냈지만 브라우저가 CORS 정책에 따라 스크립트의 읽기를 막았습니다. "
                "정상 사이트에서 보낸 요청의 응답 헤더와 비교해, 서버가 어떤 출처를 허용하는지 규칙을 추측해 보세요."
            ),
        }
    if origin_type == "legit":
        return {
            "success": False,
            "reason": (
                "정상 사이트(www.vuln-bank.local)에서 보낸 요청이라 응답을 읽을 수 있는 것은 의도된 동작입니다. "
                "이제 공격자가 소유할 수 있는 출처에서 같은 결과를 만들어 보세요."
            ),
        }
    if not response["logged_in"]:
        return {
            "success": False,
            "reason": (
                "공격 페이지의 스크립트가 응답을 읽었지만, 쿠키를 보내지 않아 로그인되지 않은 응답(401)입니다. "
                "피해자의 로그인 세션으로 요청하도록 fetch 옵션을 바꿔 보세요."
            ),
        }

    leaked = list(LEAK_LABELS.values())
    where = "sandbox iframe(Origin: null)" if origin_type == "null" else "공격자 사이트"
    return {
        "success": True,
        "leaked": leaked,
        "reason": (
            f"{where}의 스크립트가 피해자의 쿠키로 계정 API를 호출하고 응답({', '.join(leaked)})을 그대로 읽었습니다. "
            "서버가 신뢰할 수 없는 출처를 허용하고 자격 증명까지 허용했기 때문입니다."
        ),
        "simulated_impact": (
            "공격자는 피해자에게 링크 하나만 보내면 됩니다. 피해자가 Vuln Bank에 로그인한 채로 공격 페이지를 열면, "
            "페이지의 스크립트가 피해자의 쿠키로 API를 호출하고 응답을 읽어 공격자 서버로 몰래 전송합니다. "
            "이번처럼 이름·이메일·전화번호·계좌번호·잔액이 유출되면 맞춤형 피싱과 보이스피싱에 악용되고, "
            "함께 읽힌 API 토큰으로는 피해자 권한으로 API를 직접 호출할 수 있습니다. "
            "같은 방식으로 거래 내역과 CSRF 토큰까지 읽어 내면 송금·비밀번호 변경 같은 요청을 피해자 이름으로 보내는 계정 탈취로 이어집니다."
        ),
    }
