import json
from ..schemas.journey_map import PartMap, Step, JourneyMap, KeyAction

def generate_journey_map_example() -> str:
    """
    Generate a JSON example for JourneyMap using the Pydantic model.
    """
    example = JourneyMap(
        project_name="Name of project",
        core_use="Description of sustainable end state",
        personas=["Persona 1", "Persona 2"],
        key_actions=[
            KeyAction(
                id="unique_id_for_action",
                name="Action Name (e.g. Installation)",
                target_docs=["path/to/doc.md"],
                goal="Specific goal of this action"
            )
        ]
    )
    return example.model_dump_json(indent=2)

def generate_part_map_example(action_id: str) -> str:
    """
    Generate a JSON example for PartMap using the Pydantic model.
    """
    example = PartMap(
        action_id=action_id,
        steps=[
            Step(
                type="prompt",
                content="Extract from doc...",
                guidance_pattern="Defaults"
            ),
            Step(
                type="work",
                content="Execute the installation commands.",
                subtasks=["Run npm install", "Configure .env"],
                contextual_support="Explains why .env is needed"
            ),
            Step(
                type="follow_up",
                acknowledgement="You have successfully installed...",
                next_action="Go to Hello World"
            )
        ]
    )
    return example.model_dump_json(indent=2)
