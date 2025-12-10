"""ReAct Agent - Core implementation of the Reasoning and Acting pattern.

This module implements the main agent logic using the ReAct pattern:
- Thought: Agent thinks about what to do next
- Action: Agent decides to use a tool
- Observation: Agent observes the result
- Repeat until ready to give final answer

The agent coordinates between the LLM and available tools to accomplish tasks.
"""

import json
import logging
from typing import Any

from presales_agent.function_schema import get_all_tool_schemas
from presales_agent.llm.ollama_client import OllamaClient
from presales_agent.models import (
    AgentResponse,
    AgentStep,
    ChatMessage,
    ToolCall,
    ToolResult,
)
from presales_agent.parser import (
    extract_final_answer,
    extract_react_step,
    is_final_answer,
    parse_tool_calls_from_text,
)
from presales_agent.prompts import PRESALES_SYSTEM_PROMPT

# Set up logging
logger = logging.getLogger(__name__)


class ReactAgent:
    """ReAct Agent that uses LLM and tools to analyze RFPs.

    This agent follows the ReAct pattern to systematically work through
    problems by thinking, acting (using tools), observing results,
    and iterating until it can provide a final answer.
    """

    def __init__(
        self,
        ollama_client: OllamaClient,
        tools_registry: dict[str, Any],
        max_iterations: int = 5,
    ) -> None:
        """Initialize the ReAct agent.

        Args:
            ollama_client: Client for communicating with Ollama LLM
            tools_registry: Dictionary mapping tool names to tool implementations
            max_iterations: Maximum number of ReAct iterations before stopping
        """
        self.llm = ollama_client
        self.tools = tools_registry
        self.max_iterations = max_iterations
        self.tool_schemas = get_all_tool_schemas()

    async def run(self, messages: list[ChatMessage]) -> AgentResponse:
        """Run the ReAct agent to process user messages.

        This is the main entry point that executes the ReAct loop:
        1. Send messages to LLM with system prompt and tool schemas
        2. Parse LLM response for tool calls or final answer
        3. Execute tools if needed
        4. Add observations and continue loop
        5. Return final answer when ready

        Args:
            messages: Conversation history including user messages

        Returns:
            AgentResponse with complete history, steps, and final answer

        Raises:
            RuntimeError: If max iterations exceeded without final answer
        """
        # Add system prompt if not already present
        if not messages or messages[0].role != "system":
            system_msg = ChatMessage(role="system", content=PRESALES_SYSTEM_PROMPT)
            messages = [system_msg] + messages

        steps: list[AgentStep] = []
        tools_used: list[str] = []
        iteration = 0

        logger.info("Starting ReAct agent with max %d iterations", self.max_iterations)

        while iteration < self.max_iterations:
            iteration += 1
            logger.info("ReAct iteration %d/%d", iteration, self.max_iterations)

            # Call LLM with current messages and available tools
            try:
                response = await self.llm.chat(
                    messages=messages, tools=self.tool_schemas, stream=False
                )
            except Exception as e:
                logger.error("Error calling LLM: %s", str(e))
                raise RuntimeError(f"LLM call failed: {str(e)}") from e

            # Extract response content
            content = await self.llm.extract_response_content(response)
            logger.debug("LLM response: %s", content[:200])

            # Check if this is a final answer
            if is_final_answer(content):
                logger.info("Final answer detected")
                final_answer = extract_final_answer(content)
                if final_answer:
                    # Add assistant message with final answer
                    messages.append(ChatMessage(role="assistant", content=content))

                    return AgentResponse(
                        messages=messages,
                        steps=steps,
                        final_answer=final_answer,
                        iterations_used=iteration,
                        tools_used=tools_used,
                    )

            # Try to extract tool calls (native or from text)
            tool_calls = await self.llm.extract_tool_calls(response)

            if not tool_calls:
                # Fallback: parse tool calls from text
                tool_calls_data = parse_tool_calls_from_text(content)
                if tool_calls_data:
                    # Convert to ToolCall objects
                    tool_calls = [
                        ToolCall(
                            id=f"call_{i}",
                            type="function",
                            function={
                                "name": tc["name"],
                                "arguments": json.dumps(tc["arguments"]),
                            },
                        )
                        for i, tc in enumerate(tool_calls_data)
                    ]

            if tool_calls:
                # Execute tool calls
                logger.info("Executing %d tool calls", len(tool_calls))

                # Add assistant message with tool calls
                messages.append(
                    ChatMessage(
                        role="assistant", content=content, tool_calls=tool_calls
                    )
                )

                # Execute each tool and collect results
                for tool_call in tool_calls:
                    tool_name = tool_call.function.name
                    logger.info("Executing tool: %s", tool_name)

                    # Execute tool
                    tool_result = await self._execute_tool(tool_call)

                    # Track which tools were used
                    if tool_name not in tools_used:
                        tools_used.append(tool_name)

                    # Record step
                    step = AgentStep(
                        thought=f"Using {tool_name}",
                        action=tool_name,
                        action_input=json.loads(tool_call.function.arguments),
                        observation=tool_result.result,
                    )
                    steps.append(step)

                    # Add tool result as a message
                    messages.append(
                        ChatMessage(
                            role="tool",
                            content=tool_result.result,
                            tool_call_id=tool_call.id,
                            name=tool_name,
                        )
                    )

            else:
                # No tool calls and no final answer - add response and continue
                logger.warning("No tool calls or final answer found, continuing")
                messages.append(ChatMessage(role="assistant", content=content))

                # Try to extract a ReAct step for tracking
                step = extract_react_step(content)
                if step:
                    steps.append(step)

        # Max iterations exceeded
        logger.error("Max iterations exceeded without final answer")
        raise RuntimeError(
            f"Agent exceeded maximum iterations ({self.max_iterations}) "
            "without producing a final answer"
        )

    async def _execute_tool(self, tool_call: ToolCall) -> ToolResult:
        """Execute a single tool call.

        Args:
            tool_call: The tool call to execute

        Returns:
            ToolResult with success status and output or error message
        """
        tool_name = tool_call.function.name

        # Check if tool exists
        if tool_name not in self.tools:
            logger.error("Tool not found: %s", tool_name)
            return ToolResult(
                tool_name=tool_name,
                result="",
                success=False,
                error=f"Tool '{tool_name}' not found in registry",
            )

        # Parse arguments
        try:
            arguments = json.loads(tool_call.function.arguments)
        except json.JSONDecodeError as e:
            logger.error("Failed to parse tool arguments: %s", str(e))
            return ToolResult(
                tool_name=tool_name,
                result="",
                success=False,
                error=f"Invalid JSON arguments: {str(e)}",
            )

        # Execute the tool
        try:
            tool_instance = self.tools[tool_name]
            result = await tool_instance.execute(**arguments)

            logger.info("Tool %s executed successfully", tool_name)
            return ToolResult(
                tool_name=tool_name, result=str(result), success=True, error=None
            )

        except Exception as e:
            logger.error("Tool execution failed: %s", str(e))
            return ToolResult(
                tool_name=tool_name,
                result="",
                success=False,
                error=f"Execution error: {str(e)}",
            )
