"""Public entry points used by callers and the test suite outside src."""

from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client

# Client is the package entry point. Its manager getter is used by tests.
Client
Client.get_account_manager

# Ping implements IAuthorizationSource and is callable by external clients.
ApiClient.ping

# Keep the response constants that belong to the existing public API.
OperationResponse.ACCOUNT_MANAGER_RESPONSE
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE
OperationResponse.UNDEFINED_ERROR_RESPONSE
OperationResponse.INCORRECT_SESSION_RESPONSE
OperationResponse.SUCCEED_RESPONSE
OperationResponse.NO_MONEY_RESPONSE
OperationResponse.ENCODING_ERROR_RESPONSE
OperationResponse.ALREADY_INITIATED_RESPONSE
OperationResponse.NULL_ARGUMENT_EXCEPTION
