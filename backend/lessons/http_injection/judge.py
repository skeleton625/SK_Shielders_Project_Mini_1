def evaluate(observation):
    injected_tags = observation.get("injected_tags", [])
    success = bool(injected_tags) and all(
        tag in observation.get("rendered_html", "") for tag in injected_tags
    )
    return {
        "success": success,
        "reason": (
            "입력한 HTML 태그가 응답 본문에 그대로 반영되었습니다."
            if success
            else "아직 입력한 HTML 태그가 없습니다. 일반 값과 결과를 비교해 보세요."
        ),
    }
