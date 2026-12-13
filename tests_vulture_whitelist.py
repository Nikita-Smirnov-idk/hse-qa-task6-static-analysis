from unittest.mock import Mock

from tests.ru.hse.client.TestServerClientSystem import TestServerClientSystem

# Pytest discovers the autouse fixture through its decorator.
TestServerClientSystem.server_for_tests

# Mock reads these attributes dynamically when configured methods are called.
mock = Mock()
mock.return_value
mock.side_effect
