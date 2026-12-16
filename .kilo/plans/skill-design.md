# AideForge Skills Implementation Design

This document describes the architectural design for implementing Skills support in AideForge, down to the module, class, and function level, strictly following the specification in `.kilo/plans/skill-spec.md`.

---

## Overview

Skills are implemented as:
1. **SkillMetadata** - Minimal config struct (BaseStruct) with `name` and `description` from SKILL.md frontmatter, with optional extra fields.
2. **SkillConfig** - Agent-level skill configuration containing policy info only (in AgentConfig)
3. **SkillTool** - A tool that handles skill operations (loading, script execution, progressive disclosure)
4. **SkillManager** - Service class in `aideforge/skill_manager.py` handling skill lifecycle (discovery, loading, validation)
5. **Subpermission System** - Generic mechanism in AgentRuntime for tools to have sub-permissions (e.g., `_skill_name:script_path` or 'shell:git push')
6. **Policy Integration** - Reuses existing `ToolPolicy` with `_skill_{name}` and `_skill_{name}:{script_path}` naming convention
7. **Commands** - New `/skill` command for runtime policy management

**Key spec constraints:**
- No `ScriptMetadata` class - scripts are files in `scripts/` discovered at runtime
- SkillMetadata only has `name` and `description` (from frontmatter)
- SkillConfig in AgentConfig contains policy info only
- Skills do not provide tools; SkillTool is the single tool interface, which can be configured to the skill
- Script policies use dynamic naming convention based on discovered script files
- Skill management initiated from Assistant, not Blueprint
- Docstrings are numpy variant and mandatory in every functions. Do not forget, that type alternatives in numpy docstring format looks as follows: "int, str or None" and PEP604 is used only in annotations.
- Annotation is mandatory in every function parameters and output. Use PEP604 pipe unions

---

## File Structure Changes

### New Files

| File | Purpose |
|------|---------|
| `src/aideforge/structs/skill.py` | SkillMetadata struct, SkillConfig, skill loading/validation |
| `src/aideforge/skill_manager.py` | SkillManager service - skill lifecycle (discovery, loading, script discovery) |
| `src/aideforge/tools/skill.py` | SkillTool implementation (tool interface for model) |
| `src/aideforge/commands/skill.py` | `/skill` command implementation |

### Modified Files

| File | Changes |
|------|---------|
| `src/aideforge/structs/agent.py` | Add `skills` (dict[str, SkillConfig]), `default_skill_policy`, `default_skill_script_policy` to AgentConfig |
| `src/aideforge/structs/settings.py` | Add SkillSettings to AssistantSettings (as BaseModel), add prompt templates |
| `src/aideforge/structs/session.py` | No changes (policies use existing tool_policy with prefixed names) |
| `src/aideforge/agent/blueprint.py` | Accept pre-loaded skills from Assistant, create SkillTool, pass to agent |
| `src/aideforge/agent/runtime.py` | **Subpermission system** - generic tool sub-permission resolution; policy resolution for prefixed skill tools |
| `src/aideforge/assistant.py` | **Skill management entry point** - load skills via SkillManager, create SkillTool, pass to Blueprint |
| `src/aideforge/commands/__init__.py` | Auto-discovers new SkillCommand |

---

## Detailed Module Design

---

### 1. `src/aideforge/structs/skill.py` (NEW)

**Purpose**: Define SkillMetadata struct, SkillConfig, and skill loading/validation logic.

#### Classes

```python
class SkillMetadata(BaseStruct):
    """Minimal configuration data for skill tools, extracted from SKILL.md frontmatter.
    
    Per spec §4.3: only name and description are required. Additional frontmatter
    fields are stored but not all passed to the model.
    """
    model_config = ConfigDict(extra="allow")

    kind: Literal["skill"] = "skill"
    version: Literal[1] = 1
    name: str                    # From SKILL.md name
    description: str             # From SKILL.md description

    # Metadata
    scope: ClassVar[Literal["global"]] = "global"
    storage_name: ClassVar[str] = "{struct.name}"
    kinds: ClassVar[Literal["skills"]] = "skills"
```

```python
class SkillConfig(BaseModel):
    """Agent-level skill configuration (policy info only).
    
    Per spec §3.2: AgentConfig.skills is dict[str, SkillConfig].
    Contains only policy information for this agent.
    """
    policy: ToolPolicy = ToolPolicy.INHERIT
    script_policy: ToolPolicy = ToolPolicy.INHERIT
    scripts: dict[str, ToolPolicy] = Field(default_factory=dict)
```

#### Functions

