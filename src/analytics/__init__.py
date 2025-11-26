"""
Analytics module for Better Onboarding.

Provides event tracking, metrics aggregation, and analytics
reporting for understanding user onboarding patterns.
"""

from .tracker import AnalyticsTracker
from .aggregator import AnalyticsAggregator

__all__ = ["AnalyticsTracker", "AnalyticsAggregator"]
