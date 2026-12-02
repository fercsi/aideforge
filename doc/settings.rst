Settings
========

AideForge uses a **domain-based settings system** where configuration is
organized into named domains (``assistant``, ``ui``, etc.). Each domain is a
Pydantic model with automatic persistence via the storage backend.

Architecture
------------

* **``BaseSettings``** — Base class with domain, storage integration, auto-persist
* **``SettingsGroup``** — Container managing multiple domains, dot-path access
* **Domains** — ``assistant`` (behavior), ``ui`` (interface), extensible
* **Auto-persist** — Attribute changes written to storage immediately
* **Special handlers** — Custom logic for complex settings (e.g., themes)

Domains
-------

assistant (``AssistantSettings``)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Controls core assistant behavior.

.. list-table::
   :header-rows: 1
   :widths: 25 15 60

   * - Field
     - Type
     - Description
   * - ``domain``
     - ``Literal["assistant"]``
     - Domain identifier (fixed)
   * - ``history``
     - ``HistorySettings``
     - Command history configuration
   * - ``llm``
     - ``LlmConfig``
     - Default LLM configuration (required)

``HistorySettings``:

.. list-table::
   :header-rows: 1
   :widths: 25 15 60

   * - Field
     - Type
     - Description
   * - ``path``
     - ``str | None``
     - History file path (``None`` = no persistence)
   * - ``size``
     - ``int | None``
     - Max entries (``None`` = infinite, default: 1000)

ui (``UiSettings``)
^^^^^^^^^^^^^^^^^^^

Controls terminal interface appearance and behavior.

.. list-table::
   :header-rows: 1
   :widths: 25 15 60

   * - Field
     - Type
     - Description
   * - ``domain``
     - ``Literal["ui"]``
     - Domain identifier (fixed)
   * - ``theme``
     - ``str``
     - Active theme name (default: ``"default"``)
   * - ``display``
     - ``DisplaySettings``
     - Prompt strings and display options

``DisplaySettings``:

.. list-table::
   :header-rows: 1
   :widths: 25 15 60

   * - Field
     - Type
     - Description
   * - ``prompt_string``
     - ``str``
     - Main prompt template (default: ``"@[{agent}]> "``)
   * - ``tool_prompt_string``
     - ``str``
     - Tool approval prompt template
   * - ``tool_prompt_error_string``
     - ``str``
     - Error prompt for invalid approval input
   * - ``thinking``
     - ``ThinkingOption``
     - LLM thinking display mode (default: ``OFF``)
   * - ``show_warnings``
     - ``bool``
     - Display application warnings (default: ``False``)

``ThinkingOption``:

* ``OFF`` — No thinking output
* ``TEXT`` — Show reasoning text only
* ``TOOL`` — Show tool calls only
* ``ALL`` — Show reasoning + tool calls
* ``DETAILS`` — All above + message IDs, tool output

See :doc:`templates` for prompt string variables. See :doc:`cli` for tool
approval dialog variables.

SettingsGroup
-------------

``SettingsGroup`` aggregates domains and provides unified access:

.. code-block:: python

   from aideforge.structs.settings import SettingsGroup, UiSettings, AssistantSettings
   from aideforge.storage import FileSystemStorage

   storage = FileSystemStorage(struct_paths=["~/.aideforge"])
   settings = SettingsGroup(storage=storage)

   # Register domains
   settings.register(AssistantSettings(llm=llm_config))
   settings.register(UiSettings())

   # Access via attribute
   theme = settings.ui.theme

   # Access via subscription (dot-path)
   prompt = settings["display.prompt_string"]
   prompt = settings["display", "prompt_string"]

   # Modify (auto-persists to storage)
   settings["display.prompt_string"] = "{time:hm} {agent}@{model}> "
   settings["ui.theme"] = "dracula"

   # Get with default
   size = settings.get("history.size", 500)

   # List available options
   settings.get_options("ui.theme")        # ["default", "monochrome", "dracula"]
   settings.get_options("display.thinking") # ThinkingOption enum values
   settings.get_options()                   # ["assistant", "ui", "display", "history", ...]

Special Handlers
^^^^^^^^^^^^^^^^

Certain keys have custom logic via handlers:

.. list-table::
   :header-rows: 1
   :widths: 20 40 40

   * - Key
     - Get Options
     - Set Handler
   * - ``theme`` / ``ui.theme``
     - Lists built-in + stored themes
     - Loads theme from storage, registers it

Registration
^^^^^^^^^^^^

.. code-block:: python

   settings.register(settings_obj, override=False, ignore_failure=False)

* ``override=True`` — Replace existing domain
* ``ignore_failure=True`` — Silently skip if domain exists

Auto-Persistence
----------------

When a settings attribute is modified, it **automatically persists** to storage:

