# Better Onboarding Agent Plan

## Overview

We aim to create a **Claude Code Agent** system that automates the creation of "Better Onboarding" journey maps for documentation repositories. This system will clone a target documentation repository and generate a structured journey map based on Krystal Higgins' "Better Onboarding" principles.

The system consists of two main agentic components:
1.  **Journey Map Orchestrator**: Clones the repo and creates the high-level "Overall Journey Map".
2.  **Part Builder**: detailed analysis of specific parts/docs to build the granular steps of the journey.

## Architecture

We will leverage the existing `vanilla-cc-walkthrough-cc` architecture, specifically reusing the `ClaudeSDKClient`, `AgentLogger`, and `Hook` systems.

### 1. Journey Map Orchestrator

**Responsibility**:
-   Clone the target documentation repository.
-   Analyze the high-level structure (e.g., `mkdocs.yml`, `docusaurus.config.js`, file tree).
-   Identify the "Core Use" (Sustainable End State) and "Key Actions" (steps bridging the gap from start to core use) based on the "Better Onboarding" framework.
-   Output a `journey_map.json` defining the overall structure and the parts that need detailed mapping.

**Implementation**:
-   **Base Class**: Reuse `RepositoryManager` from `src/cc_experiment_runner/repository_manager.py`. It already handles cloning, metadata storage, and directory management.
-   **Agent**: `JourneyOrchestratorAgent` using `ClaudeSDKClient`.
-   **Prompt**: System prompt instructed on "Better Onboarding" principles (Core Use, Key Actions, etc.).
-   **Output**: `journey_map.json` (High-level).

### 2. Part Builder

**Responsibility**:
-   Take a specific "Part" or "Doc" identified by the Orchestrator.
-   Analyze the content of that document (resolving snippets if necessary, using `DocumentResolver`).
-   Map the content to the "Better Onboarding" 3-part structure: **Prompt -> Work -> Follow-Up**.
-   Output a `part_map.json` for that specific section.

**Implementation**:
-   **Agent**: `PartBuilderAgent` (evolution of `WalkthroughGenerator`).
-   **Prompt**: System prompt focused on extracting Prompt/Work/Follow-Up from the doc content.
-   **Output**: `part_map_{id}.json`.

## Data Structures (Schemas)

We will define Pydantic models for validation, similar to `Walkthrough` schema.

### Journey Map Schema
```json
{
  "project_name": "FastAPI",
  "core_use": "The sustainable end state where a developer has successfully integrated the library...",
  "personas": ["..."],
  "key_actions": [
    {
      "id": "action_1",
      "name": "Discovery",
      "target_docs": ["index.md", "about.md"],
      "goal": "Bridge gap from awareness to decision"
    },
    {
      "id": "action_2",
      "name": "Installation",
      "target_docs": ["install.md"],
      "goal": "Bridge gap from decision to environment setup"
    }
  ]
}
```

### Part Map Schema
```json
{
  "action_id": "action_2",
  "steps": [
    {
      "type": "prompt",
      "content": "...",
      "guidance_pattern": "Defaults"
    },
    {
      "type": "work",
      "subtasks": ["..."],
      "contextual_support": "..."
    },
    {
      "type": "follow_up",
      "acknowledgement": "...",
      "next_action": "..."
    }
  ]
}
```

## Logging and Hooks

We will strictly use the `AgentLogger` and `Hook` system to ensure reliability and observability.

### 1. Logging
-   **`AgentLogger`**: Reuse `src/cc_experiment_runner/hooks/logging.py`.
-   **Logs**:
    -   `agent.log`: Human-readable agent thoughts and actions.
    -   `tools.jsonl`: Structured log of every tool call (inputs/outputs).
    -   `messages.jsonl`: Full conversation history.

### 2. Hooks
-   **Schema Validation Hook**:
    -   **Event**: `PostToolUse` (specifically for `Write` tool).
    -   **Logic**: Intercept writes to `.json` files. Validate the content against `JourneyMapSchema` or `PartMapSchema`.
    -   **Feedback**: If validation fails, return a `hookSpecificOutput` with error details to the agent, forcing it to correct the JSON.
    -   **Path Validation**: Ensure files are written to the correct `experiments/{id}/journey_maps/` directory.

## Workflow

1.  **Init**: `run_journey_generation.py` starts.
2.  **Clone**: `RepositoryManager` clones the target repo.
3.  **Orchestrate**:
    -   `JourneyOrchestratorAgent` analyzes repo.
    -   Writes `journey_map.json`.
    -   Hook validates schema.
4.  **Build Parts**:
    -   Script parses `journey_map.json`.
    -   For each `key_action`:
        -   `PartBuilderAgent` is spun up.
        -   Reads target docs.
        -   Generates `part_map_{id}.json`.
        -   Hook validates schema.
5.  **Compile**: Combine all JSONs into a full Journey Report.

## Next Steps

1.  Define `JourneyMap` and `PartMap` Pydantic schemas.
2.  Create `JourneyOrchestratorAgent` prompt.
3.  Create `PartBuilderAgent` prompt (adapting `WalkthroughGenerator`).
4.  Implement the runner script.
