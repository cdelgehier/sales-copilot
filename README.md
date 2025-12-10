# Pre-Sales Assistant Agent 🤖

![Python](https://img.shields.io/badge/Python-3.13-3776AB.svg?style=for-the-badge&logo=Python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688.svg?style=for-the-badge&logo=FastAPI&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-E92063.svg?style=for-the-badge&logo=Pydantic&logoColor=white)
![Poetry](https://img.shields.io/badge/Poetry-60A5FA.svg?style=for-the-badge&logo=Poetry&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED.svg?style=for-the-badge&logo=Docker&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-000000.svg?style=for-the-badge&logo=Ollama&logoColor=white)
![Qdrant](https://img.shields.io/badge/Qdrant-DC244C.svg?style=for-the-badge&logo=Qdrant&logoColor=white)
![Black](https://img.shields.io/badge/Black-000000.svg?style=for-the-badge&logo=Black&logoColor=white)
![Ruff](https://img.shields.io/badge/Ruff-FCC21B.svg?style=for-the-badge&logo=Ruff&logoColor=black)
![Pytest](https://img.shields.io/badge/Pytest-0A9EDC.svg?style=for-the-badge&logo=Pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)

An AI-powered agent for analyzing Request for Proposals (RFPs) and proposing technical solutions. Built with the ReAct pattern (Reasoning + Acting), this agent helps pre-sales teams save time by automating the analysis of tender documents.

## ✨ Features

- 📄 **Automatic PDF Analysis** - Extract and understand key information from RFP documents
- 🔍 **Semantic Solution Matching** - Find relevant technical solutions from your knowledge base
- ⚠️ **Risk Detection** - Identify potential weaknesses in your response
- 💪 **Strength Identification** - Highlight competitive advantages and key selling points
- 🎯 **Oral Presentation Recommendations** - Get suggestions for what to emphasize during pitches
- 🤖 **ReAct Agent Pattern** - Transparent reasoning with Thought → Action → Observation loops
- 🔧 **OpenAI-Compatible API** - Works seamlessly with OpenWebUI for a ChatGPT-like experience

## 🏗️ Architecture

```mermaid
graph TB
    User[👤 User]

    subgraph "Frontend Layer"
        OpenWebUI["🖥️ OpenWebUI<br/>(ChatGPT-like UI)<br/>Port 3000"]
    end

    subgraph "Backend Layer"
        Agent["🤖 Pre-Sales Agent<br/>(FastAPI)<br/>Port 8000"]

        subgraph "ReAct Engine"
            ReactLoop["ReAct Loop<br/>(max 5 iterations)"]
            Parser["Parser<br/>(Tool Calls)"]
            Tools["Tools Registry<br/>(4 tools)"]
        end
    end

    subgraph "LLM Layer"
        Ollama["🧠 Ollama<br/>(phi3.5 - 2.2GB)<br/>Port 11434"]
    end

    subgraph "Data Layer"
        Qdrant["🔍 Qdrant<br/>(Vector Store)<br/>Port 6333"]
        Storage["📁 File Storage<br/>(uploads/ + solutions_kb/)"]
    end

    User -->|HTTP| OpenWebUI
    OpenWebUI -->|POST /v1/chat/completions| Agent
    Agent -->|messages + tools| ReactLoop
    ReactLoop -->|LLM call| Ollama
    Ollama -->|response| Parser
    Parser -->|tool_calls| Tools
    Tools -->|semantic search| Qdrant
    Tools -->|read/write files| Storage
    Tools -->|observations| ReactLoop
    ReactLoop -->|final answer| Agent
    Agent -->|response| OpenWebUI
    OpenWebUI -->|display| User

    style User fill:#e1f5ff
    style OpenWebUI fill:#bbdefb
    style Agent fill:#c8e6c9
    style ReactLoop fill:#fff9c4
    style Ollama fill:#ffccbc
    style Qdrant fill:#f8bbd0
    style Storage fill:#d1c4e9
```

**Stack:**
- **Backend:** Python 3.13, FastAPI, Pydantic v2
- **LLM:** Ollama with phi3.5 (2.2GB)
- **Vector Store:** Qdrant for semantic search
- **Frontend:** OpenWebUI (ChatGPT-like interface)
- **Deployment:** Docker Compose (4 containers)

**Data Flow:**
1. User sends query via OpenWebUI
2. Agent receives request at `/v1/chat/completions`
3. ReAct loop starts with system prompt + user message
4. LLM generates Thought → Action → calls tool
5. Tools execute (PDF analysis, semantic search, etc.)
6. Observations added to conversation context
7. Loop repeats until final answer (max 5 iterations)
8. Response sent back to user via OpenWebUI

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- At least 8GB RAM available
- ~10GB disk space (for models and data)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/cdelgehier/presales-agent.git
   cd presales-agent
   ```

2. **Start all services**
   ```bash
   docker-compose up -d
   ```

3. **Wait for initialization** (first time only, ~5 minutes)
   ```bash
   # Monitor Ollama pulling the phi3.5:mini model
   docker-compose logs -f ollama

   # Once you see "success", the model is ready
   ```

4. **Access OpenWebUI**
   ```bash
   open http://localhost:3000
   ```

5. **Start chatting!**
   - Upload a PDF (appel d'offres)
   - Ask: "Analyse ce document et propose des solutions adaptées"
   - Watch the agent use its tools to analyze and respond

## 📚 Documentation

Complete documentation is available in the `docs/` folder:

- [Introduction & Use Cases](docs/00-introduction.md)
- [Quick Start Guide](docs/01-quick-start.md)
- [Architecture Details](docs/02-architecture.md)
- [Tools Reference](docs/03-tools-reference.md)
- [Adding Solutions to Knowledge Base](docs/04-add-solutions.md)
- [Development Guide](docs/05-development.md)
- [Contributing Guidelines](docs/06-contributing.md)

See also: [PLAN.md](PLAN.md) for the complete implementation plan.

## 🛠️ Development

### Local Setup (without Docker)

```bash
# Install dependencies with Poetry
poetry install

# Start external services
docker run -d -p 6333:6333 qdrant/qdrant
ollama serve

# Pull the model
ollama pull phi3.5:mini

# Install pre-commit hooks
pre-commit install --hook-type commit-msg
pre-commit install

# Run tests
poetry run pytest

# Start the API in development mode
poetry run uvicorn presales_agent.api.main:app --reload
```

### Running Tests

```bash
# Run all tests with coverage
poetry run pytest

# Run specific test file
poetry run pytest tests/unit/test_tools.py

# Run with verbose output
poetry run pytest -vv
```

### Code Quality

This project uses:
- **Black** for code formatting
- **Ruff** for linting
- **Pre-commit hooks** for automatic checks

```bash
# Format code
poetry run black .

# Lint code
poetry run ruff check . --fix

# Run pre-commit checks manually
pre-commit run --all-files
```

## 📝 Adding Solutions to the Knowledge Base

Solutions are stored as Markdown files in `data/solutions_kb/`:

```markdown
---
title: Infrastructure AWS Cloud
tags: [cloud, aws, infrastructure]
cost_range: 100K-500K
complexity: medium
team_size: 3-5
duration_months: 6
---

# Infrastructure AWS Cloud

## Description
Complete cloud infrastructure solution on AWS...

## Components
- EC2, S3, RDS, Lambda, CloudFormation
- Auto-scaling, load balancing
- Monitoring with CloudWatch

## Advantages
- Scalability and elasticity
- High availability (99.99% SLA)
- Pay-as-you-go pricing
```

After adding new solutions, reindex:

```bash
docker-compose exec presales-agent python scripts/index_solutions.py
```

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes following our code style
4. Write tests for new features
5. Commit using [Conventional Commits](https://www.conventionalcommits.org/)
   ```bash
   git commit -m "feat: Add new risk detection pattern"
   git commit -m "fix: Correct PDF extraction for multi-column layouts"
   ```
6. Push and create a Pull Request

Please read [CONTRIBUTING.md](docs/06-contributing.md) for detailed guidelines.

## 🗺️ Roadmap

- [x] **Step 1: Project setup and Docker infrastructure** ✅
  - Docker Compose avec 4 services (agent, Ollama, Qdrant, OpenWebUI)
  - Poetry dependency management
  - Pre-commit hooks (Black, Ruff)
  - Dockerfile multi-stage optimisé

- [x] **Step 2: ReAct agent with function calling** ✅
  - `models.py` - Modèles Pydantic v2 (ChatMessage, ToolCall, AgentResponse, etc.)
  - `llm/ollama_client.py` - Client async Ollama avec streaming
  - `prompts.py` - Prompts système ReAct en français
  - `parser.py` - Extraction des tool calls (natif + regex fallback)
  - `function_schema.py` - Conversion au format OpenAI function calling
  - `agent/react_agent.py` - Boucle ReAct principale (max 5 itérations)

- [ ] **Step 3: Tools and Qdrant integration** ⏳ NEXT
  - `knowledge/qdrant_manager.py` - Wrapper Qdrant avec init_collection, search
  - `knowledge/embeddings.py` - sentence-transformers wrapper
  - `tools/base.py` - Classe BaseTool abstraite
  - `tools/pdf_analyzer.py` - Extraction pypdf + chunking
  - `tools/solution_matcher.py` - Recherche sémantique dans Qdrant
  - `tools/risk_detector.py` - Détection de risques par pattern matching
  - `tools/strength_identifier.py` - Identification des forces
  - `tools/registry.py` - Décorateur @tool et auto-registration
  - `scripts/index_solutions.py` - Indexation des .md dans Qdrant

- [ ] **Step 4: OpenAI-compatible API**
  - `api/config.py` - Configuration avec pydantic-settings
  - `api/schemas.py` - ChatCompletionRequest/Response
  - `api/routes/chat.py` - POST /v1/chat/completions
  - `api/routes/files.py` - POST /v1/files (upload PDF)
  - `api/routes/models.py` - GET /v1/models
  - `api/main.py` - Application FastAPI avec lifespan, CORS

- [ ] **Step 5: Comprehensive test suite**
  - Tests unitaires avec pytest, @patch, @parametrize
  - Tests d'intégration pour l'agent complet
  - Tests des tools avec fixtures
  - Coverage > 80%

- [ ] **Step 6: Complete documentation**
  - 6 fichiers markdown dans docs/
  - Diagrammes d'architecture
  - Exemples d'utilisation
  - Guide de contribution


## 📂 Project Structure

```
agentic_python/
├── src/presales_agent/
│   ├── models.py              # ✅ Pydantic v2 data models
│   ├── prompts.py             # ✅ System prompts (ReAct instructions)
│   ├── parser.py              # ✅ Tool call & ReAct step extraction
│   ├── function_schema.py     # ✅ OpenAI function format converters
│   ├── llm/
│   │   ├── __init__.py
│   │   └── ollama_client.py   # ✅ Async Ollama HTTP client
│   ├── agent/
│   │   ├── __init__.py
│   │   └── react_agent.py     # ✅ Main ReAct loop implementation
│   ├── knowledge/             # ⏳ Vector store & embeddings (Step 3)
│   │   ├── qdrant_manager.py
│   │   └── embeddings.py
│   ├── tools/                 # ⏳ Tool implementations (Step 3)
│   │   ├── base.py
│   │   ├── pdf_analyzer.py
│   │   ├── solution_matcher.py
│   │   ├── risk_detector.py
│   │   ├── strength_identifier.py
│   │   └── registry.py
│   └── api/                   # ⏳ FastAPI routes (Step 4)
│       ├── main.py
│       ├── config.py
│       ├── schemas.py
│       └── routes/
├── tests/                     # ⏳ Test suite (Step 5)
│   ├── unit/
│   └── integration/
├── docs/                      # ⏳ Documentation (Step 6)
├── examples/
│   ├── test_basic.py          # ✅ Component tests (no Docker)
│   └── test_docker.py         # ✅ Integration test with Docker
├── scripts/
│   ├── test_docker.fish       # ✅ Quick test script
│   └── index_solutions.py     # ⏳ Qdrant indexing (Step 3)
├── data/
│   ├── solutions_kb/          # Markdown solutions
│   └── uploads/               # Uploaded PDFs
├── docker-compose.yml         # ✅ 4 services orchestration
├── Dockerfile                 # ✅ Multi-stage build
├── pyproject.toml            # ✅ Poetry config + tools
├── .env.example              # ✅ Environment variables template
└── README.md                 # ✅ This file
```

### Key Files Explained

**Core Agent (Step 2 - ✅ Complete)**
- `models.py`: Defines all data structures (ChatMessage, ToolCall, AgentStep, AgentResponse). Uses Pydantic v2 with Field descriptions.
- `llm/ollama_client.py`: Async HTTP client for Ollama API. Handles chat(), streaming, tool call extraction, health checks.
- `prompts.py`: Contains PRESALES_SYSTEM_PROMPT with ReAct instructions in French. Explains the Thought/Action/Observation pattern to the LLM.
- `parser.py`: Extracts tool calls from LLM responses (native JSON or regex fallback). Also parses ReAct steps and final answers.
- `function_schema.py`: Converts Python tool definitions to OpenAI function calling format (JSON Schema).
- `agent/react_agent.py`: Main agent loop. Coordinates LLM calls, tool execution, observation tracking. Max 5 iterations before timeout.


**Tools (Step 3 - ⏳ Next)**
- Will implement 4 tools: pdf_analyzer, solution_matcher, risk_detector, strength_identifier
- Each tool inherits from BaseTool with async execute() method
- Registry decorator @tool for auto-discovery
- Qdrant integration for semantic search in solutions KB

**API (Step 4 - ⏳ Coming)**
- FastAPI app with OpenAI-compatible endpoints
- POST /v1/chat/completions - main chat endpoint
- POST /v1/files - PDF upload handling
- GET /v1/models - list available models
- Works seamlessly with OpenWebUI frontend

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- LLM powered by [Ollama](https://ollama.ai/)
- Vector search with [Qdrant](https://qdrant.tech/)
- UI by [OpenWebUI](https://github.com/open-webui/open-webui)
- Inspired by [ReAct: Reasoning and Acting](https://arxiv.org/abs/2210.03629)

---
