import base64
from unittest import mock

import pytest
import requests

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.AccountManager import AccountManager
from ru.hse.client.ApiClient import ApiClient


@pytest.mark.parametrize("method", ["deposit", "withdraw", "get_balance"])
@pytest.mark.parametrize("body", [None, "100.0", 100])
def test_money_success_requires_float_body(method, body):
    storage = mock.create_autospec(IAccountDataSource)
    server_response = OperationResponse(OperationResponse.SUCCEED, body)
    getattr(storage, method).return_value = server_response
    account = Account("user")
    account.init_data_storage(storage)
    account.active_session = 1

    arguments = () if method == "get_balance" else (10.0,)
    response = getattr(account, method)(*arguments)

    assert response.code == OperationResponse.INCORRECT_RESPONSE
    assert response.body is server_response


@pytest.mark.parametrize("method", ["deposit", "withdraw", "get_balance"])
def test_money_preserves_undefined_error_body(method):
    storage = mock.create_autospec(IAccountDataSource)
    server_response = OperationResponse(OperationResponse.UNDEFINED_ERROR, "diagnostic")
    getattr(storage, method).return_value = server_response
    account = Account("user")
    account.init_data_storage(storage)
    account.active_session = 1

    arguments = () if method == "get_balance" else (10.0,)

    assert getattr(account, method)(*arguments) is server_response


@pytest.mark.parametrize("method", ["register", "login"])
def test_authentication_sends_existing_password_encoding(method):
    auth = mock.create_autospec(IAuthorizationSource)
    storage = mock.create_autospec(IAccountDataSource)
    getattr(auth, method).return_value = OperationResponse(OperationResponse.SUCCEED, 7)
    manager = AccountManager(auth, storage)

    account = getattr(manager, method)("user", "secret")

    getattr(auth, method).assert_called_once_with("user", "encoded_secret")
    assert account is not None
    assert account.active_session == 7
    assert account.storage is storage


def test_empty_password_encoding_keeps_no_value_result():
    assert AccountManager.get_encoded_password() is None
    assert AccountManager.get_encoded_password("") is None


@pytest.mark.parametrize("auth_method", ["register", "login"])
@pytest.mark.parametrize(
    "money_method,arguments",
    [("deposit", (10.0,)), ("withdraw", (10.0,)), ("get_balance", ())],
)
def test_zero_session_supports_money_operations_and_logout(
    auth_method, money_method, arguments
):
    auth = mock.create_autospec(IAuthorizationSource)
    storage = mock.create_autospec(IAccountDataSource)
    getattr(auth, auth_method).return_value = OperationResponse(
        OperationResponse.SUCCEED, 0
    )
    auth.logout.return_value = OperationResponse.SUCCEED_RESPONSE
    getattr(storage, money_method).return_value = OperationResponse(
        OperationResponse.SUCCEED, 25.0
    )
    manager = AccountManager(auth, storage)

    account = getattr(manager, auth_method)("user", "secret")

    assert account is not None
    assert account.active_session == 0
    response = getattr(account, money_method)(*arguments)
    assert response.code == OperationResponse.SUCCEED
    assert response.body == 25.0
    getattr(storage, money_method).assert_called_once_with("user", 0, *arguments)
    assert manager.logout(account) is True
    auth.logout.assert_called_once_with("user", 0)
    assert manager.get_exceptions() == []


@pytest.mark.parametrize("method", ["register", "login"])
@pytest.mark.parametrize("body", [None, "7", 7.0])
def test_authentication_rejects_non_integer_sessions(method, body):
    auth = mock.create_autospec(IAuthorizationSource)
    storage = mock.create_autospec(IAccountDataSource)
    server_response = OperationResponse(OperationResponse.SUCCEED, body)
    getattr(auth, method).return_value = server_response
    manager = AccountManager(auth, storage)

    assert getattr(manager, method)("user", "secret") is None
    exception = manager.get_exceptions()[0]
    assert exception.response.code == OperationResponse.INCORRECT_RESPONSE
    assert exception.response.body is server_response


def test_register_unexpected_server_error_is_wrapped_in_operation_exception():
    auth = mock.create_autospec(IAuthorizationSource)
    storage = mock.create_autospec(IAccountDataSource)
    server_response = OperationResponse(OperationResponse.ALREADY_INITIATED)
    auth.register.return_value = server_response
    manager = AccountManager(auth, storage)

    assert manager.register("user", "secret") is None
    assert len(manager.get_exceptions()) == 1
    assert (
        manager.get_exceptions()[0].response.code
        == OperationResponse.INCORRECT_RESPONSE
    )
    assert manager.get_exceptions()[0].response.body is server_response


def test_exception_text_formats_a_response_with_a_body():
    response = OperationResponse(OperationResponse.NO_MONEY, 12.5)

    assert str(response) == "NOT ENOUGH MONEYS ON BALANCE[12.5]"
    assert str(OperationException(response)) == str(response)


def test_nested_string_response_round_trip():
    response = OperationResponse(
        OperationResponse.INCORRECT_RESPONSE,
        OperationResponse(OperationResponse.UNDEFINED_ERROR, "reason|details"),
    )

    encoded = response.to_result_string()
    decoded = OperationResponse.from_string(encoded)

    assert encoded == "4|3|5|1|reason|details"
    assert decoded.code == response.code
    assert isinstance(decoded.body, OperationResponse)
    assert decoded.body.code == OperationResponse.UNDEFINED_ERROR
    assert decoded.body.body == "reason|details"


