Storage
=======

AideForge uses a **pluggable storage abstraction** for persisting structs
(agents, settings, themes, sessions, etc.), resources, and agent checkpoints.
The ``AbstractStorage`` interface defines the contract; built-in
implementations include ``FileSystemStorage`` and ``MemoryStorage``.

Architecture
------------

* **``AbstractStorage``** — Abstract base class (sync + async methods)
* **``FileSystemStorage``** — JSON/YAML files with multi-path search & merge
* **``MemoryStorage``** — In-memory dict (testing, ephemeral use)
* **``BaseStruct``** — Pydantic models with storage metadata (``kind``, ``kinds``, ``storage_name``)
* **``BaseIncrementalStruct``** — Event-sourced structs (JSONL lines)
* **Checkpoint stores** — LangGraph ``SqliteSaver`` / ``InMemorySaver`` for agent state

Struct Storage Model
--------------------

Each ``BaseStruct`` subclass declares its storage identity:

.. code-block:: python

   class AgentConfig(BaseStruct):
       kind: Literal["agent"] = "agent"      # Singular type identifier
       version: Literal[1] = 1               # Schema version
       name: str                             # Instance name

       # Metadata (class variables)
       scope: ClassVar[Literal["global"]] = "global"
       storage_name: ClassVar[str] = "{struct.name}"
       kinds: ClassVar[Literal["agents"]] = "agents"  # Collection directory

* **``kind``** — Singular type (e.g., ``"agent"``, ``"theme"``)
* **``kinds``** — Collection directory name (e.g., ``"agents"``, ``"themes"``)
* **``storage_name``** — Format string for instance filename (interpolated with struct)
* **``scope``** — ``"global"`` (shared) or ``"user"`` (per-user, not yet implemented)

FileSystemStorage
-----------------

Persists structs as JSON or YAML files with **multi-path search and deep-merge**.

Search Paths
^^^^^^^^^^^^

Configured via ``struct_paths`` (list of directories):

.. code-block:: python

   storage = FileSystemStorage(
       struct_paths=[
           "./aideforge",           # Project-local (highest priority)
           "~/.aideforge",          # User config
           "/etc/aideforge",        # System config
       ],
       struct_format="json"         # or "yaml", "yml"
   )

When retrieving, **all matching files across paths are deep-merged**, with
the first path having highest precedence. This enables layering:
project overrides user overrides system.

File Format
^^^^^^^^^^^

* **Snapshot structs** — Single JSON/YAML file (``agent.json``, ``theme.yaml``)
* **Incremental structs** — JSONL (``session.jsonl``) or YAML multi-doc (``---``)

Directory Layout
^^^^^^^^^^^^^^^^

.. code-block:: text

   ~/.aideforge/
   ├── agents/
   │   ├── code_reviewer.json
   │   └── researcher.json
   ├── themes/
   │   ├── default.json
   │   └── dracula.yaml
   ├── settings/
   │   ├── assistant.json
   │   └── ui.json
   ├── sessions/
   │   └── abc123.jsonl          # incremental
   ├── checkpoints/
   │   └── checkpoint.db         # SQLite (LangGraph)
   └── resources/
       └── instructions/
           └── guidelines.md

Struct Naming
^^^^^^^^^^^^^

Files named via ``storage_name`` template:

* ``AgentConfig`` → ``{name}.json`` in ``agents/``
* ``Theme`` → ``{name}.json`` in ``themes/``
* ``AssistantSettings`` → ``assistant.json`` in ``settings/``

Custom structs define their own ``kinds`` and ``storage_name``.

Merging Behavior
^^^^^^^^^^^^^^^^

``_load_struct_merged()`` loads all matching files (all extensions) and
deep-merges with **first-found wins**:

.. code-block:: python

   # Project ./aideforge/agents/reviewer.json (priority 1)
   { "name": "reviewer", "system_prompt": "Project prompt" }

   # User ~/.aideforge/agents/reviewer.json (priority 2)
   { "name": "reviewer", "system_prompt": "User prompt", "tools": {...} }

   # Result:
   { "name": "reviewer",
     "system_prompt": "Project prompt",  # from priority 1
     "tools": {...} }                    # from priority 2

Incremental Storage
^^^^^^^^^^^^^^^^^^^

Structs with ``storage_mode = "incremental"`` (e.g., ``SessionState``)
append events as JSONL lines:

.. code-block:: json
   :force:

   {"kind": "session", "version": 1, "name": "abc123", ...}
   {"event_type": "change-property", "property": "input_count", "new_value": 1}
   {"event_type": "change-property", "property": "history", "new_value": [...]}

On load, base struct validated, then events replayed in order.

Resources
^^^^^^^^^

Arbitrary files (markdown, text, binary) stored under ``resources/``:

.. code-block:: python

   storage.store_resource("instructions/guidelines.md", "# Guidelines\n...")
   content = storage.retrieve_resource("instructions/guidelines.md")

Used by agents via ``Content(path="instructions/guidelines.md")`` in resources.

Checkpoint Store
^^^^^^^^^^^^^^^^

If ``langgraph-checkpoint-sqlite`` installed, creates ``checkpoint.db``:

