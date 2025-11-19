"""
Logging hooks for the agent.
"""

from typing import Any, Dict, Optional, List
from claude_agent_sdk import HookMatcher
from ..core.logging import AgentLogger, ToolLogEntry
from datetime import datetime

def create_logging_hooks(logger: AgentLogger) -> Dict[str, List[HookMatcher]]:
    """
    Create PreToolUse and PostToolUse hooks for logging.

    Args:
        logger: AgentLogger instance to use for logging

    Returns:
        Dictionary with hook configurations
    """

    async def pre_tool_hook(
        input_data: Dict[str, Any],
        tool_use_id: Optional[str],
        context: Any
    ) -> Dict[str, Any]:
        """Hook that runs before tool execution."""
        try:
            tool_name = input_data.get('tool_name', 'unknown')
            tool_input = input_data.get('tool_input', {})

            # Log to agent log
            logger.log_message(f"PRE-TOOL: {tool_name}", level="DEBUG")

            # Log to tools JSONL
            entry = ToolLogEntry(
                timestamp=datetime.now().isoformat(),
                event_type="pre_tool",
                tool_name=tool_name,
                tool_input=tool_input,
                tool_use_id=tool_use_id
            )
            logger.log_tool_call(entry)

        except Exception as e:
            logger.log_message(f"Error in pre_tool_hook: {e}", level="ERROR")

        return {}

    async def post_tool_hook(
        input_data: Dict[str, Any],
        tool_use_id: Optional[str],
        context: Any
    ) -> Dict[str, Any]:
        """Hook that runs after tool execution."""
        try:
            tool_name = input_data.get('tool_name', 'unknown')
            tool_input = input_data.get('tool_input', {})
            tool_output = input_data.get('tool_output', {})

            # Check for errors
            error = None
            if isinstance(tool_output, dict):
                if tool_output.get('is_error'):
                    error = str(tool_output.get('content', 'Unknown error'))

            # Log to agent log
            level = "ERROR" if error else "DEBUG"
            logger.log_message(f"POST-TOOL: {tool_name}", level=level)

            # Log to tools JSONL
            entry = ToolLogEntry(
                timestamp=datetime.now().isoformat(),
                event_type="post_tool",
                tool_name=tool_name,
                tool_input=tool_input,
                tool_output=tool_output,
                tool_use_id=tool_use_id,
                error=error
            )
            logger.log_tool_call(entry)

        except Exception as e:
            logger.log_message(f"Error in post_tool_hook: {e}", level="ERROR")

        return {}

    return {
        'PreToolUse': [
            HookMatcher(hooks=[pre_tool_hook])
        ],
        'PostToolUse': [
            HookMatcher(hooks=[post_tool_hook])
        ]
    }
