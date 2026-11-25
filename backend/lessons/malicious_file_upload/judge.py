def evaluate(observation, execution_result):
    results = execution_result.get("results", [])
    success = (
        observation.get("accepted")
        and observation.get("risk_detected")
        and observation.get("source_executed")
        and execution_result.get("complete")
        and bool(results)
        and all(result.get("return_code") == 0 for result in results)
    )
    return {
        "success": bool(success),
        "reason": (
            "이 확장자는 실행하지 않고 파일 내용을 표시했습니다."
            if execution_result.get("mode") == "display"
            else
            "검증되지 않은 스크립트 파일이 허용되었고, 일회용 격리 컨테이너에서 실행되었습니다."
            if success
            else "격리 컨테이너에서 스크립트 실행이 완료되지 않았습니다. 예시 파일로 확인해 보세요."
        ),
        "simulated_impact": (
            "실제 서비스가 업로드된 스크립트의 실행을 허용하면 공격자가 서버에서 명령을 실행할 수 있습니다. "
            "이 실습은 파일을 프로젝트·데이터베이스·네트워크에서 분리된 일회용 컨테이너에서 실행하고 "
            "실행이 끝나면 컨테이너를 제거합니다."
            if success
            else "격리 스크립트 실행이 완료되지 않아 공격 성공으로 판정하지 않았습니다."
        ),
    }
