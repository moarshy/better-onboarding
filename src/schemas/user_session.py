"""
Pydantic schemas for User Onboarding Sessions and Analytics.

These schemas track user progress through the Better Onboarding journey,
capturing full insights for the Better Onboarding thesis including:
- Step-by-step progress tracking
- Blockers and struggles
- Conversation history with Claude
- D1/D7/D30 retention patterns
"""

from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field
from datetime import datetime
import uuid


class StepProgress(BaseModel):
    """Progress on a single step within a key action."""
    step_index: int = Field(..., description="Index of the step within the action")
    step_type: Literal["prompt", "work", "follow_up"] = Field(..., description="Type of step")
    status: Literal["not_started", "in_progress", "completed", "skipped", "blocked"] = Field(
        default="not_started", description="Current status of the step"
    )
    started_at: Optional[datetime] = Field(None, description="When the user started this step")
    completed_at: Optional[datetime] = Field(None, description="When the user completed this step")
    time_spent_seconds: int = Field(default=0, description="Total time spent on this step")
    attempts: int = Field(default=0, description="Number of attempts at this step")
    notes: Optional[str] = Field(None, description="User notes or context for this step")


class ActionProgress(BaseModel):
    """Progress on a key action in the journey."""
    action_id: str = Field(..., description="ID of the key action")
    action_name: str = Field(..., description="Human-readable name of the action")
    status: Literal["not_started", "in_progress", "completed", "skipped"] = Field(
        default="not_started", description="Current status of the action"
    )
    steps_progress: List[StepProgress] = Field(
        default_factory=list, description="Progress on each step within this action"
    )
    started_at: Optional[datetime] = Field(None, description="When the user started this action")
    completed_at: Optional[datetime] = Field(None, description="When the user completed this action")
    total_time_spent_seconds: int = Field(default=0, description="Total time spent on this action")


class Blocker(BaseModel):
    """A blocker or struggle encountered by the user during onboarding."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8], description="Unique blocker ID")
    action_id: str = Field(..., description="ID of the action where blocker occurred")
    step_index: Optional[int] = Field(None, description="Step index where blocker occurred")
    description: str = Field(..., description="User's description of the blocker")
    severity: Literal["low", "medium", "high", "critical"] = Field(
        default="medium", description="Severity of the blocker"
    )
    resolved: bool = Field(default=False, description="Whether the blocker has been resolved")
    resolution: Optional[str] = Field(None, description="How the blocker was resolved")
    created_at: datetime = Field(default_factory=datetime.now, description="When blocker was reported")
    resolved_at: Optional[datetime] = Field(None, description="When blocker was resolved")
    conversation_context: Optional[str] = Field(
        None, description="Relevant conversation snippet when blocker was discussed"
    )


class ConversationEntry(BaseModel):
    """A single conversation turn with the Claude assistant."""
    timestamp: datetime = Field(default_factory=datetime.now, description="When this message was sent")
    role: Literal["user", "assistant", "system"] = Field(..., description="Role of the message sender")
    content: str = Field(..., description="Content of the message")
    action_id: Optional[str] = Field(None, description="Action context when message was sent")
    step_index: Optional[int] = Field(None, description="Step context when message was sent")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class UserSession(BaseModel):
    """Complete user onboarding session tracking all progress and interactions."""
    # Session identification
    session_id: str = Field(..., description="Unique session identifier")
    user_id: Optional[str] = Field(None, description="Optional user identifier")

    # Journey context
    journey_map_path: str = Field(..., description="Path to the journey map being used")
    project_name: str = Field(..., description="Name of the project being onboarded to")

    # Overall progress
    status: Literal["not_started", "in_progress", "completed", "abandoned"] = Field(
        default="not_started", description="Overall session status"
    )
    current_action_id: Optional[str] = Field(None, description="ID of the current action")
    current_step_index: int = Field(default=0, description="Current step within the action")

    # Detailed progress
    actions_progress: List[ActionProgress] = Field(
        default_factory=list, description="Progress on each key action"
    )
    blockers: List[Blocker] = Field(
        default_factory=list, description="All blockers encountered"
    )

    # Conversation history
    conversation_history: List[ConversationEntry] = Field(
        default_factory=list, description="Full conversation history with Claude"
    )

    # Timing
    created_at: datetime = Field(default_factory=datetime.now, description="Session creation time")
    last_activity_at: datetime = Field(default_factory=datetime.now, description="Last activity time")
    total_session_time_seconds: int = Field(default=0, description="Total time in session")

    # Environment and metadata
    environment: Dict[str, str] = Field(
        default_factory=dict, description="User's environment info"
    )
    custom_data: Dict[str, Any] = Field(
        default_factory=dict, description="Custom session data"
    )


class SessionAnalytics(BaseModel):
    """
    Full analytics derived from a user session.
    Captures insights for the Better Onboarding thesis including
    completion rates, time analysis, blocker patterns, and retention.
    """
    session_id: str = Field(..., description="Session this analytics belongs to")

    # Completion metrics
    total_actions: int = Field(..., description="Total number of actions in journey")
    completed_actions: int = Field(default=0, description="Number of completed actions")
    skipped_actions: int = Field(default=0, description="Number of skipped actions")
    completion_rate: float = Field(default=0.0, description="Percentage of actions completed")

    # Time metrics
    total_time_seconds: int = Field(default=0, description="Total time spent")
    average_time_per_action_seconds: float = Field(default=0.0, description="Average time per action")
    fastest_action: Optional[str] = Field(None, description="Action completed fastest")
    fastest_action_time_seconds: Optional[int] = Field(None, description="Time for fastest action")
    slowest_action: Optional[str] = Field(None, description="Action that took longest")
    slowest_action_time_seconds: Optional[int] = Field(None, description="Time for slowest action")

    # Blocker metrics
    total_blockers: int = Field(default=0, description="Total blockers encountered")
    resolved_blockers: int = Field(default=0, description="Blockers that were resolved")
    unresolved_blockers: int = Field(default=0, description="Blockers still unresolved")
    most_problematic_action: Optional[str] = Field(
        None, description="Action with most blockers"
    )
    blocker_resolution_rate: float = Field(default=0.0, description="Percentage of blockers resolved")

    # Conversation metrics
    total_conversation_turns: int = Field(default=0, description="Total conversation messages")
    questions_asked: int = Field(default=0, description="Number of user questions to Claude")
    average_turns_per_action: float = Field(default=0.0, description="Average conversation per action")

    # Retention metrics (for D1/D7/D30 tracking)
    session_dates: List[datetime] = Field(
        default_factory=list, description="All dates user was active"
    )
    first_session_date: Optional[datetime] = Field(None, description="First session date")
    d1_return: bool = Field(default=False, description="User returned on day 1")
    d7_return: bool = Field(default=False, description="User returned on day 7")
    d30_return: bool = Field(default=False, description="User returned on day 30")

    # Struggle detection
    struggled_actions: List[str] = Field(
        default_factory=list, description="Actions where user struggled (high time or blockers)"
    )
    help_heavy_actions: List[str] = Field(
        default_factory=list, description="Actions where user asked most questions"
    )


class AnalyticsEvent(BaseModel):
    """A single analytics event for append-only logging."""
    timestamp: datetime = Field(default_factory=datetime.now, description="Event timestamp")
    session_id: str = Field(..., description="Session ID")
    event_type: str = Field(..., description="Type of event")
    action_id: Optional[str] = Field(None, description="Related action ID")
    step_index: Optional[int] = Field(None, description="Related step index")
    data: Dict[str, Any] = Field(default_factory=dict, description="Event-specific data")
