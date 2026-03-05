# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI Native Workflow MVP - An AI-driven automated development workflow system that takes user requirements and generates complete software artifacts including PRD, technical design, code, and tests. The system uses a multi-agent architecture with quality scoring, review workflows, and a web UI.

**Key Architecture**: The system orchestrates multiple specialized agents (requirement, PRD, design, code, test, release) through a plugin-based system with automatic quality evaluation and human review checkpoints.

## Common Development Commands

```bash
# === Running Tests ===
# Run all tests
cd mvp-impl && pytest tests/ -v

# Run specific test file
pytest tests/test_workflow.py -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html --cov-report=term

# === Running the Application ===
# Run workflow directly
cd mvp-impl && python workflow.py

# Start web service (FastAPI)
cd mvp-web && python app.py
# Access at http://localhost:8080

# Using systemd service
cd mvp-web && ./manage-service.sh start|stop|restart|status|logs

# === Development ===
# Format code with Black
black mvp-impl/ mvp-web/

# Install dependencies
pip install -r requirements.txt
```

## High-Level Architecture

### Core Workflow System (`mvp-impl/`)

The workflow system follows a sequential pipeline with validation gates:

1. **Requirement Agent** - Structured user input extraction
2. **PRD Generation Agent** - Product requirements document generation
3. **PRD Validation Agent** - Quality validation (requires human review to proceed)
4. **Design Generation Agent** - Technical design document generation
5. **Code Generation Agent** - Source code generation
6. **Test Generation Agent** - Test case generation
7. **Test Execution Agent** - Runs generated tests
8. **Release Agent** - Deployment and release notes

**Key constraint**: PRD validation blocks progress until human approval - this is the quality gate for the entire workflow.

### Agent Plugin System (`agent_plugin.py`)

- **BaseAgent**: Abstract base class for all agents
- **AgentOrchestrator**: Manages agent execution order and context passing
- **AgentRegistry**: Dynamic agent registration and discovery
- Agents communicate via `AgentContext` which carries workflow state and artifacts

### Quality Scoring (`quality_scorer.py`)

Automatically evaluates artifacts across 8 dimensions:
- Completeness, Correctness, Consistency, Clarity
- Maintainability, Security, Performance, Best Practices

Each artifact type (requirement, PRD, design, code, test) has specialized scoring logic. Quality scores determine if artifacts pass validation gates.

### Review System (`review.py`)

Human-in-the-loop review workflow:
- ReviewManager tracks review status (pending, in_review, approved, rejected, needs_revision)
- Integrates with audit system for compliance
- Supports comments and multi-reviewer workflows

### Data Persistence

- **SQLite** (`database.py`): Stores artifacts, versions, execution history, quality scores
- **File System** (`artifact_manager.py`): Manages generated files in `mvp-impl/output/<project_name>/`
- **JSON**: Review records, audit logs

### LLM Provider Abstraction

The system supports multiple LLM providers via `LLM_PROVIDER` environment variable:
- `mock` - No API calls, returns predefined responses (for testing)
- `openai` - GPT-4o, GPT-4 Turbo
- `anthropic` - Claude 3.5/4 Sonnet
- `gemini` - Google Gemini 1.5 Pro/Flash
- `ollama` - Local models (Llama2, Mistral, Qwen2, etc.)
- `zai/*` - Custom provider format for zai models

All providers use the same interface in `workflow.py:_call_llm_impl()`.

## Important Files and Locations

```
mvp-impl/
├── workflow.py              # Main workflow entry point, agent implementations
├── agent_plugin.py          # Agent base classes and orchestration
├── quality_scorer.py        # Quality evaluation logic
├── project_config.py        # Project type definitions (YAML-based)
├── database.py              # SQLite persistence layer
├── artifact_manager.py      # File-based artifact storage
├── review.py                # Human review workflow
├── audit.py                 # Audit logging
├── error_handler.py         # Retry logic and error classification
├── notification.py          # Telegram notifications
├── output/                  # Generated artifacts (by project/timestamp)
├── data/                    # SQLite database, review records
├── project_types.yaml       # Project type configurations
└── tests/                   # Comprehensive test suite

mvp-web/
├── app.py                   # FastAPI web service with WebSocket support
├── static/                  # Frontend assets (HTML/CSS/JS)
└── manage-service.sh        # systemd service management

templates/
├── requirement_template.md
├── prd_template.md
├── design_template.md
└── code_template.md
```

