from hashlib import sha256
from pathlib import PurePath


def inspect_upload(filename, content_type, content):
    """Record the intentionally vulnerable upload decision before isolated execution."""
    suffix = PurePath(filename).suffix.lower()
    return {
        "accepted": True,
        "filename": filename,
        "extension": suffix or "(없음)",
        "content_type": content_type or "application/octet-stream",
        "size": len(content),
        "sha256": sha256(content).hexdigest(),
        "risk_detected": True,
        "stored": False,
        "source_executed": False,
        "storage_note": "교육용 실습: API 서버에 파일을 저장하지 않습니다.",
    }
