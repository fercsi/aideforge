Themes
======

AideForge uses a **theme system** to control terminal colors and text styles.
Themes define how different UI elements are rendered — prompts, responses,
tool calls, errors, and more.

Themes are built on **Rich** (the terminal formatting library) and map
AideForge's semantic style names to Rich-compatible style strings.

Overview
--------

* **``TextStyle``** — Individual style definition (color, background, bold,
  italic, decoration)
* **``TextStyles``** — Collection of styles for all UI elements
* **``Theme``** — Named theme containing a ``TextStyles`` instance
* **``theme_collection``** — Built-in theme registry (default, monochrome)
* **Storage** — Custom themes persisted via ``FileSystemStorage``

Color Formats
-------------

Each color attribute accepts:

* **Integer** — 0–255 (256-color palette) or 0–15 (16-color palette)
* **Hex string** — ``"#rrggbb"`` (true color, 24-bit)
* **Named color** — Rich color names (e.g., ``"bright_yellow"``, ``"cyan"``,
  ``"white"``, ``"bright_black"``)
* **``None``** — No color (inherit terminal default)

``TextStyle`` attributes:
* ``color`` — Foreground color
* ``bgcolor`` — Background color
* ``bold`` — Bold weight
* ``italic`` — Italic
* ``decoration`` — ``underline``, ``overline``, ``line-through``, ``double-line``
* ``custom`` — Additional Rich style attributes (dict)

Style Categories
----------------

``TextStyles`` groups styles by UI function:

Input Styles
^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Attribute
     - Description
   * - ``prompt_string``
     - Main prompt (shown before user input)
   * - ``tool_prompt_string``
     - Tool approval prompt
   * - ``input``
     - User's typed input text
   * - ``tool_input``
     - Tool argument display

Assistant Styles
^^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Attribute
     - Description
   * - ``welcome_message``
     - Agent welcome message on switch
   * - ``llm_thinking``
     - LLM reasoning/thinking output
   * - ``llm_id``
     - LLM message identifiers
   * - ``llm_tool_call``
     - Tool calls made by LLM
   * - ``llm_tool_output``
     - Tool results returned to LLM
   * - ``response``
     - LLM's final response text

Output Styles
^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Attribute
     - Description
   * - ``output``
     - General command/output text
   * - ``output_error``
     - Command execution errors

Application Styles
^^^^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Attribute
     - Description
   * - ``warning``
     - Application warnings
   * - ``error``
     - Application errors

Built-in Themes
---------------

Default Theme
^^^^^^^^^^^^^

Colorful, accessible theme with semantic coloring:

.. code-block:: python

   Theme(
       name="default",
       text_styles={
           "welcome_message": {"color": "bright_yellow"},
           "tool_prompt_string": {"color": "bright_cyan"},
           "llm_id": {"color": "white"},
           "llm_thinking": {"color": "bright_black"},
           "llm_tool_call": {"color": "cyan"},
           "llm_tool_output": {"color": "cyan"},
           "response": {"color": "bright_yellow"},
           "output_error": {"color": "bright_white"},
           "error": {"color": "bright_red"},
       },
   )

Monochrome Theme
^^^^^^^^^^^^^^^^

No colors — pure text for compatibility or preference:

.. code-block:: python

   Theme(
       name="monochrome",
       text_styles={},
   )

Using Themes
------------

Via Settings (Recommended)
^^^^^^^^^^^^^^^^^^^^^^^^^^

Set the active theme in ``UiSettings``:

.. code-block:: python

   from aideforge.assistant import Assistant
   from aideforge.structs.settings import UiSettings

   assistant = Assistant(
       settings=UiSettings(theme="default")  # or "monochrome"
   )

Or change at runtime via slash command:

.. code-block:: text

   /settings set theme monochrome
   /settings set theme default

List available themes:

.. code-block:: text

   /settings get theme
   # Or programmatically:
   settings.get_themes()  # ["default", "monochrome", "my_custom"]

