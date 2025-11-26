#!/usr/bin/env python3
"""
Better Onboarding - Interactive CLI Guide

Meet Sherpa - your expert guide through the learning terrain.
An active Claude-powered guide that walks you through learning
a new technology step by step.

Usage:
    uv run python run_onboarding.py --journey <path_to_onboarding_report>
    uv run python run_onboarding.py --list
"""

import asyncio
import argparse
from pathlib import Path
from datetime import datetime

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt
from rich.status import Status

from src.onboarding_cli.theme import OnboardingTheme
from src.core.session_manager import SessionManager
from src.agents.onboarding_agent import OnboardingAgent
from src.analytics.tracker import AnalyticsTracker
from src.utils.journey_loader import (
    load_journey,
    find_journey_reports,
    get_project_name_from_report,
)


class ConversationalOnboarding:
    """
    Conversational onboarding experience powered by Claude.

    Claude actively guides the user through each step, explains concepts,
    answers questions, and celebrates progress.
    """

    def __init__(
        self,
        journey_path: str,
        console: Console,
        session_manager: SessionManager,
    ):
        self.journey_path = journey_path
        self.console = console
        self.session_manager = session_manager

        # Load journey data
        self.journey_map, self.part_maps = load_journey(journey_path)

        # Initialize agent
        self.agent = OnboardingAgent(self.journey_map, self.part_maps)

        # State tracking
        self.current_action_index = 0
        self.current_step_index = 0
        self.session = None
        self.tracker = None

    def print_sherpa(self, message: str) -> None:
        """Print a message from Sherpa with nice formatting."""
        self.console.print()
        self.console.print(Panel(
            Markdown(message),
            title="[bold green]Sherpa[/bold green]",
            border_style="green",
            padding=(1, 2),
        ))
        self.console.print()

    async def agent_thinking(self, coro, message: str = "Sherpa is thinking..."):
        """
        Run an agent coroutine with a thinking indicator.

        Args:
            coro: The coroutine to run (agent method call)
            message: The thinking message to display

        Returns:
            The result of the coroutine
        """
        with Status(f"[green]{message}[/green]", console=self.console, spinner="dots"):
            return await coro

    def print_progress(self) -> None:
        """Print current progress indicator."""
        total_actions = len(self.journey_map.key_actions)
        action_num = self.current_action_index + 1

        if self.current_action_index < total_actions:
            action = self.journey_map.key_actions[self.current_action_index]
            part_map = self.part_maps.get(action.id)
            total_steps = len(part_map.steps) if part_map else 0
            step_num = self.current_step_index + 1

            self.console.print(
                f"[dim]Progress: Action {action_num}/{total_actions} "
                f"| Step {step_num}/{total_steps}[/dim]"
            )

    def get_user_input(self) -> str:
        """Get input from the user."""
        self.print_progress()
        return Prompt.ask("[bold cyan]You[/bold cyan]")

    async def run(self) -> None:
        """Run the conversational onboarding session."""
        # Create session for tracking
        self.session = self.session_manager.create_session(
            journey_map=self.journey_map,
            journey_map_path=self.journey_path,
            part_maps=self.part_maps,
        )
        self.tracker = AnalyticsTracker(
            self.session_manager.get_session_dir(self.session.session_id)
        )
        self.tracker.session_started(self.session.session_id, self.journey_map.project_name)

        # Header
        self.console.print()
        self.console.print(Panel(
            f"[bold]{self.journey_map.project_name}[/bold] Onboarding",
            subtitle=f"Session: {self.session.session_id}",
            style="cyan",
        ))

        try:
            async with self.agent:
                # Phase 1: Introduce the journey
                intro = await self.agent_thinking(
                    self.agent.introduce_journey(),
                    "Sherpa is preparing your journey..."
                )
                self.print_sherpa(intro)

                # Wait for user to confirm before starting
                self.console.print("[dim]Press Enter or type 'ready' to begin...[/dim]")
                user_input = self.get_user_input().strip().lower()

                if user_input in ('quit', 'exit', 'q'):
                    self.console.print("[yellow]See you next time![/yellow]")
                    return

                # Main conversation loop
                await self.conversation_loop()

        except KeyboardInterrupt:
            self.console.print("\n[yellow]Session paused. Your progress has been saved.[/yellow]")
        finally:
            self.session_manager.save_session(self.session)

    async def conversation_loop(self) -> None:
        """Main conversation loop."""
        # Start with first action
        action_intro = await self.agent_thinking(
            self.agent.introduce_action(self.current_action_index),
            "Sherpa is introducing the first action..."
        )
        self.print_sherpa(action_intro)

        while self.current_action_index < len(self.journey_map.key_actions):
            # Get user input
            user_input = self.get_user_input().strip().lower()

            # Handle special commands
            if user_input in ('quit', 'exit', 'q'):
                self.console.print("[yellow]Saving your progress...[/yellow]")
                break

            if user_input in ('skip', 's'):
                # Skip current step/action
                response = await self.advance_step(skipped=True)
                self.print_sherpa(response)
                continue

            if user_input in ('ready', 'next', 'done', 'continue', 'c', 'n', 'yes', 'y', "let's go", 'lets go', 'go'):
                # User is ready to proceed
                response = await self.advance_step()
                self.print_sherpa(response)
                continue

            if user_input in ('help', 'h', '?'):
                self.show_help()
                continue

            if user_input in ('progress', 'status'):
                self.show_detailed_progress()
                continue

            # Regular conversation - let Claude handle it
            response = await self.agent_thinking(
                self.agent.handle_user_response(user_input),
                "Sherpa is thinking..."
            )
            self.print_sherpa(response)

            # Log the conversation
            self.session_manager.add_conversation_entry(
                self.session,
                role="user",
                content=user_input,
            )
            self.session_manager.add_conversation_entry(
                self.session,
                role="assistant",
                content=response,
            )

    async def advance_step(self, skipped: bool = False) -> str:
        """Advance to the next step or action."""
        action = self.journey_map.key_actions[self.current_action_index]
        part_map = self.part_maps.get(action.id)

        if part_map:
            # Track step completion
            if skipped:
                self.tracker.step_skipped(
                    self.session.session_id,
                    action.id,
                    self.current_step_index,
                )
            else:
                self.tracker.step_completed(
                    self.session.session_id,
                    action.id,
                    self.current_step_index,
                    time_spent_seconds=0,  # TODO: track actual time
                )

            self.current_step_index += 1

            # Check if more steps in this action
            if self.current_step_index < len(part_map.steps):
                return await self.agent_thinking(
                    self.agent.introduce_step(
                        self.current_action_index,
                        self.current_step_index,
                    ),
                    "Sherpa is preparing the next step..."
                )

        # Action complete - move to next action
        self.tracker.action_completed(
            self.session.session_id,
            action.id,
            time_spent_seconds=0,
        )

        self.current_action_index += 1
        self.current_step_index = 0

        if self.current_action_index >= len(self.journey_map.key_actions):
            # Journey complete!
            self.session.status = "completed"
            return await self.agent_thinking(
                self.agent.complete_journey(),
                "Sherpa is celebrating your achievement..."
            )

        # Introduce next action
        return await self.agent_thinking(
            self.agent.introduce_action(self.current_action_index),
            "Sherpa is preparing the next action..."
        )

    def show_help(self) -> None:
        """Show help information."""
        help_text = """
**Commands:**
- Type naturally to ask Sherpa questions
- `ready` / `next` / `done` - Move to next step
- `skip` - Skip current step
- `progress` - Show detailed progress
- `quit` - Save and exit

**Tips:**
- Ask questions anytime - Sherpa is here to help!
- Take your time with each step
- It's okay to skip steps you already know
        """
        self.console.print(Panel(
            Markdown(help_text),
            title="Help",
            border_style="blue",
        ))

    def show_detailed_progress(self) -> None:
        """Show detailed progress information."""
        self.console.print()
        self.console.print("[bold]Your Progress[/bold]")
        self.console.print()

        for i, action in enumerate(self.journey_map.key_actions):
            if i < self.current_action_index:
                status = "[green]✔ Completed[/green]"
            elif i == self.current_action_index:
                status = "[yellow]▶ In Progress[/yellow]"
            else:
                status = "[dim]○ Not Started[/dim]"

            self.console.print(f"  {i+1}. {status} {action.name}")

        self.console.print()


