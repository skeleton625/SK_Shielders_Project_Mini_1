"""서버가 실제로 만든 응답 HTML을 근거로 성공 여부를 판정한다.

경고창은 브라우저에서 뜨기 때문에 서버는 직접 볼 수 없다. 대신 응답 HTML을 HTML 파서로
읽어서, 브라우저가 코드로 실행할 수 있는 형태(<script> 태그, on* 이벤트 속성,
javascript: 주소)가 변형 없이 남아 있는지 확인한다. 입력 문자열이 아니라 출력을 검사한다.
"""
import re
from html.parser import HTMLParser

EVENT_ATTR = re.compile(r"on[a-z]+\Z")
URL_ATTRS = {"href", "src", "action", "formaction", "data", "xlink:href"}
_IGNORED_IN_URL = re.compile(r"[\s\x00-\x1f]")


class _MarkupInspector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.executable = []  # 실행 가능한 코드로 해석된 요소
        self.injected_tags = []  # 결과 메시지(p.summary) 안에서 HTML로 해석된 태그
        self._in_summary = False

    def handle_starttag(self, tag, attrs):
        if self._in_summary:
            self.injected_tags.append(tag)
        if tag == "p" and ("class", "summary") in attrs:
            self._in_summary = True
        if tag == "script":
            self.executable.append("<script> 태그")
        for name, value in attrs:
            if EVENT_ATTR.match(name or ""):
                self.executable.append(f"<{tag}> 태그의 {name} 이벤트 속성")
            elif name in URL_ATTRS and value and _IGNORED_IN_URL.sub("", value).lower().startswith("javascript:"):
                self.executable.append(f"<{tag}> 태그의 javascript: 주소")

    def handle_endtag(self, tag):
        if tag == "p":
            self._in_summary = False


def evaluate(html, query=""):
    if html is None:
        return {"success": False, "reason": "검색 요청이 처리되지 않았습니다. 요청 형식을 확인해 보세요."}

    inspector = _MarkupInspector()
    inspector.feed(html)
    inspector.close()

    if inspector.executable:
        found = inspector.executable[0]
        return {
            "success": True,
            "reason": (
                f"응답 HTML에 입력한 {found}이(가) 변형 없이 포함되었습니다. "
                "브라우저는 이 문자열을 글자가 아닌 코드로 해석해 실행합니다."
            ),
            "findings": inspector.executable,
        }
    if inspector.injected_tags:
        tags = ", ".join(f"<{tag}>" for tag in dict.fromkeys(inspector.injected_tags))
        return {
            "success": False,
            "reason": (
                f"입력한 {tags} 태그가 글자가 아닌 HTML로 해석되었습니다. 방향은 맞지만 실행되는 코드는 아닙니다. "
                "브라우저가 스크립트를 실행하게 만드는 태그나 속성을 생각해 보세요."
            ),
        }
    if "<" in query:
        return {
            "success": False,
            "reason": "입력한 꺾쇠(<)가 &lt; 로 이스케이프되어 HTML이 아닌 글자로 출력되었습니다.",
        }
    return {
        "success": False,
        "reason": "검색어가 결과 메시지에 그대로 출력되었습니다. 응답 HTML에서 검색어가 들어간 자리를 확인해 보세요.",
    }
