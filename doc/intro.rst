Introduction
============

AideForge is an **agent-based AI assistant framework** built for developers
who want a programmable, extensible, and terminal-native AI companion. It
provides a structured foundation for building specialized AI agents with
custom tools, models, and workflows — all controllable from a rich CLI or
embeddable in your own applications.

Key Features
------------

* **Agent Architecture** — Create named, persistent agents with distinct
  system prompts, tool sets, models, and resource libraries
* **Extensible Tool System** — Build custom tools in Python; configure
  per-agent tool policies (allow/ask/deny/inherit)
* **Multi-Provider LLM Support** — OpenAI, Anthropic, Groq, Ollama, and
  any LangChain-compatible provider
* **Model Context Protocol (MCP)** — Connect to external MCP servers for
  additional capabilities
* **Rich Terminal Interface** — Colorized output, themes, prompt templates,
  and interactive approval dialogs
* **Template System** — Dynamic prompt strings with runtime variables
  (agent, model, context, tokens, time, custom resolvers)
* **Persistent Storage** — File-based or in-memory storage for sessions,
  agents, and configurations
* **Slash Commands** — Built-in commands (``/agent``, ``/model``, ``/tool``,
  ``/session``, ``/context``, ``/history``, ``/usage``, ``/mcp``) plus
  custom command API
* **Session Management** — Fork, branch, export, import, and resume
  conversations
* **Context Awareness** — Token counting, context limits, auto-compaction
* **Programmable API** — Use ``Assistant`` and ``Cli`` as libraries in
  your own Python applications

Architecture Overview
---------------------

.. admonition:: TODO

   Create architectural diagram!

.. #code-block:: text

   This is a very stupid diagram
   ┌────────────────────────────────────────────────────────────┐
   │                         Assistant                          │
   │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────────┐  │
   │  │  Agent   │  │  Agent   │  │  Agent   │  │  Commands  │  │
   │  │ Blueprint│  │ Blueprint│  │ Blueprint│  │            │  │
   │  └────┬─────┘  └────┬─────┘  └────┬─────┘  └─────┬──────┘  │
   │       │             │             │              │         │
   │       ▼             ▼             ▼              ▼         │
   │  ┌──────────────────────────────────────────────────────┐  │
   │  │                   Agent Runtime                      │  │
   │  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  │  │
   │  │  │  Tool   │  │  Tool   │  │  Tool   │  │   LLM   │  │  │
   │  │  │  Pool   │  │  Pool   │  │  Pool   │  │ Config  │  │  │
   │  │  └─────────┘  └─────────┘  └─────────┘  └─────────┘  │  │
   │  └──────────────────────────────────────────────────────┘  │
   │       │                                                    │
   │       ▼                                                    │
   │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
   │  │  Storage    │  │  Settings   │  │  Templates  │         │
   │  │ (FS/Memory) │  │             │  │             │         │
   │  └─────────────┘  └─────────────┘  └─────────────┘         │
   └────────────────────────────────────────────────────────────┘

Installation
------------

Requirements
^^^^^^^^^^^^

* **Python 3.11+**
* **LangChain ecosystem** (core, langgraph, provider packages)

  .. note::

     AideForge is designed to be flexible and extensible, allowing integration
     with different agent frameworks and AI systems through appropriate
     implementations. Its current agent implementation is built around the
     LangChain ecosystem.

Install from PyPI
^^^^^^^^^^^^^^^^^

.. code-block:: bash

   # Core installation
   pip install aideforge

   # With provider extras
   pip install aideforge[openai]        # OpenAI models
   pip install aideforge[anthropic]     # Anthropic Claude
   pip install aideforge[groq]          # Groq inference
   pip install aideforge[ollama]        # Local Ollama models
   # You can use any other model supported by the LangChain ecosystem.
   pip install langchain-*

   # SQLite-backend storage
   pip install aideforge[sqlite]

.. note::

   SQLite is included in the Python standard library, but AideForge
   accesses it asynchronously. Checkpoints are always stored in a database,
   making SQLite necessary when using the default storage backend and
   creating a persistent assistant. If you prefer another database, you can
   use an alternative implementation instead.

List of available LangChain providers:
https://docs.langchain.com/oss/python/integrations/providers/all_providers

Install from Source
^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   git clone https://github.com/fercsi/aideforge.git
   cd aideforge
   pip install -e .[dev,openai,anthropic,groq,ollama,sqlite]

Development dependencies include ``pytest``, ``ruff``, ``pre-commit``,
and documentation tools (``sphinx``, ``autodoc-pydantic``).

Quick Start
-----------

1. **Configure an LLM provider**

   Set your API key as an environment variable:

   .. code-block:: bash

      export OPENAI_API_KEY="sk-..."        # OpenAI
      export ANTHROPIC_API_KEY="sk-ant-..." # Anthropic
      # Or use Ollama locally: ollama serve

2. **Run the CLI**

   .. code-block:: bash

      python -m aideforge.cli openai:gpt-40-mini

   Or create a custom entry script:

   .. code-block:: python
      :caption: my_assistant.py

      from aideforge.assistant import Assistant
      from aideforge.cli import Cli
      from aideforge.structs import LlmConfig

      # Configure your model
      llm = LlmConfig(
          provider="openai",
          model="gpt-4o-mini",
      )

      # Create assistant and CLI
      assistant = Assistant(llm=llm)
      cli = Cli(assistant=assistant)
      cli.run()

