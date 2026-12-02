Commands
========

AideForge uses a **slash-command** system (commands prefixed with ``/``) for
controlling the assistant, managing agents, configuring settings, and
performing utility operations. Commands are implemented as classes deriving
from ``BaseCommand`` and registered with the ``CommandExecutor``.

Overview
--------

* **``/command``** — Primary syntax (e.g., ``/agent use code_reviewer``)
* **Aliases** — Short alternatives (e.g., ``/h`` for ``/help``, ``/x`` for ``/exit``)
* **Subcommands** — Hierarchical commands (e.g., ``/agent list``, ``/tool allow``)
* **Arguments** — Parsed via custom ``CommandArgumentParser`` (argparse-based)
* **Results** — Typed result objects (``Success``, ``CommandOutput``, ``ExitAssistant``, errors)

Built-in Commands
-----------------

.. list-table::
   :header-rows: 1
   :widths: 15 20 65

   * - Command
     - Aliases
     - Description
   * - ``/help``
     - ``/h``
     - Show general help or command-specific help
   * - ``/exit``
     - ``/x``
     - Exit the assistant
   * - ``/agent``
     - —
     - Manage agents (list, use, swap)
   * - ``/model``
     - —
     - Manage LLM models (list, use, swap)
   * - ``/tool``
     - —
     - Manage tool permissions (list, allow, deny, ask, reset)
   * - ``/session``
     - —
     - Manage sessions (list, load, new, branch, swap, export, import)
   * - ``/context``
     - —
     - Manage context files and show token usage
   * - ``/history``
     - —
     - Show history stats or clear history
   * - ``/clear``
     - —
     - Clear messages from current session
   * - ``/compact``
     - —
     - Summarize context messages
   * - ``/editor``
     - —
     - Open ``$EDITOR`` for prompt composition
   * - ``/usage``
     - —
     - Show token usage statistics
   * - ``/mcp``
     - —
     - Manage MCP servers (list, enable, disable)
   * - ``/settings``
     - —
     - Get/set assistant settings (theme, prompt strings, etc.)

Command Reference
-----------------

/help
^^^^^

.. code-block:: text

   /help                    # General help (lists all commands)
   /help <COMMAND>          # Help for specific command
   /help <COMMAND> <SUBCOMMAND>  # Help for subcommand

/agent
^^^^^^

.. code-block:: text

   /agent list              # List all agents (✓ marks current)
   /agent use <NAME>        # Switch to agent
   /agent swap              # Toggle between current and previous agent

/model
^^^^^^

.. code-block:: text

   /model list              # List available models
   /model use <NAME>        # Switch to model
   /model swap              # Toggle to previous model

/tool
^^^^^

.. code-block:: text

   /tool list               # List tools with current policies
   /tool allow <NAME>       # Allow tool in current session
   /tool deny <NAME>        # Deny tool in current session
   /tool ask <NAME>         # Ask for permission each invocation
   /tool reset <NAME>       # Reset to agent default
   /tool allow-all          # Allow all tools
   /tool deny-all           # Deny all tools
   /tool ask-all            # Ask for all tools
   /tool reset-all          # Reset all tools

/session
^^^^^^^^

.. code-block:: text

   /session id              # Show current session ID
   /session list            # List available sessions
   /session load <ID>       # Load session
   /session new             # New session with same system message
   /session branch [N]      # Fork session, step back N user messages
   /session swap            # Toggle to previous session
   /session export <FILE>   # Export session to file
   /session import <FILE>   # Import session from file

/context
^^^^^^^^

.. code-block:: text

   /context info            # Show context info (size, files, message counts)
   /context add <PATH>      # Add file to context
   /context remove <PATH>   # Remove file from context
   /context clear           # Clear all context files

/history
^^^^^^^^

.. code-block:: text

   /history stats           # Show history statistics
   /history clear [N]       # Clear last N messages
   /history clear all       # Clear all history

/clear
^^^^^^

.. code-block:: text

   /clear                   # Clear all messages (default: all)
   /clear <N>               # Clear last N messages
   /clear <FROM> <N>        # Clear N messages from index FROM

/compact
^^^^^^^^

.. code-block:: text

   /compact                 # Summarize conversation history

/editor
^^^^^^^

.. code-block:: text

   /editor                  # Open $EDITOR, return content as prompt

/usage
^^^^^^

.. code-block:: text

   /usage                   # Show token usage (details by default)
   /usage details           # Detailed breakdown by model

/mcp
^^^^

.. code-block:: text

   /mcp list                # List MCP servers
   /mcp enable <NAME>       # Enable MCP server
   /mcp disable <NAME>     # Disable MCP server

/settings
^^^^^^^^^

.. code-block:: text

   /settings get [KEY]      # Get setting value (all if no key)
   /settings set <KEY> <VALUE>  # Set setting value
   /settings list           # List all settings with descriptions