.. code-block:: python

   store = storage.get_checkpoint_store()  # SqliteSaver
   # Used by AgentRuntime for LangGraph checkpointing

Async: ``await storage.aget_checkpoint_store()`` → ``AsyncSqliteSaver``.

MemoryStorage
-------------

In-memory implementation for testing and ephemeral use:

.. code-block:: python

   from aideforge.storage import MemoryStorage

   storage = MemoryStorage()
   assistant = Assistant(storage=storage)

* **Shared class-level state** — All instances share ``_structs``, ``_resources``
* **No persistence** — Data lost on process exit
* **Fast** — No I/O overhead
* **Checkpoints** — Uses ``InMemorySaver`` if LangGraph available

Usage
-----

Default Storage
^^^^^^^^^^^^^^^

``Assistant`` defaults to ``FileSystemStorage`` with platform-appropriate paths:

.. code-block:: python

   from aideforge.assistant import Assistant

   assistant = Assistant()  # Uses default FileSystemStorage

Custom Storage
^^^^^^^^^^^^^^

.. code-block:: python

   from aideforge.assistant import Assistant
   from aideforge.storage import FileSystemStorage, MemoryStorage

   # Custom paths
   storage = FileSystemStorage(
       struct_paths=["/custom/path", "~/.myapp"],
       struct_format="yaml"
   )
   assistant = Assistant(storage=storage)

   # Testing
   assistant = Assistant(storage=MemoryStorage())

Programmatic Access
^^^^^^^^^^^^^^^^^^^

.. code-block:: python

   # Store struct
   assistant.storage.store_struct(agent_config)

   # Retrieve struct
   config = assistant.storage.retrieve_struct(AgentConfig, "code_reviewer")

   # List structs
   names = assistant.storage.list_structs(AgentConfig)  # ["code_reviewer", "researcher"]

   # Resources
   assistant.storage.store_resource("docs/api.md", "# API\n...")
   text = assistant.storage.retrieve_resource("docs/api.md")

   # Async versions
   config = await assistant.storage.aretrieve_struct(AgentConfig, "code_reviewer")
   names = await assistant.storage.alist_structs(AgentConfig)

Settings Integration
^^^^^^^^^^^^^^^^^^^^

``SettingsGroup`` uses storage to load persisted settings on startup:

.. code-block:: python

   settings = SettingsGroup(storage=storage)
   settings.register(AssistantSettings())  # Register defaults
   # Loads from storage automatically

Creating Custom Storage
-----------------------

Implement ``AbstractStorage``:

.. code-block:: python

   from aideforge.abc.storage import AbstractStorage
   from aideforge.structs.abc import BaseStruct
   from typing import TypeVar

   StructT = TypeVar("StructT", bound=BaseStruct)

   class DatabaseStorage(AbstractStorage):
       def __init__(self, connection_string: str):
           self.conn = connect(connection_string)

       def retrieve_struct(self, struct_type, struct_name=None, *, ignore_failure=False):
           row = self.conn.query("SELECT data FROM structs WHERE kind=? AND name=?",
                                 struct_type.kinds, struct_name)
           if row:
               return struct_type.model_validate_json(row["data"])
           if ignore_failure:
               return None
           raise FileNotFoundError(...)

       def store_struct(self, struct, struct_name=None, *, ignore_failure=False):
           self.conn.execute("UPSERT INTO structs (kind, name, data) VALUES (?, ?, ?)",
                             struct.kinds, struct_name or struct.storage_name, struct.model_dump_json())

       def list_structs(self, struct_type):
           return [row["name"] for row in
                   self.conn.query("SELECT name FROM structs WHERE kind=?", struct_type.kinds)]

       def retrieve_resource(self, path, *, mode="t", ignore_failure=False):
           # ...
           pass

       def store_resource(self, path, content, *, ignore_failure=False):
           # ...
           pass

       def store_struct_increment(self, struct, increment, *, struct_name=None, ignore_failure=False):
           # Append event to event log table
           pass

       def get_checkpoint_store(self, store_id=None):
           # Return custom checkpoint implementation
           pass

       # Lifecycle
       def prepare(self):
           self.conn.connect()

       def cleanup(self):
           self.conn.close()

   # Use it
   assistant = Assistant(storage=DatabaseStorage("postgresql://..."))

Best Practices
--------------

* **Use ``FileSystemStorage`` for production** — Durable, inspectable, version-controllable
* **Layer paths** — Project > User > System for config override hierarchy
* **Use ``MemoryStorage`` for tests** — Fast, isolated, no cleanup needed
* **Prefer JSON for incremental** — JSONL is line-oriented, append-friendly
* **Register structs early** — ``SettingsGroup`` loads from storage on registration
* **Handle ``ignore_failure``** — Return ``None`` vs raise based on flag

See Also
--------

* :doc:`structs` — ``BaseStruct``, ``BaseIncrementalStruct``, storage metadata
* :doc:`agents` — Agent config persistence
* :doc:`settings` — Settings storage and layering
* :doc:`themes` — Theme persistence
* :doc:`api/aideforge.abc.storage` — ``AbstractStorage`` API reference
* :doc:`api/aideforge.storage.filesystem` — ``FileSystemStorage`` API reference
* :doc:`api/aideforge.storage.memory` — ``MemoryStorage`` API reference
