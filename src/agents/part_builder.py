"""
Part Builder Agent.
Analyzes specific docs to build detailed Part Maps.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, List

from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AssistantMessage
from ..hooks.logging_hooks import create_logging_hooks
from ..hooks.schema_validation import create_schema_validation_hooks
from ..core.logging import AgentLogger
from ..schemas.journey_map import PartMap, KeyAction
from ..utils.example_generation import generate_part_map_example

SYSTEM_PROMPT = """You are an expert Technical Onboarding Specialist.

Your goal is to analyze specific documentation files and map them to the "Better Onboarding" 3-part structure: **Prompt -> Work -> Follow-Up**.

# The Structure
For the assigned Key Action, identify the steps in the documentation that correspond to:

1.  **The Prompt**: Making the case for action. Context, benefits, expectations.
2.  **The Work**: The actual subtasks/commands. Continuity, contextual support, error handling.
3.  **The Follow-Up**: Acknowledging success, reinforcing value, connecting to next steps.

# Your Task
1.  Read the provided documentation files.
2.  Extract the content and map it to the Prompt/Work/Follow-Up structure.
3.  Identify guidance patterns used (e.g., Defaults, Inline Cues, Hints).
4.  Output a `part_map_{action_id}.json` file.

# Output Format
You MUST use the `Write` tool to create the requested JSON file in the current directory.
The JSON must strictly follow this schema.
IMPORTANT: `subtasks` must be a list of strings. `next_action` must be a single string. `contextual_support` must be a single string. Do not use objects for these fields.

```json
{example_json}
```
"""

class PartBuilderAgent:
    def __init__(self, api_key: str, logger: AgentLogger):
        self.api_key = api_key
        self.logger = logger
        os.environ['ANTHROPIC_API_KEY'] = api_key

    async def run(self, repo_path: Path, output_dir: Path, action: KeyAction, index: int) -> PartMap:
        """
        Run the agent to generate a part map for a specific action.
        """
        self.logger.log_message(f"Starting PartBuilderAgent for action: {action.name} (Index: {index})")

        logging_hooks = create_logging_hooks(self.logger)
        validation_hooks = create_schema_validation_hooks(self.logger)

        combined_hooks = {**logging_hooks}
        for event, matchers in validation_hooks.items():
            if event in combined_hooks:
                combined_hooks[event].extend(matchers)
            else:
                combined_hooks[event] = matchers

        # Generate example JSON dynamically
        example_json = generate_part_map_example(action.id)

        # Construct filename with index
        filename = f"{index}.part_map_{action.id}.json"

        options = ClaudeAgentOptions(
            system_prompt=SYSTEM_PROMPT.format(action_id=action.id, example_json=example_json),
            allowed_tools=["Read", "Write"],
            permission_mode="acceptEdits",
            cwd=str(repo_path),
            hooks=combined_hooks
        )

        async with ClaudeSDKClient(options=options) as client:
            # Construct prompt with specific docs to analyze
            docs_list = ", ".join(action.target_docs)
            prompt = (
                f"Analyze the following documentation files for the action '{action.name}' (ID: {action.id}): {docs_list}.\n"
                f"The goal of this action is: {action.goal}.\n"
                f"Create `{filename}` in {output_dir}."
            )
            self.logger.log_conversation_message("user", prompt)

            await client.query(prompt)

            async for message in client.receive_response():
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if hasattr(block, 'text'):
                            self.logger.log_conversation_message("assistant", block.text)

        result_file = output_dir / filename
        if not result_file.exists():
            raise RuntimeError(f"Agent failed to create {filename}")

        with open(result_file) as f:
            data = json.load(f)
            return PartMap(**data)
