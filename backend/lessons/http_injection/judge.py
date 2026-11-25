"""성공 판정: 실제 응답 HTML을 파싱해, 페이지 틀에 없던 HTML 요소가 생겼는지로 판단한다.

입력 문자열에 '<'가 있는지가 아니라, 서버가 돌려준 응답 본문이 브라우저에서 어떤 요소로
해석되는지를 기준으로 한다. 같은 입력이라도 안전한 서버의 응답은 성공으로 판정되지 않는다.
"""
from collections import Counter
from html.parser import HTMLParser

from lessons.http_injection import vulnerable


class _TagCollector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.tags.append(tag)


def element_tags(html):
    parser = _TagCollector()
    parser.feed(html)
    parser.close()
    return parser.tags


# 아무것도 주입되지 않은 정상 페이지의 요소 목록 (비교 기준)
_BASELINE = Counter(element_tags(vulnerable.render_current_url("vuln-lab.local", "/htmli_current_url.php")))


def evaluate(response_packet, request):
    if request is None:
        return {"success": False, "injected_tags": [], "reason": "요청 패킷 형식이 올바르지 않아 서버가 400으로 응답했습니다. 요청 줄과 헤더 형식을 확인해 보세요."}
    if response_packet["status"] != 200:
        return {"success": False, "injected_tags": [], "reason": "대상 페이지가 응답하지 않았습니다. 경로와 메서드를 확인해 보세요."}

    injected = Counter(element_tags(response_packet["body"])) - _BASELINE
    tags = sorted(injected)
    if tags:
        names = ", ".join(f"<{t}>" for t in tags)
        return {
            "success": True,
            "injected_tags": tags,
            "reason": f"응답 HTML에 페이지 틀에 없던 요소({names})가 생겼습니다. 요청 패킷에 넣은 마크업이 글자가 아니라 HTML로 해석되었습니다.",
            "simulated_impact": (
                f"이번에 삽입된 {names} 처럼 공격자가 원하는 HTML을 진짜 도메인의 페이지 안에 그릴 수 있습니다. "
                "\"서비스 점검 중\", \"계정이 정지되었습니다\" 같은 허위 공지로 화면을 위조하거나, "
                "<form>과 <input>으로 가짜 로그인 창을 만들어 사용자가 입력한 아이디·비밀번호를 공격자 서버로 보내게 할 수 있습니다. "
                "닫히지 않은 <img src=\"http://공격자/? 를 넣으면 뒤따르는 페이지 내용(CSRF 토큰 등)이 공격자에게 전송될 수 있고, "
                "스크립트 필터가 허술하다면 세션 탈취 같은 XSS 공격으로 그대로 이어집니다."
            ),
        }

    target = request["target"] + request["host"]
    if "%3c" in target.lower() or "%3e" in target.lower():
        reason = "URL이 그대로 반사되었지만 < > 가 %3C %3E 로 인코딩된 채 출력되어 태그로 해석되지 않았습니다. 브라우저가 보낸 패킷을 직접 고쳐 보세요."
    else:
        reason = "요청 URL이 응답에 반사되었지만, 새로 생긴 HTML 요소는 없습니다."
    return {"success": False, "injected_tags": [], "reason": reason}
