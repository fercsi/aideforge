import pytest

from aideforge.exceptions import DuplicateKeyError


class TestDuplicateKeyError:
    def test_inheritance(self):
        assert issubclass(DuplicateKeyError, ValueError)

    def test_creation(self):
        exc = DuplicateKeyError("Key 'test' already exists")
        assert str(exc) == "Key 'test' already exists"

    def test_catch_as_value_error(self):
        try:
            raise DuplicateKeyError("duplicate")
        except ValueError:
            pass  # Should be caught as ValueError
        except Exception:
            pytest.fail("DuplicateKeyError not caught as ValueError")

    def test_creation_no_args(self):
        exc = DuplicateKeyError()
        assert str(exc) == ""
