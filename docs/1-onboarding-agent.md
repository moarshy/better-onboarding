# Onboarding Agent (Sherpa)

## Overview

The **Onboarding Agent** is a conversational CLI tool that actively guides users through documentation onboarding journeys. Meet **Sherpa** - your expert guide through the learning terrain. Just like mountain Sherpas guide climbers to summit peaks, Sherpa guides developers through their onboarding journey.

Unlike passive help systems, Sherpa acts as an **active guide** - introducing each step, explaining concepts, checking understanding, and celebrating progress.

Built with Rich for terminal UI and powered by Claude for conversational guidance.

## Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Flow Style | Conversational | Claude leads the conversation, user responds naturally |
| Claude Role | Active Guide | Introduces steps, checks understanding, adapts to user |
| Claude Access | Guidance only | No command execution for safety |
| Storage | Project directory (`data/sessions/`) | Keep sessions with experiment data |
| Analytics | Full insights | Progress, conversations, blockers, D1/D7/D30 patterns |

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    run_onboarding.py                        │
│            (ConversationalOnboarding Entry Point)           │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│  Rich Panel   │    │OnboardingAgent│    │SessionManager │
│  (Claude UI)  │◄──►│(Active Guide) │◄──►│  (Persist)    │
└───────────────┘    └───────────────┘    └───────────────┘
        │                     │                     │
        ▼                     ▼                     ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│  Markdown     │    │ClaudeSDKClient│    │AnalyticsTracker│
│  Rendering    │    │(Guidance Only)│    │(Full Insights) │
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

## Complete Onboarding Flow

### High-Level Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         USER STARTS SESSION                              │
│                    uv run python run_onboarding.py                       │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  1. INITIALIZATION                                                       │
│     • Load journey map (JourneyMap + PartMaps from onboarding_report)   │
│     • Create session (SessionManager)                                    │
│     • Start analytics tracking                                           │
│     • Connect to Claude (OnboardingAgent)                                │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  2. JOURNEY INTRODUCTION                                                 │
│     Sherpa: "Welcome! You'll learn FastAPI..."                          │
│     • What the project is                                                │
│     • The end goal (Core Use)                                            │
│     • Overview of key actions                                            │
│     • "Ready to start?"                                                  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  3. ACTION LOOP (for each of N actions)                                 │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  3a. INTRODUCE ACTION                                              │  │
│  │      Sherpa: "Now let's work on [Action Name]..."                 │  │
│  │      • Goal of this action                                         │  │
│  │      • Why it matters                                              │  │
│  │      • What they'll do                                             │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                              │                                           │
│                              ▼                                           │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  3b. STEP LOOP (for each step in action)                          │  │
│  │  ┌─────────────────────────────────────────────────────────────┐  │  │
│  │  │  INTRODUCE STEP                                              │  │  │
│  │  │  Claude explains: PROMPT → WORK → FOLLOW_UP                  │  │  │
│  │  └─────────────────────────────────────────────────────────────┘  │  │
│  │                         │                                          │  │
│  │                         ▼                                          │  │
│  │  ┌─────────────────────────────────────────────────────────────┐  │  │
│  │  │  CONVERSATION (until user says "ready/next/done")            │  │  │
│  │  │                                                              │  │  │
│  │  │  User: "How do I do X?"                                      │  │  │
│  │  │  Sherpa: [answers with examples]                             │  │  │
│  │  │                                                              │  │  │
│  │  │  User: "I'm stuck"                                           │  │  │
│  │  │  Sherpa: [breaks down problem, offers alternatives]          │  │  │
│  │  │                                                              │  │  │
│  │  │  User: "done" ──────────────────────► advance_step()         │  │  │
│  │  │  User: "skip" ──────────────────────► advance_step(skip)     │  │  │
│  │  └─────────────────────────────────────────────────────────────┘  │  │
│  │                         │                                          │  │
│  │                         ▼                                          │  │
│  │              [Next step or complete action]                        │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                              │                                           │
│                              ▼                                           │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │  3c. COMPLETE ACTION                                               │  │
│  │      Sherpa: "Great job! You've completed [Action]..."            │  │
│  │      • Summary of accomplishment                                   │  │
│  │      • Tease next action                                           │  │
│  └───────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  4. JOURNEY COMPLETE                                                     │
│     Sherpa: "Congratulations! You've completed the journey!"            │
│     • Celebration                                                        │
│     • Summary of all learned                                             │
│     • Next steps for continued learning                                  │
└─────────────────────────────────────────────────────────────────────────┘
```

### Data Flow

```
run_onboarding.py (ConversationalOnboarding)
       │
       ├──► OnboardingAgent ──► Claude API
       │         │
       │         └──► Prompts: introduce_journey()
       │                       introduce_action()
       │                       introduce_step()
       │                       handle_user_response()
       │                       complete_action()
       │                       complete_journey()
       │
       ├──► SessionManager ──► data/sessions/{id}/session.json
       │
       └──► AnalyticsTracker ──► data/sessions/{id}/analytics/events.jsonl
