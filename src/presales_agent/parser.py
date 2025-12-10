"""Parser for extracting tool calls and ReAct steps from LLM responses.

This module provides utilities to parse the LLM's text output and extract
structured information like tool calls, thoughts, actions, and observations.
"""

import json
import re
from typing import Any

from presales_agent.models import AgentStep


def parse_tool_calls_from_text(text: str) -> list[dict[str, Any]]:
    """Parse tool calls from LLM text response (fallback method).

    This function uses regex patterns to extract tool calls when the LLM
    doesn't use native function calling. It looks for patterns like:
    "Action: tool_name" followed by "Input: {...}"

    Args:
        text: Text response from the LLM

    Returns:
        List of tool call dictionaries with name and arguments
    """
    tool_calls = []

    # Pattern to match: Action: tool_name
    action_pattern = r"Action:\s*(\w+)"
    # Pattern to match: Input: {...} or Action Input: {...}
    input_pattern = r"(?:Action )?Input:\s*(\{[^}]+\}|\{.*?\})"

    # Find all Action matches
    action_matches = list(re.finditer(action_pattern, text, re.IGNORECASE))

    for i, action_match in enumerate(action_matches):
        tool_name = action_match.group(1)

        # Look for the corresponding Input after this Action
        # Search from the end of the action match to the start of next action (or end of text)
        search_start = action_match.end()
        search_end = (
            action_matches[i + 1].start() if i + 1 < len(action_matches) else len(text)
        )
        search_region = text[search_start:search_end]

        # Find input in this region
        input_match = re.search(input_pattern, search_region, re.IGNORECASE | re.DOTALL)

        if input_match:
            try:
                # Try to parse the JSON arguments
                arguments_str = input_match.group(1)
                arguments = json.loads(arguments_str)

                tool_calls.append(
                    {
                        "name": tool_name,
                        "arguments": arguments,
                    }
                )
            except json.JSONDecodeError:
                # If JSON parsing fails, treat the whole string as a single argument
                tool_calls.append(
                    {
                        "name": tool_name,
                        "arguments": {"input": input_match.group(1)},
                    }
                )
        else:
            # No input found, call with empty arguments
            tool_calls.append(
                {
                    "name": tool_name,
                    "arguments": {},
                }
            )

    return tool_calls


def extract_react_step(text: str) -> AgentStep | None:
    """Extract a ReAct step (Thought, Action, Observation) from LLM response.

    This function parses the LLM output to identify the components of a
    ReAct step: what the agent is thinking, what action it wants to take,
    and what it observed from previous actions.

    Args:
        text: Text response from the LLM

    Returns:
        AgentStep object or None if no valid step found
    """
    # Pattern to extract Thought
    thought_pattern = r"Thought:\s*(.+?)(?=\n(?:Action|Observation|Final Answer)|$)"
    # Pattern to extract Action
    action_pattern = r"Action:\s*(\w+)"
    # Pattern to extract Action Input
    input_pattern = r"(?:Action )?Input:\s*(\{[^}]+\}|\{.*?\})"
    # Pattern to extract Observation
    observation_pattern = r"Observation:\s*(.+?)(?=\n(?:Thought|Action|Final Answer)|$)"

    # Extract thought
    thought_match = re.search(thought_pattern, text, re.IGNORECASE | re.DOTALL)
    thought = thought_match.group(1).strip() if thought_match else ""

    # Extract action
    action_match = re.search(action_pattern, text, re.IGNORECASE)
    action = action_match.group(1).strip() if action_match else None

    # Extract action input
    action_input = None
    if action:
        input_match = re.search(input_pattern, text, re.IGNORECASE | re.DOTALL)
        if input_match:
            try:
                action_input = json.loads(input_match.group(1))
            except json.JSONDecodeError:
                action_input = {"input": input_match.group(1)}

    # Extract observation
    observation_match = re.search(observation_pattern, text, re.IGNORECASE | re.DOTALL)
    observation = observation_match.group(1).strip() if observation_match else None

    # Create step only if we have at least a thought
    if thought or action or observation:
        return AgentStep(
            thought=thought or "Processing...",
            action=action,
            action_input=action_input,
            observation=observation,
        )

    return None


def is_final_answer(text: str) -> bool:
    """Check if the LLM response contains a final answer.

    Args:
        text: Text response from the LLM

    Returns:
        True if text contains "Final Answer", False otherwise
    """
    return bool(re.search(r"Final Answer:", text, re.IGNORECASE))


def extract_final_answer(text: str) -> str | None:
    """Extract the final answer from LLM response.

    Args:
        text: Text response from the LLM

    Returns:
        Final answer text or None if not found
    """
    pattern = r"Final Answer:\s*(.+?)(?=\n\n|$)"
    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)

    if match:
        return match.group(1).strip()

    return None


def clean_json_string(text: str) -> str:
    """Clean and prepare a string for JSON parsing.

    This function removes common formatting issues that prevent JSON parsing,
    such as single quotes instead of double quotes, trailing commas, etc.

    Args:
        text: Text that should be valid JSON

    Returns:
        Cleaned text ready for JSON parsing
    """
    # Replace single quotes with double quotes (basic case)
    text = text.replace("'", '"')

    # Remove trailing commas before closing braces/brackets
    text = re.sub(r",\s*([}\]])", r"\1", text)

    # Remove newlines and extra spaces
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def validate_tool_call(tool_call: dict[str, Any], available_tools: set[str]) -> bool:
    """Validate that a tool call is properly formatted and uses an available tool.

    Args:
        tool_call: Tool call dictionary with 'name' and 'arguments'
        available_tools: Set of available tool names

    Returns:
        True if valid, False otherwise
    """
    if not isinstance(tool_call, dict):
        return False

    if "name" not in tool_call:
        return False

    if tool_call["name"] not in available_tools:
        return False

    # Arguments is optional but if present should be a dict
    if "arguments" in tool_call and not isinstance(tool_call["arguments"], dict):
        return False

    return True
