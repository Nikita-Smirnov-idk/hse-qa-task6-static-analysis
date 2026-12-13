from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


class Account:
    def __init__(self, login: str):
        self.storage: IAccountDataSource | None = None
        self.login = login
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> int | None:
        return self.active_session

    def withdraw(self, amount: float) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = self.storage.withdraw(self.login, self.active_session, amount)
        return self._validate_money_response(
            response,
            (
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.INCORRECT_SESSION,
                OperationResponse.NOT_LOGGED,
                OperationResponse.NO_MONEY,
                OperationResponse.SUCCEED,
            ),
        )

    def deposit(self, amount: float) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = self.storage.deposit(self.login, self.active_session, amount)
        return self._validate_money_response(
            response,
            (
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.NOT_LOGGED,
                OperationResponse.SUCCEED,
            ),
        )

    def get_balance(self) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = self.storage.get_balance(self.login, self.active_session)
        return self._validate_money_response(
            response,
            (
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.NOT_LOGGED,
                OperationResponse.INCORRECT_SESSION,
                OperationResponse.SUCCEED,
            ),
        )

    @staticmethod
    def _validate_money_response(
        response: OperationResponse, accepted_codes: tuple[int, ...]
    ) -> OperationResponse:
        if response.code == OperationResponse.UNDEFINED_ERROR:
            return response
        if response.code not in accepted_codes:
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        if response.code in (OperationResponse.SUCCEED, OperationResponse.NO_MONEY):
            if isinstance(response.body, float):
                return OperationResponse(response.code, response.body)
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        return OperationResponse(response.code)

    def init_data_storage(self, accounts_data: IAccountDataSource | None) -> None:
        self.storage = accounts_data
