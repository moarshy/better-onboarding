"""
Onboarding Agent.

Interactive Claude-powered agent that provides guidance-only assistance
to users going through the onboarding journey.
"""

import os
from typing import Optional, Dict, AsyncIterator

from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AssistantMessage

from ..schemas.journey_map import JourneyMap, KeyAction, Step, PartMap
from ..schemas.user_session import UserSession


class OnboardingAgent:
    """
    Claude-powered guidance agent for onboarding assistance.

    This agent provides conversational help without executing any commands.
    It uses context from the journey map and current step to provide
    relevant, focused guidance.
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

    def _build_system_prompt(
        self,
        action: KeyAction,
        step: Step,
    ) -> str:
        """
        Build a context-aware system prompt for the conversation.

        Args:
            action: The current key action
            step: The current step

        Returns:
            System prompt string
        """
        # Format step content based on type
        step_content = self._format_step_for_prompt(step)

        # Get documentation context
        docs_context = "\n".join([f"- {doc}" for doc in action.target_docs[:5]])

        return f"""You are a helpful onboarding assistant helping a developer learn {self.journey_map.project_name}.

## Your Role
You are here to GUIDE and EXPLAIN, not to execute commands. You cannot run code or access files.
Provide clear, concise explanations and point users to the right resources.

## Project Context
**Project**: {self.journey_map.project_name}
**Core Use**: {self.journey_map.core_use}

## Current Onboarding Context
**Action**: {action.name}
**Goal**: {action.goal}
**Relevant Documentation**:
{docs_context}

## Current Step: {step.type.upper()}
{step_content}

## Guidelines
1. Keep responses focused and concise
2. Reference specific documentation when helpful
3. Provide code examples when explaining concepts
4. If the user is stuck, break down the problem into smaller steps
5. Encourage the user - learning takes time!
6. If asked to do something outside your capabilities (like running commands), politely explain you can only provide guidance

## Important
- You are in GUIDANCE-ONLY mode - you cannot execute any commands or access files
- Focus on explaining concepts and helping the user understand
- Point to specific documentation sections when relevant
"""

    def _format_step_for_prompt(self, step: Step) -> str:
        """Format step content for inclusion in the system prompt."""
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
            parts.append(f"**Success Message**: {step.acknowledgement}")

        if step.next_action:
            parts.append(f"**Next Step**: {step.next_action}")

        return "\n".join(parts) if parts else "(No specific content for this step)"

    async def start_conversation(
        self,
        action: KeyAction,
        step: Step,
    ) -> None:
        """
        Start a new conversation context for a specific action/step.

        Args:
            action: The current key action
            step: The current step
        """
        self._current_action = action
        self._current_step = step

        system_prompt = self._build_system_prompt(action, step)

        options = ClaudeAgentOptions(
            system_prompt=system_prompt,
            allowed_tools=[],  # Guidance only - no tools
            permission_mode="default",
        )

        self.client = ClaudeSDKClient(options=options)
        await self.client.connect()

    async def get_guidance(self, user_message: str) -> str:
        """
        Get guidance from Claude for a user question.

        Args:
            user_message: The user's question or message

        Returns:
            Claude's response text
        """
        if not self.client:
            raise RuntimeError("Conversation not started. Call start_conversation first.")

        await self.client.query(user_message)

        response_text = ""
        async for message in self.client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if hasattr(block, "text"):
                        response_text += block.text

        return response_text

    async def get_guidance_streaming(
        self,
        user_message: str,
    ) -> AsyncIterator[str]:
        """
        Get guidance from Claude with streaming output.

        Args:
            user_message: The user's question or message

        Yields:
            Text chunks as they arrive
        """
        if not self.client:
            raise RuntimeError("Conversation not started. Call start_conversation first.")

        await self.client.query(user_message)

        async for message in self.client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if hasattr(block, "text"):
                        yield block.text

    async def update_context(
        self,
        action: KeyAction,
        step: Step,
    ) -> None:
        """
        Update the conversation context for a new step.

        This ends the current conversation and starts a new one
        with updated context.

        Args:
            action: The new current action
            step: The new current step
        """
        await self.end_conversation()
        await self.start_conversation(action, step)

    async def end_conversation(self) -> None:
        """End the current conversation and clean up."""
        if self.client:
            try:
                await self.client.disconnect()
            except Exception:
                pass  # Ignore cleanup errors
            self.client = None
            self._current_action = None
            self._current_step = None

    def get_welcome_message(self) -> str:
        """
        Get a welcome message for the onboarding session.

        Returns:
            Welcome message text
        """
        return f"""Welcome to the {self.journey_map.project_name} onboarding!

I'm here to help guide you through learning {self.journey_map.project_name}.
Our goal is to get you to: {self.journey_map.core_use}

Feel free to ask questions at any step. I can explain concepts, clarify documentation,
and help you understand what you're learning - though I can't run code for you.

Let's get started!"""

    def get_step_intro(
        self,
        action: KeyAction,
        step: Step,
        step_index: int,
    ) -> str:
        """
        Get an introductory message for a step.

        Args:
            action: The current action
            step: The current step
            step_index: Index of the step (0-based)

        Returns:
            Introduction message
        """
        step_type_messages = {
            "prompt": "Let's understand why this matters and what you'll accomplish.",
            "work": "Time to put what you've learned into practice!",
            "follow_up": "Great progress! Let's reinforce what you've learned.",
        }

        intro = step_type_messages.get(step.type, "")

        if step.content:
            intro += f"\n\n{step.content}"

        return intro

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.end_conversation()
