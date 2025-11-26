#!/usr/bin/env python3
"""
Better Onboarding - Interactive CLI Guide

Run this script to start an interactive onboarding session guided by
Claude and the Better Onboarding framework.

Usage:
    uv run run_onboarding.py --journey <path_to_onboarding_report>
    uv run run_onboarding.py --resume <session_id>
    uv run run_onboarding.py --list  # List available journeys and sessions
"""

import asyncio
import argparse
from pathlib import Path
from datetime import datetime
from typing import Optional

from rich.console import Console

from src.onboarding_cli.display import OnboardingDisplay
from src.onboarding_cli.prompts import OnboardingPrompts
from src.onboarding_cli.theme import OnboardingTheme
from src.core.session_manager import SessionManager
from src.agents.onboarding_agent import OnboardingAgent
from src.analytics.tracker import AnalyticsTracker
from src.analytics.aggregator import AnalyticsAggregator
from src.utils.journey_loader import (
    load_journey,
    find_journey_reports,
    get_project_name_from_report,
)
from src.schemas.journey_map import JourneyMap, PartMap, KeyAction, Step


async def run_help_mode(
    agent: OnboardingAgent,
    action: KeyAction,
    step: Step,
    display: OnboardingDisplay,
    prompts: OnboardingPrompts,
    session_manager: SessionManager,
    session,
    tracker: AnalyticsTracker,
) -> None:
    """
    Run the help conversation mode.

    Args:
        agent: The onboarding agent
        action: Current action
        step: Current step
        display: Display manager
        prompts: Prompts handler
        session_manager: Session manager
        session: Current session
        tracker: Analytics tracker
    """
    display.print_help_header()

    # Start conversation with current context
    await agent.start_conversation(action, step)

    while True:
        question = prompts.get_help_question()

        if question is None:  # User wants to go back
            break

        # Track help request
        tracker.help_requested(
            session_id=session.session_id,
            action_id=action.id,
            step_index=session.current_step_index,
            question=question,
        )

        # Add to conversation history
        session_manager.add_conversation_entry(
            session=session,
            role="user",
            content=question,
        )

        # Get Claude's response
        display.console.print()
        try:
            response = await agent.get_guidance(question)

            display.print_conversation_message("assistant", response)

            # Track response
            tracker.help_response_received(
                session_id=session.session_id,
                action_id=action.id,
                step_index=session.current_step_index,
                response_length=len(response),
            )

            # Add to conversation history
            session_manager.add_conversation_entry(
                session=session,
                role="assistant",
                content=response,
            )
        except Exception as e:
            display.print_error(f"Error getting response: {e}")

    await agent.end_conversation()


def handle_blocker_report(
    display: OnboardingDisplay,
    prompts: OnboardingPrompts,
    session_manager: SessionManager,
    session,
    action: KeyAction,
    tracker: AnalyticsTracker,
) -> None:
    """
    Handle blocker reporting.

    Args:
        display: Display manager
        prompts: Prompts handler
        session_manager: Session manager
        session: Current session
        action: Current action
        tracker: Analytics tracker
    """
    display.print_blocker_prompt()

    description = prompts.get_blocker_description()
    if description is None:
        return

    severity = prompts.get_blocker_severity()

    blocker = session_manager.add_blocker(
        session=session,
        action_id=action.id,
        description=description,
        step_index=session.current_step_index,
        severity=severity,
    )

    tracker.blocker_reported(session_id=session.session_id, blocker=blocker)

    display.print_success(f"Blocker reported (ID: {blocker.id}). Thank you for the feedback!")


