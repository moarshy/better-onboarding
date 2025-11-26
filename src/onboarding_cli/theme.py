"""
Theme configuration for the Better Onboarding CLI.

Defines color schemes and styling constants for consistent
Rich-based terminal output.
"""

from rich.theme import Theme
from rich.style import Style


class OnboardingTheme:
    """
    Color theme and styling for the onboarding CLI.

    Uses a professional color palette that works well on both
    light and dark terminals.
    """

    # Primary colors
    PRIMARY = "cyan"
    SECONDARY = "blue"
    ACCENT = "magenta"

    # Status colors
    SUCCESS = "green"
    WARNING = "yellow"
    ERROR = "red"
    INFO = "blue"

    # Step type colors
    PROMPT_COLOR = "yellow"
    WORK_COLOR = "cyan"
    FOLLOW_UP_COLOR = "green"

    # Progress colors
    COMPLETED = "green"
    IN_PROGRESS = "yellow"
    NOT_STARTED = "dim"
    SKIPPED = "dim strike"
    BLOCKED = "red"

    # UI elements
    BORDER = "blue"
    HEADER = "bold cyan"
    SUBHEADER = "bold"
    MUTED = "dim"
    HIGHLIGHT = "bold yellow"

    # Message styles
    USER_MESSAGE = "bold white"
    ASSISTANT_MESSAGE = "white"
    SYSTEM_MESSAGE = "dim italic"

    @classmethod
    def get_rich_theme(cls) -> Theme:
        """
        Get a Rich Theme object with all styles defined.

        Returns:
            Rich Theme for use with Console
        """
        return Theme({
            # Status styles
            "success": cls.SUCCESS,
            "warning": cls.WARNING,
            "error": cls.ERROR,
            "info": cls.INFO,

            # Step styles
            "step.prompt": cls.PROMPT_COLOR,
            "step.work": cls.WORK_COLOR,
            "step.follow_up": cls.FOLLOW_UP_COLOR,

            # Progress styles
            "progress.completed": cls.COMPLETED,
            "progress.in_progress": cls.IN_PROGRESS,
            "progress.not_started": cls.NOT_STARTED,
            "progress.skipped": cls.SKIPPED,
            "progress.blocked": cls.BLOCKED,

            # UI element styles
            "header": cls.HEADER,
            "subheader": cls.SUBHEADER,
            "muted": cls.MUTED,
            "highlight": cls.HIGHLIGHT,

            # Message styles
            "message.user": cls.USER_MESSAGE,
            "message.assistant": cls.ASSISTANT_MESSAGE,
            "message.system": cls.SYSTEM_MESSAGE,

            # Custom component styles
            "panel.border": cls.BORDER,
            "action.name": "bold cyan",
            "action.goal": "italic",
            "subtask.done": "green strike",
            "subtask.pending": "white",
            "menu.option": "bold",
            "menu.key": "yellow bold",
        })

    @classmethod
    def get_step_style(cls, step_type: str) -> str:
        """
        Get the style for a step type.

        Args:
            step_type: One of "prompt", "work", "follow_up"

        Returns:
            Style string for the step type
        """
        styles = {
            "prompt": cls.PROMPT_COLOR,
            "work": cls.WORK_COLOR,
            "follow_up": cls.FOLLOW_UP_COLOR,
        }
        return styles.get(step_type, cls.INFO)

    @classmethod
    def get_status_style(cls, status: str) -> str:
        """
        Get the style for a status.

        Args:
            status: One of "completed", "in_progress", "not_started", "skipped", "blocked"

        Returns:
            Style string for the status
        """
        styles = {
            "completed": cls.COMPLETED,
            "in_progress": cls.IN_PROGRESS,
            "not_started": cls.NOT_STARTED,
            "skipped": cls.SKIPPED,
            "blocked": cls.BLOCKED,
        }
        return styles.get(status, cls.MUTED)

    @classmethod
    def get_status_icon(cls, status: str) -> str:
        """
        Get an icon for a status.

        Args:
            status: One of "completed", "in_progress", "not_started", "skipped", "blocked"

        Returns:
            Unicode icon for the status
        """
        icons = {
            "completed": "[green]\u2714[/green]",  # Checkmark
            "in_progress": "[yellow]\u25b6[/yellow]",  # Play
            "not_started": "[dim]\u25cb[/dim]",  # Empty circle
            "skipped": "[dim]\u21b7[/dim]",  # Skip arrow
            "blocked": "[red]\u2716[/red]",  # X mark
        }
        return icons.get(status, "\u25cb")

    @classmethod
    def get_step_icon(cls, step_type: str) -> str:
        """
        Get an icon for a step type.

        Args:
            step_type: One of "prompt", "work", "follow_up"

        Returns:
            Unicode icon for the step type
        """
        icons = {
            "prompt": "\U0001F4AC",  # Speech bubble
            "work": "\U0001F528",  # Hammer
            "follow_up": "\u2728",  # Sparkles
        }
        return icons.get(step_type, "\u2022")