## Project Types System

Projects are configured via `project_types.yaml`. Each project type defines:
- **Tech stack**: Language, framework, database, test framework
- **Enabled agents**: Which agents to run
- **Quality requirements**: Minimum scores for each dimension
- **Templates**: File paths for artifact templates

Available project types: `calculator`, `web_app`, `rest_api`, `cli_tool`, `library`

## Environment Configuration

Critical environment variables (see `.env.example`):

```bash
# Required for production
LLM_PROVIDER=openai|anthropic|gemini|ollama
OPENAI_API_KEY=sk-...   # or ANTHROPIC_API_KEY, etc.

# Optional
OUTPUT_DIR=./output      # Artifact output location
WEB_PORT=8080           # Web service port
LOG_LEVEL=INFO

# Notification (optional)
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...
```

## Testing Approach

- **pytest** for all testing
- **Fixtures** in `tests/conftest.py` provide common test data
- **Mock environment variables** via `monkeypatch` or `mock_env_vars` fixture
- Test structure: `tests/test_<module>.py` with `Test<ClassName>` classes
- Coverage target: 75% overall (varies by module)

**Key test patterns**:
- Use `@patch` decorators to mock LLM calls
- Test error handling with `pytest.raises()`
- Use temporary directories for file operations
- Test both success and failure paths for agent execution

## Code Style and Conventions

- **PEP 8** compliant (4-space indentation, 100 char line length)
- **Black** formatting
- **Google-style docstrings** for functions and classes
- **Conventional Commits** for git messages (feat:, fix:, docs:, etc.)
- Naming: `snake_case` for functions/variables, `PascalCase` for classes

## Development Workflow Notes

1. **Adding a new agent**:
   - Inherit from `BaseAgent` in `agent_plugin.py`
   - Implement `execute()` method
   - Register in `AgentRegistry.global_registry`
   - Add to workflow in `workflow.py:run_workflow()`

2. **Adding a new LLM provider**:
   - Add branch to `workflow.py:_call_llm_impl()`
   - Update `.env.example` with required variables
   - Document in `docs/LLM_PROVIDERS.md`

3. **Debugging agent failures**:
   - Check `error_handler.py` for retry logic and error classification
   - Review `audit.py` logs for execution history
   - Use `LLM_PROVIDER=mock` for testing without API calls

4. **Quality score failures**:
   - Review `quality_scorer.py` dimension logic
   - Adjust thresholds in `project_types.yaml`
   - Add improvement suggestions to scorer output

## Known Constraints and Gotchas

- **PRD validation is mandatory**: The workflow pauses at PRD validation until human approval - this is intentional, not a bug
- **Database locking**: SQLite locks during concurrent access - use separate databases for parallel tests
- **LLM rate limits**: The system has exponential backoff retry, but may still fail with aggressive parallelization
- **Artifact file naming**: Uses timestamp format `YYYYMMDD_HHMMSS` - collisions possible with rapid execution
- **WebSocket connections**: Web UI uses WebSocket for real-time updates - connection drops require page refresh
- **Port configuration**: Default port 8080, can be overridden via `WEB_PORT` env var (port 40399 also supported for legacy)

## Related Documentation

- `README.md` - Project overview and quick start
- `docs/DEVELOPMENT.md` - Detailed development guide
- `docs/LLM_PROVIDERS.md` - LLM provider configuration
- `TECHNICAL_ARCHITECTURE.md` - System architecture design
- `AGENT_DESIGN.md` - Agent specifications
- `DELIVERABLE_STANDARDS.md` - Output format standards