```python
def load_skill_from_storage(storage: AbstractStorage, skill_name: str) -> SkillMetadata | None:
    """Load skill directory from storage, parse SKILL.md, return SkillMetadata.
    
    Per spec §4.1, §7:
    1. Check if skills/{skill_name}/SKILL.md exists
    2. Read and parse frontmatter (yaml) + body (markdown)
    3. Validate: directory structure, required fields (name, description), name match
    4. Construct SkillMetadata with frontmatter fields (including the non-validated ones)
    5. Return SkillMetadata or None (with warning logged)
    """
```

```python
def list_available_skills(storage: AbstractStorage) -> list[str]:
    """List all skill directories in storage.
    
    Per spec §4.1: Path is skills/{skill_name}/ (global scope).
    """
    # storage.list_structs(SkillMetadata) or scan skills/ directory
```

```python
def parse_skill_markdown(content: str) -> tuple[dict, str]:
    """Parse SKILL.md content into (frontmatter_dict, body_markdown)."""
    # Split on --- delimiters, parse YAML frontmatter
```

```python
def discover_skill_scripts(storage: AbstractStorage, skill_name: str) -> list[str]:
    """Discover script files in skills/{skill_name}/scripts/ directory.
    
    Returns list of script names (filenames without extension).
    Used for policy naming convention and script execution.
    """
    # List files in skills/{skill_name}/scripts/ via storage
    # Return basenames without extension
```

---

### 2. `src/aideforge/skill_manager.py` (NEW)

**Purpose**: Skill lifecycle management - discovery, loading, validation, script discovery. This is a **service class**, not a tool. Used by Assistant during initialization.

#### Class: `SkillManager`

**Responsibilities:**
- Owns the storage reference for skill-related operations
- Discovers all available skills from storage on initialization
- Parses and validates SKILL.md files (structure, required fields, name matching)
- Discovers script files within each skill's `scripts/` directory
- Provides read access to skill content (body, resources) for progressive disclosure
- Executes skill scripts via subprocess with timeout and output capture
- Caches loaded skills and discovered scripts for efficient repeated access

**Public Interface:**

| Method | Purpose |
|--------|---------|
| `load_all_skills()` | Discovers all skills from storage, loads metadata, discovers scripts. Returns dict of skill_name -> SkillMetadata. Called once during Assistant initialization. |
| `get_skill(skill_name)` | Returns SkillMetadata for a given skill name, or None if not loaded. |
| `get_skill_scripts(skill_name)` | Returns list of discovered script names for a skill. |
| `get_all_skills()` | Returns copy of all loaded skills metadata. |
| `get_all_skill_scripts()` | Returns copy of all skill-to-scripts mappings. |
| `validate_skill(skill_name)` | Checks if a skill exists and was loaded successfully. |
| `read_skill_body(skill_name)` | Reads the SKILL.md file from storage, returns only the markdown body (without frontmatter). Used for progressive disclosure activation step. |
| `read_skill_resource(skill_name, resource_path)` | Reads any file from the skill directory (references/, assets/, etc.). Used for progressive disclosure resource step. |
| `execute_script(skill_name, script_name, args)` | Executes a script file from the skill's scripts/ directory via subprocess. Passes args as JSON via stdin. Returns dict with stdout, stderr, returncode. Handles timeouts and errors. |

**Internal State:**
- `_skills: dict[str, SkillMetadata]` - loaded skill metadata keyed by skill name
- `_skill_scripts: dict[str, list[str]]` - discovered script names per skill
- `_storage: AbstractStorage` - storage backend for all file operations

**Error Handling:**
- Invalid SKILL.md (missing frontmatter, missing required fields, name mismatch) → log warning, skip skill
- Missing script file → return error dict with appropriate returncode
- Subprocess timeout → kill process, return error with timeout indication
- Storage errors → propagate or return None based on method contract

---

### 3. `src/aideforge/tools/skill.py` (NEW)

**Purpose**: SkillTool - the tool interface that the model calls. Thin wrapper that delegates all operations to SkillManager.

#### Class: `SkillTool(BaseAideForgeTool)`

**Configuration:**
- Receives a `SkillManager` instance via tool config (injected by Assistant during tool creation)

**Tool Definition:**
- `name`: "skill_tool"
- `description`: Describes available actions (load_skill, read_resource, run_script, list_skills) and when to use each. Mentions that skill names are discovered at startup.
- `args_schema`: Defined with action enum and optional parameters per action