```

### User Commands During Conversation

| Input | Action |
|-------|--------|
| Natural text | Claude responds contextually |
| `ready` / `next` / `done` / `yes` | Advance to next step |
| `skip` | Skip current step |
| `progress` | Show detailed progress |
| `help` | Show commands |
| `quit` | Save and exit |

## CLI Interface

### Conversational Session

```
╭──────────────────────────────────────────────────────────╮
│              FastAPI Onboarding                          │
│              Session: fastapi_20251120_123456            │
╰──────────────────────────────────────────────────────────╯

╭─────────────────────── Sherpa ───────────────────────────╮
│                                                          │
│  Welcome to your FastAPI learning journey! 🎉            │
│                                                          │
│  FastAPI is a modern, fast web framework for building    │
│  APIs with Python. By the end of this journey, you'll    │
│  be able to build production-ready REST APIs with        │
│  automatic documentation and type validation.            │
│                                                          │
│  We'll cover 6 key actions together:                     │
│  1. Set Up Development Environment                       │
│  2. Create Your First API                                │
│  3. Learn Core Concepts                                  │
│  ...                                                     │
│                                                          │
│  Ready to start with "Set Up Development Environment"?   │
│                                                          │
╰──────────────────────────────────────────────────────────╯

Progress: Action 1/6 | Step 1/3
You: yes, let's go!
```

### User Commands

During the conversation, users can:
- **Type naturally** - Ask questions, share progress, express confusion
- `ready` / `next` / `done` - Signal readiness to proceed
- `skip` - Skip the current step
- `progress` - View detailed progress
- `help` - Show available commands
- `quit` - Save and exit

## Key Components

### OnboardingAgent (`src/agents/onboarding_agent.py`)

Active Claude-powered guide that leads users through the onboarding journey:

- **Active Guide**: Claude introduces each step, doesn't wait to be asked
- **Conversational**: Natural back-and-forth dialogue
- **Context Aware**: Tracks current action, step, and adapts responses
- **Encouraging**: Celebrates progress and keeps motivation high

```python
agent = OnboardingAgent(journey_map, part_maps)

async with agent:
    # Claude welcomes user and overviews the journey
    intro = await agent.introduce_journey()

    # Claude introduces each action
    action_intro = await agent.introduce_action(action_index)

    # Claude guides through each step
    step_intro = await agent.introduce_step(action_index, step_index)

    # Claude responds to user questions and progress
    response = await agent.handle_user_response("I'm confused about X")

    # Claude celebrates completion
    congrats = await agent.complete_journey()
```

### ConversationalOnboarding (`run_onboarding.py`)

Main orchestrator that manages the conversation flow:

```python
class ConversationalOnboarding:
    async def run(self) -> None:
        async with self.agent:
            intro = await self.agent.introduce_journey()
            self.print_claude(intro)
            await self.conversation_loop()

    async def conversation_loop(self) -> None:
        while self.current_action_index < len(self.journey_map.key_actions):
            user_input = self.get_user_input()

            # Handle commands or let Claude respond
            if user_input in ('ready', 'next', 'done'):
                response = await self.advance_step()
            else:
                response = await self.agent.handle_user_response(user_input)

            self.print_claude(response)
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
