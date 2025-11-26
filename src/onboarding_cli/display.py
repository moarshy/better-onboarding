"""
Display components for the Better Onboarding CLI.

Provides Rich-based UI elements for displaying journey progress,
steps, conversations, and user prompts.
"""

from typing import Optional, List, Dict, Any
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, BarColumn, TextColumn, TaskProgressColumn
from rich.markdown import Markdown
from rich.text import Text
from rich.rule import Rule
from rich.box import ROUNDED, SIMPLE
from rich.columns import Columns
from rich.padding import Padding

from .theme import OnboardingTheme
from ..schemas.journey_map import JourneyMap, KeyAction, Step, PartMap
from ..schemas.user_session import UserSession, ActionProgress


class OnboardingDisplay:
    """
    Rich-based display manager for the onboarding CLI.

    Provides methods for rendering journey progress, steps,
    conversations, and interactive menus.
    """

    def __init__(self, console: Optional[Console] = None):
        """
        Initialize the display manager.

        Args:
            console: Optional Rich Console. Creates one if not provided.
        """
        self.console = console or Console(theme=OnboardingTheme.get_rich_theme())
        self.theme = OnboardingTheme

    def clear(self) -> None:
        """Clear the console screen."""
        self.console.clear()

    def print_header(self, title: str, subtitle: Optional[str] = None) -> None:
        """
        Print a styled header.

        Args:
            title: Main title text
            subtitle: Optional subtitle
        """
        self.console.print()
        self.console.print(
            Panel(
                Text(title, style="bold cyan", justify="center"),
                subtitle=subtitle,
                box=ROUNDED,
                border_style="cyan",
                padding=(1, 2),
            )
        )
        self.console.print()

    def print_journey_overview(
        self,
        journey_map: JourneyMap,
        session: UserSession,
    ) -> None:
        """
        Print an overview of the journey with progress.

        Args:
            journey_map: The journey map
            session: The user's session
        """
        # Core Use panel
        self.console.print(
            Panel(
                f"[bold]Core Use:[/bold] {journey_map.core_use}",
                title="Goal",
                border_style="green",
                padding=(0, 1),
            )
        )

        # Progress bar
        total = len(journey_map.key_actions)
        completed = sum(
            1 for a in session.actions_progress if a.status == "completed"
        )
        progress_pct = (completed / total * 100) if total > 0 else 0

        self.console.print()
        self.console.print(f"[bold]Your Progress:[/bold] {completed}/{total} actions ({progress_pct:.0f}%)")

        # Visual progress bar
        with Progress(
            TextColumn("[progress.description]{task.description}"),
            BarColumn(bar_width=40),
            TaskProgressColumn(),
            console=self.console,
            transient=True,
        ) as progress:
            task = progress.add_task("Progress", total=total, completed=completed)
            progress.update(task, completed=completed)

        self.console.print()

    def print_actions_list(
        self,
        journey_map: JourneyMap,
        session: UserSession,
        highlight_current: bool = True,
    ) -> None:
        """
        Print a list of all actions with their status.

        Args:
            journey_map: The journey map
            session: The user's session
            highlight_current: Whether to highlight the current action
        """
        self.console.print()
        self.console.print("[bold]Key Actions[/bold]")
        self.console.print()

        for idx, action in enumerate(journey_map.key_actions, 1):
            # Get action progress
            action_progress = next(
                (a for a in session.actions_progress if a.action_id == action.id),
                None
            )
            status = action_progress.status if action_progress else "not_started"

            # Style based on current
            is_current = action.id == session.current_action_id
            icon = self.theme.get_status_icon(status)

            # Format number with padding
            num = f"{idx:2d}"

            # Highlight current action
            if is_current and highlight_current:
                action_name = f"[bold yellow]{action.name}[/bold yellow]"
                pointer = "[yellow]>[/yellow]"
            else:
                action_name = f"[bold]{action.name}[/bold]"
                pointer = " "

            # Truncate goal
            goal_preview = action.goal[:50] + "..." if len(action.goal) > 50 else action.goal

            self.console.print(f"  {pointer} {num}. {icon} {action_name}")
            self.console.print(f"        [dim]{goal_preview}[/dim]")

        self.console.print()

    def print_action_header(
        self,
        action: KeyAction,
        index: int,
        total: int,
    ) -> None:
        """
        Print the header for an action.

        Args:
            action: The key action
            index: Current action index (1-based)
            total: Total number of actions
        """
        self.console.print()
        self.console.print(
            Rule(f"[bold cyan]Action {index}/{total}: {action.name}[/]")
        )
        self.console.print(f"[italic]{action.goal}[/]")
        self.console.print()

    def print_step(
        self,
        step: Step,
        step_index: int,
        total_steps: int,
        completed_subtasks: Optional[List[int]] = None,
    ) -> None:
        """
        Print a step with its content.

        Args:
            step: The step to display
            step_index: Current step index (0-based)
            total_steps: Total number of steps
            completed_subtasks: Optional list of completed subtask indices
        """
        completed_subtasks = completed_subtasks or []

        # Step type with icon
        icon = self.theme.get_step_icon(step.type)
        style = self.theme.get_step_style(step.type)
        step_type_display = step.type.upper().replace("_", "-")

        self.console.print(
            Panel(
                self._format_step_content(step, completed_subtasks),
                title=f"{icon} Step {step_index + 1}/{total_steps}: [{style}]{step_type_display}[/]",
                border_style=style,
                padding=(1, 2),
            )
        )

    def _format_step_content(
        self,
        step: Step,
        completed_subtasks: List[int],
    ) -> str:
        """Format the content of a step for display."""
        parts = []

        # Main content
        if step.content:
            parts.append(step.content)

        # Guidance pattern
        if step.guidance_pattern:
            parts.append(f"\n[dim]Pattern: {step.guidance_pattern}[/dim]")

        # Subtasks (for work steps)
        if step.subtasks:
            parts.append("\n[bold]Subtasks:[/bold]")
            for idx, subtask in enumerate(step.subtasks):
                if idx in completed_subtasks:
                    parts.append(f"  [green]\u2714[/green] [strike]{subtask}[/strike]")
                else:
                    parts.append(f"  [dim]\u25cb[/dim] {subtask}")

        # Contextual support
        if step.contextual_support:
            parts.append(f"\n[dim italic]Tip: {step.contextual_support}[/dim italic]")

        # Acknowledgement (for follow-up steps)
        if step.acknowledgement:
            parts.append(f"\n[green]\u2728 {step.acknowledgement}[/green]")

        # Next action pointer
        if step.next_action:
            parts.append(f"\n[blue]\u2192 Next: {step.next_action}[/blue]")

        return "\n".join(parts)

    def print_menu(
        self,
        options: List[tuple[str, str, str]],
        title: Optional[str] = None,
    ) -> None:
        """
        Print an action menu.

        Args:
            options: List of (key, label, description) tuples
            title: Optional menu title
        """
        if title:
            self.console.print(f"\n[bold]{title}[/bold]")

        self.console.print()
        for key, label, description in options:
            self.console.print(
                f"  [[yellow bold]{key}[/]] {label} [dim]- {description}[/dim]"
            )
        self.console.print()

    def print_conversation_message(
        self,
        role: str,
        content: str,
        show_role: bool = True,
    ) -> None:
        """
        Print a conversation message.

        Args:
            role: Message role (user, assistant, system)
            content: Message content
            show_role: Whether to show the role label
        """
        if role == "user":
            prefix = "[bold cyan]You:[/bold cyan]" if show_role else ""
            style = "white"
        elif role == "assistant":
            prefix = "[bold green]Claude:[/bold green]" if show_role else ""
            style = "white"
        else:
            prefix = "[dim]System:[/dim]" if show_role else ""
            style = "dim italic"

        if show_role:
            self.console.print(prefix)
        self.console.print(Markdown(content) if role == "assistant" else Text(content, style=style))
        self.console.print()

    def print_help_header(self) -> None:
        """Print the header for help/conversation mode."""
        self.console.print()
        self.console.print(
            Panel(
                "[bold]Ask Claude for Help[/bold]\n\n"
                "Type your question and press Enter.\n"
                "Type [yellow]'back'[/yellow] to return to the step.",
                border_style="green",
                padding=(1, 2),
            )
        )
        self.console.print()

    def print_blocker_prompt(self) -> None:
        """Print the blocker reporting prompt."""
        self.console.print()
        self.console.print(
            Panel(
                "[bold red]Report a Blocker[/bold red]\n\n"
                "Describe what's blocking your progress.\n"
                "This helps us improve the onboarding experience.",
                border_style="red",
                padding=(1, 2),
            )
        )
        self.console.print()

    def print_success(self, message: str) -> None:
        """Print a success message."""
        self.console.print(f"[green]\u2714 {message}[/green]")

    def print_warning(self, message: str) -> None:
        """Print a warning message."""
        self.console.print(f"[yellow]\u26a0 {message}[/yellow]")

    def print_error(self, message: str) -> None:
        """Print an error message."""
        self.console.print(f"[red]\u2716 {message}[/red]")

    def print_info(self, message: str) -> None:
        """Print an info message."""
        self.console.print(f"[blue]\u2139 {message}[/blue]")

    def print_session_summary(self, session: UserSession) -> None:
        """
        Print a summary of the session.

        Args:
            session: The user session
        """
        total_actions = len(session.actions_progress)
        completed = sum(1 for a in session.actions_progress if a.status == "completed")
        skipped = sum(1 for a in session.actions_progress if a.status == "skipped")

        summary = Table(title="Session Summary", box=ROUNDED)
        summary.add_column("Metric", style="bold")
        summary.add_column("Value")

        summary.add_row("Actions Completed", f"[green]{completed}[/green] / {total_actions}")
        summary.add_row("Actions Skipped", f"[yellow]{skipped}[/yellow]")
        summary.add_row("Blockers Reported", str(len(session.blockers)))
        summary.add_row("Conversation Turns", str(len(session.conversation_history)))
        summary.add_row(
            "Time Spent",
            f"{session.total_session_time_seconds // 60} min {session.total_session_time_seconds % 60} sec"
        )

        self.console.print()
        self.console.print(summary)

    def print_welcome(self, project_name: str) -> None:
        """
        Print a welcome message.

        Args:
            project_name: Name of the project
        """
        self.console.print()
        self.console.print(
            Panel(
                f"[bold cyan]Welcome to Better Onboarding[/bold cyan]\n\n"
                f"Let's help you learn [bold]{project_name}[/bold] step by step.\n\n"
                f"[dim]Press [yellow]C[/yellow] to continue, [yellow]H[/yellow] for help, "
                f"or [yellow]Q[/yellow] to quit at any time.[/dim]",
                border_style="cyan",
                padding=(1, 2),
            )
        )
        self.console.print()

    def print_completion(self, project_name: str) -> None:
        """
        Print a completion message.

        Args:
            project_name: Name of the project
        """
        self.console.print()
        self.console.print(
            Panel(
                f"[bold green]\u2728 Congratulations! \u2728[/bold green]\n\n"
                f"You've completed the [bold]{project_name}[/bold] onboarding journey!\n\n"
                f"You're now ready to build amazing things with {project_name}.",
                border_style="green",
                padding=(1, 2),
            )
        )
        self.console.print()
