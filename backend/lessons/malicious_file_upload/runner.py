import base64
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


EXECUTOR_URL = os.environ.get(
    "MALICIOUS_UPLOAD_EXECUTOR_URL",
    "http://executor:8081/run",
)


def execute_uploaded_script(content, extension):
    payload = json.dumps(
        {
            "extension": extension.lower(),
            "script": base64.b64encode(content).decode("ascii"),
        }
    ).encode("utf-8")
    request = Request(
        EXECUTOR_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        try:
            return json.loads(error.read().decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {
                "complete": False,
                "results": [],
                "error": "격리 실행기가 업로드 스크립트를 처리하지 못했습니다.",
            }
    except (URLError, TimeoutError, json.JSONDecodeError):
        return {
            "complete": False,
            "results": [],
            "error": "격리 실행기에 연결할 수 없습니다.",
        }
