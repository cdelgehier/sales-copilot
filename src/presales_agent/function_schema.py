"""Convert tool definitions to OpenAI function calling format.

This module provides utilities to convert internal tool definitions
to the OpenAI function calling schema, enabling compatible tool use
with OpenWebUI and other OpenAI-compatible interfaces.
"""

from typing import Any


def tool_to_openai_function(
    name: str, description: str, parameters: dict[str, Any]
) -> dict[str, Any]:
    """Convert a tool definition to OpenAI function format.

    Args:
        name: Name of the tool/function
        description: Description of what the tool does
        parameters: JSON Schema describing the tool parameters

    Returns:
        Dictionary in OpenAI function calling format
    """
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": parameters,
        },
    }


def create_parameter_schema(
    properties: dict[str, dict[str, Any]],
    required: list[str] | None = None,
) -> dict[str, Any]:
    """Create a JSON Schema for function parameters.

    Args:
        properties: Dictionary of parameter definitions
        required: List of required parameter names

    Returns:
        JSON Schema for the parameters

    Example:
        >>> schema = create_parameter_schema(
        ...     properties={
        ...         "file_path": {
        ...             "type": "string",
        ...             "description": "Path to the PDF file"
        ...         },
        ...         "extract_images": {
        ...             "type": "boolean",
        ...             "description": "Whether to extract images"
        ...         }
        ...     },
        ...     required=["file_path"]
        ... )
    """
    return {
        "type": "object",
        "properties": properties,
        "required": required or [],
    }


def get_pdf_analyzer_schema() -> dict[str, Any]:
    """Get the OpenAI function schema for the PDF analyzer tool.

    Returns:
        Complete function definition for pdf_analyzer
    """
    return tool_to_openai_function(
        name="pdf_analyzer",
        description=(
            "Analyze a PDF document (RFP/tender) and extract key information "
            "such as title, budget, deadline, technical requirements, and constraints. "
            "Use this tool when you need to understand the content of an uploaded PDF."
        ),
        parameters=create_parameter_schema(
            properties={
                "file_path": {
                    "type": "string",
                    "description": "Absolute path to the PDF file to analyze",
                }
            },
            required=["file_path"],
        ),
    )


def get_solution_matcher_schema() -> dict[str, Any]:
    """Get the OpenAI function schema for the solution matcher tool.

    Returns:
        Complete function definition for solution_matcher
    """
    return tool_to_openai_function(
        name="solution_matcher",
        description=(
            "Search the knowledge base for technical solutions that match "
            "the requirements of an RFP. Uses semantic search to find the most "
            "relevant solutions with their costs, complexity, and descriptions. "
            "Use this tool after analyzing the RFP to propose concrete solutions."
        ),
        parameters=create_parameter_schema(
            properties={
                "query": {
                    "type": "string",
                    "description": (
                        "Natural language description of the requirements "
                        "to search for (e.g., 'cloud infrastructure AWS with "
                        "high availability')"
                    ),
                },
                "top_k": {
                    "type": "integer",
                    "description": "Number of top solutions to return (default: 5)",
                    "default": 5,
                },
            },
            required=["query"],
        ),
    )


def get_risk_detector_schema() -> dict[str, Any]:
    """Get the OpenAI function schema for the risk detector tool.

    Returns:
        Complete function definition for risk_detector
    """
    return tool_to_openai_function(
        name="risk_detector",
        description=(
            "Identify potential risks and weaknesses in the response to an RFP. "
            "Analyzes constraints like tight deadlines, low budgets, penalties, "
            "and technical challenges. Returns a risk score and mitigation "
            "recommendations. Use this tool to prepare risk management strategies."
        ),
        parameters=create_parameter_schema(
            properties={
                "rfp_summary": {
                    "type": "string",
                    "description": (
                        "Summary of the RFP including budget, deadline, "
                        "requirements, and constraints"
                    ),
                },
                "proposed_solutions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of proposed solution names",
                },
            },
            required=["rfp_summary"],
        ),
    )


def get_strength_identifier_schema() -> dict[str, Any]:
    """Get the OpenAI function schema for the strength identifier tool.

    Returns:
        Complete function definition for strength_identifier
    """
    return tool_to_openai_function(
        name="strength_identifier",
        description=(
            "Identify competitive strengths and key selling points to emphasize "
            "during the oral presentation. Matches RFP requirements with available "
            "capabilities and highlights unique advantages. Use this tool to prepare "
            "the argumentation for the pitch."
        ),
        parameters=create_parameter_schema(
            properties={
                "rfp_requirements": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of key requirements from the RFP",
                },
                "proposed_solutions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of proposed solution names",
                },
            },
            required=["rfp_requirements"],
        ),
    )


def get_all_tool_schemas() -> list[dict[str, Any]]:
    """Get all available tool schemas in OpenAI function format.

    Returns:
        List of all tool function definitions
    """
    return [
        get_pdf_analyzer_schema(),
        get_solution_matcher_schema(),
        get_risk_detector_schema(),
        get_strength_identifier_schema(),
    ]


def get_tool_schema_by_name(tool_name: str) -> dict[str, Any] | None:
    """Get a specific tool schema by name.

    Args:
        tool_name: Name of the tool

    Returns:
        Tool schema or None if not found
    """
    schema_getters = {
        "pdf_analyzer": get_pdf_analyzer_schema,
        "solution_matcher": get_solution_matcher_schema,
        "risk_detector": get_risk_detector_schema,
        "strength_identifier": get_strength_identifier_schema,
    }

    getter = schema_getters.get(tool_name)
    return getter() if getter else None
