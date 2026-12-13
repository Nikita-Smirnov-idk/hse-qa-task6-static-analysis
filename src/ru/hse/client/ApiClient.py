import re
import shutil

# Ping receives a validated host through an argument list without a shell.
import subprocess  # nosec B404

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url: str):
        self.connection_uri = url

    def _post(
        self, path: str, payload: dict[str, str | int | float]
    ) -> OperationResponse:
        try:
            response = requests.post(
                f"{self.connection_uri}/{path}",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=10,
                verify=True,
            )
            response.raise_for_status()
            return OperationResponse.from_string(response.text)
        except (requests.ConnectionError, requests.Timeout) as error:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(error))
        except Exception as error:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(error))

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "account/withdraw", {"login": login, "session": session, "amount": balance}
        )

    def deposit(self, login: str, session: int, amount: float) -> OperationResponse:
        return self._post(
            "account/deposit", {"login": login, "session": session, "amount": amount}
        )

    def get_balance(self, login: str, session: int) -> OperationResponse:
        return self._post("account/balance", {"login": login, "session": session})

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post("register", {"login": login, "password": password})

    def ping_server(self, host: str) -> subprocess.Popen[bytes]:
        if not re.fullmatch(r"[A-Za-z0-9:][A-Za-z0-9.:-]*", host):
            raise ValueError("Invalid ping host")
        executable = shutil.which("ping")
        if executable is None:
            raise FileNotFoundError("ping executable is not available")
        # B603 is a heuristic here. The executable is resolved, shell is disabled,
        # and host cannot contain options, whitespace, or shell syntax.
        return subprocess.Popen([executable, "-c", "1", host])  # nosec B603

    def ping(self, host: str, retry_count: int) -> bool:
        for _attempt in range(retry_count):
            if self.ping_server(host).wait() == 0:
                return True
        return False

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post("login", {"login": login, "password": password})

    def logout(self, login: str, active_session: int) -> OperationResponse:
        return self._post("account/logout", {"login": login, "session": active_session})
