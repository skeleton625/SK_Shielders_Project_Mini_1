import base64
import binascii
import io
import json
import logging
import os
import tarfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import docker
from docker.types import Ulimit


HOST = "0.0.0.0"
PORT = 8081
MAX_SCRIPT_BYTES = 1024 * 1024
MAX_BODY_BYTES = 2 * 1024 * 1024
SANDBOX_IMAGE = os.environ.get("SANDBOX_IMAGE", "shielder-lesson-executor:local")
MAX_CONCURRENT_JOBS = 2
JOB_SLOTS = threading.BoundedSemaphore(MAX_CONCURRENT_JOBS)
LOGGER = logging.getLogger("lesson_executor")


def make_script_archive(script, extension):
    filename = "upload.php" if extension == ".php" else "upload.sh"
    archive_buffer = io.BytesIO()
    with tarfile.open(fileobj=archive_buffer, mode="w") as archive:
        entry = tarfile.TarInfo(filename)
        entry.size = len(script)
        # Docker's archive extraction may normalize ownership; keep the script readable
        # by the unprivileged sandbox user regardless of the resulting file owner.
        entry.mode = 0o444
        entry.uid = 65534
        entry.gid = 65534
        archive.addfile(entry, io.BytesIO(script))
    return archive_buffer.getvalue()


def execute_in_sandbox(script, extension):
    client = docker.from_env(timeout=12)
    container = None
    try:
        container = client.containers.create(
            image=SANDBOX_IMAGE,
            command=["sleep", "30"],
            user="65534:65534",
            network_mode="none",
            # The disposable container needs a writable layer for Docker's put_archive API.
            # It has no host mounts, runs as an unprivileged user, and is force-removed per job.
            cap_drop=["ALL"],
            security_opt=["no-new-privileges:true"],
            mem_limit="128m",
            nano_cpus=500_000_000,
            pids_limit=32,
            ulimits=[Ulimit(name="fsize", soft=1_048_576, hard=1_048_576)],
            tmpfs={
                "/tmp": "rw,nosuid,nodev,noexec,size=16m,uid=65534,gid=65534",
            },
            environment={
                "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
                "HOME": "/tmp",
            },
            labels={"purpose": "malicious-file-upload-lesson"},
        )
        container.start()
        archive_copied = container.put_archive("/workspace", make_script_archive(script, extension))
        script_name = "upload.php" if extension == ".php" else "upload.sh"
        script_readable = container.exec_run(
            ["/usr/bin/test", "-r", f"/workspace/{script_name}"],
            demux=True,
            user="65534:65534",
        )
        if not archive_copied or script_readable.exit_code != 0:
            raise RuntimeError("Docker did not place a readable script in the sandbox workspace")
        execution = container.exec_run(
            ["python", "/opt/lab/run_job.py", extension],
            demux=True,
            user="65534:65534",
            workdir="/workspace",
        )
        stdout, stderr = execution.output
        if execution.exit_code != 0:
            error_text = (stderr or stdout or b"").decode("utf-8", errors="replace")[:2000]
            return {
                "complete": False,
                "results": [],
                "error": error_text or "격리 컨테이너에서 스크립트를 실행하지 못했습니다.",
            }

        try:
            result = json.loads((stdout or b"").decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {
                "complete": False,
                "results": [],
                "error": "격리 컨테이너의 실행 결과를 읽지 못했습니다.",
            }
        if result.get("error"):
            return {"complete": False, "results": [], "error": result["error"]}
        return {"complete": True, "results": [result], "error": None}
    finally:
        if container is not None:
            try:
                container.remove(force=True)
            except docker.errors.NotFound:
                pass
        client.close()


class ExecutorHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
            return
        self.send_error(404)

    def do_POST(self):
        if self.path != "/run":
            self.send_error(404)
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"complete": False, "results": [], "error": "잘못된 요청입니다."})
            return
        if content_length <= 0 or content_length > MAX_BODY_BYTES:
            self._send_json(413, {"complete": False, "results": [], "error": "스크립트 요청 크기 제한을 초과했습니다."})
            return

        try:
            payload = json.loads(self.rfile.read(content_length))
            extension = payload.get("extension", "")
            if not isinstance(extension, str):
                raise ValueError("파일 확장자 정보가 올바르지 않습니다.")
            extension = extension.lower()
            script = base64.b64decode(payload.get("script", ""), validate=True)
            if not script or len(script) > MAX_SCRIPT_BYTES:
                raise ValueError("스크립트는 1MB 이하의 비어 있지 않은 파일이어야 합니다.")
        except (json.JSONDecodeError, binascii.Error, TypeError, ValueError) as error:
            self._send_json(400, {"complete": False, "results": [], "error": str(error)})
            return

        if not JOB_SLOTS.acquire(blocking=False):
            self._send_json(429, {"complete": False, "results": [], "error": "실습 실행이 혼잡합니다. 잠시 후 다시 시도해 주세요."})
            return
        try:
            try:
                result = execute_in_sandbox(script, extension)
            except Exception as error:
                LOGGER.exception("Failed to run an uploaded lesson file in the sandbox")
                result = {
                    "complete": False,
                    "results": [],
                    "error": (
                        "격리 실행 실패: "
                        f"{type(error).__name__}. executor 로그에서 상세 원인을 확인해 주세요."
                    ),
                }
            self._send_json(200, result)
        finally:
            JOB_SLOTS.release()

    def _send_json(self, status, body):
        response = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    def log_message(self, format_string, *args):
        return


if __name__ == "__main__":
    ThreadingHTTPServer((HOST, PORT), ExecutorHandler).serve_forever()
