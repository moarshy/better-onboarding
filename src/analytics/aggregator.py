"""
Analytics Aggregator.

Computes aggregate metrics from session data and events
for Better Onboarding insights and thesis research.
"""

from typing import List, Dict, Optional
from datetime import datetime, timedelta
from collections import Counter

from ..schemas.user_session import UserSession, SessionAnalytics, AnalyticsEvent
from .tracker import AnalyticsTracker


class AnalyticsAggregator:
    """
    Computes aggregate analytics from session data.

    Provides insights into user progress, struggles, and patterns
    for Better Onboarding thesis research.
    """

    @staticmethod
    def compute_session_analytics(
        session: UserSession,
        events: Optional[List[AnalyticsEvent]] = None,
    ) -> SessionAnalytics:
        """
        Compute comprehensive analytics for a session.

        Args:
            session: The user session
            events: Optional list of events (if not provided, just uses session data)

        Returns:
            SessionAnalytics object with computed metrics
        """
        # Basic completion metrics
        total_actions = len(session.actions_progress)
        completed_actions = sum(1 for a in session.actions_progress if a.status == "completed")
        skipped_actions = sum(1 for a in session.actions_progress if a.status == "skipped")
        completion_rate = (completed_actions / total_actions * 100) if total_actions > 0 else 0

        # Time metrics
        total_time = session.total_session_time_seconds
        completed_action_times = [
            a.total_time_spent_seconds
            for a in session.actions_progress
            if a.status == "completed" and a.total_time_spent_seconds > 0
        ]
        avg_time_per_action = (
            sum(completed_action_times) / len(completed_action_times)
            if completed_action_times
            else 0
        )

        # Find fastest/slowest actions
        fastest_action = None
        fastest_time = None
        slowest_action = None
        slowest_time = None

        if completed_action_times:
            action_times = [
                (a.action_id, a.total_time_spent_seconds)
                for a in session.actions_progress
                if a.status == "completed" and a.total_time_spent_seconds > 0
            ]
            if action_times:
                fastest = min(action_times, key=lambda x: x[1])
                slowest = max(action_times, key=lambda x: x[1])
                fastest_action = fastest[0]
                fastest_time = fastest[1]
                slowest_action = slowest[0]
                slowest_time = slowest[1]

        # Blocker metrics
        total_blockers = len(session.blockers)
        resolved_blockers = sum(1 for b in session.blockers if b.resolved)
        unresolved_blockers = total_blockers - resolved_blockers
        blocker_resolution_rate = (
            (resolved_blockers / total_blockers * 100) if total_blockers > 0 else 100
        )

        # Find most problematic action (most blockers)
        action_blocker_counts = Counter(b.action_id for b in session.blockers)
        most_problematic_action = (
            action_blocker_counts.most_common(1)[0][0] if action_blocker_counts else None
        )

        # Conversation metrics
        total_conversation_turns = len(session.conversation_history)
        questions_asked = sum(
            1 for c in session.conversation_history if c.role == "user"
        )
        avg_turns_per_action = (
            total_conversation_turns / total_actions if total_actions > 0 else 0
        )

        # Find help-heavy actions (where user asked most questions)
        action_question_counts = Counter(
            c.action_id for c in session.conversation_history
            if c.role == "user" and c.action_id
        )
        help_heavy_actions = [
            action_id for action_id, count in action_question_counts.most_common(3)
            if count >= 2
        ]

        # Find struggled actions (high time or blockers)
        struggled_actions = []
        for action in session.actions_progress:
            has_blockers = any(b.action_id == action.action_id for b in session.blockers)
            high_time = action.total_time_spent_seconds > avg_time_per_action * 1.5 if avg_time_per_action > 0 else False
            if has_blockers or high_time:
                struggled_actions.append(action.action_id)

        # D1/D7/D30 retention (based on session dates)
        session_dates = [session.created_at]
        first_session_date = session.created_at
        d1_return = False
        d7_return = False
        d30_return = False

        # If we have events, extract activity dates
        if events:
            activity_dates = set()
            for event in events:
                activity_dates.add(event.timestamp.date())
            session_dates = [datetime.combine(d, datetime.min.time()) for d in sorted(activity_dates)]

            if session_dates:
                first_date = session_dates[0].date()
                for d in session_dates:
                    days_diff = (d.date() - first_date).days
                    if 1 <= days_diff <= 2:
                        d1_return = True
                    if 6 <= days_diff <= 8:
                        d7_return = True
                    if 28 <= days_diff <= 32:
                        d30_return = True

        return SessionAnalytics(
            session_id=session.session_id,
            total_actions=total_actions,
            completed_actions=completed_actions,
            skipped_actions=skipped_actions,
            completion_rate=completion_rate,
            total_time_seconds=total_time,
            average_time_per_action_seconds=avg_time_per_action,
            fastest_action=fastest_action,
            fastest_action_time_seconds=fastest_time,
            slowest_action=slowest_action,
            slowest_action_time_seconds=slowest_time,
            total_blockers=total_blockers,
            resolved_blockers=resolved_blockers,
            unresolved_blockers=unresolved_blockers,
            most_problematic_action=most_problematic_action,
            blocker_resolution_rate=blocker_resolution_rate,
            total_conversation_turns=total_conversation_turns,
            questions_asked=questions_asked,
            average_turns_per_action=avg_turns_per_action,
            session_dates=session_dates,
            first_session_date=first_session_date,
            d1_return=d1_return,
            d7_return=d7_return,
            d30_return=d30_return,
            struggled_actions=struggled_actions,
            help_heavy_actions=help_heavy_actions,
        )

    @staticmethod
    def compute_aggregate_analytics(
        sessions: List[UserSession],
    ) -> Dict:
        """
        Compute aggregate analytics across multiple sessions.

        Args:
            sessions: List of user sessions

        Returns:
            Dictionary with aggregate metrics
        """
        if not sessions:
            return {"total_sessions": 0}

        total_sessions = len(sessions)
        completed_sessions = sum(1 for s in sessions if s.status == "completed")
        abandoned_sessions = sum(1 for s in sessions if s.status == "abandoned")

        # Average completion rate
        completion_rates = []
        for session in sessions:
            total = len(session.actions_progress)
            completed = sum(1 for a in session.actions_progress if a.status == "completed")
            if total > 0:
                completion_rates.append(completed / total * 100)

        avg_completion_rate = sum(completion_rates) / len(completion_rates) if completion_rates else 0

        # Average time
        times = [s.total_session_time_seconds for s in sessions if s.total_session_time_seconds > 0]
        avg_time = sum(times) / len(times) if times else 0

        # Most common blockers (by action)
        all_blockers = []
        for session in sessions:
            all_blockers.extend(session.blockers)

        action_blocker_counts = Counter(b.action_id for b in all_blockers)
        top_blocker_actions = action_blocker_counts.most_common(5)

        # Most asked-about actions
        all_questions = []
        for session in sessions:
            all_questions.extend(
                c.action_id for c in session.conversation_history
                if c.role == "user" and c.action_id
            )

        action_question_counts = Counter(all_questions)
        top_question_actions = action_question_counts.most_common(5)

        return {
            "total_sessions": total_sessions,
            "completed_sessions": completed_sessions,
            "abandoned_sessions": abandoned_sessions,
            "session_completion_rate": (completed_sessions / total_sessions * 100) if total_sessions > 0 else 0,
            "average_action_completion_rate": avg_completion_rate,
            "average_session_time_seconds": avg_time,
            "total_blockers_reported": len(all_blockers),
            "top_blocker_actions": [
                {"action_id": action_id, "count": count}
                for action_id, count in top_blocker_actions
            ],
            "top_question_actions": [
                {"action_id": action_id, "count": count}
                for action_id, count in top_question_actions
            ],
        }

    @staticmethod
    def identify_onboarding_gaps(
        sessions: List[UserSession],
    ) -> Dict:
        """
        Identify gaps in the onboarding experience based on user data.

        This is a key insight for the Better Onboarding thesis - understanding
        where users struggle helps improve the onboarding design.

        Args:
            sessions: List of user sessions

        Returns:
            Dictionary with identified gaps
        """
        if not sessions:
            return {"gaps": []}

        gaps = []

        # Analyze skip patterns
        action_skip_counts = Counter()
        action_total_counts = Counter()
        for session in sessions:
            for action in session.actions_progress:
                action_total_counts[action.action_id] += 1
                if action.status == "skipped":
                    action_skip_counts[action.action_id] += 1

        for action_id, total in action_total_counts.items():
            skips = action_skip_counts.get(action_id, 0)
            skip_rate = skips / total if total > 0 else 0
            if skip_rate > 0.3:  # More than 30% skip rate
                gaps.append({
                    "type": "high_skip_rate",
                    "action_id": action_id,
                    "skip_rate": skip_rate,
                    "recommendation": f"Action '{action_id}' has a {skip_rate:.0%} skip rate. "
                                     "Consider reviewing if this step is necessary or needs better framing.",
                })

        # Analyze time outliers (actions taking too long)
        action_times = {}
        for session in sessions:
            for action in session.actions_progress:
                if action.status == "completed" and action.total_time_spent_seconds > 0:
                    if action.action_id not in action_times:
                        action_times[action.action_id] = []
                    action_times[action.action_id].append(action.total_time_spent_seconds)

        overall_avg = sum(
            sum(times) / len(times) for times in action_times.values()
        ) / len(action_times) if action_times else 0

        for action_id, times in action_times.items():
            avg_time = sum(times) / len(times)
            if avg_time > overall_avg * 2:  # Takes more than 2x average
                gaps.append({
                    "type": "high_time_spent",
                    "action_id": action_id,
                    "average_time_seconds": avg_time,
                    "overall_average_seconds": overall_avg,
                    "recommendation": f"Action '{action_id}' takes {avg_time/60:.1f} minutes on average, "
                                     f"which is 2x+ the overall average. Consider breaking it into smaller steps.",
                })

        # Analyze blocker patterns
        action_blocker_counts = Counter()
        for session in sessions:
            for blocker in session.blockers:
                action_blocker_counts[blocker.action_id] += 1

        total_blockers = sum(action_blocker_counts.values())
        for action_id, count in action_blocker_counts.most_common(3):
            if count >= 2 and total_blockers > 0:
                blocker_share = count / total_blockers
                if blocker_share > 0.2:  # More than 20% of all blockers
                    gaps.append({
                        "type": "blocker_hotspot",
                        "action_id": action_id,
                        "blocker_count": count,
                        "blocker_share": blocker_share,
                        "recommendation": f"Action '{action_id}' accounts for {blocker_share:.0%} of all blockers. "
                                         "Review documentation and add more contextual help.",
                    })

        # Analyze help-seeking patterns
        action_question_counts = Counter()
        for session in sessions:
            for entry in session.conversation_history:
                if entry.role == "user" and entry.action_id:
                    action_question_counts[entry.action_id] += 1

        total_questions = sum(action_question_counts.values())
        for action_id, count in action_question_counts.most_common(3):
            if count >= 3 and total_questions > 0:
                question_share = count / total_questions
                if question_share > 0.25:  # More than 25% of all questions
                    gaps.append({
                        "type": "high_help_seeking",
                        "action_id": action_id,
                        "question_count": count,
                        "question_share": question_share,
                        "recommendation": f"Action '{action_id}' generates {question_share:.0%} of all help requests. "
                                         "The documentation may need clarification or more examples.",
                    })

        return {
            "gaps": gaps,
            "total_sessions_analyzed": len(sessions),
            "analysis_timestamp": datetime.now().isoformat(),
        }
