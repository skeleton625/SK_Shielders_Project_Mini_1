"""의도적으로 취약한 업로드 처리 (악성 파일 업로드 실습 전용).

이 파일에는 '취약한 동작'만 둔다. 라우팅, 힌트, 성공 판정은 다른 파일에서 처리한다.
취약점: 확장자·MIME·파일 내용을 검사하지 않고 모든 파일을 받아들이며,
웹 서버처럼 스크립트 확장자(.php, .sh)는 실행한다. 실행은 일회용 격리 컨테이너에서만 일어난다.
"""
from hashlib import sha256
from pathlib import PurePath

EXECUTABLE_EXTENSIONS = (".php", ".sh")


def inspect_upload(filename, content_type, content):
    # [snippet-start]
    # 취약: 파일 이름·형식·내용을 전혀 검사하지 않고 그대로 받아들인다.
    suffix = PurePath(filename).suffix.lower()
    accepted = True
    # 업로드 폴더가 웹 루트 안에 있어, 스크립트 확장자는 요청 시 서버가 실행한다.
    executes = suffix in EXECUTABLE_EXTENSIONS
    # [snippet-end]
    return {
        "accepted": accepted,
        "executes": executes,
        "filename": filename,
        "extension": suffix or "(없음)",
        "content_type": content_type or "application/octet-stream",
        "size": len(content),
        "sha256": sha256(content).hexdigest(),
        "stored": False,
        "source_executed": False,
    }
