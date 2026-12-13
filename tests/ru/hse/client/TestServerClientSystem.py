import os
import shutil
import socket
import time
from pathlib import Path
from random import randint
from subprocess import PIPE, STDOUT, Popen
from tempfile import TemporaryDirectory

import pytest

from ru.hse.client.Client import Client


def _wait_server(process, log_path: Path, port: int, timeout_s: float = 12.0):
    marker = f"Server is running on http://localhost:{port}"
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        log = log_path.read_text(encoding="utf-8", errors="replace")
        if process.poll() is not None:
            raise RuntimeError(f"Java server exited before readiness:\n{log}")
        if marker in log:
            return
        time.sleep(0.05)
    raise RuntimeError(f"Java server was not ready after {timeout_s}s:\n{log}")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self):
        original_url = os.getenv("SERVER_URL")
        if original_url:
            yield "external-server"
            return
        executable = shutil.which("java")
        if executable is None:
            raise RuntimeError("Java must be installed and available in PATH")
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
        project_root = Path(__file__).resolve().parents[4]
        server_dir = project_root / "server"
        jar_path = server_dir / "HomeTask04Java.jar"
        server_url = f"http://127.0.0.1:{port}"
        with TemporaryDirectory(prefix="task6-java-") as temporary:
            log_path = Path(temporary) / "server.log"
            with log_path.open("w", encoding="utf-8") as output:
                process = Popen(
                    [executable, "-jar", str(jar_path), str(port)],
                    cwd=temporary,
                    stdin=PIPE,
                    stdout=output,
                    stderr=STDOUT,
                    text=True,
                )
                os.environ["SERVER_URL"] = server_url
                try:
                    _wait_server(process, log_path, port)
                    yield "local-server"
                finally:
                    if original_url is None:
                        os.environ.pop("SERVER_URL", None)
                    else:
                        os.environ["SERVER_URL"] = original_url
                    try:
                        if process.stdin:
                            process.stdin.write("stop\n")
                            process.stdin.flush()
                    except Exception:
                        pass
                    try:
                        process.wait(timeout=5)
                    except Exception:
                        try:
                            process.terminate()
                            process.wait(timeout=3)
                        except Exception:
                            try:
                                process.kill()
                            except Exception:
                                pass

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"), None)

    def test_client_register_success(self):
        # arrange
        rand_value = randint(0, 2000)
        login = f"loginRegisterCorrect_{rand_value}"

        # act
        account = self.client.register(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)

    def test_client_login_success(self):
        # arrange
        rand_value = randint(0, 2000)
        login = f"loginCorrectForRelogin_{rand_value}"
        account = self.client.register(login, "somePassword")
        self.client.logout(account)

        # act
        account = self.client.login(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)