Common settings keys: ``theme``, ``prompt_string``, ``tool_prompt_string``,
``display.thinking``, ``display.show_tool_calls``, ``display.show_token_count``.

Creating Custom Commands
------------------------

BaseCommand Structure
^^^^^^^^^^^^^^^^^^^^^

.. code-block:: python

   from aideforge.abc.command import BaseCommand, CommandArgumentParser
   from aideforge.results import CommandOutput, CommandResult, Success
   from argparse import Namespace

   class MyCommand(BaseCommand):
       name: str = "mycmd"
       aliases: list[str] = ["mc"]  # Optional
       description: str = "Does something useful"
       category: str = "utility"    # For help grouping

       def setup(
           self,
           parser: CommandArgumentParser,
           subparsers: dict[str, CommandArgumentParser],
           **kwargs
       ) -> None:
           # Add arguments
           parser.add_argument(
               "-v", "--verbose",
               action="store_true",
               help="Verbose output"
           )

           # Add subcommands
           parser_group = parser.add_subparsers(required=False)
           
           sub = parser_group.add_parser("greet", description="Say hello")
           sub.add_argument("name", help="Name to greet")
           sub.set_defaults(func=self.greet)
           subparsers["greet"] = sub

       def greet(self, args: Namespace) -> CommandResult:
           return CommandOutput(content=f"Hello, {args.name}!")

       def execute(self, args: Namespace) -> CommandResult:
           # Called when no subcommand specified (if required=False)
           return CommandOutput(content="Use /mycmd greet <name>")

Registering Commands
^^^^^^^^^^^^^^^^^^^^

Pass command classes to ``Assistant``:

.. code-block:: python

   from aideforge.assistant import Assistant
   from my_commands import MyCommand, AnotherCommand

   assistant = Assistant(commands=[MyCommand, AnotherCommand])

Or register dynamically:

.. code-block:: python

   assistant.register_commands([MyCommand])

Auto-Discovery
^^^^^^^^^^^^^^

Create ``src/aideforge/commands/my_command.py`` with a ``BaseCommand``
subclass — it will be auto-discovered and included in ``default_commands``.

Command Arguments
-----------------

The ``CommandArgumentParser`` is a custom ``argparse.ArgumentParser``:

* **No ``--help``** — Use ``/help`` command instead
* **Subparsers required by default** — Set ``required=False`` for optional
* **Errors raise ``CommandArgumentError``** — Not ``sys.exit``
* **Default function** — ``parser.set_defaults(func=self.execute)``

Accessing Assistant
^^^^^^^^^^^^^^^^^^^

Commands receive the ``AbstractAssistant`` in ``__init__``:

.. code-block:: python

   class MyCommand(BaseCommand):
       name = "mycmd"
       description = "Example command"

       def __init__(self, assistant):
           super().__init__(assistant)
           # self._assistant available

       def execute(self, args):
           agent_name = self._assistant.current_agent_name
           settings = self._assistant.settings
           storage = self._assistant.storage
           # ...

Result Types
^^^^^^^^^^^^

Return appropriate ``CommandResult`` subtypes:

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Result
     - Use Case
   * - ``Success()``
     - Silent success (no output)
   * - ``CommandOutput(content="...")``
     - Text output to display
   * - ``ExitAssistant()``
     - Signal CLI to exit
   * - ``InvalidArgument(error_message="...")``
     - Argument parsing/validation error
   * - ``UnknownCommand(error_message="...")``
     - Command not found (handled by executor)
   * - ``CommandExecutionError(error_message="...")``
     - Runtime error during execution
   * - ``InternalError.from_exception(exc)``
     - Unexpected exception (includes traceback)

Best Practices
--------------

* **Keep commands focused** — One command per domain
* **Use subcommands** — Group related operations (``/agent list|use|swap``)
* **Validate early** — Check arguments in ``execute``, return ``InvalidArgument``
* **Handle errors gracefully** — Return error results, don't raise (executor catches)
* **Use aliases sparingly** — Short aliases for frequent commands only
* **Document in ``description``** — Shown in ``/help`` output
* **Categorize** — Set ``category`` for help organization

Advanced: Command Categories
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

When ``/help`` shows more than 7 commands, they are grouped by ``category``:

.. code-block:: python

   class AgentCommand(BaseCommand):
       name = "agent"
       description = "Manage agents"
       category = "agent"  # Groups with /model, /tool, /session, /mcp

   class HelpCommand(BaseCommand):
       name = "help"
       description = "Show help"
       category = "core"   # Groups with /exit

Default categories: ``core``, ``agent``, ``context``, ``utility``, ``misc``.

See Also
--------

* :doc:`structs` — ``CommandResult``, ``Success``, ``CommandOutput``, error types
* :doc:`agents` — ``/agent`` command details
* :doc:`settings` — ``/settings`` command and configurable options
* :doc:`tools` — ``/tool`` command for tool permissions
* :doc:`api/aideforge.abc.command` — ``BaseCommand`` API reference