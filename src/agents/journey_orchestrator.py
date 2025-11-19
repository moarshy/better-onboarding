"""
Journey Orchestrator Agent.
Analyzes the repository to create the high-level Journey Map.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, List

from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AssistantMessage
from ..hooks.logging_hooks import create_logging_hooks
from ..hooks.schema_validation import create_schema_validation_hooks
from ..core.logging import AgentLogger
from ..schemas.journey_map import JourneyMap
from ..utils.example_generation import generate_journey_map_example

SYSTEM_PROMPT = """You are an expert Technical Onboarding Specialist and Documentation Architect.

Your goal is to analyze a documentation repository and create a "Better Onboarding" Journey Map based on Krystal Higgins' principles.

# Core Principles
1. **Core Use**: Define the sustainable end state where users derive maximum value. Work backwards from here.
2. **Key Actions**: Identify the critical steps that bridge the gap from the user's starting point to Core Use.
3. **Guided Interaction**: Guidance should be embedded at points of interaction (Prompt -> Work -> Follow-Up).

# Your Task
1. Explore the repository to understand the project structure and documentation organization (e.g., look for `mkdocs.yml`, `docusaurus.config.js`, `docs/` folder).
2. Identify the "Core Use" of the project. What is the ultimate goal for a developer using this?
3. Identify the "Key Actions" a user must take to reach Core Use. These are typically:
    - Discovery/Evaluation
    - Installation/Setup
    - First Success (Hello World)
    - Integration/Configuration
    - Advanced/Core Usage
4. Map these actions to specific documentation files.
5. Output a `journey_map.json` file.

# Output Format
You MUST use the `Write` tool to create a file named `0.journey_map.json` in the current directory.
The JSON must strictly follow this schema:

```json
{example_json}
```

Be thorough in your analysis. Read the documentation files to ensure they are relevant to the actions.
"""

class JourneyOrchestratorAgent:
    def __init__(self, api_key: str, logger: AgentLogger):
        self.api_key = api_key
        self.logger = logger
        # Set env var for SDK
        os.environ['ANTHROPIC_API_KEY'] = api_key

    async def run(self, repo_path: Path, output_dir: Path) -> JourneyMap:
        """
        Run the agent to generate the journey map.
        """
        self.logger.log_message(f"Starting JourneyOrchestratorAgent in {repo_path}")
        
        # Combine hooks
        logging_hooks = create_logging_hooks(self.logger)
        validation_hooks = create_schema_validation_hooks(self.logger)
        
        combined_hooks = {**logging_hooks}
        for event, matchers in validation_hooks.items():
            if event in combined_hooks:
                combined_hooks[event].extend(matchers)
            else:
                combined_hooks[event] = matchers

        # Generate example JSON dynamically
        example_json = generate_journey_map_example()

        options = ClaudeAgentOptions(
            system_prompt=SYSTEM_PROMPT.format(example_json=example_json),
            allowed_tools=["Read", "ListDir", "Write"],
            permission_mode="acceptEdits", # Auto-approve for automation
            cwd=str(repo_path),
            hooks=combined_hooks
        )

        async with ClaudeSDKClient(options=options) as client:
            prompt = f"Analyze this repository and create a `0.journey_map.json` in {output_dir}. The repository root is {repo_path}."
            self.logger.log_conversation_message("user", prompt)
            
            await client.query(prompt)
            
            async for message in client.receive_response():
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if hasattr(block, 'text'):
                            self.logger.log_conversation_message("assistant", block.text)

        # Load and return the result
        result_file = output_dir / "0.journey_map.json"
        if not result_file.exists():
            raise RuntimeError("Agent failed to create 0.journey_map.json")
            
        with open(result_file) as f:
            data = json.load(f)
            return JourneyMap(**data)
