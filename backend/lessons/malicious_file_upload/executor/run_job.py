import json
import os
import signal
import subprocess
import sys


MAX_RUNTIME_SECONDS = 8
MAX_OUTPUT_BYTES = 24 * 1024


def read_output(path):
    try:
        with open(path, "rb") as output_file:
            value = output_file.read(MAX_OUTPUT_BYTES + 1)
    except OSError:
        return ""

    text = value[:MAX_OUTPUT_BYTES].decode("utf-8", errors="replace")
    if len(value) > MAX_OUTPUT_BYTES:
        text += "\n[출력이 24KB에서 잘렸습니다.]"
    return text


def main():
    extension = sys.argv[1]
    if extension == ".php":
        command = ["/usr/bin/php", "/workspace/upload.php"]
        display_command = "php upload.php"
    else:
        command = ["/bin/bash", "/workspace/upload.sh"]
        display_command = "bash upload.sh (확장자와 무관하게 Bash로 처리)"

    stdout_path = "/tmp/lab.stdout"
    stderr_path = "/tmp/lab.stderr"
    timed_out = False
    try:
        with open(stdout_path, "wb") as stdout_file, open(stderr_path, "wb") as stderr_file:
            process = subprocess.Popen(
                command,
                cwd="/workspace",
                env={"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", "HOME": "/tmp"},
                stdin=subprocess.DEVNULL,
                stdout=stdout_file,
                stderr=stderr_file,
                start_new_session=True,
            )
            try:
                return_code = process.wait(timeout=MAX_RUNTIME_SECONDS)
            except subprocess.TimeoutExpired:
                timed_out = True
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    return_code = process.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.wait()
                return_code = 124
    except OSError as error:
        print(json.dumps({"error": f"격리 실행 중 오류가 발생했습니다: {error}"}, ensure_ascii=False))
        return 1

    result = {
        "command": display_command,
        "return_code": return_code,
        "output": read_output(stdout_path),
        "error_output": read_output(stderr_path),
        "timed_out": timed_out,
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
