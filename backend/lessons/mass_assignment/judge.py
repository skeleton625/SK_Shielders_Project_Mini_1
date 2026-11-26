"""서버가 실제로 저장한 계정과 관리자 페이지 접근 결과로 판정합니다."""


def evaluate(outcome):
    if outcome["admin_page"]["access"] == "allowed":
        fields = ", ".join(outcome["stored_privileged"]) or "권한 필드"
        return {
            "success": True,
            "reason": f"가입 요청에 넣은 {fields} 값이 그대로 저장되어, 일반 회원가입으로 만든 계정이 관리자 페이지에 접근했어요.",
        }
    return {
        "success": False,
        "reason": "계정은 만들어졌지만 일반 사용자 권한이라 관리자 페이지에는 접근할 수 없어요. 가입 폼에 없는 필드를 요청에 더해 보면 서버가 어떻게 처리하는지 확인할 수 있어요.",
    }
