"""
Session Manager for User Onboarding Sessions.

Handles persistence of user sessions to the project's data/sessions/ directory,
allowing users to resume their onboarding progress across multiple sessions.
"""

import json
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from ..schemas.user_session import (
    UserSession,
    ActionProgress,
    StepProgress,
    Blocker,
    ConversationEntry,
)
from ..schemas.journey_map import JourneyMap, PartMap


class SessionManager:
    """
    Manages user onboarding session persistence.

    Sessions are stored in data/sessions/{session_id}/ with:
    - session.json: Full session state
    - conversation.jsonl: Append-only conversation log
    """

    def __init__(self, base_dir: Optional[Path] = None):
        """
        Initialize session manager.

        Args:
            base_dir: Base directory for sessions. Defaults to data/sessions/
        """
        self.base_dir = base_dir or Path("data/sessions")
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def create_session(
        self,
        journey_map: JourneyMap,
        journey_map_path: str,
        part_maps: dict[str, PartMap],
        user_id: Optional[str] = None,
    ) -> UserSession:
        """
        Create a new user session from a journey map.

        Args:
            journey_map: The JourneyMap defining the onboarding journey
            journey_map_path: Path to the journey map directory
            part_maps: Dictionary of action_id -> PartMap
            user_id: Optional user identifier

        Returns:
            Initialized UserSession
        """
        # Generate session ID
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        project_slug = journey_map.project_name.lower().replace(" ", "_")
        session_id = f"{project_slug}_{timestamp}"

        # Initialize action progress for each key action
        actions_progress = []
        for action in journey_map.key_actions:
            # Get steps from part map if available
            part_map = part_maps.get(action.id)
            steps_progress = []
            if part_map:
                for idx, step in enumerate(part_map.steps):
                    steps_progress.append(
                        StepProgress(
                            step_index=idx,
                            step_type=step.type,
                            status="not_started",
                        )
                    )

            actions_progress.append(
                ActionProgress(
                    action_id=action.id,
                    action_name=action.name,
                    status="not_started",
                    steps_progress=steps_progress,
                )
            )

        # Create session
        session = UserSession(
            session_id=session_id,
            user_id=user_id,
            journey_map_path=journey_map_path,
            project_name=journey_map.project_name,
            status="not_started",
            current_action_id=journey_map.key_actions[0].id if journey_map.key_actions else None,
            current_step_index=0,
            actions_progress=actions_progress,
            created_at=datetime.now(),
            last_activity_at=datetime.now(),
        )

        # Create session directory and save
        session_dir = self.get_session_dir(session_id)
        session_dir.mkdir(parents=True, exist_ok=True)
        self.save_session(session)

        return session

    def get_session_dir(self, session_id: str) -> Path:
        """Get the directory path for a session."""
        return self.base_dir / session_id

    def save_session(self, session: UserSession) -> None:
        """
        Persist session state to JSON file.

        Args:
            session: The UserSession to save
        """
        session.last_activity_at = datetime.now()
        session_dir = self.get_session_dir(session.session_id)
        session_dir.mkdir(parents=True, exist_ok=True)

        session_file = session_dir / "session.json"
        session_file.write_text(session.model_dump_json(indent=2))

    def load_session(self, session_id: str) -> UserSession:
        """
        Load a session from disk.

        Args:
            session_id: The session ID to load

        Returns:
            The loaded UserSession

        Raises:
            FileNotFoundError: If session doesn't exist
        """
        session_dir = self.get_session_dir(session_id)
        session_file = session_dir / "session.json"

        if not session_file.exists():
            raise FileNotFoundError(f"Session not found: {session_id}")

        data = json.loads(session_file.read_text())
        return UserSession(**data)

    def list_sessions(self) -> List[UserSession]:
        """
        List all available sessions.

        Returns:
            List of UserSession objects
        """
        sessions = []
        for item in self.base_dir.iterdir():
            if item.is_dir():
                session_file = item / "session.json"
                if session_file.exists():
                    try:
                        data = json.loads(session_file.read_text())
                        sessions.append(UserSession(**data))
                    except Exception:
                        # Skip invalid sessions
                        continue

        # Sort by last activity (most recent first)
        sessions.sort(key=lambda s: s.last_activity_at, reverse=True)
        return sessions

    def list_sessions_for_project(self, project_name: str) -> List[UserSession]:
        """
        List sessions for a specific project.

        Args:
            project_name: Name of the project

        Returns:
            List of UserSession objects for that project
        """
        all_sessions = self.list_sessions()
        return [s for s in all_sessions if s.project_name.lower() == project_name.lower()]

    def delete_session(self, session_id: str) -> None:
        """
        Delete a session and all its data.

        Args:
            session_id: The session ID to delete
        """
        import shutil
        session_dir = self.get_session_dir(session_id)
        if session_dir.exists():
            shutil.rmtree(session_dir)

    # Progress tracking methods

    def update_step_status(
        self,
        session: UserSession,
        action_id: str,
        step_index: int,
        status: str,
    ) -> None:
        """
        Update the status of a specific step.

        Args:
            session: The session to update
            action_id: The action ID
            step_index: The step index within the action
            status: New status
        """
        for action in session.actions_progress:
            if action.action_id == action_id:
                for step in action.steps_progress:
                    if step.step_index == step_index:
                        step.status = status
                        if status == "in_progress" and not step.started_at:
                            step.started_at = datetime.now()
                        elif status == "completed":
                            step.completed_at = datetime.now()
                            if step.started_at:
                                step.time_spent_seconds = int(
                                    (step.completed_at - step.started_at).total_seconds()
                                )
                        break
                break

        self.save_session(session)

    def update_action_status(
        self,
        session: UserSession,
        action_id: str,
        status: str,
    ) -> None:
        """
        Update the status of a key action.

        Args:
            session: The session to update
            action_id: The action ID
            status: New status
        """
        for action in session.actions_progress:
            if action.action_id == action_id:
                action.status = status
                if status == "in_progress" and not action.started_at:
                    action.started_at = datetime.now()
                elif status == "completed":
                    action.completed_at = datetime.now()
                    if action.started_at:
                        action.total_time_spent_seconds = int(
                            (action.completed_at - action.started_at).total_seconds()
                        )
                break

        self.save_session(session)

    def advance_to_next_step(
        self,
        session: UserSession,
        part_map: PartMap,
    ) -> bool:
        """
        Advance to the next step in the current action.

        Args:
            session: The session to update
            part_map: The part map for the current action

        Returns:
            True if advanced to next step, False if at end of action
        """
        current_step_index = session.current_step_index
        if current_step_index + 1 < len(part_map.steps):
            session.current_step_index = current_step_index + 1
            self.save_session(session)
            return True
        return False

    def advance_to_next_action(
        self,
        session: UserSession,
        journey_map: JourneyMap,
    ) -> bool:
        """
        Advance to the next action in the journey.

        Args:
            session: The session to update
            journey_map: The journey map

        Returns:
            True if advanced to next action, False if at end of journey
        """
        current_action_id = session.current_action_id
        action_ids = [a.id for a in journey_map.key_actions]

        if current_action_id in action_ids:
            current_index = action_ids.index(current_action_id)
            if current_index + 1 < len(action_ids):
                session.current_action_id = action_ids[current_index + 1]
                session.current_step_index = 0
                self.save_session(session)
                return True

        return False

    def add_blocker(
        self,
        session: UserSession,
        action_id: str,
        description: str,
        step_index: Optional[int] = None,
        severity: str = "medium",
    ) -> Blocker:
        """
        Add a blocker to the session.

        Args:
            session: The session to update
            action_id: The action where blocker occurred
            description: Description of the blocker
            step_index: Optional step index
            severity: Blocker severity

        Returns:
            The created Blocker
        """
        blocker = Blocker(
            action_id=action_id,
            step_index=step_index,
            description=description,
            severity=severity,
            created_at=datetime.now(),
        )
        session.blockers.append(blocker)
        self.save_session(session)
        return blocker

    def resolve_blocker(
        self,
        session: UserSession,
        blocker_id: str,
        resolution: Optional[str] = None,
    ) -> None:
        """
        Mark a blocker as resolved.

        Args:
            session: The session to update
            blocker_id: ID of the blocker to resolve
            resolution: Optional resolution description
        """
        for blocker in session.blockers:
            if blocker.id == blocker_id:
                blocker.resolved = True
                blocker.resolution = resolution
                blocker.resolved_at = datetime.now()
                break

        self.save_session(session)

    def add_conversation_entry(
        self,
        session: UserSession,
        role: str,
        content: str,
        action_id: Optional[str] = None,
        step_index: Optional[int] = None,
        metadata: Optional[dict] = None,
    ) -> ConversationEntry:
        """
        Add a conversation entry to the session.

        Args:
            session: The session to update
            role: Message role (user, assistant, system)
            content: Message content
            action_id: Optional action context
            step_index: Optional step context
            metadata: Optional additional metadata

        Returns:
            The created ConversationEntry
        """
        entry = ConversationEntry(
            role=role,
            content=content,
            action_id=action_id or session.current_action_id,
            step_index=step_index if step_index is not None else session.current_step_index,
            metadata=metadata or {},
        )
        session.conversation_history.append(entry)

        # Also append to conversation.jsonl for durability
        session_dir = self.get_session_dir(session.session_id)
        conversation_file = session_dir / "conversation.jsonl"
        with open(conversation_file, "a") as f:
            f.write(entry.model_dump_json() + "\n")

        self.save_session(session)
        return entry

    def get_progress_summary(self, session: UserSession) -> dict:
        """
        Get a summary of session progress.

        Args:
            session: The session to summarize

        Returns:
            Dictionary with progress metrics
        """
        total_actions = len(session.actions_progress)
        completed_actions = sum(
            1 for a in session.actions_progress if a.status == "completed"
        )
        skipped_actions = sum(
            1 for a in session.actions_progress if a.status == "skipped"
        )
        in_progress_actions = sum(
            1 for a in session.actions_progress if a.status == "in_progress"
        )

        total_steps = sum(
            len(a.steps_progress) for a in session.actions_progress
        )
        completed_steps = sum(
            sum(1 for s in a.steps_progress if s.status == "completed")
            for a in session.actions_progress
        )

        completion_rate = (completed_actions / total_actions * 100) if total_actions > 0 else 0
        step_completion_rate = (completed_steps / total_steps * 100) if total_steps > 0 else 0

        return {
            "total_actions": total_actions,
            "completed_actions": completed_actions,
            "skipped_actions": skipped_actions,
            "in_progress_actions": in_progress_actions,
            "completion_rate": completion_rate,
            "total_steps": total_steps,
            "completed_steps": completed_steps,
            "step_completion_rate": step_completion_rate,
            "total_blockers": len(session.blockers),
            "resolved_blockers": sum(1 for b in session.blockers if b.resolved),
            "total_conversation_turns": len(session.conversation_history),
        }
