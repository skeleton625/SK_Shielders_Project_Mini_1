ALLOWED_TYPES = {
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
    ".gif": ("image/gif", b"GIF8"),
    ".webp": ("image/webp", b"RIFF"),
}


def validate_upload(filename, content_type, content):
    """Example defense: allowlisted image type, declared MIME, and file signature."""
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    extension = f".{suffix}"
    allowed = ALLOWED_TYPES.get(extension)
    if not allowed:
        return {"accepted": False, "reason": "허용되지 않은 파일 확장자입니다."}

    expected_type, signature = allowed
    if content_type != expected_type or not content.startswith(signature):
        return {"accepted": False, "reason": "파일 형식과 내용이 일치하지 않습니다."}

    return {"accepted": True, "reason": "허용된 이미지 형식과 파일 서명을 확인했습니다."}
