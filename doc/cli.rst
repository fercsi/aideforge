Command-Line Interface (CLI)
=============================

The ``Cli`` class provides an interactive REPL (Read-Eval-Print Loop) for
interacting with an ``Assistant`` instance. It handles terminal I/O, prompt
rendering, command dispatch, tool approval dialogs, and LLM response display.

Overview
--------

* **Async-first** — Main loop is ``arun()`` (async); ``run()`` not yet implemented
* **Rich-based** — Uses ``RichTerminal`` for colorized output, history, themes
* **Template-driven** — Prompt strings and tool approval dialogs use template system
* **Callback integration** — ``CliCallbackHandler`` prints LLM events (thinking, tool calls, errors)
* **Signal handling** — Graceful ``Ctrl+C`` handling (disabled during input)
* **History persistence** — Readline history saved/restored per session

Quick Start
-----------

.. code-block:: python

   from aideforge.assistant import Assistant
   from aideforge.cli import Cli
   from aideforge.structs.llm import LlmConfig

   # Configure model
   llm = LlmConfig(provider="openai", model="gpt-4o-mini")

   # Create assistant and CLI
   assistant = Assistant(llm=llm)
   cli = Cli(assistant=assistant)

   # Parse CLI args (optional: handles --session, --verbose)
   cli.process_arguments()

   # Run the async event loop
   import asyncio
   asyncio.run(cli.arun())

CLI Arguments
-------------

``Cli.process_arguments()`` parses standard arguments:

.. code-block:: text

   python -m my_assistant [OPTIONS]

   Options:
     -s, --session SESSION   Continue with the given session ID
     -v, --verbose           Enable verbose output

Custom arguments can be added:

.. code-block:: python

   def custom_parser(parser):
       parser.add_argument("--my-flag", action="store_true")

   cli.process_arguments(custom_parser=custom_parser)

Main Loop (``arun()``)
----------------------

The async loop performs:

1. **Prepare** — ``await assistant.aprepare()`` (initializes storage)
2. **Theme** — Apply current theme to terminal
3. **Welcome** — Print agent's ``welcome_message`` if set
4. **Loop** — Until EOF/Ctrl+C/exit:

   a. Render prompt string via template system
   b. Read input via ``terminal.ainput()``
   c. Skip empty input
   d. Create ``aprompt_processor()`` for the query
   e. Process response stream:

      * ``ActionRequest`` → Show approval dialog, send decision
      * ``LlmResponse`` → Print with ``response`` style
      * ``CommandOutput`` → Print with ``output`` style
      * ``Error`` → Print with ``output_error`` style
      * ``ExitAssistant`` → Break loop
5. **Cleanup** — ``await assistant.acleanup()``

Prompt String
-------------

The prompt is rendered from ``UiSettings.display.prompt_string`` using the
template system. Default:

.. code-block:: python

   "{time:hm} {agent}@{model}> "

Variables available: ``{time}``, ``{date}``, ``{agent}``, ``{model}``,
``{model_provider}``, ``{session_id}``, ``{sn}``, ``{context}``,
``{tokens}``, plus custom resolvers.

See :doc:`templates` for full variable reference.

Tool Approval Dialog
--------------------

When a tool requires approval (policy ``ASK``), the CLI shows a prompt
rendered from ``UiSettings.display.tool_prompt_string`` with
``PsActionResolver`` extension.

Default prompt:

.. code-block:: text

   Tool: {tool}
   Arguments: {args:min}
   Approve? [y/n/a/always/yfr/yatfr] >

Variables available:
* ``{tool}`` — Tool name
* ``{args}`` / ``{args:min}`` — Compact argument string
* ``{args:pretty}`` — Multi-line ``key = value``
* ``{args:pretty,N}`` — Pretty with N-space indent
* ``{args:json}`` — JSON format
* ``{args:json,N}`` — JSON with N-space indent

Response options:

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - Input
     - Decision
   * - ``y``, ``yes``, ``approve``
     - ``APPROVE`` — Allow this invocation
   * - ``n``, ``no``, ``reject``
     - ``REJECT`` — Deny this invocation
   * - ``a``, ``always``
     - ``ALWAYS`` — Allow this tool for rest of session
   * - ``aat``, ``alwaysalltools``
     - ``ALWAYS_ALL_TOOLS`` — Allow all tools for rest of session
   * - ``yfr``, ``yesforrun``
     - ``APPROVE_FOR_RUN`` — Allow this tool for current LLM run
   * - ``yatfr``, ``yesallforrun``
     - ``APPROVE_ALL_TOOLS_FOR_RUN`` — Allow all tools for current run

Error prompt uses ``tool_prompt_error_string`` (default: "Invalid choice. ").

Callback Handler (``CliCallbackHandler``)
-----------------------------------------

Prints LLM lifecycle events to terminal using theme styles.

