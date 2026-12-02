Tools
=====

AideForge's tool system enables agents to interact with the outside world —
reading files, searching the web, executing code, and more. Tools are
first-class components that can be created, configured, and assigned to agents
with fine-grained access control.

.. important::

   The current tool implementation is built on **LangChain's ``BaseTool``**
   abstraction. Tools created with AideForge's tool classes will not work with
   alternative (non-LangChain) AideForge implementations. This is an
   implementation detail that may change in future versions.

Architecture
------------

* **``AgentToolProtocol``** — Minimal interface (``name``, ``description``)
* **``BaseAideForgeTool``** — Sync tool base with description templating
* **``AideForgeStructuredTool``** — Structured input tool (Pydantic schema)
* **``BaseAsyncTool``** — Async-first tool with sync bridge
* **``PreconfiguredTool``** — Tool class + config bundle (partial application)
* **``ToolConfig``** — Persistent per-agent tool configuration (policy, config)
* **Tool Pool** — Registry of available tool classes passed to ``Assistant``

Tool Types
----------

BaseAideForgeTool (Sync)
^^^^^^^^^^^^^^^^^^^^^^^^

Simple synchronous tools. Implement ``_run()``:

.. code-block:: python

   from aideforge.tools import BaseAideForgeTool
   from pydantic import BaseModel

   class EchoTool(BaseAideForgeTool):
       name: str = "echo"
       description: str = "Echo back the input: {message}"

       class Config(BaseModel):
           message: str

       def _run(self, message: str, **kwargs) -> str:
           return f"Echo: {message}"

* **Description templating** — ``{message}`` in description replaced with
  ``self.model_dump()`` values via ``update_description()``
* **Pydantic config** — Define ``Config`` inner class for validation

AideForgeStructuredTool (Structured Input)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Tools with explicit argument schema. Best for LLM function calling:

.. code-block:: python

   from aideforge.tools import AideForgeStructuredTool
   from pydantic import BaseModel

   class SearchInput(BaseModel):
       query: str
       max_results: int = 5

   class WebSearchTool(AideForgeStructuredTool):
       name: str = "web_search"
       description: str = "Search the web for {query}"
       args_schema: type = SearchInput

       def _run(self, query: str, max_results: int = 5, **kwargs) -> str:
           # Implementation here
           return f"Results for '{query}'"

* **``args_schema``** — Pydantic model defining tool parameters
* **Automatic schema** — LangChain generates OpenAPI schema for LLM

BaseAsyncTool (Async-First)
^^^^^^^^^^^^^^^^^^^^^^^^^^^

For I/O-bound operations (HTTP, file system, subprocesses). Implement
``_arun()``; ``_run()`` bridges sync contexts automatically:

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

Bundle a tool class with default configuration:

.. code-block:: python

   from aideforge.tools import PreconfiguredTool, BaseAideForgeTool

   class GreetTool(BaseAideForgeTool):
       name: str = "greet"
       description: str = "Greet {name} in {language}"

       class Config:
           name: str
           language: str = "English"

       def _run(self, name: str, language: str = "English", **kwargs) -> str:
           greetings = {"English": "Hello", "Spanish": "Hola", "French": "Bonjour"}
           return f"{greetings.get(language, 'Hello')} {name}!"

   # Pre-configure with defaults
   spanish_greeter = PreconfiguredTool(
       tool=GreetTool,
       config={"language": "Spanish"}
   )

   # Add to tool pool
   assistant = Assistant(tool_pool=[spanish_greeter])

When agent uses ``greet`` tool, ``language`` defaults to "Spanish" unless
overridden in agent's ``ToolConfig``.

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

Fields:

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

Pass tool classes, ``PreconfiguredTool`` instances, or callables to
``Assistant(tool_pool=[...])``:

.. code-block:: python

   from aideforge.assistant import Assistant
   from aideforge.tools import PreconfiguredTool, BaseAideForgeTool
   from langchain_core.tools import StructuredTool

   class MyTool(BaseAideForgeTool):
       name: str = "my_tool"
       description: str = "Does something"
       def _run(self, **kwargs): ...

   def ad_hoc_func(x: int) -> int:
       return x * 2

   assistant = Assistant(
       tool_pool=[
           MyTool,                              # Class
           PreconfiguredTool(MyTool, {"opt": 1}),  # Pre-configured
           StructuredTool.from_function(ad_hoc_func),  # Function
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
     - Use agent's ``default_tool_policy`` (default)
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

Runtime policy changes via ``/tool`` command:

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
       path: str = Field(default=".", description="Directory to list")
       show_hidden: bool = Field(default=False, description="Include hidden files")
       max_entries: int = Field(default=100, description="Maximum entries to return")

   class ListDirTool(BaseAideForgeTool):
       name: str = "list_dir"
       description: str = "List files in {path} (hidden: {show_hidden})"
       args_schema: type = ListDirConfig

       def _run(
           self,
           path: str = ".",
           show_hidden: bool = False,
           max_entries: int = 100,
           **kwargs
       ) -> str:
           p = Path(path).expanduser().resolve()
           if not p.exists():
               return f"Error: Path '{path}' does not exist"
           if not p.is_dir():
               return f"Error: '{path}' is not a directory"

           entries = []
           for entry in sorted(p.iterdir(), key=lambda e: e.name):
               if not show_hidden and entry.name.startswith("."):
                   continue
               if len(entries) >= max_entries:
                   break
               prefix = "📁 " if entry.is_dir() else "📄 "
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
         max_entries: 50

Best Practices
--------------

* **Use ``BaseAsyncTool`` for I/O** — Network, filesystem, subprocess calls
* **Use ``AideForgeStructuredTool`` for LLM-called tools** — Explicit schema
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