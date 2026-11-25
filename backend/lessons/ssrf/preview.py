"""가져온 응답에서 링크 카드(제목·설명)를 만든다. 취약/안전 구현이 함께 쓴다."""
import json
from html.parser import HTMLParser


class _CardParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.description = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "meta" and (attrs.get("name") or "").lower() == "description":
            self.description = attrs.get("content") or ""

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def build_preview(response):
    """HTML이면 <title>과 description을, 그 밖의 응답이면 본문 앞부분을 카드로 쓴다."""
    host = response["trace"]["host"]
    if response["content_type"] == "text/html":
        parser = _CardParser()
        parser.feed(response["body"])
        title, description = parser.title.strip(), parser.description.strip()
    elif response["content_type"] == "application/json":
        title = f"{host} · JSON 응답"
        try:
            data = json.loads(response["body"])
            description = ", ".join(f"{k}: {v}" for k, v in data.items()) if isinstance(data, dict) else ""
        except ValueError:
            description = ""
    else:
        lines = [line for line in response["body"].splitlines() if line.strip()]
        title = lines[0].strip() if lines else ""
        description = " ".join(line.strip() for line in lines[1:4])
    return {"site": host, "title": title[:120] or host, "description": description[:200]}
