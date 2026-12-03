Agents
======

An **agent** is a self-contained AI persona with a specific system prompt, tool
set, model configuration, and resources. Agents allow you to create specialized
assistants for different tasks (coding, research, writing, analysis) each
with tailored capabilities.

Agents are identified by a unique name and can be switched dynamically during
a session using the ``/agent`` command.

Overview
--------

* **Configuration-driven**: Agents are defined via
  :class:`~aideforge.structs.agent.AgentConfig` (YAML/JSON or programmatically)
* **Persistent**: Stored in the configured storage backend, shared across
  sessions
* **Composable**: Each agent declares its own tools, model, and resources
* **Session-aware**: Agent state (history, tool permissions) is preserved
  when switching

The ``/agent`` Command
----------------------

Manage agents interactively during a session:

.. code-block:: text

   /agent list        # List all available agents (current marked with ✓)
   /agent use <NAME>  # Switch to agent <NAME>
   /agent swap        # Toggle between current and previous agent

Agent Configuration
-------------------

Agents are configured via :class:`~aideforge.structs.agent.AgentConfig`.
Configuration can be provided as:

* **YAML/JSON files** in the agents storage directory
* **Python dictionaries** passed programmatically
* :class:`~aideforge.structs.agent.AgentConfig` **objects** directly

Schema Reference
^^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 20 15 65

   * - Field
     - Type
     - Description
   * - ``kind``
     - ``Literal["agent"]``
     - Type discriminator (always ``"agent"``)
   * - ``version``
     - ``Literal[1]``
     - Configuration schema version
   * - ``name``
     - ``str``
     - **Required.** Unique agent identifier
   * - ``description``
     - ``str``
     - Human-readable purpose description
   * - ``default_tool_policy``
     - :class:`~aideforge.tools.ToolPolicy`
     - Default tool access policy (default: ``ASK``)
   * - ``tools``
     - ``dict[str,`` :class:`~aideforge.structs.tool.ToolConfig` ``]``
     - Tool configurations keyed by user-defined name
   * - ``system_prompt``
     - ``str``
     - System prompt defining agent behavior
   * - ``resources``
     - ``list[str | Content]``
     - Resource paths or ``Content`` objects to embed in system prompt
   * - ``welcome_message``
     - ``str``
     - Message shown when agent is activated
   * - ``llm``
     - ``LlmConfig | None``
     - Agent-specific model configuration (optional)
   * - ``mcp_servers``
     - ``list[McpServerConfig]``
     - MCP server configurations for this agent
   * - ``context``
     - ``ContextConfig``
     - Context window settings (input/output token limits)

Tool Policy
^^^^^^^^^^^

``ToolPolicy`` controls whether a tool requires approval:

* ``INHERIT``: Use agent's default policy
* ``ALLOW``: Execute without prompting
* ``ASK``: Prompt for permission each invocation
* ``DENY``: Block tool entirely

Tools Configuration
^^^^^^^^^^^^^^^^^^^

The ``tools`` dictionary maps a **user-chosen name** to a ``ToolConfig``:

.. code-block:: yaml

   tools:
     my_filesystem:
       type: "filesystem"           # Tool type identifier
       policy: "allow"              # ToolPolicy: inherit/allow/ask/deny
       config:
         root_path: "/home/user"    # Tool-specific config

* ``type``: The tool type to instantiate (defaults to the key name).
  Allows using the same tool type multiple times with different configs.
* ``policy``: Overrides ``default_tool_policy`` for this tool.
* ``config``: Arbitrary tool-specific configuration.

.. note::

   If no additional name is needed, specifying the type as the user-chosen
   name is sufficient; there is no need to specify it separately in the
   ``type`` field.

   .. code-block:: yaml

      tools:
        filesystem:

   Which conforms to the following.

   .. code-block:: yaml

      tools:
        filesystem:
          type: "filesystem"
          policy: "inherit"

Resources
^^^^^^^^^
Resources inject external content into the agent's system prompt. Each entry
is either a path string or a ``Content`` object:

.. code-block:: yaml

   resources:
     - "instructions/coding_guidelines.md"
     - content: "Project uses Python 3.11+, type hints required"
       type: "Instruction"
     - path: "docs/api_reference.md"
       type: "Reference"

``Content`` fields:

* ``content``: Inline text (mutually exclusive with ``path``)
* ``path``: Storage path to load content from
* ``type``: Tag used in XML wrapper (default: ``"Instruction"``)

.. Context Configuration
   ^^^^^^^^^^^^^^^^^^^^^
   
   ``ContextConfig`` controls token limits:
   
   .. code-block:: yaml
   
      context:
        max_input_tokens: 8000
        max_output_tokens: 2000
   
   If ``None``, limits are derived from the model's profile at runtime.

