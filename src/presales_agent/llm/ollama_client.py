"""Ollama LLM client for communicating with the local Ollama server.

This client provides an async interface to interact with Ollama,
supporting both standard chat completions and streaming responses.
"""

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx
from pydantic import BaseModel, Field

from presales_agent.models import ChatMessage, ToolCall


class OllamaConfig(BaseModel):
    """Configuration for the Ollama client."""

    base_url: str = Field(
        default="http://localhost:11434", description="Base URL of Ollama server"
    )
    model: str = Field(default="phi3.5", description="Model name to use")
    timeout: float = Field(default=120.0, description="Request timeout in seconds")
    temperature: float = Field(
        default=0.7, description="Sampling temperature (0.0 to 1.0)"
    )
    max_tokens: int = Field(default=2000, description="Maximum tokens to generate")


class OllamaClient:
    """Async client for interacting with Ollama LLM.

    This client handles communication with the Ollama API, including
    message formatting, tool calling, and error handling.
    """

    def __init__(self, config: OllamaConfig | None = None) -> None:
        """Initialize the Ollama client.

        Args:
            config: Client configuration. If None, uses default values.
        """
        self.config = config or OllamaConfig()
        self.client = httpx.AsyncClient(timeout=self.config.timeout)

    async def close(self) -> None:
        """Close the HTTP client connection."""
        await self.client.aclose()

    async def __aenter__(self) -> "OllamaClient":
        """Async context manager entry."""
        return self

    async def __aexit__(self, *args: Any) -> None:
        """Async context manager exit."""
        await self.close()

    def _format_messages(self, messages: list[ChatMessage]) -> list[dict[str, Any]]:
        """Convert ChatMessage objects to Ollama API format.

        Args:
            messages: List of ChatMessage objects

        Returns:
            List of message dictionaries formatted for Ollama
        """
        formatted = []
        for msg in messages:
            formatted_msg: dict[str, Any] = {
                "role": msg.role,
                "content": msg.content,
            }

            # Include tool calls if present (for assistant messages)
            if msg.tool_calls:
                formatted_msg["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": tc.type,
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ]

            # Include tool call ID if this is a tool response
            if msg.tool_call_id:
                formatted_msg["tool_call_id"] = msg.tool_call_id

            # Include tool name if this is a tool message
            if msg.name:
                formatted_msg["name"] = msg.name

            formatted.append(formatted_msg)

        return formatted

    def _format_tools(
        self, tools: list[dict[str, Any]] | None
    ) -> list[dict[str, Any]] | None:
        """Format tool definitions for Ollama API.

        Args:
            tools: List of tool definitions in OpenAI format

        Returns:
            Formatted tools list or None if no tools provided
        """
        if not tools:
            return None

        # Ollama uses OpenAI-compatible format for tools
        return tools

    async def chat(
        self,
        messages: list[ChatMessage],
        tools: list[dict[str, Any]] | None = None,
        stream: bool = False,
    ) -> dict[str, Any] | AsyncIterator[dict[str, Any]]:
        """Send a chat request to Ollama.

        Args:
            messages: Conversation messages
            tools: Available tools in OpenAI function format
            stream: Whether to stream the response

        Returns:
            Response dictionary or async iterator of response chunks

        Raises:
            httpx.HTTPError: If the request fails
        """
        url = f"{self.config.base_url}/api/chat"

        # Build request payload
        payload: dict[str, Any] = {
            "model": self.config.model,
            "messages": self._format_messages(messages),
            "stream": stream,
            "options": {
                "temperature": self.config.temperature,
            },
        }

        # Add tools if provided
        if tools:
            payload["tools"] = self._format_tools(tools)

        # Make request
        if stream:
            return self._stream_chat(url, payload)
        else:
            response = await self.client.post(url, json=payload)
            response.raise_for_status()
            return response.json()

    async def _stream_chat(
        self, url: str, payload: dict[str, Any]
    ) -> AsyncIterator[dict[str, Any]]:
        """Stream chat responses from Ollama.

        Args:
            url: API endpoint URL
            payload: Request payload

        Yields:
            Response chunks as they arrive
        """
        async with self.client.stream("POST", url, json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.strip():
                    try:
                        chunk = json.loads(line)
                        yield chunk
                    except json.JSONDecodeError:
                        # Skip malformed lines
                        continue

    async def extract_response_content(self, response: dict[str, Any]) -> str:
        """Extract text content from Ollama response.

        Args:
            response: Ollama API response

        Returns:
            Text content from the response
        """
        message = response.get("message", {})
        return message.get("content", "")

    async def extract_tool_calls(
        self, response: dict[str, Any]
    ) -> list[ToolCall] | None:
        """Extract tool calls from Ollama response.

        Args:
            response: Ollama API response

        Returns:
            List of ToolCall objects or None if no tools were called
        """
        message = response.get("message", {})
        tool_calls_data = message.get("tool_calls")

        if not tool_calls_data:
            return None

        tool_calls = []
        for tc_data in tool_calls_data:
            tool_call = ToolCall(
                id=tc_data["id"],
                type=tc_data["type"],
                function={
                    "name": tc_data["function"]["name"],
                    "arguments": tc_data["function"]["arguments"],
                },
            )
            tool_calls.append(tool_call)

        return tool_calls

    async def health_check(self) -> bool:
        """Check if Ollama server is accessible.

        Returns:
            True if server is healthy, False otherwise
        """
        try:
            url = f"{self.config.base_url}/api/tags"
            response = await self.client.get(url)
            response.raise_for_status()
            return True
        except Exception:
            return False