async def run_onboarding_loop(
    session,
    journey_map: JourneyMap,
    part_maps: dict[str, PartMap],
    display: OnboardingDisplay,
    prompts: OnboardingPrompts,
    session_manager: SessionManager,
    tracker: AnalyticsTracker,
) -> None:
    """
    Main onboarding loop - guides user through all actions sequentially.

    Args:
        session: The user session
        journey_map: The journey map
        part_maps: Dictionary of action_id -> PartMap
        display: Display manager
        prompts: Prompts handler
        session_manager: Session manager
        tracker: Analytics tracker
    """
    agent = OnboardingAgent(journey_map, part_maps)

    # Find starting position
    action_ids = [a.id for a in journey_map.key_actions]
    start_action_idx = 0
    if session.current_action_id in action_ids:
        start_action_idx = action_ids.index(session.current_action_id)

    # Update session status
    session.status = "in_progress"
    session_manager.save_session(session)

    step_start_time = datetime.now()

    # Iterate through actions sequentially
    for action_idx in range(start_action_idx, len(journey_map.key_actions)):
        action = journey_map.key_actions[action_idx]
        part_map = part_maps.get(action.id)

        if not part_map:
            display.print_warning(f"No part map found for action: {action.name}")
            continue

        # Update current action
        session.current_action_id = action.id
        session_manager.update_action_status(session, action.id, "in_progress")

        # Track action start
        tracker.action_started(
            session_id=session.session_id,
            action_id=action.id,
            action_name=action.name,
        )

        # Display action header
        display.print_action_header(action, action_idx + 1, len(journey_map.key_actions))

        # Find starting step (for resumed sessions)
        start_step_idx = 0
        if action.id == session.current_action_id:
            start_step_idx = session.current_step_index

        action_start_time = datetime.now()
        action_skipped = False

        # Iterate through steps
        for step_idx in range(start_step_idx, len(part_map.steps)):
            step = part_map.steps[step_idx]

            # Update current step
            session.current_step_index = step_idx
            session_manager.update_step_status(session, action.id, step_idx, "in_progress")

            # Track step start
            tracker.step_started(
                session_id=session.session_id,
                action_id=action.id,
                step_index=step_idx,
                step_type=step.type,
            )

            step_start_time = datetime.now()

            # Display the step
            display.print_step(step, step_idx, len(part_map.steps))

            # Handle user input
            while True:
                choice = prompts.get_step_action()

                if choice == "continue":
                    # Complete step
                    time_spent = int((datetime.now() - step_start_time).total_seconds())
                    session_manager.update_step_status(session, action.id, step_idx, "completed")
                    tracker.step_completed(
                        session_id=session.session_id,
                        action_id=action.id,
                        step_index=step_idx,
                        time_spent_seconds=time_spent,
                    )
                    display.print_success("Step completed!")
                    break

                elif choice == "help":
                    await run_help_mode(
                        agent, action, step, display, prompts,
                        session_manager, session, tracker
                    )
                    # Re-display the step after help
                    display.print_step(step, step_idx, len(part_map.steps))

                elif choice == "blocker":
                    handle_blocker_report(
                        display, prompts, session_manager, session, action, tracker
                    )

                elif choice == "skip":
                    if prompts.confirm_skip():
                        session_manager.update_step_status(session, action.id, step_idx, "skipped")
                        tracker.step_skipped(
                            session_id=session.session_id,
                            action_id=action.id,
                            step_index=step_idx,
                        )
                        display.print_warning("Step skipped.")
                        break

                elif choice == "quit":
                    if prompts.confirm_quit():
                        # Save and exit
                        time_spent = int((datetime.now() - step_start_time).total_seconds())
                        session.total_session_time_seconds += time_spent
                        session_manager.save_session(session)
                        tracker.session_paused(
                            session_id=session.session_id,
                            action_id=action.id,
                            step_index=step_idx,
                        )
                        display.print_info("Session saved. You can resume later!")
                        display.print_session_summary(session)
                        return

            # Reset step timer for next step
            step_start_time = datetime.now()

        # Complete action (if not skipped entirely)
        if not action_skipped:
            action_time = int((datetime.now() - action_start_time).total_seconds())
            session_manager.update_action_status(session, action.id, "completed")
            tracker.action_completed(
                session_id=session.session_id,
                action_id=action.id,
                time_spent_seconds=action_time,
            )
            display.print_success(f"Action '{action.name}' completed!")
            display.console.print()

        # Reset for next action
        session.current_step_index = 0

    # Journey completed!
    session.status = "completed"
    session_manager.save_session(session)

    # Compute analytics
    analytics = AnalyticsAggregator.compute_session_analytics(session)

    tracker.session_completed(
        session_id=session.session_id,
        completion_rate=analytics.completion_rate,
        total_time_seconds=analytics.total_time_seconds,
    )

    display.print_completion(journey_map.project_name)
    display.print_session_summary(session)