.. code-block:: python

   settings["display.prompt_string"] = "> "
   # Immediately calls storage.store_struct(ui_settings)

This requires:
1. ``SettingsGroup`` initialized with ``storage``
2. Settings instance registered with ``set_storage()`` (done by ``register``)
3. Field is a model field (not in ``type_fields``: ``kind``, ``version``, ``domain``)

To disable auto-persist, don't pass storage to ``SettingsGroup``.

Creating Custom Settings
------------------------

Define a new domain by subclassing ``BaseSettings``:

.. code-block:: python

   from aideforge.structs.settings import BaseSettings, serializable_settings
   from pydantic import Field

   @serializable_settings("myplugin")
   class MyPluginSettings(BaseSettings):
       domain: Literal["myplugin"] = "myplugin"
       api_key: str = Field(default="", description="API key for service")
       timeout: int = Field(default=30, description="Request timeout")
       enabled: bool = Field(default=True)

Register with assistant:

.. code-block:: python

   from aideforge.assistant import Assistant

   assistant = Assistant()
   assistant.settings.register(MyPluginSettings(api_key="secret"))

Access in code:

.. code-block:: python

   api_key = assistant.settings["myplugin.api_key"]
   assistant.settings["myplugin.timeout"] = 60

The ``@serializable_settings`` decorator registers the class for dynamic
validation via ``validate_settings()`` (used when loading from storage).

Settings via CLI (``/settings`` command)
----------------------------------------

.. code-block:: text

   /settings list                    # List all settings with descriptions
   /settings get                     # Show all current values
   /settings get ui.theme            # Get specific value
   /settings get display.prompt_string
   /settings set ui.theme dracula    # Set value (persists)
   /settings set display.prompt_string "{time:hm} {agent}> "
   /settings get_options ui.theme    # Show available themes
   /settings get_options display.thinking  # Show ThinkingOption values

Programmatic Defaults
---------------------

Assistant loads defaults in order:

1. **Hard-coded defaults** — Field defaults in model definitions
2. **Constructor args** — Passed to ``Assistant(settings=...)``
3. **Storage** — Persisted structs loaded on ``SettingsGroup`` init
4. **Runtime changes** — Via ``/settings`` or programmatic ``settings[...] = ...``

Example: Custom defaults at startup:

.. code-block:: python

   from aideforge.assistant import Assistant
   from aideforge.structs.settings import UiSettings, DisplaySettings, ThinkingOption
   from aideforge.structs.llm import LlmConfig
   from aideforge.storage import FileSystemStorage

   ui = UiSettings(
       theme="dracula",
       display=DisplaySettings(
           prompt_string="{time:hm} {agent}@{model}> ",
           tool_prompt_string="Tool: {tool}\nArgs: {args:pretty,2}\n[y/n/a] ",
           thinking=ThinkingOption.ALL,
           show_warnings=True,
       ),
   )

   assistant = Assistant(
       llm=LlmConfig(provider="openai", model="gpt-4o"),
       settings=ui,
       storage=FileSystemStorage(struct_paths=["~/.myapp"]),
   )

YAML Configuration
------------------

Settings persist as YAML/JSON in storage directory:

.. code-block:: yaml
   :caption: ~/.aideforge/settings/ui.yaml

   kind: settings
   version: 1
   domain: ui
   theme: dracula
   display:
     prompt_string: "{time:hm} {agent}@{model}> "
     tool_prompt_string: |
       Tool: {tool}
       Args: {args:pretty,2}
       Approve? [y/n/a] >
     tool_prompt_error_string: "Invalid. [y/n/a] "
     thinking: "all"
     show_warnings: true

.. code-block:: yaml
   :caption: ~/.aideforge/settings/assistant.yaml

   kind: settings
   version: 1
   domain: assistant
   history:
     path: "~/.aideforge/history.txt"
     size: 1000
   llm:
     provider: openai
     model: gpt-4o-mini
     temperature: 0.7

Best Practices
--------------

* **Use domains** — Group related settings (don't put everything in ``ui``)
* **Register early** — Call ``register()`` before accessing settings
* **Provide storage** — Enable persistence for production use
* **Use ``get()`` for optional** — Avoid ``KeyError`` for missing nested paths
* **Validate via ``get_options()``** — Show users valid values in UI
* **Decorate custom domains** — Use ``@serializable_settings`` for storage loading

See Also
--------

* :doc:`structs` — ``BaseSettings``, ``AssistantSettings``, ``UiSettings``, ``DisplaySettings``, ``HistorySettings``
* :doc:`themes` — Theme setting and custom themes
* :doc:`templates` — Prompt string variables
* :doc:`cli` — Tool approval prompt configuration
* :doc:`storage` — Persistence backend
* :doc:`commands` — ``/settings`` command reference
* :doc:`api/aideforge.structs.settings` — Full API reference