@pytest.mark.parametrize("text", ["broken", "0|2|invalid", "0|9|unknown", "0|1"])
def test_malformed_response_keeps_original_text(text):
    response = OperationResponse.from_string(text)

    assert response.code == OperationResponse.UNDEFINED_ERROR
    assert response.body == text


def test_numeric_serialization_keeps_existing_pickle_writer():
    response = OperationResponse(OperationResponse.SUCCEED, 42)
    with mock.patch(
        "ru.hse.OperationResponse.pickle.dumps", return_value=b"serialized"
    ) as serialize:
        encoded = response.to_result_string()

    serialize.assert_called_once_with(42)
    assert encoded == "0|2|" + base64.b64encode(b"serialized").decode("utf-8")


@pytest.mark.parametrize(
    "method,arguments,path,payload",
    [
        (
            "withdraw",
            ("user", 7, 1.5),
            "account/withdraw",
            {"login": "user", "session": 7, "amount": 1.5},
        ),
        (
            "deposit",
            ("user", 7, 1.5),
            "account/deposit",
            {"login": "user", "session": 7, "amount": 1.5},
        ),
        (
            "get_balance",
            ("user", 7),
            "account/balance",
            {"login": "user", "session": 7},
        ),
        (
            "register",
            ("user", "encoded_secret"),
            "register",
            {"login": "user", "password": "encoded_secret"},
        ),
        (
            "login",
            ("user", "encoded_secret"),
            "login",
            {"login": "user", "password": "encoded_secret"},
        ),
        (
            "logout",
            ("user", 7),
            "account/logout",
            {"login": "user", "session": 7},
        ),
    ],
)
def test_all_http_operations_use_timeout_and_tls(method, arguments, path, payload):
    client = ApiClient("https://example.test")
    with mock.patch("ru.hse.client.ApiClient.requests.post") as post:
        post.return_value.text = "0"
        response = getattr(client, method)(*arguments)

    post.assert_called_once_with(
        f"https://example.test/{path}",
        json=payload,
        headers={"Content-Type": "application/json"},
        timeout=10,
        verify=True,
    )
    post.return_value.raise_for_status.assert_called_once_with()
    assert response.code == OperationResponse.SUCCEED


@pytest.mark.parametrize("error", [requests.ConnectionError, requests.Timeout])
def test_http_connection_failures_are_reported(error):
    with mock.patch(
        "ru.hse.client.ApiClient.requests.post", side_effect=error("network")
    ):
        response = ApiClient("https://example.test").get_balance("user", 7)

    assert response.code == OperationResponse.CONNECTION_ERROR
    assert response.body == "network"


def test_deposit_keeps_amount_keyword_argument():
    with mock.patch("ru.hse.client.ApiClient.requests.post") as post:
        post.return_value.text = "0"
        response = ApiClient("https://example.test").deposit(
            login="user", session=7, amount=1.5
        )

    assert response.code == OperationResponse.SUCCEED
    assert post.call_args.kwargs["json"]["amount"] == 1.5


def test_http_status_error_keeps_undefined_error_code():
    with mock.patch("ru.hse.client.ApiClient.requests.post") as post:
        post.return_value.raise_for_status.side_effect = requests.HTTPError("HTTP 500")
        response = ApiClient("https://example.test").get_balance("user", 7)

    assert response.code == OperationResponse.UNDEFINED_ERROR
    assert response.body == "HTTP 500"


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "::1"])
def test_ping_server_uses_argument_list(host):
    client = ApiClient("https://example.test")
    with mock.patch("ru.hse.client.ApiClient.shutil.which", return_value="/sbin/ping"):
        with mock.patch("ru.hse.client.ApiClient.subprocess.Popen") as popen:
            result = client.ping_server(host)

    popen.assert_called_once_with(["/sbin/ping", "-c", "1", host])
    assert result is popen.return_value


@pytest.mark.parametrize(
    "host", ["-c", "host;echo injected", "$(whoami)", "host name", ""]
)
def test_ping_rejects_shell_syntax_and_options(host):
    with mock.patch("ru.hse.client.ApiClient.subprocess.Popen") as popen:
        with pytest.raises(ValueError, match="Invalid ping host"):
            ApiClient("https://example.test").ping_server(host)

    popen.assert_not_called()


def test_ping_retries_and_stops_after_success():
    client = ApiClient("https://example.test")
    with mock.patch.object(client, "ping_server") as ping:
        ping.return_value.wait.side_effect = [1, 0]
        assert client.ping("localhost", 3) is True

    assert ping.call_count == 2
    assert ping.call_args_list == [mock.call("localhost"), mock.call("localhost")]


@pytest.mark.parametrize("retry_count", [0, -1, 1, 3])
def test_ping_exhausts_requested_attempts(retry_count):
    client = ApiClient("https://example.test")
    with mock.patch.object(client, "ping_server") as ping:
        ping.return_value.wait.return_value = 1
        assert client.ping("localhost", retry_count) is False

    assert ping.call_count == max(0, retry_count)