def list_available(display: OnboardingDisplay, session_manager: SessionManager) -> None:
    """List available journeys and sessions."""
    display.print_header("Better Onboarding", "Available Journeys & Sessions")

    # Find journeys
    reports = find_journey_reports()
    if reports:
        display.console.print("[bold]Available Journeys:[/bold]")
        for idx, report in enumerate(reports, 1):
            project_name = get_project_name_from_report(report)
            display.console.print(f"  [{idx}] {project_name} ({report})")
        display.console.print()
    else:
        display.print_warning("No journey maps found in data/ directory.")
        display.console.print()

    # Find sessions
    sessions = session_manager.list_sessions()
    if sessions:
        display.console.print("[bold]Existing Sessions:[/bold]")
        for session in sessions[:10]:  # Show last 10
            progress = session_manager.get_progress_summary(session)
            status_icon = OnboardingTheme.get_status_icon(session.status)
            display.console.print(
                f"  {status_icon} {session.session_id} - {session.project_name} "
                f"({progress['completion_rate']:.0f}% complete)"
            )
        display.console.print()
    else:
        display.console.print("[dim]No existing sessions.[/dim]")
        display.console.print()


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Better Onboarding - Interactive CLI Guide",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  uv run run_onboarding.py --journey data/experiment_fastapi_*/onboarding_report
  uv run run_onboarding.py --resume fastapi_20251120_123456
  uv run run_onboarding.py --list
        """,
    )
    parser.add_argument(
        "--journey", "-j",
        help="Path to the onboarding_report directory",
    )
    parser.add_argument(
        "--resume", "-r",
        help="Resume a session by ID",
    )
    parser.add_argument(
        "--list", "-l",
        action="store_true",
        help="List available journeys and sessions",
    )

    args = parser.parse_args()

    # Initialize components
    console = Console(theme=OnboardingTheme.get_rich_theme())
    display = OnboardingDisplay(console)
    prompts = OnboardingPrompts(console)
    session_manager = SessionManager()

    # Handle --list
    if args.list:
        list_available(display, session_manager)
        return

    # Handle --resume
    if args.resume:
        try:
            session = session_manager.load_session(args.resume)
            journey_map, part_maps = load_journey(session.journey_map_path)

            tracker = AnalyticsTracker(session_manager.get_session_dir(session.session_id))
            progress = session_manager.get_progress_summary(session)
            tracker.session_resumed(session.session_id, progress["completion_rate"])

            display.print_header(
                f"Better Onboarding - {journey_map.project_name}",
                "Resuming session..."
            )
            display.print_journey_overview(journey_map, session)

            await run_onboarding_loop(
                session, journey_map, part_maps,
                display, prompts, session_manager, tracker
            )
        except FileNotFoundError as e:
            display.print_error(f"Session not found: {args.resume}")
            return
        return

    # Handle --journey (start new)
    if args.journey:
        journey_path = Path(args.journey)
        if not journey_path.exists():
            display.print_error(f"Journey path not found: {args.journey}")
            return

        journey_map, part_maps = load_journey(str(journey_path))

        # Create new session
        session = session_manager.create_session(
            journey_map=journey_map,
            journey_map_path=str(journey_path),
            part_maps=part_maps,
        )

        tracker = AnalyticsTracker(session_manager.get_session_dir(session.session_id))
        tracker.session_started(session.session_id, journey_map.project_name)

        display.print_header(
            f"Better Onboarding - {journey_map.project_name}",
            f"Session: {session.session_id}"
        )
        display.print_welcome(journey_map.project_name)
        display.print_journey_overview(journey_map, session)
        display.print_actions_list(journey_map, session)

        prompts.press_enter_to_continue()

        await run_onboarding_loop(
            session, journey_map, part_maps,
            display, prompts, session_manager, tracker
        )
        return

    # No arguments - interactive selection
    display.print_header("Better Onboarding", "Interactive Onboarding Guide")

    # Check for existing sessions
    sessions = session_manager.list_sessions()
    if sessions:
        session_infos = [
            {
                "id": s.session_id,
                "project": s.project_name,
                "progress": session_manager.get_progress_summary(s)["completion_rate"],
                "last_activity": s.last_activity_at.strftime("%Y-%m-%d %H:%M"),
            }
            for s in sessions[:5]
        ]
        session_id = prompts.select_session(session_infos)
        if session_id:
            # Resume selected session
            session = session_manager.load_session(session_id)
            journey_map, part_maps = load_journey(session.journey_map_path)

            tracker = AnalyticsTracker(session_manager.get_session_dir(session.session_id))
            progress = session_manager.get_progress_summary(session)
            tracker.session_resumed(session.session_id, progress["completion_rate"])

            display.print_journey_overview(journey_map, session)

            await run_onboarding_loop(
                session, journey_map, part_maps,
                display, prompts, session_manager, tracker
            )
            return

    # Start new session - select journey
    reports = find_journey_reports()
    if not reports:
        display.print_error(
            "No journey maps found. Run the journey generator first:\n"
            "  uv run run_agent.py -r <repo_url>"
        )
        return

    journey_infos = [
        {
            "path": str(report),
            "project": get_project_name_from_report(report),
        }
        for report in reports
    ]
    journey_path = prompts.select_journey(journey_infos)
    if not journey_path:
        return

    journey_map, part_maps = load_journey(journey_path)

    session = session_manager.create_session(
        journey_map=journey_map,
        journey_map_path=journey_path,
        part_maps=part_maps,
    )

    tracker = AnalyticsTracker(session_manager.get_session_dir(session.session_id))
    tracker.session_started(session.session_id, journey_map.project_name)

    display.print_welcome(journey_map.project_name)
    display.print_journey_overview(journey_map, session)
    display.print_actions_list(journey_map, session)

    prompts.press_enter_to_continue()

    await run_onboarding_loop(
        session, journey_map, part_maps,
        display, prompts, session_manager, tracker
    )


if __name__ == "__main__":
    asyncio.run(main())
