"""
Schema validation hooks for the agent.
"""

import json
from typing import Dict, Any, List
from claude_agent_sdk import HookContext, HookMatcher
from pydantic import ValidationError

from ..schemas.journey_map import JourneyMap, PartMap
from ..core.logging import AgentLogger

from datetime import datetime

def log_validation_error(logger: AgentLogger, error_msg: str, status: str = "FAILED"):
    """Log validation error to a text file."""
    log_path = logger.log_file.parent / "validation_errors.txt"
    timestamp = datetime.now().isoformat()
    
    with open(log_path, "a") as f:
        f.write(f"{'='*70}\n")
        f.write(f"Timestamp: {timestamp}\n")
        f.write(f"Status: {status}\n")
        f.write(f"Details:\n{error_msg}\n")
        f.write(f"{'='*70}\n\n")


async def validate_json_hook(
    input_data: Dict[str, Any],
    tool_use_id: str | None,
    context: HookContext,
    logger: AgentLogger
) -> Dict[str, Any]:
    """
    Post-tool hook to validate JSON structure against schemas.
    """
    if input_data.get('tool_name') == 'Write':
        content = input_data.get('tool_input', {}).get('content', '')
        file_path = input_data.get('tool_input', {}).get('file_path', '')

        # Only validate specific files
        if file_path.endswith('journey_map.json'):
            schema_cls = JourneyMap
        elif 'part_map_' in file_path and file_path.endswith('.json'):
            schema_cls = PartMap
        else:
            return {}

        try:
            data = json.loads(content)
            schema_cls(**data)
            
            return {
                'hookSpecificOutput': {
                    'hookEventName': 'PostToolUse',
                    'feedbackMessage': f'✅ Valid {schema_cls.__name__} JSON'
                }
            }

        except ValidationError as e:
            error_details = []
            for error in e.errors():
                field = " -> ".join(str(x) for x in error['loc'])
                msg = error['msg']
                error_details.append(f"  • {field}: {msg}")

            feedback = (
                f'❌ {schema_cls.__name__} schema validation failed:\n\n'
                f'{chr(10).join(error_details)}\n\n'
                f'Please fix the validation errors.\n'
                f'Exit Code: 2'
            )

            log_validation_error(logger, feedback)

            return {
                'hookSpecificOutput': {
                    'hookEventName': 'PostToolUse',
                    'feedbackMessage': feedback
                }
            }

        except json.JSONDecodeError as e:
            msg = f'❌ Invalid JSON syntax: {str(e)}\nExit Code: 2'
            log_validation_error(logger, msg)
            return {
                'hookSpecificOutput': {
                    'hookEventName': 'PostToolUse',
                    'feedbackMessage': msg
                }
            }

    return {}


def create_schema_validation_hooks(logger: AgentLogger) -> Dict[str, List[HookMatcher]]:
    """
    Create hook configuration for JSON schema validation.
    """
    async def bound_validate_hook(input_data, tool_use_id, context):
        return await validate_json_hook(input_data, tool_use_id, context, logger)

    return {
        'PostToolUse': [
            HookMatcher(matcher='Write', hooks=[bound_validate_hook])
        ]
    }
