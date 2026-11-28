from argparse import Namespace
from unittest.mock import MagicMock

import pytest

from aideforge.abc.command import BaseCommand
from aideforge.commands.agent import AgentCommand
from aideforge.commands.exit import ExitCommand
from aideforge.commands.help import HelpCommand
from aideforge.results import (
    CommandOutput,
    CommandResult,
    ExitAssistant,
    InvalidArgument,
    Success,
)


class TestHelpCommand:
    def setup_method(self):
        self.mock_assistant = MagicMock()
        self.mock_assistant.commands = {}

    def test_help_command_attributes(self):
        assert HelpCommand.name == "help"
        assert HelpCommand.aliases == ["h"]
        assert "help" in HelpCommand.description.lower()

    def test_setup_adds_arguments(self):
        cmd = HelpCommand(self.mock_assistant)
        parser = cmd.parser
        
        # Check that command_name and subcommand_name arguments exist
        args = parser.parse_args([])
        assert hasattr(args, 'command_name')
        assert hasattr(args, 'subcommand_name')

    def test_execute_no_args_prints_general_help(self):
        cmd = HelpCommand(self.mock_assistant)
        
        # Add some mock commands
        mock_cmd1 = MagicMock()
        mock_cmd1.name = "cmd1"
        mock_cmd1.aliases = ["c1"]
        mock_cmd1.description = "Command 1"
        
        mock_cmd2 = MagicMock()
        mock_cmd2.name = "cmd2"
        mock_cmd2.aliases = []
        mock_cmd2.description = "Command 2"
        
        cmd._assistant.commands = {"cmd1": mock_cmd1, "cmd2": mock_cmd2}
        
        result = cmd.execute(Namespace(command_name=None, subcommand_name=None))
        
        assert isinstance(result, CommandOutput)
        assert "cmd1" in result.content
        assert "cmd2" in result.content

    def test_execute_with_known_command(self):
        cmd = HelpCommand(self.mock_assistant)
        
        mock_parser = MagicMock()
        mock_parser.format_help.return_value = "Help for cmd1"
        mock_parser.subparsers = {}
        
        mock_cmd = MagicMock()
        mock_cmd.name = "cmd1"
        mock_cmd.aliases = []
        mock_cmd.description = "Command 1"
        mock_cmd.parser = mock_parser
        mock_cmd.subparsers = {}
        
        cmd._assistant.commands = {"cmd1": mock_cmd}
        
        result = cmd.execute(Namespace(command_name="cmd1", subcommand_name=None))
        
        assert isinstance(result, CommandOutput)
        assert result.content == "Help for cmd1"

    def test_execute_with_unknown_command(self):
        cmd = HelpCommand(self.mock_assistant)
        cmd._assistant.commands = {}
        
        result = cmd.execute(Namespace(command_name="unknown", subcommand_name=None))
        
        assert isinstance(result, InvalidArgument)
        assert "Unknown command" in result.error_message

    def test_execute_with_subcommand(self):
        cmd = HelpCommand(self.mock_assistant)
        
        mock_subparser = MagicMock()
        mock_subparser.format_help.return_value = "Subcommand help"
        
        mock_parser = MagicMock()
        mock_parser.subparsers = {"sub1": mock_subparser}
        
        mock_cmd = MagicMock()
        mock_cmd.name = "cmd1"
        mock_cmd.parser = mock_parser
        mock_cmd.subparsers = {"sub1": mock_subparser}
        
        cmd._assistant.commands = {"cmd1": mock_cmd}
        
        result = cmd.execute(Namespace(command_name="cmd1", subcommand_name="sub1"))
        
        assert isinstance(result, CommandOutput)
        assert result.content == "Subcommand help"

    def test_execute_with_invalid_subcommand(self):
        cmd = HelpCommand(self.mock_assistant)
        
        mock_parser = MagicMock()
        mock_parser.subparsers = {}
        
        mock_cmd = MagicMock()
        mock_cmd.name = "cmd1"
        mock_cmd.parser = mock_parser
        mock_cmd.subparsers = {}
        
        cmd._assistant.commands = {"cmd1": mock_cmd}
        
        result = cmd.execute(Namespace(command_name="cmd1", subcommand_name="invalid"))
        
        assert isinstance(result, InvalidArgument)
        assert "does not have" in result.error_message


class TestAgentCommand:
    def setup_method(self):
        self.mock_assistant = MagicMock()
        self.mock_assistant.agent_blueprints = {"agent1": MagicMock(), "agent2": MagicMock()}
        self.mock_assistant.current_agent_name = "agent1"

    def test_agent_command_attributes(self):
        assert AgentCommand.name == "agent"
        assert "agent" in AgentCommand.description.lower()

    def test_setup_adds_subcommands(self):
        cmd = AgentCommand(self.mock_assistant)
        assert "list" in cmd.subparsers
        assert "use" in cmd.subparsers
        assert "swap" in cmd.subparsers

    def test_list_subcommand(self):
        cmd = AgentCommand(self.mock_assistant)
        
        result = cmd.list(Namespace())
        
        assert isinstance(result, CommandOutput)
        assert "agent1" in result.content
        assert "agent2" in result.content
        assert "✓ agent1" in result.content  # current agent marked

    def test_use_subcommand_valid(self):
        cmd = AgentCommand(self.mock_assistant)
        cmd._last_agent_name = None
        
        result = cmd.use(Namespace(agent_name="agent2"))
        
        assert isinstance(result, Success)
        assert cmd._assistant.current_agent_name == "agent2"
        assert cmd._last_agent_name == "agent1"

    def test_use_subcommand_invalid(self):
        cmd = AgentCommand(self.mock_assistant)
        
        result = cmd.use(Namespace(agent_name="nonexistent"))
        
        assert isinstance(result, InvalidArgument)
        assert "Unknown agent" in result.error_message

    def test_swap_subcommand_with_last(self):
        cmd = AgentCommand(self.mock_assistant)
        cmd._last_agent_name = "agent2"
        cmd._assistant.current_agent_name = "agent1"
        
        result = cmd.swap(Namespace())
        
        assert isinstance(result, Success)
        assert cmd._assistant.current_agent_name == "agent2"
        assert cmd._last_agent_name == "agent1"

    def test_swap_subcommand_no_last(self):
        cmd = AgentCommand(self.mock_assistant)
        cmd._last_agent_name = None
        cmd._assistant.current_agent_name = "agent1"
        
        result = cmd.swap(Namespace())
        
        assert isinstance(result, Success)
        assert cmd._assistant.current_agent_name == "agent1"
        assert cmd._last_agent_name is None


class TestExitCommand:
    def setup_method(self):
        self.mock_assistant = MagicMock()

    def test_exit_command_attributes(self):
        assert ExitCommand.name == "exit"
        assert ExitCommand.aliases == ["x"]
        assert "exit" in ExitCommand.description.lower()

    def test_execute_returns_exit_assistant(self):
        cmd = ExitCommand(self.mock_assistant)
        
        result = cmd.execute(Namespace())
        
        assert isinstance(result, ExitAssistant)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])