from unittest.mock import MagicMock, patch

import pytest

from aideforge.abc.command import BaseCommand
from aideforge.commands import _import_commands, default_commands
from aideforge.results import CommandResult, Success


class TestCommandsInit:
    def test_default_commands_discovery(self):
        # Import should work and discover built-in commands
        assert len(default_commands) >= 3
        command_names = {cmd.name for cmd in default_commands}
        assert "help" in command_names
        assert "agent" in command_names
        assert "exit" in command_names

    def test_import_commands_function_basic(self):
        # Test that the function exists and can be called
        # (Full mocking is complex due to module inspection)
        commands = _import_commands()
        # Should return a list (may be empty in test environment)
        assert isinstance(commands, list)

    def test_imported_commands_are_subclasses(self):
        for cmd in default_commands:
            assert issubclass(cmd, BaseCommand)
            assert cmd is not BaseCommand


if __name__ == "__main__":
    pytest.main([__file__, "-v"])