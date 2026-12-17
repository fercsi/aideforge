Tools
=====

AideForge's tool system enables agents to interact with the outside world —
reading files, searching the web, executing code, and more. Tools are
first-class components that can be created, configured, and assigned to agents
with fine-grained access control.

.. important::

   The current tool implementation is built on LangChain's "BaseTool"
   abstraction. While AideForge is designed to be flexible and does not
   inherently depend on LangChain, the current implementation specifically
   targets the LangChain ecosystem. Its architecture allows alternative
   implementations to be developed for other frameworks or backends, but
   providing such implementations is outside the scope of this project.


Architecture
------------

* **``AgentToolProtocol``** — Minimal interface (``name``, ``description``)
* **``BaseAideForgeTool``** — Sync tool base with description templating
* **``BaseAsyncTool``** — Async-first tool with sync bridge
* **``PreconfiguredTool``** — Tool class + config bundle (partial application)
* **``ToolConfig``** — Persistent per-agent tool configuration (policy, config)
* **Tool Pool** — Registry of available tool classes passed to ``Assistant``

Tool Types
----------

.. _baseaideforgetool:

BaseAideForgeTool (Sync)
^^^^^^^^^^^^^^^^^^^^^^^^

Simple synchronous tools. Implement ``_run()``:

.. code-block:: python

   from pathlib import Path
   from aideforge.tools import BaseAideForgeTool

   class ListDirTool(BaseAideForgeTool):
       name: str = "listdir"
       description: str = "List files in given directory using filter {filter}"
       path: str = "."
       filter: str = "*"

       def _run(self, message: str, **kwargs) -> str:
           files = [p.name for p in Path(self.path).glob(self.filter)]
           return files

    mytool = ProconfiguredTool(
        tool=ListDirTool,
        config={"path": "/home/user/docs", "filter": "*.md"},
    )
    # Model gets the filter in description, but not path

* **Description templating** — Configuration values can optionally be
  embedded in the tool description using ``{config_value}``
  placeholders. These are replaced with the corresponding values from
  ``self.model_dump()``, and the resulting description is provided to the
  model.
* **Tool Configuration** - Use the ``PreconfiguredTool`` class to obtain a
  tool blueprint that already has its configuration applied.

BaseAsyncTool (Async-First)
^^^^^^^^^^^^^^^^^^^^^^^^^^^

For I/O-bound operations (HTTP, file system, subprocesses), implement
``_arun()``. Unlike LangChain's ``BaseTool``, which requires a synchronous
``_run()`` implementation, AideForge automatically provides the synchronous
``_run()`` as a bridge to synchronous contexts.

.. code-block:: python

   from aideforge.tools import BaseAsyncTool
   import httpx

   class FetchUrlTool(BaseAsyncTool):
       name: str = "fetch_url"
       description: str = "Fetch content from {url}"

       class Config:
           url: str
           timeout: float = 10.0

       async def _arun(self, url: str, timeout: float = 10.0, **kwargs) -> str:
           async with httpx.AsyncClient(timeout=timeout) as client:
               response = await client.get(url)
               return response.text

       # _run() inherited — works in sync and async contexts

**Sync bridge behavior:**

1. If running event loop detected → ``asyncio.run_coroutine_threadsafe()``
2. Otherwise → ``asyncio.run()`` (new event loop)

This allows async tools to work seamlessly in both CLI and programmatic use.

PreconfiguredTool (Partial Application)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Bundle a tool class with default configuration: To pass a preconfigured tool
blueprint to the assistant, ``PreconfiguredTool`` must be used. It allows
the tool to be configured without creating its runtime instance (the runtime
is always created by the agent). When used with ``BaseAideForgeTool``,
it also substitutes the configuration values into the description field,
meaning that the model will also be aware of these configuration values.

See :ref:`BaseAideForgeTool <baseaideforgetool>` for an example.

Function Tools (Callable)
^^^^^^^^^^^^^^^^^^^^^^^^^

Any callable can be wrapped as a tool via ``StructuredTool.from_function()``:

.. code-block:: python

   from langchain_core.tools import StructuredTool
   from aideforge.tools import ToolBlueprintType

   def calculate(expression: str) -> float:
       """Evaluate a mathematical expression."""
       return eval(expression)  # Note: unsafe, example only

   calc_tool = StructuredTool.from_function(calculate)
   # calc_tool.name == "calculate"

   # Use in tool pool
   assistant = Assistant(tool_pool=[calc_tool])

Tool Configuration
------------------

Tools are assigned to agents via ``AgentConfig.tools`` dictionary:

.. code-block:: yaml

   tools:
     read_file:
       type: "filesystem"           # Tool type identifier
       policy: "allow"              # ToolPolicy: inherit/allow/ask/deny
       config:
         root_path: "/home/user"    # Tool-specific config
     web_search:
       type: "web_search"
       policy: "ask"
       config:
         engine: "duckduckgo"
         max_results: 10

Fields (all optonal):

* **``type``** — Tool type identifier (defaults to dictionary key).
  Allows multiple instances of same tool type with different configs.
* **``policy``** — Overrides agent's ``default_tool_policy`` for this tool
* **``config``** — Arbitrary configuration passed to tool constructor

Tool Resolution Flow
^^^^^^^^^^^^^^^^^^^^

When ``AgentBlueprint.instantiate()`` creates an agent runtime:

1. Iterate over agent's ``tools`` dict
2. For each entry, resolve ``type`` (or key) in ``tool_pool``
3. Instantiate tool with merged config (tool default + agent config)
4. Apply custom name if key differs from type
5. Collect into runtime tool list

