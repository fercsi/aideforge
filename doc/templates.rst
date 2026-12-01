Templates
=========

The template system provides a lightweight string interpolation mechanism for
embedding runtime values into prompts, status lines, and approval dialogs.
Templates use **single-brace placeholders** (``{variable}``) with optional
**format specifiers** (``{variable:format}``).

Architecture
------------

* **``TemplateResolver``** (abstract base) — Interface for resolving variables
* **``Assistant``** — Implements ``TemplateResolver`` with built-in resolvers
* **``render_template()``** — Public method to evaluate a template string
* **Extension resolvers** — Additional ``TemplateResolver`` instances passed
  at call time for contextual variables (e.g., tool approval prompts)

Template Syntax
---------------

Placeholders
^^^^^^^^^^^^

.. code-block:: text

   {variable}          # Simple variable
   {variable:format}   # Variable with format specifier

* **Single braces** ``{...}`` are evaluated
* **Double braces** ``{{`` and ``}}`` are escaped to literal ``{`` and ``}``
* **Format specifier** follows a colon (``:``) — no spaces
* **Unknown variables** raise ``ValueError`` (except in extension resolvers
  which must return ``None`` for unsupported variables)

Built-in Variables
------------------

Session Variables
^^^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Placeholder
     - Description
   * - ``{session_id}``
     - Current session's unique identifier
   * - ``{sn}``
     - Serial number of the current input (1-based)

Agent Variables
^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Placeholder
     - Description
   * - ``{agent}``
     - Name of the currently active agent
   * - ``{model}``
     - Name of the model used by the current agent
   * - ``{model_provider}``
     - Provider name of the current agent's model

Context Variables
^^^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Placeholder
     - Description
   * - ``{context}``
     - Current context size (default: auto-format)
   * - ``{context:a}``
     - Auto-format: bytes if <10k, else kB (default)
   * - ``{context:b}``
     - Size in bytes (e.g., ``8192B``)
   * - ``{context:k}``
     - Size in kilobytes (e.g., ``8.0kB``)
   * - ``{context:%}``
     - Percentage of max input tokens (e.g., ``42%``)

Token Variables
^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Placeholder
     - Description
   * - ``{tokens}``
     - Last output tokens (auto-format)
   * - ``{tokens:oa}``
     - Output tokens, auto-format (default)
   * - ``{tokens:ob}``
     - Output tokens in bytes
   * - ``{tokens:ok}``
     - Output tokens in kB
   * - ``{tokens:ia}``
     - Input tokens, auto-format
   * - ``{tokens:ib}`` / ``{tokens:ik}``
     - Input tokens in bytes / kB
   * - ``{tokens:ta}``
     - Total tokens, auto-format
   * - ``{tokens:tb}`` / ``{tokens:tk}``
     - Total tokens in bytes / kB
   * - ``{tokens:ra}``
     - Reasoning tokens, auto-format
   * - ``{tokens:rb}`` / ``{tokens:rk}``
     - Reasoning tokens in bytes / kB

Date/Time Variables
^^^^^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Placeholder
     - Description
   * - ``{time}`` / ``{time:hm}``
     - Current time in ``HH:MM`` format
   * - ``{time:hms}``
     - Current time in ``HH:MM:SS`` format
   * - ``{date}`` / ``{date:ymd}``
     - Current date in ``YYYY-MM-DD`` format
   * - ``{date:md}``
     - Current date in ``MM-DD`` format

All times are **local time** (system timezone).

Usage Examples
--------------

Prompt String Configuration
^^^^^^^^^^^^^^^^^^^^^^^^^^^

The assistant's prompt string (shown before user input) supports templates:

.. code-block:: python

   assistant = Assistant(
       ...,
       settings=AssistantSettings(
           prompt_string="{time:hm} {agent}@{model}> "
       )
   )
   # Renders: "14:32 code_reviewer@gpt-4> "

Status Bar
^^^^^^^^^^

.. code-block:: python

   status_template = (
       " {agent} | {model} | ctx: {context:%} | "
       "tokens: {tokens:oa} | {date} {time:hms} "
   )
   rendered = assistant.render_template(status_template)
   # " code_reviewer | gpt-4 | ctx: 42% | tokens: 1.2kB | 2026-01-15 14:32:45 "

