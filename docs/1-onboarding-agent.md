# Onboarding Agent Plan

## Overview

The **Onboarding Agent** is an interactive CLI tool that guides users through documentation onboarding journeys using pre-generated journey maps. Built with Rich for terminal UI and powered by Claude for conversational guidance.

## Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Flow Style | Sequential | Guide through all key actions in order |
| Claude Access | Guidance only | No command execution for safety |
| Storage | Project directory (`data/sessions/`) | Keep sessions with experiment data |
| Analytics | Full insights | Progress, conversations, blockers, D1/D7/D30 patterns |

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    run_onboarding.py                        │
│                    (CLI Entry Point)                        │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│ OnboardingCLI │    │OnboardingAgent│    │SessionManager │
│   (Rich UI)   │◄──►│ (Orchestrator)│◄──►│  (Persist)    │
└───────────────┘    └───────────────┐    └───────────────┘
        │                     │                     │
        ▼                     ▼                     ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│DisplayManager │    │ClaudeSDKClient│    │AnalyticsTracker│
│(Progress/UI)  │    │(Guidance Only)│    │(Full Insights) │
└───────────────┘    └───────────────┘    └───────────────┘
                              │
                              ▼
                     data/sessions/{session_id}/
                     ├── session.json
                     ├── conversation.jsonl
                     └── analytics/events.jsonl
```

## File Structure

```
src/
├── agents/
│   └── onboarding_agent.py        # Interactive guidance agent
├── onboarding_cli/
│   ├── __init__.py
│   ├── display.py                 # Rich display components
│   ├── prompts.py                 # User input handling
│   └── theme.py                   # Color scheme
├── core/
│   └── session_manager.py         # Session persistence
├── schemas/
│   └── user_session.py            # Session & analytics schemas
├── analytics/
│   ├── __init__.py
│   ├── tracker.py                 # Event tracking
│   └── aggregator.py              # Metrics computation
└── utils/
    └── journey_loader.py          # Load journey maps

run_onboarding.py                  # CLI entry point
```

## Usage

### Start a New Session

```bash
# Using a specific journey
uv run run_onboarding.py --journey data/experiment_fastapi_*/onboarding_report