MCP Servers
^^^^^^^^^^^

``mcp_servers`` lists Model Context Protocol servers this agent can access.
Each entry is an :class:`~aideforge.structs.mcp.McpServerConfig` (see also
:doc:`mcp`).

Creating an Agent
-----------------

File-Based
^^^^^^^^^^

Create a YAML file in the agents storage directory (default: ``~/.aideforge/agents/``):

.. code-block:: yaml
   :caption: ~/.aideforge/agents/code_reviewer.yaml

   kind: agent
   version: 1
   name: code_reviewer
   description: "Expert code reviewer focusing on security and maintainability"
   default_tool_policy: ask
   system_prompt: |
     You are a senior software engineer performing code reviews.
     Focus on:
     - Security vulnerabilities
     - Performance issues
     - Maintainability and readability
     - Test coverage
     Provide specific, actionable feedback with examples.
   tools:
     read_file:
       type: filesystem
       policy: allow
       config:
         root_path: "."
     grep_tool:
       type: grep
       policy: allow
     linter:
       type: python_lint
       policy: ask
   default_skill_policy: deny
   default_skill_script_policy: ask
   skills:
     pdf-processing:
       policy: allow
       script_policy: allow
       scripts:
         remove-pdf: deny
   resources:
     - path: "resources/security_checklist.md"
       type: "Checklist"

The agent loads automatically on next startup.

Programmatic Creation
^^^^^^^^^^^^^^^^^^^^^

.. code-block:: python

   from aideforge.structs.agent import AgentConfig, ToolConfig
   from aideforge.tools import ToolPolicy

   config = AgentConfig(
       name="researcher",
       description="Web research specialist",
       default_tool_policy=ToolPolicy.ASK,
       system_prompt="You are a research assistant...",
       tools={
           "web_search": ToolConfig(
               type="web_search",
               policy=ToolPolicy.ALLOW,
               config={"engine": "duckduckgo"}
           ),
           "fetch": ToolConfig(
               type="web_fetch",
               policy=ToolPolicy.ALLOW
           ),
       },
       resources=[
           "resources/research_methodology.md"
       ],
   )

   # Register with assistant
   assistant.register_agent(config)

Minimal Example
^^^^^^^^^^^^^^^

.. code-block:: yaml

   kind: agent
   version: 1
   name: minimal
   description: "Basic chat agent with no tools"
   # Uses defaults for everything else

Agent Lifecycle
---------------

Loading
^^^^^^^

On assistant startup:

1. Default agent blueprint created (if no agents configured)
2. All ``AgentConfig`` structs loaded from storage
3. Each config converted to ``AgentBlueprint``
4. Blueprints stored in ``assistant.agent_blueprints`` dict keyed by name

Instantiation
^^^^^^^^^^^^^

When an agent becomes active (via ``/agent use`` or first use):

1. ``AgentBlueprint.instantiate()`` creates an ``AgentRuntime``
2. Tools resolved from tool pool and configured
3. LLM configuration resolved (agent's > assistant's > default)
4. System message built from prompt + resources
5. Runtime ready for conversation

Switching Agents
^^^^^^^^^^^^^^^^

* Current agent's runtime state preserved in ``assistant._agents``
* New agent instantiated (or restored if previously used)
* Tool permissions reset to agent's defaults
* Welcome message displayed (if configured)

Persistence
^^^^^^^^^^^

Agent configurations persisted via storage backend (``MemoryStorage`` by
default). Runtime state (history, tool policy overrides) stored per-session.

Best Practices
--------------

* **One agent per domain**: Keep agents focused (coding, writing, analysis)
* **Explicit tool policies**: Set ``policy`` per tool; avoid relying on
  ``default_tool_policy`` for security-sensitive tools
* **Version control agent configs**: Store YAML in your project for team
  sharing
* **Use resources for static knowledge**: Inject guidelines, API docs,
  checklists via ``resources`` rather than bloating system prompt
.. * **Set context limits**: Configure ``max_input_tokens``/``max_output_tokens``
  per agent to match task complexity and model capabilities

Troubleshooting
---------------

* **Agent not appearing in ``/agent list``**: Verify file is in storage
  directory and has ``kind: agent``, ``name`` field
* **Tool not available**: Check ``type`` matches a registered tool in tool
  pool; verify tool name in ``tools`` dict
* **Resource not loading**: Ensure storage backend configured; path is
  relative to storage root
* **Model not using agent's LLM**: Verify ``llm`` field in config; check
  ``force_llm`` behavior in ``AgentBlueprint.instantiate``

See Also
--------

* :doc:`tools` — Available tools and configuration
* :doc:`mcp` — Model Context Protocol integration
* :doc:`storage` — Storage backends and configuration
