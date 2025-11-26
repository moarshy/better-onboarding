"""
Analytics Event Tracker.

Provides append-only event logging for user onboarding sessions,
capturing detailed insights for the Better Onboarding thesis.
"""

import json
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

from ..schemas.user_session import AnalyticsEvent, Blocker


class AnalyticsTracker:
    """
    Event tracker for onboarding analytics.

    Events are appended to a JSONL file for durability and
    easy post-processing. Each event captures a specific
    moment in the user's onboarding journey.
    """

    def __init__(self, session_dir: Path):
        """
        Initialize the analytics tracker.

        Args:
            session_dir: Directory for this session's data
        """
        self.session_dir = Path(session_dir)
        self.analytics_dir = self.session_dir / "analytics"
        self.analytics_dir.mkdir(parents=True, exist_ok=True)
        self.events_file = self.analytics_dir / "events.jsonl"

    def _track_event(
        self,
        session_id: str,
        event_type: str,
        action_id: Optional[str] = None,
        step_index: Optional[int] = None,
        data: Optional[Dict[str, Any]] = None,
    ) -> AnalyticsEvent:
        """
        Internal method to track an event.

        Args:
            session_id: The session ID
            event_type: Type of event
            action_id: Related action ID
            step_index: Related step index
            data: Event-specific data

        Returns:
            The created AnalyticsEvent
        """
        event = AnalyticsEvent(
            session_id=session_id,
            event_type=event_type,
            action_id=action_id,
            step_index=step_index,
            data=data or {},
        )

        # Append to JSONL file
        with open(self.events_file, "a") as f:
            f.write(event.model_dump_json() + "\n")

        return event

    # Session lifecycle events

    def session_started(self, session_id: str, project_name: str) -> AnalyticsEvent:
        """
        Track session start.

        Args:
            session_id: The session ID
            project_name: Name of the project

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="session_started",
            data={"project_name": project_name},
        )

    def session_resumed(self, session_id: str, progress_percent: float) -> AnalyticsEvent:
        """
        Track session resume.

        Args:
            session_id: The session ID
            progress_percent: Current progress percentage

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="session_resumed",
            data={"progress_percent": progress_percent},
        )

    def session_paused(
        self,
        session_id: str,
        action_id: str,
        step_index: int,
    ) -> AnalyticsEvent:
        """
        Track session pause (user quit).

        Args:
            session_id: The session ID
            action_id: Current action ID
            step_index: Current step index

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="session_paused",
            action_id=action_id,
            step_index=step_index,
        )

    def session_completed(
        self,
        session_id: str,
        completion_rate: float,
        total_time_seconds: int,
    ) -> AnalyticsEvent:
        """
        Track session completion.

        Args:
            session_id: The session ID
            completion_rate: Final completion rate
            total_time_seconds: Total time spent

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="session_completed",
            data={
                "completion_rate": completion_rate,
                "total_time_seconds": total_time_seconds,
            },
        )

    # Action events

    def action_started(
        self,
        session_id: str,
        action_id: str,
        action_name: str,
    ) -> AnalyticsEvent:
        """
        Track action start.

        Args:
            session_id: The session ID
            action_id: The action ID
            action_name: Name of the action

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="action_started",
            action_id=action_id,
            data={"action_name": action_name},
        )

    def action_completed(
        self,
        session_id: str,
        action_id: str,
        time_spent_seconds: int,
    ) -> AnalyticsEvent:
        """
        Track action completion.

        Args:
            session_id: The session ID
            action_id: The action ID
            time_spent_seconds: Time spent on this action

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="action_completed",
            action_id=action_id,
            data={"time_spent_seconds": time_spent_seconds},
        )

    def action_skipped(
        self,
        session_id: str,
        action_id: str,
    ) -> AnalyticsEvent:
        """
        Track action skip.

        Args:
            session_id: The session ID
            action_id: The action ID

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="action_skipped",
            action_id=action_id,
        )

    # Step events

    def step_started(
        self,
        session_id: str,
        action_id: str,
        step_index: int,
        step_type: str,
    ) -> AnalyticsEvent:
        """
        Track step start.

        Args:
            session_id: The session ID
            action_id: The action ID
            step_index: The step index
            step_type: Type of step (prompt, work, follow_up)

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="step_started",
            action_id=action_id,
            step_index=step_index,
            data={"step_type": step_type},
        )

    def step_completed(
        self,
        session_id: str,
        action_id: str,
        step_index: int,
        time_spent_seconds: int,
    ) -> AnalyticsEvent:
        """
        Track step completion.

        Args:
            session_id: The session ID
            action_id: The action ID
            step_index: The step index
            time_spent_seconds: Time spent on this step

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="step_completed",
            action_id=action_id,
            step_index=step_index,
            data={"time_spent_seconds": time_spent_seconds},
        )

    def step_skipped(
        self,
        session_id: str,
        action_id: str,
        step_index: int,
    ) -> AnalyticsEvent:
        """
        Track step skip.

        Args:
            session_id: The session ID
            action_id: The action ID
            step_index: The step index

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="step_skipped",
            action_id=action_id,
            step_index=step_index,
        )

    # Help/conversation events

    def help_requested(
        self,
        session_id: str,
        action_id: str,
        step_index: int,
        question: str,
    ) -> AnalyticsEvent:
        """
        Track help request (user asked Claude a question).

        Args:
            session_id: The session ID
            action_id: The action ID
            step_index: The step index
            question: The user's question

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="help_requested",
            action_id=action_id,
            step_index=step_index,
            data={"question": question[:500]},  # Truncate long questions
        )

    def help_response_received(
        self,
        session_id: str,
        action_id: str,
        step_index: int,
        response_length: int,
    ) -> AnalyticsEvent:
        """
        Track Claude's help response.

        Args:
            session_id: The session ID
            action_id: The action ID
            step_index: The step index
            response_length: Length of the response

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="help_response_received",
            action_id=action_id,
            step_index=step_index,
            data={"response_length": response_length},
        )

    # Blocker events

    def blocker_reported(
        self,
        session_id: str,
        blocker: Blocker,
    ) -> AnalyticsEvent:
        """
        Track blocker report.

        Args:
            session_id: The session ID
            blocker: The blocker object

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="blocker_reported",
            action_id=blocker.action_id,
            step_index=blocker.step_index,
            data={
                "blocker_id": blocker.id,
                "severity": blocker.severity,
                "description": blocker.description[:200],  # Truncate
            },
        )

    def blocker_resolved(
        self,
        session_id: str,
        blocker_id: str,
        action_id: str,
        time_to_resolve_seconds: int,
    ) -> AnalyticsEvent:
        """
        Track blocker resolution.

        Args:
            session_id: The session ID
            blocker_id: The blocker ID
            action_id: The action ID
            time_to_resolve_seconds: Time taken to resolve

        Returns:
            The created event
        """
        return self._track_event(
            session_id=session_id,
            event_type="blocker_resolved",
            action_id=action_id,
            data={
                "blocker_id": blocker_id,
                "time_to_resolve_seconds": time_to_resolve_seconds,
            },
        )

    # Utility methods

    def load_events(self) -> list[AnalyticsEvent]:
        """
        Load all events from the events file.

        Returns:
            List of AnalyticsEvent objects
        """
        events = []
        if self.events_file.exists():
            with open(self.events_file) as f:
                for line in f:
                    line = line.strip()
                    if line:
                        data = json.loads(line)
                        events.append(AnalyticsEvent(**data))
        return events

    def get_events_by_type(self, event_type: str) -> list[AnalyticsEvent]:
        """
        Get events filtered by type.

        Args:
            event_type: Type of events to retrieve

        Returns:
            List of matching AnalyticsEvent objects
        """
        return [e for e in self.load_events() if e.event_type == event_type]