Tool Pool Registration
^^^^^^^^^^^^^^^^^^^^^^

Pass tool classes (blueprint), ``PreconfiguredTool`` instances, or callables
to ``Assistant(tool_pool=[...])``:

.. code-block:: python

   from aideforge.assistant import Assistant
   from aideforge.tools import PreconfiguredTool, BaseAideForgeTool

   class MyTool(BaseAideForgeTool):
       name: str = "my_tool"
       description: str = "Does something"
       def _run(self, **kwargs): ...

   def ad_hoc_func(x: int) -> int:
       """Description for LLM..."""
       return x * 2

   assistant = Assistant(
       tool_pool=[
           MyTool,                                 # Class
           PreconfiguredTool(MyTool, {"opt": 1}),  # Pre-configured
           ad_hoc_func,                            # Function
       ]
   )

Discovery (``default_tools``)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

``aideforge.tools.default_tools`` auto-discovers ``BaseTool`` subclasses in
the ``aideforge.tools`` package. Create ``src/aideforge/tools/my_tool.py``:

.. code-block:: python
   :caption: src/aideforge/tools/my_tool.py

   from aideforge.tools import BaseAideForgeTool

   class MyTool(BaseAideForgeTool):
       name: str = "my_tool"
       description: str = "Does something useful"

       def _run(self, **kwargs) -> str:
           return "done"

It will be available in ``default_tools`` on import.

Tool Policies
-------------

``ToolPolicy`` controls whether tool invocation requires approval:

.. list-table::
   :header-rows: 1
   :widths: 15 85

   * - Policy
     - Behavior
   * - ``INHERIT``
     - Inherit the policy from the parent configuration level (default).
   * - ``ALLOW``
     - Execute without prompting
   * - ``ASK``
     - Prompt user for approval each invocation
   * - ``DENY``
     - Block tool entirely

Set at three levels (most specific wins):

1. **Per-tool** in ``AgentConfig.tools[...].policy``
2. **Agent default** in ``AgentConfig.default_tool_policy``
3. **Global default** — ``ASK``

When callinf a tool with the ``ASK`` policy in effect, the policy can be
changed to either ``ALLOW`` or ``DENY``. The change can apply to the current
run or the entire session, and either to the current tool only or to all
tools.

.. Runtime policy changes alsoia ``/tool`` command:

   .. code-block:: text
   
      /tool allow read_file        # Allow in current session
      /tool deny web_search        # Deny in current session
      /tool ask calculate          # Ask each time
      /tool reset read_file        # Restore agent default

Creating a Custom Tool: Complete Example
----------------------------------------

Let's build a **directory listing tool** with configuration:

.. code-block:: python
   :caption: src/aideforge/tools/list_dir.py

   from pathlib import Path
   from aideforge.tools import BaseAideForgeTool
   from pydantic import BaseModel, Field

   class ListDirConfig(BaseModel):
       path: str = Field(default=".", description="Directory to list with relative path")
       max_entries: int = Field(default=100, description="Maximum entries to return")

   class ListDirTool(BaseAideForgeTool):
       name: str = "list_dir"
       description: str = "List files in working directory recursively (showing hidden files: {show_hidden})"
       args_schema: type = ListDirConfig
       root_path: str = Field(default=".", description="Root of working directory to list")
       show_hidden: bool = Field(default=False, description="Include hidden files")

       def _run(
           self,
           path: str = ".",
           max_entries: int = 100,
           **kwargs
       ) -> str:
           root = self.root_path.expanduser().resolve()
           p = (root / path).resolve()

           if not p.is_relative_to(root):
               return f"Error: Path '{path}' does not exist"
           if not p.exists():
               return f"Error: Path '{path}' does not exist"
           if not p.is_dir():
               return f"Error: '{path}' is not a directory"

           entries = []
           for entry in sorted(p.iterdir(), key=lambda e: e.name):
               if not self.show_hidden and entry.name.startswith("."):
                   continue
               if len(entries) >= max_entries:
                   break
               prefix = "d " if entry.is_dir() else "f "
               entries.append(f"{prefix}{entry.name}")

           return "\n".join(entries) if entries else "(empty)"

Register with assistant:

.. code-block:: python

   from aideforge.assistant import Assistant
   from aideforge.tools import default_tools

   # Add to default tools (auto-discovered if in tools/ dir)
   # Or explicitly:
   from aideforge.tools.list_dir import ListDirTool

   assistant = Assistant(
       tool_pool=default_tools + [ListDirTool]
   )

Use in agent config:

.. code-block:: yaml

   tools:
     list_files:
       type: "list_dir"
       policy: "allow"
       config:
         show_hidden: true
         root_path: "~user/docs"

Best Practices
--------------

* **Use ``BaseAsyncTool`` for I/O** — Network, filesystem, subprocess calls
* **Keep descriptions clear** — LLM uses description to decide when to call
* **Validate input** — Pydantic models catch errors early
* **Handle errors gracefully** — Return error strings, don't raise (unless
  truly exceptional)
* **Prefer ``PreconfiguredTool`` for variants** — Same tool, different defaults
* **Namespace tool names** — Avoid collisions (``git_status``, ``git_diff``)

See Also
--------

* :doc:`agents` — Assigning tools to agents
* :doc:`structs` — ``ToolConfig``, ``ToolModeConfig`` reference
* :doc:`settings` — ``default_tool_policy`` in ``UiSettings``
* :doc:`commands` — ``/tool`` command for runtime policy management
* `LangChain Tools Documentation <https://python.langchain.com/docs/concepts/tools/>`_
