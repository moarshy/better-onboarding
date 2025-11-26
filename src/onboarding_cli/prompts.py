"""
User input prompts for the Better Onboarding CLI.

Handles user input collection with validation and styling.
"""

from typing import Optional, List, Literal
from rich.console import Console
from rich.prompt import Prompt, Confirm

from .theme import OnboardingTheme


class OnboardingPrompts:
    """
    User input prompts for the onboarding CLI.

    Provides styled input collection with validation.
    """

    def __init__(self, console: Optional[Console] = None):
        """
        Initialize the prompts handler.

        Args:
            console: Optional Rich Console
        """
        self.console = console or Console(theme=OnboardingTheme.get_rich_theme())

    def get_step_action(self) -> Literal["continue", "help", "blocker", "skip", "quit"]:
        """
        Prompt user for action at a step.

        Returns:
            The selected action
        """
        self.console.print(
            "\n[[yellow bold]C[/]]ontinue  "
            "[[yellow bold]H[/]]elp  "
            "[[yellow bold]B[/]]locker  "
            "[[yellow bold]S[/]]kip  "
            "[[yellow bold]Q[/]]uit"
        )

        while True:
            choice = Prompt.ask(
                "[bold]Choose action[/bold]",
                console=self.console,
                default="c",
            ).lower().strip()

            if choice in ("c", "continue"):
                return "continue"
            elif choice in ("h", "help", "?"):
                return "help"
            elif choice in ("b", "blocker", "block"):
                return "blocker"
            elif choice in ("s", "skip"):
                return "skip"
            elif choice in ("q", "quit", "exit"):
                return "quit"
            else:
                self.console.print("[red]Invalid choice. Please try again.[/red]")

    def get_help_question(self) -> Optional[str]:
        """
        Prompt user for a help question.

        Returns:
            The question text, or None if user wants to go back
        """
        question = Prompt.ask(
            "[cyan]Your question[/cyan] [dim](or 'back' to return)[/dim]",
            console=self.console,
        ).strip()

        if question.lower() in ("back", "exit", "quit", "q"):
            return None
        return question

    def get_blocker_description(self) -> Optional[str]:
        """
        Prompt user for blocker description.

        Returns:
            The blocker description, or None if cancelled
        """
        description = Prompt.ask(
            "[red]Describe the blocker[/red] [dim](or 'cancel' to go back)[/dim]",
            console=self.console,
        ).strip()

        if description.lower() in ("cancel", "back", "exit", "q"):
            return None
        return description

    def get_blocker_severity(self) -> Literal["low", "medium", "high", "critical"]:
        """
        Prompt user for blocker severity.

        Returns:
            The selected severity level
        """
        self.console.print(
            "\n[bold]Severity:[/bold]\n"
            "  [1] Low - Minor inconvenience\n"
            "  [2] Medium - Slows progress\n"
            "  [3] High - Blocks progress significantly\n"
            "  [4] Critical - Cannot continue at all"
        )

        while True:
            choice = Prompt.ask(
                "Select severity",
                console=self.console,
                default="2",
            ).strip()

            severity_map = {
                "1": "low",
                "2": "medium",
                "3": "high",
                "4": "critical",
                "low": "low",
                "medium": "medium",
                "high": "high",
                "critical": "critical",
            }

            if choice.lower() in severity_map:
                return severity_map[choice.lower()]
            else:
                self.console.print("[red]Invalid choice. Please enter 1-4.[/red]")

    def confirm_skip(self) -> bool:
        """
        Confirm that user wants to skip the current step.

        Returns:
            True if confirmed, False otherwise
        """
        return Confirm.ask(
            "[yellow]Are you sure you want to skip this step?[/yellow]",
            console=self.console,
            default=False,
        )

    def confirm_quit(self) -> bool:
        """
        Confirm that user wants to quit.

        Returns:
            True if confirmed, False otherwise
        """
        return Confirm.ask(
            "[yellow]Are you sure you want to quit? Your progress will be saved.[/yellow]",
            console=self.console,
            default=False,
        )

    def select_session(self, sessions: List[dict]) -> Optional[str]:
        """
        Prompt user to select a session to resume.

        Args:
            sessions: List of session info dicts with 'id', 'project', 'progress', 'last_activity'

        Returns:
            Selected session ID, or None for new session
        """
        if not sessions:
            return None

        self.console.print("\n[bold]Available Sessions:[/bold]")
        self.console.print("[dim][0] Start new session[/dim]")

        for idx, session in enumerate(sessions, 1):
            self.console.print(
                f"[{idx}] {session['project']} - {session['progress']}% complete "
                f"[dim](last activity: {session['last_activity']})[/dim]"
            )

        while True:
            choice = Prompt.ask(
                "\n[bold]Select session[/bold]",
                console=self.console,
                default="0",
            ).strip()

            try:
                idx = int(choice)
                if idx == 0:
                    return None
                elif 1 <= idx <= len(sessions):
                    return sessions[idx - 1]["id"]
                else:
                    self.console.print("[red]Invalid choice.[/red]")
            except ValueError:
                self.console.print("[red]Please enter a number.[/red]")

    def select_journey(self, journeys: List[dict]) -> Optional[str]:
        """
        Prompt user to select a journey to start.

        Args:
            journeys: List of journey info dicts with 'path', 'project'

        Returns:
            Selected journey path, or None if cancelled
        """
        if not journeys:
            self.console.print("[red]No journey maps found.[/red]")
            return None

        self.console.print("\n[bold]Available Journeys:[/bold]")

        for idx, journey in enumerate(journeys, 1):
            self.console.print(f"[{idx}] {journey['project']}")

        while True:
            choice = Prompt.ask(
                "\n[bold]Select journey[/bold] [dim](or 'q' to quit)[/dim]",
                console=self.console,
            ).strip()

            if choice.lower() in ("q", "quit", "exit"):
                return None

            try:
                idx = int(choice)
                if 1 <= idx <= len(journeys):
                    return journeys[idx - 1]["path"]
                else:
                    self.console.print("[red]Invalid choice.[/red]")
            except ValueError:
                self.console.print("[red]Please enter a number.[/red]")

    def press_enter_to_continue(self) -> None:
        """Wait for user to press Enter."""
        Prompt.ask(
            "[dim]Press Enter to continue[/dim]",
            console=self.console,
            default="",
        )

    def get_text_input(
        self,
        prompt: str,
        default: Optional[str] = None,
    ) -> str:
        """
        Get free-form text input from user.

        Args:
            prompt: The prompt to display
            default: Optional default value

        Returns:
            User's input
        """
        return Prompt.ask(
            prompt,
            console=self.console,
            default=default or "",
        ).strip()