def list_available(console: Console) -> None:
    """List available journeys."""
    console.print()
    console.print(Panel(
        "[bold]Better Onboarding[/bold]",
        subtitle="Available Journeys",
        style="cyan",
    ))
    console.print()

    reports = find_journey_reports()
    if reports:
        for idx, report in enumerate(reports, 1):
            project_name = get_project_name_from_report(report)
            console.print(f"  [{idx}] [bold]{project_name}[/bold]")
            console.print(f"      [dim]{report}[/dim]")
            console.print()
    else:
        console.print("[yellow]No journey maps found.[/yellow]")
        console.print("[dim]Run the journey generator first:[/dim]")
        console.print("[dim]  uv run python run_agent.py -r <repo_url>[/dim]")


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Better Onboarding - Interactive Claude-Powered Guide",
    )
    parser.add_argument(
        "--journey", "-j",
        help="Path to the onboarding_report directory",
    )
    parser.add_argument(
        "--list", "-l",
        action="store_true",
        help="List available journeys",
    )

    args = parser.parse_args()

    # Setup
    console = Console(theme=OnboardingTheme.get_rich_theme())
    session_manager = SessionManager()

    # Handle --list
    if args.list:
        list_available(console)
        return

    # Handle --journey
    if args.journey:
        journey_path = args.journey

        if not Path(journey_path).exists():
            console.print(f"[red]Journey path not found: {journey_path}[/red]")
            return

        onboarding = ConversationalOnboarding(
            journey_path=journey_path,
            console=console,
            session_manager=session_manager,
        )
        await onboarding.run()
        return

    # No args - interactive selection
    reports = find_journey_reports()
    if not reports:
        list_available(console)
        return

    console.print()
    console.print(Panel(
        "[bold]Better Onboarding[/bold]\n\n"
        "Meet Sherpa - your expert guide through the learning terrain.\n"
        "Powered by Claude to help you learn new technologies step by step.",
        style="cyan",
    ))
    console.print()

    console.print("[bold]Available Journeys:[/bold]")
    for idx, report in enumerate(reports, 1):
        project_name = get_project_name_from_report(report)
        console.print(f"  [{idx}] {project_name}")

    console.print()
    choice = Prompt.ask(
        "Select a journey",
        choices=[str(i) for i in range(1, len(reports) + 1)],
        default="1",
    )

    journey_path = str(reports[int(choice) - 1])

    onboarding = ConversationalOnboarding(
        journey_path=journey_path,
        console=console,
        session_manager=session_manager,
    )
    await onboarding.run()


if __name__ == "__main__":
    asyncio.run(main())
