def evaluated(exhibit_id, document):
    success = exhibit_id == "sample" and bool(document.get("body"))
    reason = "가상 정산 백업의 본문 노출을 확인했습니다." if success else "공개 문서에서 보관함 단서를 찾아보세요."
    return {"success": success, "reason": reason}
