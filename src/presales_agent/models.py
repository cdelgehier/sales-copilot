"""Pydantic models for the Pre-Sales Agent.

This module defines the core data structures used throughout the application,
including messages, tool calls, agent steps, and responses. All models use
Pydantic v2 for validation and serialization.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field


class FunctionCall(BaseModel):
    """Represents a function call in OpenAI format.

    This model is used when the LLM decides to call a tool/function.
    The arguments are stored as a JSON string.
    """

    name: str = Field(..., description="Name of the function to call")
    arguments: str = Field(
        ..., description="Function arguments as a JSON-encoded string"
    )


class ToolCall(BaseModel):
    """Represents a tool call request from the LLM.

    This follows the OpenAI tool calling format where each tool call
    has a unique ID and contains the function details.
    """

    id: str = Field(..., description="Unique identifier for this tool call")
    type: Literal["function"] = Field(
        default="function", description="Type of tool call (always 'function')"
    )
    function: FunctionCall = Field(..., description="Function call details")


class ChatMessage(BaseModel):
    """A single message in the conversation.

    This model supports different roles (system, user, assistant, tool)
    and can optionally include tool calls made by the assistant.
    """

    role: Literal["system", "user", "assistant", "tool"] = Field(
        ..., description="Role of the message sender"
    )
    content: str = Field(..., description="Message content as text")
    tool_calls: list[ToolCall] | None = Field(
        default=None, description="Tool calls made by the assistant (if any)"
    )
    tool_call_id: str | None = Field(
        default=None,
        description="ID of the tool call this message responds to (for tool role)",
    )
    name: str | None = Field(
        default=None, description="Name of the tool (for tool role messages)"
    )


class AgentStep(BaseModel):
    """Represents a single step in the ReAct reasoning loop.

    Each step contains:
    - thought: What the agent is thinking
    - action: Which tool to use (optional)
    - action_input: Arguments for the tool (optional)
    - observation: Result from executing the tool (optional)
    """

    thought: str = Field(..., description="Agent's reasoning about what to do next")
    action: str | None = Field(
        default=None, description="Name of the tool/action to execute"
    )
    action_input: dict[str, Any] | None = Field(
        default=None, description="Arguments to pass to the tool"
    )
    observation: str | None = Field(
        default=None, description="Result observed after executing the action"
    )


class AgentResponse(BaseModel):
    """Final response from the agent after processing.

    This contains the complete conversation history, all steps taken,
    and the final answer for the user.
    """

    messages: list[ChatMessage] = Field(
        ..., description="Complete conversation history"
    )
    steps: list[AgentStep] = Field(..., description="All ReAct steps executed")
    final_answer: str = Field(..., description="Final answer for the user")
    iterations_used: int = Field(
        ..., description="Number of ReAct iterations performed"
    )
    tools_used: list[str] = Field(
        ..., description="List of tool names that were called"
    )


class ToolDefinition(BaseModel):
    """Definition of a tool that the agent can use.

    This model is used to register tools and convert them to
    OpenAI function calling format.
    """

    name: str = Field(..., description="Unique name of the tool")
    description: str = Field(..., description="Clear description of what the tool does")
    parameters: dict[str, Any] = Field(
        ..., description="JSON Schema for the tool parameters"
    )


class ToolResult(BaseModel):
    """Result returned after executing a tool.

    Contains the tool output and optional error information
    if the execution failed.
    """

    tool_name: str = Field(..., description="Name of the tool that was executed")
    result: str = Field(..., description="Output from the tool")
    success: bool = Field(..., description="Whether the tool executed successfully")
    error: str | None = Field(
        default=None, description="Error message if execution failed"
    )