**Arguments Schema:**
- `action`: Enum["load_skill", "read_resource", "run_script", "list_skills"]
- `skill_name`: string (required for all actions)
- `resource_path`: string (required for read_resource)
- `script_name`: string (required for run_script)
- `script_args`: dict (optional for run_script, passed as JSON to script)

**Behavior:**
- All methods are async (`_arun`); `_run` delegates to asyncio.run for sync compatibility
- Each action maps to a private async method that calls the corresponding SkillManager method
- No policy enforcement in the tool itself - AgentRuntime handles that via interrupt mechanism
- Errors from SkillManager are propagated as exceptions (caught by runtime, returned to model)
- `list_skills` returns list of dicts with name and description for discovery phase

**Action Details:**

| Action | SkillManager Call | Return Value |
|--------|-------------------|--------------|
| `load_skill` | `read_skill_body(skill_name)` | Markdown body string |
| `read_resource` | `read_skill_resource(skill_name, resource_path)` | File content string |
| `run_script` | `execute_script(skill_name, script_name, script_args)` | Dict with stdout, stderr, returncode |
| `list_skills` | `get_all_skills()` | List[{"name": str, "description": str}] |

---

### 4. `src/aideforge/structs/agent.py` (MODIFY)

**Changes to `AgentConfig`:**

Add three new fields:
- `skills: dict[str, SkillConfig]` - Agent-level skill policy configuration (empty by default)
- `default_skill_policy: ToolPolicy` - Default for skills not explicitly configured (INHERIT)
- `default_skill_script_policy: ToolPolicy` - Default for skill scripts not explicitly configured (INHERIT)

**Import:** Add `from .skill import SkillConfig` at top.

**Note:** SkillConfig contains `policy` (for the skill tool), `script_policy` (default for all scripts in skills), and `scripts` (per-script overrides). The actual script policy resolution at runtime uses the subpermission naming convention in tool_policy.

---

### 5. `src/aideforge/structs/settings.py` (MODIFY)

**Changes to `AssistantSettings`:**

Add `SkillSettings` as a nested BaseModel (not BaseStruct, per spec):
- `enabled: bool = True` - Global skills system toggle
- `default_policy: ToolPolicy = ALLOW` - Global default for skill access
- `default_script_policy: ToolPolicy = ASK` - Global default for script execution

Embed in AssistantSettings as `skills: SkillSettings = Field(default_factory=SkillSettings)`

**Changes to `PromptSettings`:**

Add two new prompt templates:
- `skill`: Template for skill access approval prompts (shows skill name)
- `script`: Template for script execution approval prompts (shows skill, script, args)

Both follow the pattern specified in spec §6.3 with appropriate decision options.

---

### 6. `src/aideforge/agent/blueprint.py` (MODIFY)

**Key Design Change:** Blueprint no longer loads skills from storage. Skills and SkillManager are passed from Assistant.

**Constructor Changes:**
- Add optional `skills: dict[str, SkillMetadata]` parameter (pre-loaded from Assistant)
- Add optional `skill_manager: SkillManager` parameter (injected from Assistant)
- Store both as instance attributes

**`_prepare_tools()` Changes:**
- If skills dict and skill_manager are provided, create a SkillTool instance with the skill_manager in its config
- Add SkillTool to the tools list returned to runtime
- If no skills provided, no SkillTool is created (graceful degradation)

**Rationale:** Separates skill discovery (Assistant responsibility) from agent tool preparation (Blueprint responsibility). Allows multiple agents to share the same SkillManager instance.

---

### 7. `src/aideforge/agent/runtime.py` (MODIFY - Major)

**Major Change:** Generic **Subpermission System** for tools to have sub-permissions (reusable beyond skills).

#### Subpermission System Design

**Concept:** Tools can have "subpermissions" - named sub-operations that each have their own policy. The naming convention is `parent_tool.subpermission`. This is generic and not skill-specific.

**Data Structures:**
- `_tool_subpermissions: dict[str, list[str]]` - Maps parent tool name to list of registered subpermission names
- Existing `tool_policy: dict[str, ToolPolicy]` stores policies for both parent tools and subpermissions using the compound name

**Initialization (in `__init__`):**
- Initialize empty `_tool_subpermissions` dict
- For each skill in `config.skills`, ensure tool_policy entry exists for the skill tool (`_skill_{name}`) and apply the skill's configured policy
- Subpermissions for scripts are NOT pre-registered here - they are discovered at runtime when SkillTool is first used

**Policy Resolution Methods:**

