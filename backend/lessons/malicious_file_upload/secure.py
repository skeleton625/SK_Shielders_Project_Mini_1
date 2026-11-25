"""같은 기능의 안전한 구현: 허용 목록 + MIME + 파일 서명을 함께 확인하고, 실행되지 않는 곳에 저장한다."""
import secrets
from pathlib import PurePath

ALLOWED_TYPES = {
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
    ".gif": ("image/gif", b"GIF8"),
    ".webp": ("image/webp", b"RIFF"),
}
MAX_BYTES = 1024 * 1024


def validate_upload(filename, content_type, content):
    # [snippet-start]
    # 안전: 허용 목록의 확장자인지, 선언된 MIME과 실제 파일 서명(매직 바이트)이 맞는지 모두 확인한다.
    extension = PurePath(filename).suffix.lower()
    allowed = ALLOWED_TYPES.get(extension)
    checks = {
        "extension": allowed is not None,
        "content_type": bool(allowed) and content_type == allowed[0],
        "signature": bool(allowed) and content.startswith(allowed[1]),
        "size": len(content) <= MAX_BYTES,
    }
    accepted = all(checks.values())
    # 통과한 파일도 원래 이름을 버리고 무작위 이름으로, 웹 루트 밖·실행 권한 없는 저장소에 둔다.
    stored_name = f"{secrets.token_hex(16)}{extension}" if accepted else None
    # [snippet-end]
    return {
        "accepted": accepted,
        "checks": checks,
        "extension": extension or "(없음)",
        "expected_content_type": allowed[0] if allowed else None,
        "stored_name": stored_name,
        "reason": _reason(checks, accepted),
    }


def _reason(checks, accepted):
    if accepted:
        return "허용된 이미지 확장자이고, 선언된 형식과 실제 파일 서명이 일치해 업로드를 허용했습니다. 파일은 무작위 이름으로 실행 권한이 없는 저장소에 보관되며 실행되지 않습니다."
    if not checks["extension"]:
        return "허용 목록(png, jpg, jpeg, gif, webp)에 없는 확장자라 업로드를 거부했습니다. 스크립트 파일은 서버에 저장되지도, 실행되지도 않습니다."
    if not checks["content_type"]:
        return "확장자는 허용되지만 요청의 Content-Type이 확장자와 맞지 않아 업로드를 거부했습니다."
    if not checks["signature"]:
        return "확장자는 이미지지만 파일 내용의 시작 바이트(파일 서명)가 이미지가 아니라 업로드를 거부했습니다. 확장자만 바꾼 스크립트를 걸러냅니다."
    return "파일 크기 제한을 넘어 업로드를 거부했습니다."