Agent Welcome Message
^^^^^^^^^^^^^^^^^^^^^

In agent configuration (YAML):

.. code-block:: yaml

   welcome_message: |
     Welcome to {agent}!
     Model: {model} ({model_provider})
     Session: {session_id} (input #{sn})
     Context limit: {context:k} / {context:b} available
     Current time: {time:hms}

Action Approval Prompts
^^^^^^^^^^^^^^^^^^^^^^^

When a tool requires approval, the prompt uses a **``PsActionResolver``**
extension with tool-specific variables:

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - Placeholder
     - Description
   * - ``{tool}``
     - Name of the tool requesting approval
   * - ``{args}`` / ``{args:min}``
     - Arguments as compact string (default)
   * - ``{args:pretty}``
     - Multi-line ``key = value`` format
   * - ``{args:pretty,4}``
     - Pretty format with 4-space indentation
   * - ``{args:json}``
     - JSON with default indentation
   * - ``{args:json,2}``
     - JSON with 2-space indentation

Configuration example:

.. code-block:: python

   settings = AssistantSettings(
       tool_prompt_string=(
           "Tool: {tool}\n"
           "Arguments:\n{args:pretty,2}\n"
           "Approve? [y/n] "
       )
   )

Creating Custom Resolvers
-------------------------

Implement ``TemplateResolver`` to add domain-specific variables:

.. code-block:: python

   from aideforge.abc.assistant import TemplateResolver
   from datetime import datetime

   class ProjectResolver(TemplateResolver):
       """Resolve project-specific template variables."""

       def __init__(self, project_root: Path):
           self.project_root = project_root

       def resolve(self, name: str, fmt: str) -> str | None:
           if name == "project":
               if fmt == "name":
                   return self.project_root.name
               if fmt == "path":
                   return str(self.project_root)
               return self.project_root.name  # default
           if name == "git":
               if fmt == "branch":
                   return self._get_git_branch()
               if fmt == "commit":
                   return self._get_git_commit()
           return None  # Important: return None for unknown variables

       def _get_git_branch(self) -> str:
           # ... implementation ...
           return "main"

       def _get_git_commit(self) -> str:
           # ... implementation ...
           return "abc1234"

   # Usage
   resolver = ProjectResolver(Path.cwd())
   rendered = assistant.render_template(
       "Project: {project:name} | Branch: {git:branch}", resolver
   )
   # "Project: myapp | Branch: main"

**Key rules for custom resolvers:**

1. **Never raise** for unknown variables — return ``None``
2. **Handle empty format** (``fmt == ""``) as default
3. **Return ``str``** or ``None`` — no other types
4. **Stateless preferred** — avoid side effects in ``resolve()``

Programmatic API
----------------

.. code-block:: python

   # Basic rendering
   result = assistant.render_template("Hello {agent}!")

   # With extension resolvers (evaluated in order, first match wins)
   result = assistant.render_template(
       "{agent} | {custom_var}",
       custom_resolver1, custom_resolver2, ...
   )

   # Direct resolver access (used internally)
   value = assistant.resolve("model", "")  # "gpt-4"
   value = assistant.resolve("time", "hms")  # "14:32:45"

Error Handling
--------------

* ``ValueError`` raised for unknown variables when **no resolver handles it**
* Extension resolvers **must return ``None``** (not raise) for unsupported vars
* Built-in resolvers cover all documented variables — ``ValueError`` only for
  typos or truly unknown placeholders

Integration Points
------------------

Templates are evaluated in:

1. **``AssistantSettings.prompt_string``** — Main input prompt
2. **``AssistantSettings.tool_prompt_string``** — Tool approval dialog
3. **``AgentConfig.welcome_message``** — Agent activation message
4. **Custom code** via ``assistant.render_template()``

The ``PsActionResolver`` is automatically injected for tool approval prompts
and provides ``{tool}`` and ``{args}`` variables.

See Also
--------

* :doc:`agents` — Agent configuration (welcome_message)
* :doc:`settings` — Assistant settings (prompt_string, tool_prompt_string)
* :doc:`cli` — CLI integration and action approval flow