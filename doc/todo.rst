Roadmap and Ideas
=================

This document outlines planned features, areas for future consideration, and
refactoring tasks. Items in the **Roadmap** are prioritized for implementation
before the first stable release. **Items to Consider** require further analysis
before commitment. **Refactoring** tasks are code quality improvements planned
before stabilization.

Roadmap
-------

Core Features
^^^^^^^^^^^^^

* **Enhanced Documentation** — Migrate to reStructuredText/Sphinx for
  professional documentation
* **Default Commands & Settings** — Built-in command framework with
  configurable defaults
* **Default Tools** — Core toolset available out of the box
* **Skill System** — Plugin architecture for domain-specific capabilities
* **MCP Support** — Model Context Protocol integration
* **Stored Prompts** — Persistent, reusable prompt templates
* **CLI Enhancements** — Improved command-line experience
* **Web Interface** — Browser-based interaction option
* **History Management** — Session history persistence and querying
* **Context Management** — Token-aware context handling and optimization

Items to Consider
-----------------

These features require further design analysis before implementation:

* **Knowledge Base System** — Long-term memory and document retrieval
* **Memory Management** — Conversation memory strategies and retention
* **API Key Management** — Secure model credential handling from the UI
* **Lifecycle Management** — Component initialization and cleanup protocols
* **Hook System** — Extensible event hooks with associated commands
* **Background Prompt Processing** — Non-blocking prompt handling
* **Help Agent** — Documentation assistant (system message vs. RAG approach)
* **UI Polish** — Animations, transitions, and visual enhancements

Refactoring
-----------

Code quality improvements targeted before stable release:

* **Synchron solution** - Synchron solution has been only partly implemented.
* **Consistent Result Status** — All successful results use ``status="OK"``
  discriminator
* **Event Registration** — Unified event system with validation in
  ``FileSystemStorage``
* **YAML Configuration** — Fix type conversion issues (JSON works natively
  with Pydantic)
* **Context Manager** — Ensure proper updates on model changes
* **Unified Error Messages** — Consistent error formatting and handling
* **Storage Singleton** — Convert storage to singleton pattern
* **Model Selection** — Refactor model selection logic

Enhanced Interface
------------------

Interactive Commands
^^^^^^^^^^^^^^^^^^^^

Separate assistant-level logic from interface-specific implementation:

* Simple input/prompt handling
* Inline selection (e.g., on/off toggles)
* Filterable selection boxes

Prompting
^^^^^^^^^

* Adopt ``prompt_toolkit`` for advanced line editing and completion

Layout System
^^^^^^^^^^^^^

* **Status Bar** — Configurable content via settings
* **Terminal Output** —
  * Indentation support
  * Maximum height constraints
* **Window Title** — Configurable via settings

Scroll Management on Resize
^^^^^^^^^^^^^^^^^^^^^^^^^^^

Configurable feature for handling scrolled content during terminal resize:

1. Render renderables to string buffer and store
2. Truncate buffer as needed
3. Output to stdio

On resize:

1. Restart from last rendered position
2. Strip formatting, split into lines
3. Evaluate line lengths vs. pane width to determine visible renderables

Reference implementation approach:

.. code-block:: python

   from io import StringIO
   from rich.ansi import AnsiDecoder
   from rich.console import Console

   buffer = StringIO()
   console = Console(file=buffer, force_terminal=True, ...)
   console.print("Hello [blue]world[/]!")
   console.print({"foo": "bar"})
   console.print("Test", style="red")

   result = buffer.getvalue()
   decoder = AnsiDecoder()
   text = decoder.decode(result)
   for line in text:
       print(f"[{line.plain}]")

Visual Enhancements
^^^^^^^^^^^^^^^^^^^

* Spinners and progress bars
* Borders and separation lines
* Logo and ASCII art
* Icon support

Keyboard Shortcuts
^^^^^^^^^^^^^^^^^^

Optional keyboard shortcut system for power users.

Component Lifecycle Management
------------------------------

* **Async Context Manager Protocol** — ``__aenter__``/``__aexit__`` support
* **Lifecycle Manager** — Registry with cleanup callbacks on async loop exit
* **Reference Counting** —
  * "Singleton" pattern: multiple storage objects share cleanup
  * Cleanup decrements refcount; prepare increments
  * Final cleanup triggers on last leave

Memory and Knowledge Base
-------------------------

Memory Management
^^^^^^^^^^^^^^^^^

* Collection triggers and strategies
* Search approach: RAG vs. alternatives

Knowledge Base Management
^^^^^^^^^^^^^^^^^^^^^^^^^

Features:

* Named knowledge bases
* Background indexing
* External index creation (outside assistant runtime)
* Agent configuration references KB names
* Concurrent multiple KB support
* Full-text search via SQLite
* Semantic search via ChromaDB

Subcommands:

* ``add`` — Index file or directory
* ``remove`` — Remove file from KB
* ``list`` — List KB contents
* ``refresh`` — Reindex KB
* ``load`` — Load existing KB
* ``new`` — Create new KB
* ``clear`` — Remove all knowledge bases

Model Changes
-------------

* Context management updates for new model limits
* Token limit handling: absolute vs. percentage-based strategies

Tools
-----

Local Tools
^^^^^^^^^^^

General shell execution is excluded due to security risk. Planned safe
operations:

* File listing
* File reading (full and chunked with line ranges, negative indices)
* Structured extraction (functions, classes, etc.)
* Search utilities (sed, grep, awk-style)
* File metadata (status, line counts, etc.)

Web Tools
^^^^^^^^^

* Playwright support for browser automation

Commands
--------

* ``/clear`` — Clear session history
  * ``all`` (default) — Clear all messages
  * ``[FROM] COUNT/PERCENT`` — Clear N messages from FROM or start
* ``/compact`` — Summarize context into shorter form
* ``/context`` — Manage context files or show token usage
  * ``info`` (default) — Show context statistics
  * *TBD*: add/remove files, clear all
* ``/editor`` — Open ``$EDITOR`` for prompt composition (interface-dependent)
* ``/history`` —
  * ``stats`` — Show history statistics
  * ``clear [[FROM] COUNT/PERCENT]`` — Clear history entries
* ``/mcp`` —
  * ``list`` (default) — List available MCPs
  * ``enable NAME`` — Enable MCP
  * ``disable NAME`` — Disable MCP
* ``/model`` —
  * ``list`` (default) — List available models
  * ``use NAME`` — Switch to model
  * ``swap`` — Toggle to previous model
* ``/session`` —
  * ``id`` (default) — Show current session ID
  * ``list`` — List available sessions
  * ``load ID`` — Load session
  * ``export FILENAME`` — Export session (interface-dependent)
  * ``import FILENAME`` — Import session (interface-dependent)
  * ``new`` — New session with same system message
  * ``branch [STEPBACK]`` — Fork session, stepping back N user messages
  * ``swap`` — Switch to previous session
* ``/tool`` —
  * ``list`` (default) — List available tools
  * ``allow NAME`` — Allow tool in session
  * ``deny NAME`` — Deny tool in session
  * ``ask NAME`` — Prompt for permission
  * ``reset NAME`` — Restore default permission
  * ``xx-all`` — Bulk operations (allow/deny/ask/reset)
* ``/usage`` — Show session token usage per model
  * ``details`` (default) — Detailed breakdown
