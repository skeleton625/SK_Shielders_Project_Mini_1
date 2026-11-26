"""브라우저의 CORS 검사를 흉내 낸다 (Fetch 표준의 CORS check를 단순화).

서버는 출처와 관계없이 응답을 돌려준다. 그 응답을 자바스크립트가 읽을 수 있는지는
브라우저가 응답 헤더를 보고 결정한다. 이 실습의 요청은 단순 GET 이라 사전 요청(preflight)이 없다.
"""
from lessons.cors.service import API_URL


def _header(response, name):
    for header in response["headers"]:
        if header["name"].lower() == name.lower():
            return header["value"]
    return None


def cors_check(origin, credentials, response):
    acao = _header(response, "Access-Control-Allow-Origin")
    acac = _header(response, "Access-Control-Allow-Credentials")
    include = credentials == "include"
    prefix = f"Access to fetch at '{API_URL}' from origin '{origin}' has been blocked by CORS policy: "

    checks = []
    console_error = None

    present = acao is not None
    checks.append({
        "label": "Access-Control-Allow-Origin 헤더",
        "ok": present,
        "detail": f"응답에 '{acao}' 값이 있습니다." if present else "응답에 이 헤더가 없습니다. 서버가 이 출처를 허용하지 않았습니다.",
    })
    if not present:
        console_error = prefix + "No 'Access-Control-Allow-Origin' header is present on the requested resource."
    else:
        if acao == "*" and include:
            match, detail = False, "쿠키를 함께 보낸 요청에는 와일드카드(*)를 쓸 수 없습니다."
            console_error = prefix + (
                "The value of the 'Access-Control-Allow-Origin' header in the response must not be "
                "the wildcard '*' when the request's credentials mode is 'include'."
            )
        elif acao == origin:
            match, detail = True, f"요청 출처 '{origin}' 와 일치합니다."
        elif acao == "*":
            match, detail = True, "모든 출처(*)를 허용합니다."
        else:
            match, detail = False, f"'{acao}' 는 요청 출처 '{origin}' 와 다릅니다."
            console_error = prefix + f"The 'Access-Control-Allow-Origin' header has a value '{acao}' that is not equal to the supplied origin."
        checks.append({"label": "허용 출처 일치", "ok": match, "detail": detail})

        if include and match:
            allowed = acac == "true"
            checks.append({
                "label": "Access-Control-Allow-Credentials: true",
                "ok": allowed,
                "detail": "쿠키가 담긴 응답을 스크립트가 읽도록 허용합니다." if allowed else "쿠키를 보낸 요청의 응답은 이 헤더가 true 여야 읽을 수 있습니다.",
            })
            if not allowed:
                console_error = prefix + (
                    f"The value of the 'Access-Control-Allow-Credentials' header in the response is '{acac or ''}' "
                    "which must be 'true' when the request's credentials mode is 'include'."
                )

    readable = all(check["ok"] for check in checks)
    return {
        "readable": readable,
        "checks": checks,
        "console_error": console_error,
        "script_result": response["body"] if readable else "TypeError: Failed to fetch",
    }
