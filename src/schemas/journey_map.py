"""
Pydantic schemas for Better Onboarding Journey Maps.
"""

from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class KeyAction(BaseModel):
    """A key action in the onboarding journey."""
    id: str = Field(..., description="Unique identifier for the action")
    name: str = Field(..., description="Human-readable name of the action")
    target_docs: List[str] = Field(..., description="List of documentation files relevant to this action")
    goal: str = Field(..., description="The specific goal/gap this action bridges (e.g., 'Bridge gap from awareness to decision')")


class JourneyMap(BaseModel):
    """The high-level journey map for a project."""
    project_name: str = Field(..., description="Name of the project/library")
    core_use: str = Field(..., description="Definition of the sustainable end state (Core Use)")
    personas: List[str] = Field(..., description="List of target user personas")
    key_actions: List[KeyAction] = Field(..., description="Ordered list of key actions from start to Core Use")


class Step(BaseModel):
    """A single step in a Part Map (Prompt, Work, or Follow-Up)."""
    type: Literal["prompt", "work", "follow_up"] = Field(..., description="The type of step in the 3-part structure")
    content: Optional[str] = Field(None, description="The content/guidance for this step")
    guidance_pattern: Optional[str] = Field(None, description="The guidance pattern used (e.g., 'Defaults', 'Inline Cues')")
    subtasks: Optional[List[str]] = Field(None, description="List of subtasks for 'work' type steps")
    contextual_support: Optional[str] = Field(None, description="Description of contextual support provided")
    acknowledgement: Optional[str] = Field(None, description="Success acknowledgement for 'follow_up' type steps")
    next_action: Optional[str] = Field(None, description="Pointer to the next action for 'follow_up' type steps")


class PartMap(BaseModel):
    """Detailed map for a specific Key Action."""
    action_id: str = Field(..., description="ID of the Key Action this map belongs to")
    steps: List[Step] = Field(..., description="List of steps implementing the Prompt-Work-FollowUp structure")