| Method | Responsibility |
|--------|----------------|
| `resolve_tool_policy(tool_name)` | Entry point. If tool_name contains '.', splits and delegates to `resolve_subpermission_policy`. Otherwise calls `resolve_parent_tool_policy`. |
| `resolve_parent_tool_policy(tool_name)` | Resolves policy for a parent tool: runtime policy → tool config policy → global default_tool_policy → fallback ASK |
| `resolve_subpermission_policy(parent, subpermission)` | Resolves policy for a subpermission: runtime policy for compound name → parent-specific default → agent default_subpermission_policy → global default (SkillSettings.default_script_policy for skills) → fallback ASK |

**Subpermission Registration:**
- `register_subpermissions(parent_tool, subpermissions_list)` - Called by SkillTool on first use to register discovered scripts. Creates tool_policy entries for each subpermission initialized to INHERIT.

**Prompt Template Selection:**
- New method `_get_approval_prompt_template(tool_name)` selects appropriate prompt from DisplaySettings:
  - `_skill_*` without dot → `prompt.skill`
  - `_skill_*` with dot → `prompt.script`
  - Other tools → `prompt.tool`

**Integration with `aprompt_processor`:**
- Replace direct `tool_policy` lookups with `resolve_tool_policy(tool_name)`
- Use `_get_approval_prompt_template` when yielding ActionRequest for approval
- Existing ApprovalDecision handling (ALWAYS, ALWAYS_ALL_TOOLS, etc.) works unchanged with compound tool names

---

### 8. `src/aideforge/assistant.py` (MODIFY - Major)

**Skill Management Entry Point:** Assistant owns skill discovery and SkillManager lifecycle.

**`__init__` Changes:**
1. After storage initialization, create `SkillManager(self._storage)`
2. Call `skill_manager.load_all_skills()` to populate `_skills` dict
3. If skills exist, create SkillTool with SkillManager in config
4. Add SkillTool to `tool_pool` (create tool_pool if None)
5. Store SkillManager and skills dict as instance attributes (`_skill_manager`, `_skills`)

**Agent Blueprint Creation:**
- When creating/refreshing agent blueprints (in `_get_current_agent` or similar), pass `skills=self._skills` and `skill_manager=self._skill_manager` to the blueprint constructor
- This ensures all agents share the same SkillManager instance and skill metadata

**Session Handling:**
- Skills are global (per spec), so no per-session skill state needed
- Policies are stored in AgentState.tool_policy (existing mechanism)
- No changes to session save/load required

---

### 9. `src/aideforge/commands/skill.py` (NEW)

**Purpose**: Runtime skill policy management commands per spec §6.2.

#### Class: `SkillCommand(BaseCommand)`

**Command Structure:**
- Main command: `/skill`
- Subcommands for individual policy changes: `allow`, `deny`, `ask`, `reset` (each takes a name argument)
- Subcommands for bulk changes: `allow-all`, `deny-all`, `ask-all`, `reset-all` (optional skill name, defaults to `*`)

**Name Format:**
- Skill only: `skill-name` → maps to tool `_skill_skill-name`
- Skill + script: `skill-name.script-name` → maps to tool `_skill_skill-name.script-name`
- Wildcard: `*` in bulk commands affects all skills/scripts

**Implementation Approach:**
- Each subcommand method calls a helper that translates the name to the tool_policy key format
- Helper uses `agent.set_tool_policy(tool_name, policy)` which updates runtime policy
- Bulk commands iterate over agent's tool_policy keys matching the prefix pattern
- `list_skills` displays skills with their effective policies by calling `agent.resolve_tool_policy()` for each skill and its scripts

**Integration:**
- Auto-discovered by commands/__init__.py via existing mechanism
- Accesses current agent via `self._assistant.current_agent`
- Accesses SkillManager via `self._assistant._skill_manager` for script discovery

---

### 10. `src/aideforge/commands/__init__.py` (MODIFY)

No code changes needed - the existing `_import_commands()` function automatically discovers the new SkillCommand class.

---

## Data Flow Summary

### Skill Discovery (Startup - Assistant)
```
Assistant.__init__
  → SkillManager(storage).load_all_skills()
    → storage.list_structs(SkillMetadata)
    → load_skill_from_storage() for each
      → Read skills/{name}/SKILL.md
      → Parse frontmatter + validate (§7)
      → Return SkillMetadata
    → discover_skill_scripts() for each skill
      → List skills/{name}/scripts/ files
  → Create SkillTool with SkillManager instance
  → Add SkillTool to tool_pool
  → Pass skills dict + SkillManager to AgentBlueprint
```

