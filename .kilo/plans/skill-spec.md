# AideForge Skills Specification

This specification defines how Agent Skills (following
[agentskills.io](https://agentskills.io/specification)) are integrated into
AideForge, including policy controls for skills and their scripts.

---

## 1. Skill Structure

A skill is a directory conforming to the agentskills.io specification:

```
skill-name/
├── SKILL.md          # Required: metadata + instructions (YAML frontmatter + Markdown)
├── scripts/          # Optional: executable code (Python, Bash, JavaScript, etc.)
├── references/       # Optional: documentation (REFERENCE.md, FORMS.md, etc.)
├── assets/           # Optional: static resources (templates, images, data files)
└── ...               # Any additional files or directories
```

### 1.1 SKILL.md Frontmatter

Required fields (per agentskills.io):

| Field | Required | Description |
|-------|----------|-------------|
| `name` | Yes | Skill identifier (lowercase, numbers, hyphens; 1-64 chars; matches directory name) |
| `description` | Yes | What the skill does and when to use it |
| `license` | No | License name or reference |
| `compatibility` | No | Environment requirements |
| `metadata` | No | Arbitrary key-value mapping (string → string) |

**Example SKILL.md:**
```markdown
---
name: pdf-processing
description: Extracts text and tables from PDF files, fills PDF forms, and merges multiple PDFs. Use when working with PDF documents or when the user mentions PDFs, forms, or document extraction.
license: MIT
compatibility: Requires Python 3.10+ and pypdf library
metadata:
  author: aideforge-team
  version: "1.2"
---
# PDF Processing Skill

## Overview

This skill provides comprehensive PDF manipulation capabilities...

## Scripts

- `extract-text.py`: Extract plain text from PDF files
- `fill-form.py`: Fill PDF form fields with provided data

### Usage of `extract-text`

...

##

See [the reference guide](references/REFERENCE.md) for details.

...

Run the extraction script:
scripts/extract-text.py
```

---

## 2. Policy Model

AideForge uses **ToolPolicy** to control access to skills and their scripts
at multiple levels.

```
ToolPolicy = INHERIT | ALLOW | ASK | DENY
```

### 2.1 Skill and Script Execution Policies

Skill policies are configured at multiple levels, and there are always two
separate permission checks:

1. **Skill permission** – whether the skill itself is allowed to be used.
2. **Script execution permission** – whether scripts included in the skill
   are allowed to be executed.

Each permission can have one of three values of `ToolPolicy`.

Script execution is only relevant if the skill itself is ultimately allowed.
If the skill is denied, its scripts cannot be executed either.

If the skill permission is set to `ask`, the user is prompted for
confirmation. Once approved, the script execution policy becomes relevant
and determines whether script execution is allowed, denied, or requires a
separate confirmation. (In tool terms "ALWAYS" or "REJECT")

**Permission persistence:**
- A skill permission granted through an `ask` decision remains valid until
  the end of the session.
- Script execution permissions offer more granular options, similar to tool
  permissions (see the relevant section later in this document).
- Skill permissions can also be changed at any point during a session using
  commands.

### 2.2 Skill Usage Policy Levels (Priority Order: Highest → Lowest)

1. **Agent + skill level policy** — `AgentState.skills.<skill_name>.policy`
2. **Agent level policy** — `AgentState.default_skill_policy`
3. **Global skill policy** — `SkillSettings.default_policy`
4. **Hardcoded fallback** — `ALLOW`

### 2.3 Script Execution Policy Levels (Priority Order: Highest → Lowest)

The following rules apply only if the relevant skill is currently enabled.

1. **Agent + skill level policy** — `AgentState.skills.<skill_name>.script_policy`
2. **Agent level policy** — `AgentState.default_skill_script_policy`
3. **Global skill policy** — `SkillSettings.default_script_policy`
4. **Hardcoded fallback** — `ASK`

### 2.4 Policy Semantics

| Policy | Behavior |
|--------|----------|
| `INHERIT` | Resolve to next level in priority chain |
| `ALLOW` | Skill/script executes without prompting |
| `ASK` | Prompt user for approval before each execution |
| `DENY` | Skill/script blocked; execution fails immediately |

---

## 3. Configuration

### 3.1 Global Settings: SkillSettings

Domain: `skills`

SkillSettings must be part of AssistantSettings. As such it is a derivative of
BaseModel and not BaseStruct (Similarly to DisplaySettings)

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `enabled` | bool | `True` | Enable/disable skills system globally |
| `default_policy` | ToolPolicy | `allow` | Global default policy for skills |
| `default_script_policy` | ToolPolicy | `ASK` | Global default policy for skills scripts |

### 3.2 Agent Configuration: AgentConfig

Extensions to `AgentConfig`:

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `skills` | dict[str, SkillConfig] | `{}` | Configured skills for this agent (policy info only) |
| `default_skill_policy` | ToolPolicy | `INHERIT` | Default policy for skills not explicitly configured |
| `default_skill_script_policy` | ToolPolicy | `INHERIT` | Default policy for skill script running not explicitly configured |

### 3.3 Agent Runtime State: AgentState

Since skills are treated as regular tools at runtime, no additional
fields are needed in the AgentState. Skill tools have names prefixed with
`_skill_` and are stored in the same structures as regular tools (e.g.
`_skill_pdf-processing`).

Permission policies for skill scripts are also stored in `tool_policy`,
using the following naming convention: `_skill_pdf-processing.extract-text`

---

## 4. Skill Discovery & Loading

### 4.1 Storage

Skills are always stored like other resources in the storage backend:

- Path: `skills/{skill_name}/` (global scope)
- Each skill directory contains `SKILL.md`, `scripts/`, `references/`, `assets/`, etc.
- Storage backend handles persistence (filesystem, database, etc.)

### 4.2 Skill Loading Process

During startup, the system reads the metadata of all skills and creates a
skill tool from it (The metadata in the form of SkillMetadata is added
to the SkillManager tool configuration).
To prevent collision, skill tool names are created as: `_skill_{NAME}`

When the agent is instantiated, these tools are passed to it alongside
the other tools.

### 4.3 SkillMetadata (Internal Representation)

The following structure defines the configuration data required for skill tools.
This information is extracted from the frontmatter of the SKILL.md file.

```python
class SkillMetadata(BaseStruct):
    kind: Literal["skill"] = "skill"
    version: Literal[1] = 1
    name: str                    # From SKILL.md name
    description: str             # From SKILL.md description
```

Additional fields are also supported. All metadata from the frontmatter
will be included, but only the relevant fields will be passed to the model.
The additional fields will not be exposed to the model but can be inspected
using the `/tool` command.

---

## 5. Runtime Behavior

### 5.1 Skill Manager Tool

The **Skill Manager** is a special tool that handles skill operations:

- Configurable with SkillMetadata
- Grants read access to skill files when the model decides to use a skill
- Executes scripts with policy enforcement
- Loads skill content progressively

### 5.2 Skill Activation (Progressive Disclosure)

1. **Discovery** (startup): Model receives skill `name` and `description`
   from frontmatter
2. **Activation** (on use): Model decides to use a skill → Skill Manager loads
   full `SKILL.md` body into context
3. **Resources** (on demand): Model requests specific files → Skill Manager
   loads `references/`, `assets/`, etc. as needed
4. **Scripts** (on demand): Model requests certain scripts to be executed

### 5.3 Detailed Runtime Flow

When needed, the model calls the skill tool to request more details. One of
the tool's responsibilities is to provide a detailed description, which
is specified in the SKILL.md body.

At this point, the Skill Manager reads the SKILL.md file and passes its
non-metadata content to the model.

Based on what it reads, the model can request additional documents or ask
for a script to be executed and its output to be returned.

The skill tool provides the requested documents and executes scripts if
execution is enabled (per policy).

### 5.4 Script Invocation Flow

```
Model requests script execution via Skill Manager
                    │
                    ▼
Resolve effective policy (priority chain §2.3)
                    │
                    ├── DENY → Reject immediately, return error
                    │
                    ├── ALLOW → Execute script, return result
                    │
                    └── ASK → Prompt user for approval
                                  │
                                  └── support ApprovalDecision options
```

For approval decisions & policy persistence see ApprovalDecision enum in
aideforge/agent/types.py

---

## 6. API / User Controls

### 6.1 Settings Commands

No extra commands have to be created, if SkillSettings has been implemented,
/settings command will support it automatically. (/settings command has not
been defined, yet)

### 6.2 Skill Command

| Command | Description |
|---------|-------------|
| `/skill list` | List currently available skills with effective policies |
| `/skill allow <name>` | Allow skill in current session |
| `/skill deny <name>` | Deny skill in current session |
| `/skill ask <name>` | Ask for permission each invocation |
| `/skill reset <name>` | Reset to agent default |
| `/skill allow-all [<skill name>]` | Allow all skills or scripts for a skill |
| `/skill deny-all [<skill name>]` | Deny all skills or scripts for a skill |
| `/skill ask-all [<skill name>]` | Ask for all skills or scripts for a skill |
| `/skill reset-all [<skill name>]` | Reset all skills or scripts for a skill |

The `name` can be either the skill name or the skill name concatenated with
the script name using a `.` character (e.g. `pdf-processor.extract_text`).
An asterisk (`*`) in place of the script name represents all scripts.

If `skill name` is an asterisk (`*`) change affects every scripts:

    /skill allow-all *

### 6.3 Runtime Approval Prompts

Skill approval requests need their own prompt strings beyond the tool one.
One for the skill and one for the scripts.

When a skill requires approval (`ASK` policy), the user sees by default (`PromptSettings.skill`):

```
Permission required:
  skill: pdf-processing
```

When a script requires approval (`ASK` policy), the user sees by default
(`PromptSettings.script`):

```
Permission required:
  skill: pdf-processing
  script: extract-text
  args: {"file_path": "/path/to/doc.pdf"}

y[es], n[o], a[lways], ar[always run], aas[always all scripts], ...
? 
```

---

## 7. Validation

Skills are validated on load:

1. **Directory structure** — Contains `SKILL.md`
2. **Frontmatter schema** — Required fields present, constraints met
3. **Name match** — `SKILL.md` `name` matches directory name

Invalid skills are skipped with a warning; they do not block agent startup.

---

## 8. Open Questions (Out of Scope for v1)

1. **Resource limits** — CPU/memory/time limits for script execution
2. **Sandboxing** — Isolate script execution (containers, WASM)

---

## 9. References

- [agentskills.io Specification](https://agentskills.io/specification)
- [AideForge ToolPolicy](../src/aideforge/tools/__init__.py)
- [AideForge AgentConfig](../src/aideforge/structs/agent.py)
- [AideForge Settings](../src/aideforge/structs/settings.py)