# Interactive selection
uv run run_onboarding.py
```

### Resume a Session

```bash
uv run run_onboarding.py --resume fastapi_20251120_123456
```

### List Available Journeys & Sessions

```bash
uv run run_onboarding.py --list
```

## CLI Interface

### Main View

```
┌────────────────────────────────────────────────────────────┐
│  Better Onboarding - FastAPI                               │
│  ══════════════════════════════════════════════════════════│
│                                                            │
│  Core Use: Building production-ready REST APIs with        │
│  automatic documentation and type validation               │
│                                                            │
│  Your Progress: ████████░░░░░░░░░░░░░░ 35% (6/17 actions)  │
│                                                            │
│  Current Action: [4/17] Learn Core Concepts                │
│  ──────────────────────────────────────────────────────────│
│                                                            │
│  Step 2/3: WORK                                            │
│  ┌────────────────────────────────────────────────────────┐│
│  │ Subtasks:                                              ││
│  │ ✔ Create path parameters (/items/{item_id})           ││
│  │ ○ Add query parameters (?skip=0&limit=10)             ││
│  │ ○ Handle request body with Pydantic models            ││
│  └────────────────────────────────────────────────────────┘│
│                                                            │
│  [C]ontinue  [H]elp  [B]locker  [S]kip  [Q]uit            │
└────────────────────────────────────────────────────────────┘
```

### Help Mode (Claude Conversation)

```
┌────────────────────────────────────────────────────────────┐
│  Ask Claude for Help                                       │
│                                                            │
│  Type your question and press Enter.                       │
│  Type 'back' to return to the step.                        │
│                                                            │
│  You: How do I add a path parameter?                       │
│                                                            │
│  Claude: Great question! In FastAPI, you declare path      │
│  parameters using Python type hints...                     │
│                                                            │
│  > _                                                       │
└────────────────────────────────────────────────────────────┘
```

## Key Components

### OnboardingAgent (`src/agents/onboarding_agent.py`)

Claude-powered guidance agent that provides context-aware help:

- **Guidance Only**: No tool execution, purely conversational
- **Context Aware**: System prompt includes current action, step, and documentation
- **Streaming Support**: Can stream responses for better UX

```python
agent = OnboardingAgent(journey_map, part_maps)
await agent.start_conversation(action, step)
response = await agent.get_guidance("How do I do X?")
```

### SessionManager (`src/core/session_manager.py`)

Manages user session persistence:

- Create/save/load sessions
- Track progress through actions and steps
- Store conversation history
- Report and resolve blockers

```python
session_manager = SessionManager()
session = session_manager.create_session(journey_map, journey_path, part_maps)
session_manager.update_step_status(session, action_id, step_index, "completed")
```

### AnalyticsTracker (`src/analytics/tracker.py`)

Event tracking for Better Onboarding insights:

- Session lifecycle events
- Step completion/skip events
- Help requests and responses
- Blocker reports

```python
tracker = AnalyticsTracker(session_dir)
tracker.session_started(session_id, project_name)
tracker.help_requested(session_id, action_id, step_index, question)
```

### AnalyticsAggregator (`src/analytics/aggregator.py`)

Computes insights from session data:

- Completion rates and time metrics
- Blocker patterns and hotspots
- Help-seeking patterns
- D1/D7/D30 retention tracking
- Gap identification for improving onboarding

```python
analytics = AnalyticsAggregator.compute_session_analytics(session)
gaps = AnalyticsAggregator.identify_onboarding_gaps(sessions)
```

## Data Schemas

### UserSession

```python
class UserSession(BaseModel):
    session_id: str
    journey_map_path: str
    project_name: str
    status: Literal["not_started", "in_progress", "completed", "abandoned"]
    current_action_id: Optional[str]
    current_step_index: int
    actions_progress: List[ActionProgress]
    blockers: List[Blocker]
    conversation_history: List[ConversationEntry]
    created_at: datetime
    last_activity_at: datetime
    total_session_time_seconds: int
```

### SessionAnalytics

```python
class SessionAnalytics(BaseModel):
    session_id: str
    completion_rate: float
    total_time_seconds: int
    average_time_per_action_seconds: float
    total_blockers: int
    resolved_blockers: int
    most_problematic_action: Optional[str]
    total_conversation_turns: int
    questions_asked: int
    d1_return: bool
    d7_return: bool
    d30_return: bool
    struggled_actions: List[str]
    help_heavy_actions: List[str]
```

## Analytics & Insights

The agent captures comprehensive data for Better Onboarding thesis research:

### Metrics Tracked

1. **Completion Metrics**: Actions completed/skipped, overall progress
2. **Time Metrics**: Time per step, per action, total session time
3. **Blocker Metrics**: Blockers reported, resolution rate, hotspots
4. **Conversation Metrics**: Questions asked, help frequency by action
5. **Retention Metrics**: D1/D7/D30 return patterns

### Gap Identification

The aggregator automatically identifies onboarding gaps:

- **High Skip Rate**: Actions users frequently skip
- **High Time Spent**: Actions taking too long
- **Blocker Hotspots**: Actions generating most blockers
- **High Help Seeking**: Actions requiring most clarification

## Dependencies

```toml
dependencies = [
    "rich>=13.0.0",      # Terminal UI
    "click>=8.0.0",      # CLI framework
    "pydantic>=2.0.0",   # Data validation
    "claude-agent-sdk",  # Claude integration
]
```

## Sources

- [Claude Agent SDK - GitHub](https://github.com/anthropics/claude-agent-sdk-python)
- [Claude Agent SDK - Documentation](https://platform.claude.com/docs/en/agent-sdk/python)
- [Better Onboarding - Krystal Higgins](https://www.kryshiggins.com/evaluating-your-new-user-experience/)
- [Better Onboarding Framework](https://www.kryshiggins.com/create-a-user-onboarding-compass/)