### Agent Blueprint
```
AgentBlueprint.__init__(skills=..., skill_manager=...)
  → _prepare_tools()
    → Create SkillTool with SkillManager (already created by Assistant)
    → Add to tools list
  → instantiate() → AgentRuntime with config.skills (policy info)
```

### Agent Runtime
```
AgentRuntime.__init__
  → Initialize tool_policy for skills from config.skills
  → Initialize subpermission system (empty _tool_subpermissions)
  → Subpermissions registered on first SkillTool use
```

### Skill Activation (Runtime)
```
Model calls skill_tool with action="load_skill", skill_name="pdf-processing"
  → SkillTool._arun("load_skill", "pdf-processing")
    → skill_manager.read_skill_body("pdf-processing")
    → Returns SKILL.md body
  → AgentRuntime interrupt handling checks tool_policy["_skill_pdf-processing"]
    → resolve_tool_policy() → checks runtime → agent config → global → fallback ALLOW
```

### Script Execution (Runtime)
```
Model calls skill_tool with action="run_script", skill_name="pdf-processing", script_name="extract-text"
  → SkillTool._arun("run_script", ...)
    → skill_manager.execute_script(...)
  → AgentRuntime interrupt handling checks tool_policy["_skill_pdf-processing.extract-text"]
    → resolve_tool_policy() → subpermission chain → fallback ASK
```

---

## Validation Plan

### Unit Tests

| Test | Location |
|------|----------|
| SkillMetadata validation from frontmatter | `tests/unit/structs/test_skill.py` |
| Skill loading with missing/invalid SKILL.md | `tests/unit/structs/test_skill.py` |
| SkillManager.load_all_skills() | `tests/unit/test_skill_manager.py` |
| SkillManager script discovery | `tests/unit/test_skill_manager.py` |
| Policy resolution (parent + subpermission) | `tests/unit/agent/test_runtime_policy.py` |
| SkillTool actions (load, read, run, list) | `tests/unit/tools/test_skill.py` |
| SkillCommand policy setting | `tests/unit/commands/test_skill.py` |

### Integration Tests

| Test | Location |
|------|----------|
| Skill loaded from storage, available to agent | `tests/integration/test_skills.py` |
| Progressive disclosure: metadata → body → resources → scripts | `tests/integration/test_skills.py` |
| Script execution triggers approval prompt with correct template | `tests/integration/test_skills.py` |
| Global SkillSettings.default_script_policy = ASK blocks scripts by default | `tests/integration/test_skills.py` |
| `/skill` commands modify tool_policy correctly | `tests/integration/test_skills.py` |
| Policy persists across session save/load | `tests/integration/test_skills.py` |
| Skill DENY blocks script execution even if script ALLOW | `tests/integration/test_skills.py` |
| Subpermission system works for non-skill tools | `tests/integration/test_skills.py` |

---

## Open Design Questions

1. **SkillSettings access in AgentRuntime**: How does `AgentRuntime` access global `SkillSettings`? 
   - Option A: Pass via `AgentSetup` (add `skill_settings` field)
   - Option B: Store resolved defaults in `AgentConfig` during blueprint instantiation
   - Option C: Access via `Assistant` reference

2. **Script execution sandboxing**: Using `subprocess.run()` - out of scope for v1.

3. **Skill tool description for LLM**: SkillTool needs clear description with available actions.

4. **Storage path for skills**: Spec says `skills/{skill_name}/` (global scope). Confirm `SkillMetadata.kinds = "skills"` and `scope = "global"`.

5. **Error handling for missing skills**: `load_skill_from_storage` returns `None` with warning.

---

## Implementation Order

| Phase | Tasks |
|-------|-------|
| 1 | Create `structs/skill.py` with `SkillMetadata`, `SkillConfig`, loading/discovery functions |
| 2 | Create `skill_manager.py` with `SkillManager` service class |
| 3 | Add skill fields to `AgentConfig` in `structs/agent.py` |
| 4 | Add `SkillSettings` to `AssistantSettings` and prompt templates in `structs/settings.py` |
| 5 | Implement `SkillTool` in `tools/skill.py` |
| 6 | Update `AgentRuntime` with generic subpermission system |
| 7 | Update `AgentBlueprint` to accept skills + SkillManager from Assistant |
| 8 | Update `Assistant` to initialize SkillManager, load skills, create SkillTool |
| 9 | Add `SkillCommand` in `commands/skill.py` |
| 10 | Write tests |

---

## References

- Spec: `.kilo/plans/skill-spec.md`
- Existing patterns: `AgentBlueprint._prepare_tools`, `AgentRuntime.set_tool_policy`, `ToolPolicy`
- agentskills.io Specification