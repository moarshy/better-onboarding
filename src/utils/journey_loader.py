"""
Journey Loader Utility.

Loads journey maps and part maps from the onboarding report directory.
"""

import json
from pathlib import Path
from typing import Dict, Tuple, Optional, List

from ..schemas.journey_map import JourneyMap, PartMap


class JourneyLoader:
    """
    Loads journey maps and part maps from an onboarding report directory.

    Expected directory structure:
    onboarding_report/
    ├── 0.journey_map.json
    ├── 1.part_map_evaluate.json
    ├── 2.part_map_environment_setup.json
    └── ...
    """

    def __init__(self, report_dir: Path):
        """
        Initialize the journey loader.

        Args:
            report_dir: Path to the onboarding_report directory
        """
        self.report_dir = Path(report_dir)
        if not self.report_dir.exists():
            raise FileNotFoundError(f"Report directory not found: {report_dir}")

    def load_journey_map(self) -> JourneyMap:
        """
        Load the journey map from 0.journey_map.json.

        Returns:
            The loaded JourneyMap

        Raises:
            FileNotFoundError: If journey map file doesn't exist
        """
        journey_file = self.report_dir / "0.journey_map.json"
        if not journey_file.exists():
            raise FileNotFoundError(f"Journey map not found: {journey_file}")

        data = json.loads(journey_file.read_text())
        return JourneyMap(**data)

    def load_part_map(self, action_id: str) -> Optional[PartMap]:
        """
        Load a specific part map by action ID.

        Args:
            action_id: The action ID to load

        Returns:
            The loaded PartMap, or None if not found
        """
        # Part map files follow pattern: {index}.part_map_{action_id}.json
        for file in self.report_dir.glob("*.part_map_*.json"):
            if f"part_map_{action_id}" in file.name:
                data = json.loads(file.read_text())
                return PartMap(**data)
        return None

    def load_all_part_maps(self) -> Dict[str, PartMap]:
        """
        Load all part maps from the directory.

        Returns:
            Dictionary mapping action_id to PartMap
        """
        part_maps = {}
        for file in sorted(self.report_dir.glob("*.part_map_*.json")):
            data = json.loads(file.read_text())
            part_map = PartMap(**data)
            part_maps[part_map.action_id] = part_map
        return part_maps

    def load_all(self) -> Tuple[JourneyMap, Dict[str, PartMap]]:
        """
        Load both the journey map and all part maps.

        Returns:
            Tuple of (JourneyMap, dict of action_id -> PartMap)
        """
        journey_map = self.load_journey_map()
        part_maps = self.load_all_part_maps()
        return journey_map, part_maps


def load_journey(report_path: str) -> Tuple[JourneyMap, Dict[str, PartMap]]:
    """
    Convenience function to load a journey from a path.

    Args:
        report_path: Path to the onboarding_report directory

    Returns:
        Tuple of (JourneyMap, dict of action_id -> PartMap)
    """
    loader = JourneyLoader(Path(report_path))
    return loader.load_all()


def find_journey_reports(data_dir: Path = Path("data")) -> List[Path]:
    """
    Find all onboarding_report directories in the data directory.

    Args:
        data_dir: Base data directory to search

    Returns:
        List of paths to onboarding_report directories
    """
    reports = []
    for experiment_dir in data_dir.iterdir():
        if experiment_dir.is_dir():
            report_dir = experiment_dir / "onboarding_report"
            if report_dir.exists() and (report_dir / "0.journey_map.json").exists():
                reports.append(report_dir)
    return sorted(reports)


def get_project_name_from_report(report_dir: Path) -> str:
    """
    Get the project name from a report directory.

    Args:
        report_dir: Path to the onboarding_report directory

    Returns:
        Project name from the journey map
    """
    journey_file = report_dir / "0.journey_map.json"
    if journey_file.exists():
        data = json.loads(journey_file.read_text())
        return data.get("project_name", "Unknown")
    return "Unknown"
