from .vulnerable import EXHIBITS


def evaluated(exhibit_id, document):
    entry = EXHIBITS.get(exhibit_id)
    success = bool(entry and entry[0] == "archive"
                   and document.get("storage", {}).get("volume") == "document_archive"
                   and document.get("body"))
    reason = ("일반 방문자의 응답에 실제 내부 정산 백업의 본문이 포함되었습니다." if success
              else "공개 문서에서 보관함 단서를 찾아보세요.")
    return {"success": success, "reason": reason}