Controlled by ``UiSettings.display.thinking``:

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - Option
     - Output
   * - ``OFF``
     - Nothing (default)
   * - ``TEXT``
     - Reasoning content only
   * - ``TOOL``
     - Tool calls only
   * - ``ALL``
     - Reasoning + tool calls
   * - ``DETAILS``
     - All above + message IDs, tool output

Also prints:
* **Warnings** — If ``display.show_warnings`` enabled (theme ``warning`` style)
* **LLM Errors** — Exception trace (theme ``warning`` style)

Terminal (``RichTerminal``)
---------------------------

``Cli`` uses ``RichTerminal`` (implements ``Terminal`` protocol) for I/O:

* **Color/themes** — Full ``Theme`` support via Rich
* **History** — Readline-based, persisted to ``session.history``
* **Input styles** — ``prompt_string``, ``tool_prompt_string``, ``input``
* **Output styles** — ``response``, ``output``, ``output_error``, ``warning``, ``error``, etc.
* **Smart printing** — ``smart_end`` parameter for proper line handling

Customize by passing ``terminal`` to ``Cli`` constructor:

.. code-block:: python

   from aideforge.terminal.rich import RichTerminal

   terminal = RichTerminal()
   cli = Cli(assistant=assistant, terminal=terminal)

Settings Integration
--------------------

``Cli`` registers ``default_settings`` (``UiSettings``) with assistant on init.
Key display settings:

.. code-block:: python

   from aideforge.structs.settings import UiSettings, DisplaySettings, ThinkingOption

   ui = UiSettings(
       display=DisplaySettings(
           prompt_string="{time:hm} {agent}@{model}> ",
           tool_prompt_string=(
               "Tool: {tool}\n"
               "Args: {args:pretty,2}\n"
               "Approve? [y/n/a] "
           ),
           tool_prompt_error_string="Invalid. [y/n/a] ",
           thinking=ThinkingOption.ALL,
           show_warnings=True,
           show_tool_calls=True,
           show_token_count=False,
       ),
       theme="default",
   )

   cli = Cli(assistant=assistant, default_settings=ui)

Theme is applied at loop start via ``settings.get_theme()``.

Session Management
------------------

* **History** — Loaded from ``session.history`` at start, saved on exit
* **Session ID** — Printed on exit: ``Session <id> has ended.``
* **Continuation** — Use ``--session ID`` CLI arg or ``/session load`` command

Error Handling
--------------

* **LLM errors** — Caught by ``on_llm_error``, printed with ``warning`` style
* **Tool errors** — Returned in ``ActionRequest`` result, printed by main loop
* **Command errors** — Returned as ``CommandResult`` error types, printed with ``output_error``
* **Unknown response status** — Raises ``RuntimeError`` (should not happen)
* **EOF/Ctrl+C** — Clean exit via ``finally`` block (cleanup called)

Extending the CLI
-----------------

Custom Callback Handler
^^^^^^^^^^^^^^^^^^^^^^^

Subclass ``CliCallbackHandler`` or implement ``AgentCallbackHandler``:

.. code-block:: python

   from aideforge.abc.callback import AgentCallbackHandler
   from langchain_core.callbacks import BaseCallbackHandler

   class MyHandler(AgentCallbackHandler, BaseCallbackHandler):
       def on_llm_start(self, serialized, prompts, **kwargs):
           print("LLM started...")

   cli = Cli(assistant=assistant, callback_handler=MyHandler)

Custom Terminal
^^^^^^^^^^^^^^^

Implement ``Terminal`` protocol (``abc/terminal.py``):

.. code-block:: python

   from aideforge.abc.terminal import Terminal

   class MyTerminal(Terminal):
       async def ainput(self, prompt, style=None, history=True):
           # Custom input logic
           ...

       def print(self, *args, style=None, **kwargs):
           # Custom output logic
           ...

   cli = Cli(assistant=assistant, terminal=MyTerminal())

Custom Prompt Processing
^^^^^^^^^^^^^^^^^^^^^^^^

The main loop uses ``assistant.aprompt_processor()``. For custom behavior,
subclass ``Assistant`` and override, or wrap the loop:

.. code-block:: python

   class CustomCli(Cli):
       async def arun(self):
           # Custom loop logic
           ...

Thread Safety
-------------

**Not thread-safe** — Built on ``readline`` which is not thread-safe. This
is not expected to be an issue as the CLI runs in a single thread.

See Also
--------

* :doc:`templates` — Prompt string and tool prompt variables
* :doc:`themes` — Color themes and styles
* :doc:`settings` — ``UiSettings``, ``DisplaySettings``, ``ThinkingOption``
* :doc:`commands` — Slash-command reference
* :doc:`agents` — Agent welcome messages
* :doc:`api/aideforge.cli` — ``Cli``, ``CliCallbackHandler`` API reference
* :doc:`api/aideforge.terminal.rich` — ``RichTerminal`` API reference
