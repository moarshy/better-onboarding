"""
Onboarding CLI module for the Better Onboarding interactive agent.

Provides Rich-based terminal UI components for guiding users
through their onboarding journey.
"""

from .theme import OnboardingTheme
from .display import OnboardingDisplay
from .prompts import OnboardingPrompts

__all__ = ["OnboardingTheme", "OnboardingDisplay", "OnboardingPrompts"]