Custom Themes
^^^^^^^^^^^^^

Create a theme programmatically:

.. code-block:: python

   from aideforge.structs.theme import Theme, TextStyle, DecorationType

   my_theme = Theme(
       name="dracula",
       text_styles={
           "prompt_string": TextStyle(color="#f8f8f2", bold=True),
           "input": TextStyle(color="#f8f8f2"),
           "response": TextStyle(color="#50fa7b"),
           "llm_thinking": TextStyle(color="#6272a4", italic=True),
           "llm_tool_call": TextStyle(color="#bd93f9"),
           "llm_tool_output": TextStyle(color="#ffb86c"),
           "error": TextStyle(color="#ff5555", bold=True),
           "warning": TextStyle(color="#ffb86c"),
           "output_error": TextStyle(color="#ff5555", bgcolor="#282a36"),
           "welcome_message": TextStyle(color="#f1fa8c", bold=True),
           "tool_prompt_string": TextStyle(color="#8be9fd", bold=True),
       },
   )

   # Register with assistant
   assistant.settings.register(my_theme)
   assistant.settings.set_theme("dracula")

Persist to storage (survives restarts):

.. code-block:: python

   # Save to filesystem storage
   assistant.storage.store_struct(my_theme)

   # Later: loads automatically on startup

YAML Configuration
^^^^^^^^^^^^^^^^^^

Save as ``~/.aideforge/themes/dracula.yaml``:

.. code-block:: yaml

   kind: theme
   version: 1
   name: dracula
   text_styles:
     prompt_string:
       color: "#f8f8f2"
       bold: true
     input:
       color: "#f8f8f2"
     response:
       color: "#50fa7b"
     llm_thinking:
       color: "#6272a4"
       italic: true
     llm_tool_call:
       color: "#bd93f9"
     llm_tool_output:
       color: "#ffb86c"
     error:
       color: "#ff5555"
       bold: true
     warning:
       color: "#ffb86c"
     output_error:
       color: "#ff5555"
       bgcolor: "#282a36"
     welcome_message:
       color: "#f1fa8c"
       bold: true
     tool_prompt_string:
       color: "#8be9fd"
       bold: true

Theme Resolution
----------------

Themes are resolved in priority order:

1. **Runtime override** — Set via ``/settings set theme`` or
   ``settings.set_theme()``
2. **UiSettings** — ``theme`` field in ``AssistantSettings``/``UiSettings``
3. **Storage** — Persisted ``Theme`` structs in ``FileSystemStorage``
4. **Built-in collection** — ``theme_collection`` (default, monochrome)

The active theme is applied to the terminal via ``Terminal.set_theme()``
when the CLI starts or when the theme setting changes.

Programmatic Access
-------------------

.. code-block:: python

   from aideforge.structs.theme import theme_collection, Theme
   from aideforge.structs.settings import SettingsGroup

   # List built-in themes
   list(theme_collection.keys())  # ["default", "monochrome"]

   # Get a theme
   theme = theme_collection["default"]

   # Access via settings
   settings = SettingsGroup(storage=storage)
   theme = settings.get_theme("default")      # by name
   theme = settings.get_theme()               # current UI theme

   # Apply to terminal
   terminal.set_theme(theme)

Extending Styles
----------------

Add custom style attributes via ``custom`` dict (passed to Rich):

.. code-block:: python

   TextStyle(
       color="white",
       custom={"blink": True, "strike": True}  # Rich supports blink, strike, etc.
   )

Rich style names: ``bold``, ``dim``, ``italic``, ``underline``, ``blink``,
``blink2``, ``reverse``, ``conceal``, ``strike``, ``frame``, ``encircle``,
``overline``.

See Also
--------

* :doc:`settings` — ``UiSettings``, ``/settings`` command
* :doc:`structs` — ``Theme``, ``TextStyle``, ``TextStyles`` API reference
* :doc:`storage` — Persisting custom themes
* `Rich Style Documentation <https://rich.readthedocs.io/en/stable/style.html>`_