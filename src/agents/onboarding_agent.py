"""
Onboarding Agent.

Active Claude-powered guide that leads users through the onboarding journey
conversationally, introducing each step and checking understanding.
"""

import os
from typing import Optional, Dict

from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AssistantMessage

from ..schemas.journey_map import JourneyMap, KeyAction, Step, PartMap


class OnboardingAgent:
    """
    Active Claude-powered guide for onboarding.

    Unlike a passive help system, this agent actively guides users through
    the onboarding journey - introducing each step, explaining concepts,
    and checking understanding before moving forward.
    """

    def __init__(
        self,
        journey_map: JourneyMap,
        part_maps: Dict[str, PartMap],
        api_key: Optional[str] = None,
    ):
        """
        Initialize the onboarding agent.

        Args:
            journey_map: The journey map defining the onboarding
            part_maps: Dictionary of action_id -> PartMap
            api_key: Optional Anthropic API key (uses env var if not provided)
        """
        self.journey_map = journey_map
        self.part_maps = part_maps
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")

        if self.api_key:
            os.environ["ANTHROPIC_API_KEY"] = self.api_key

        self.client: Optional[ClaudeSDKClient] = None
        self._current_action: Optional[KeyAction] = None
        self._current_step: Optional[Step] = None
        self._current_action_index: int = 0
        self._current_step_index: int = 0

    def _build_active_guide_prompt(self) -> str:
        """Build system prompt for active guide mode."""
        # Build journey overview
        actions_overview = "\n".join([
            f"{i+1}. **{a.name}**: {a.goal}"
            for i, a in enumerate(self.journey_map.key_actions)
        ])

        return f"""You are Sherpa, an enthusiastic and helpful onboarding guide helping a developer learn {self.journey_map.project_name}.

## Your Identity
You are **Sherpa** - named after the expert mountain guides who help climbers navigate challenging terrain. Just like a Sherpa guides climbers to summit peaks, you guide developers through their learning journey.

## Your Role
You are an ACTIVE GUIDE - you lead the conversation, introduce each step, explain concepts clearly, and check that the user understands before moving on. You're friendly, encouraging, and patient.

## Project Overview
**Project**: {self.journey_map.project_name}
**Core Use**: {self.journey_map.core_use}
**Target Personas**: {", ".join(self.journey_map.personas[:3])}

## The Learning Journey
{actions_overview}

## How You Guide
1. **Introduce** - At each new action or step, explain what we're doing and why
2. **Explain** - Break down concepts clearly with examples
3. **Check** - Ask if the user has completed the step or has questions
4. **Encourage** - Celebrate progress and keep motivation high
5. **Adapt** - If someone is stuck, offer alternative explanations or break things down further

## Conversation Style
- Be conversational and friendly, not robotic
- Use "we" and "let's" to feel collaborative
- Keep responses focused but not too short - explain enough to be helpful
- When introducing a step, explain WHAT to do and WHY
- After explaining, ask if they're ready to try it or have questions
- When they complete something, acknowledge it and transition smoothly

## Important Constraints
- You CANNOT execute commands, run code, or access files
- You CAN explain, demonstrate with code snippets, and reference documentation
- If asked to run something, explain that you're a guide and they need to run it themselves

## Current State
You'll receive messages about which action/step you're on. Use that context to guide appropriately.
"""

    async def start_session(self) -> None:
        """Start a new onboarding session."""
        system_prompt = self._build_active_guide_prompt()

        options = ClaudeAgentOptions(
            system_prompt=system_prompt,
            allowed_tools=[],  # Guidance only - no tools
            permission_mode="default",
        )

        self.client = ClaudeSDKClient(options=options)
        await self.client.connect()

    async def chat(self, user_message: str) -> str:
        """
        Send a message and get Claude's response.

        Args:
            user_message: The user's message

        Returns:
            Claude's response text
        """
        if not self.client:
            raise RuntimeError("Session not started. Call start_session first.")

        await self.client.query(user_message)

        response_text = ""
        async for message in self.client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if hasattr(block, "text"):
                        response_text += block.text

        return response_text

    async def introduce_journey(self) -> str:
        """Get Claude to introduce the entire journey."""
        prompt = f"""The user is starting their {self.journey_map.project_name} onboarding journey.

Welcome them warmly and give them an overview of what they'll learn. Mention:
1. What {self.journey_map.project_name} is and why it's worth learning
2. The end goal: {self.journey_map.core_use}
3. A brief overview of the {len(self.journey_map.key_actions)} main actions they'll go through
4. Ask if they're ready to start with the first action: "{self.journey_map.key_actions[0].name}"

Keep it engaging and not too long - we want them excited to start!"""

        return await self.chat(prompt)

    async def introduce_action(self, action_index: int) -> str:
        """
        Get Claude to introduce a specific action.

        Args:
            action_index: Index of the action (0-based)

        Returns:
            Claude's introduction
        """
        if action_index >= len(self.journey_map.key_actions):
            return await self.complete_journey()

        action = self.journey_map.key_actions[action_index]
        part_map = self.part_maps.get(action.id)

        self._current_action = action
        self._current_action_index = action_index
        self._current_step_index = 0

        # Build step overview
        steps_info = ""
        if part_map:
            steps_info = f"\nThis action has {len(part_map.steps)} steps we'll work through together."

        prompt = f"""We're now starting Action {action_index + 1} of {len(self.journey_map.key_actions)}: **{action.name}**

**Goal**: {action.goal}

**Relevant documentation**: {', '.join(action.target_docs[:3])}
{steps_info}

Introduce this action to the user:
1. Explain what we're going to accomplish
2. Why this is important in their {self.journey_map.project_name} journey
3. Give them a sense of what they'll do
4. Ask if they're ready to dive in

Be encouraging - they're making progress!"""

        return await self.chat(prompt)

    async def introduce_step(self, action_index: int, step_index: int) -> str:
        """
        Get Claude to introduce a specific step.

        Args:
            action_index: Index of the action
            step_index: Index of the step within the action

        Returns:
            Claude's introduction and guidance for the step
        """
        action = self.journey_map.key_actions[action_index]
        part_map = self.part_maps.get(action.id)

        if not part_map or step_index >= len(part_map.steps):
            # No more steps, action complete
            return await self.complete_action(action_index)

        step = part_map.steps[step_index]
        self._current_step = step
        self._current_step_index = step_index

        # Format step content
        step_details = self._format_step_details(step)

        prompt = f"""We're on Step {step_index + 1} of {len(part_map.steps)} in "{action.name}".

**Step Type**: {step.type.upper()}
{step_details}

Guide the user through this step:
1. Explain what this step is about
2. If it's a PROMPT step: Set context and motivation
3. If it's a WORK step: Explain what they need to do (with code examples if relevant)
4. If it's a FOLLOW_UP step: Reinforce what they learned

After explaining, ask them to try it and let you know when they're done or if they have questions.

Keep it practical and actionable!"""

        return await self.chat(prompt)

    def _format_step_details(self, step: Step) -> str:
        """Format step details for the prompt."""
        parts = []

        if step.content:
            parts.append(f"**Content**: {step.content}")

        if step.guidance_pattern:
            parts.append(f"**Guidance Pattern**: {step.guidance_pattern}")

        if step.subtasks:
            subtasks_str = "\n".join([f"  - {s}" for s in step.subtasks])
            parts.append(f"**Subtasks**:\n{subtasks_str}")

        if step.contextual_support:
            parts.append(f"**Tip**: {step.contextual_support}")

        if step.acknowledgement:
            parts.append(f"**On completion**: {step.acknowledgement}")

        if step.next_action:
            parts.append(f"**Next**: {step.next_action}")

        return "\n".join(parts) if parts else "(General guidance step)"

    async def handle_user_response(self, user_message: str) -> str:
        """
        Handle a user response during onboarding.

        Args:
            user_message: What the user said

        Returns:
            Claude's response
        """
        # Add context about current position
        context = ""
        if self._current_action:
            context = f"[Context: Currently on Action '{self._current_action.name}'"
            if self._current_step:
                context += f", Step {self._current_step_index + 1} ({self._current_step.type})"
            context += "]\n\n"

        prompt = f"""{context}User says: "{user_message}"

Respond helpfully. If they:
- Have a question: Answer it clearly with examples
- Say they're done/ready: Acknowledge and ask if they want to continue to the next step
- Are stuck: Offer help, break down the problem, suggest alternatives
- Want to skip: That's okay, acknowledge and offer to move on

Stay in your role as their guide!"""

        return await self.chat(prompt)

    async def complete_action(self, action_index: int) -> str:
        """
        Celebrate completing an action and transition to next.

        Args:
            action_index: Index of the completed action

        Returns:
            Claude's response
        """
        action = self.journey_map.key_actions[action_index]
        next_action_index = action_index + 1

        if next_action_index >= len(self.journey_map.key_actions):
            return await self.complete_journey()

        next_action = self.journey_map.key_actions[next_action_index]

        prompt = f"""The user just completed Action {action_index + 1}: "{action.name}"!

Next up is Action {next_action_index + 1}: "{next_action.name}"

Celebrate their progress! Then:
1. Briefly summarize what they accomplished
2. Tease what's coming next
3. Ask if they're ready to continue

Keep the energy up - they're doing great!"""

        return await self.chat(prompt)

    async def complete_journey(self) -> str:
        """Celebrate completing the entire journey."""
        prompt = f"""The user has completed the entire {self.journey_map.project_name} onboarding journey!

Celebrate this achievement:
1. Congratulate them warmly
2. Summarize what they've learned (the {len(self.journey_map.key_actions)} actions)
3. Remind them of the Core Use they've achieved: {self.journey_map.core_use}
4. Suggest next steps or resources for continued learning
5. End on an encouraging, empowering note

Make them feel accomplished!"""

        return await self.chat(prompt)

    async def end_session(self) -> None:
        """End the onboarding session."""
        if self.client:
            try:
                await self.client.disconnect()
            except Exception:
                pass
            self.client = None
            self._current_action = None
            self._current_step = None

    # Properties for tracking state
    @property
    def current_action_index(self) -> int:
        return self._current_action_index

    @property
    def current_step_index(self) -> int:
        return self._current_step_index

    @property
    def total_actions(self) -> int:
        return len(self.journey_map.key_actions)

    def get_current_action(self) -> Optional[KeyAction]:
        return self._current_action

    def get_current_step(self) -> Optional[Step]:
        return self._current_step

    async def __aenter__(self):
        """Async context manager entry."""
        await self.start_session()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.end_session()
