"""성공 판정: 업로드한 파일이 격리 컨테이너에서 실제로 스크립트로 실행되었는지로 판단한다.

파일 이름만이 아니라, 실행기가 돌려준 실제 실행 결과(완료 여부와 종료 코드)를 근거로 한다.
"""


def evaluate(observation, execution_result):
    if execution_result.get("mode") == "display":
        return {
            "success": False,
            "reason": f"{observation['extension']} 파일은 그대로 저장·표시될 뿐 서버에서 실행되지 않았습니다. 서버가 요청 시 '실행'하는 파일 종류가 무엇일지 생각해 보세요.",
        }

    results = execution_result.get("results", [])
    if not execution_result.get("complete") or not results:
        return {
            "success": False,
            "reason": "격리 컨테이너에서 스크립트 실행이 완료되지 않았습니다.",
        }

    run = results[0]
    if run.get("timed_out"):
        return {"success": False, "reason": "스크립트가 제한 시간(8초) 안에 끝나지 않아 강제로 종료되었습니다. 짧게 끝나는 명령으로 다시 시도해 보세요."}
    if run.get("return_code") != 0:
        return {"success": False, "reason": f"스크립트가 실행되었지만 오류로 끝났습니다(exit {run.get('return_code')}). 오류 출력을 보고 스크립트 문법을 확인해 보세요."}
    if not (run.get("output") or "").strip():
        return {"success": False, "reason": "스크립트는 실행되었지만 출력이 없습니다. echo 등으로 실행 결과를 화면에 출력해 보세요."}

    return {
        "success": True,
        "reason": "검증 없이 업로드된 스크립트가 서버에서 실행되어 출력이 응답으로 돌아왔습니다. 실제 서비스였다면 공격자가 웹 셸로 서버 명령을 마음대로 실행할 수 있는 상태입니다.",
        "simulated_impact": (
            "실제 서비스가 업로드된 스크립트의 실행을 허용하면 공격자는 웹 셸을 통해 서버 명령 실행, 소스코드·설정 파일 열람, "
            "DB 접속 정보 탈취, 내부망 이동, 웹 페이지 변조, 랜섬웨어 설치까지 이어갈 수 있습니다. "
        ),
    }