3. **Try it out**

   .. code-block:: text

      $ python my_assistant.py
      default@gpt-4o-mini> Hello!
      Hello! How can I help you today?
      default@gpt-4o-mini> /agent list
      ✓ default

Creating Your First Agent
-------------------------

Agents are defined in YAML files under ``~/.aideforge/agents/`` (or your
configured storage path).

.. code-block:: yaml
   :caption: ~/.aideforge/agents/code_reviewer.yaml

   kind: agent
   version: 1
   name: code_reviewer
   description: "Senior code reviewer for security and quality"
   system_prompt: |
     You are a senior software engineer performing code reviews.
     Focus on security, performance, and maintainability.
     Provide specific, actionable feedback.
   welcome_message: "Welcome to code_reviewer!"
   default_tool_policy: ask
   tools:
     read_file:
       type: filesystem
       policy: allow
       config:
         root_path: "."
     grep_tool:
       type: grep
       policy: allow
   context:
     max_input_tokens: 16000
     max_output_tokens: 4000

Restart the CLI and switch agents:

.. code-block:: text

   default@gpt-4o-mini> /agent use code_reviewer
   Welcome to code_reviewer!
   code_reviewer@gpt-4o-mini>

.. note::

   Tools in this example are not part of AideForge, they must be created.

Project Structure
-----------------

.. code-block:: text

   aideforge/
   ├── src/aideforge/
   │   ├── __init__.py
   │   ├── assistant.py          # Core Assistant class
   │   ├── cli.py                # Interactive CLI (Cli class)
   │   ├── command_executor.py   # Slash command dispatch
   │   ├── results.py            # Command/prompt result types
   │   ├── exceptions.py         # Custom exceptions
   │   ├── utils.py              # Utilities (IDs, merging, etc.)
   │   ├── abc/                  # Abstract base classes
   │   │   ├── assistant.py      # AbstractAssistant, TemplateResolver
   │   │   ├── agent_blueprint.py
   │   │   ├── agent_runtime.py
   │   │   ├── command.py
   │   │   ├── storage.py
   │   │   ├── tool.py
   │   │   ├── lifecycle.py
   │   │   └── callback.py
   │   ├── agent/                # Agent runtime implementation
   │   │   ├── blueprint.py      # AgentBlueprint (config → runtime)
   │   │   ├── runtime.py        # AgentRuntime (execution)
   │   │   └── types.py          # AgentSetup, ActionRequest, etc.
   │   ├── commands/             # Built-in slash commands
   │   │   ├── agent.py          # /agent
   │   │   ├── help.py           # /help
   │   │   └── exit.py           # /exit
   │   ├── structs/              # Pydantic configuration models
   │   │   ├── agent.py          # AgentConfig, Content, ContextConfig
   │   │   ├── llm.py            # LlmConfig
   │   │   ├── mcp.py            # McpServerConfig
   │   │   ├── session.py        # SessionState, AgentState
   │   │   ├── settings.py       # AssistantSettings, UiSettings, etc.
   │   │   ├── theme.py          # Theme, ColorScheme
   │   │   ├── tool.py           # ToolConfig, ToolModeConfig
   │   │   └── abc.py            # BaseStruct
   │   ├── storage/              # Persistence backends
   │   │   ├── filesystem.py     # FileSystemStorage
   │   │   └── memory.py         # MemoryStorage
   │   ├── terminal/             # Terminal abstraction
   │   │   ├── rich.py           # RichTerminal (Rich-based)
   │   │   └── rgb_to_index.py
   │   └── tools/                # Built-in tool implementations
   │       └── __init__.py       # Tool registry, base classes
   ├── doc/                      # Documentation (this directory)
   ├── tests/                    # Unit & integration tests
   └── pyproject.toml            # Project configuration

Configuration
-------------

AideForge uses a layered configuration system:

1. **Defaults** — Built-in sensible defaults
2. **Storage** — Persisted structs (agents, settings, themes) loaded from
   ``FileSystemStorage`` (default: ``~/.aideforge/``)
3. **Programmatic** — Passed directly to ``Assistant`` constructor
4. **Runtime** — Modified via slash commands during session

Key configuration structs:

* ``AssistantSettings`` — Global assistant behavior
* ``UiSettings`` — Terminal UI, themes, prompt strings
* ``LlmConfig`` — Model provider, name, parameters
* ``AgentConfig`` — Agent definition (see :doc:`agents`)
* ``ToolConfig`` — Per-tool configuration and policy
* ``Theme`` / ``ColorScheme`` — Syntax highlighting and UI colors

See :doc:`settings` for complete reference.

Next Steps
----------

* :doc:`agents` — Create and configure specialized agents
* :doc:`settings` — Customize assistant behavior and UI
* :doc:`tools` — Built-in tools and custom tool development
* :doc:`commands` — Slash command reference and custom commands
* :doc:`templates` — Dynamic prompt strings and custom resolvers
* :doc:`storage` — Storage backends and persistence
* :doc:`mcp` — Model Context Protocol integration
* :doc:`themes` — Color schemes and UI theming
* :doc:`structs` — Configuration data models reference

Links
-----

* **GitHub**: https://github.com/fercsi/aideforge
* **Issues**: https://github.com/fercsi/aideforge/issues
* **PyPI**: https://pypi.org/project/aideforge/
* **License**: MIT

License
-------

AideForge is released under the **MIT License**. See ``LICENSE`` file for
details.
