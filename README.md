# SAVIOUR 5.0 MVP

SAVIOUR is an adaptive corporate communication trainer. A user completes a
five-question assessment, receives a `Beginner`, `Intermediate`, or `Advanced`
level through a hybrid ML-style detector, enters a meeting with three AI-ready
office agents, and receives a coaching report with a rewritten better response.

## Architecture

The MVP is designed as a Hybrid ML + GenAI system:

- **Assessment layer:** five situational workplace questions in
  `scoring/assessment_engine.py`.
- **NLP feature layer:** sentiment, clarity, length, grammar, structure, filler
  ratio, and expected-signal extraction.
- **Level detector:** `scoring/level_detector.py` loads
  `scoring/xgboost_level_detector.pkl` when present, otherwise uses a transparent
  simulated XGBoost-style fallback.
- **Hybrid scorer:** `scoring/scoring_logic.py` scores confidence, clarity,
  structure, grammar, technical explanation, and relevance.
- **Simulation agents:** `simulation/simulation_agents.py` defines Mr. Sharma
  the Boss, Neha the Manager, and Rahul the Colleague.
- **Adaptive engine:** `simulation/adaptive_engine.py` changes agent pressure
  and prompts for Beginner, Intermediate, and Advanced users.
- **Memory:** `memory/rolling_memory.py` provides a rolling context window for
  future LangChain/LangGraph agent calls.
- **Feedback:** `simulation/feedback_engine.py` rewrites the weakest response
  into a stronger corporate version.
- **API:** `app/main.py` exposes async FastAPI endpoints with Pydantic schemas
  in `app/schemas.py`.
- **UI:** `web/` contains the browser dashboard used for demos.

## Folder Structure

```text
saviour 5.0/
  app/
    main.py                 FastAPI app and async endpoints
    schemas.py              Pydantic request/response contracts
  scoring/
    assessment_engine.py    Five-question assessment and NLP features
    scoring_logic.py        Hybrid heuristic + optional LLM scorer
    level_detector.py       XGBoost model loader with deterministic fallback
  simulation/
    simulation_agents.py    Boss, Manager, Colleague personas
    adaptive_engine.py      Level-specific meeting behavior
    feedback_engine.py      Weakest-answer rewrite
    llm_client.py           Optional LangChain Groq/Gemini adapter
  memory/
    rolling_memory.py       Bounded meeting context window
  saviour/
    engine.py               Session orchestration and persistence bridge
    database.py             SQLite persistence
    web.py                  No-dependency local fallback server
  web/
    index.html
    styles.css
    app.js
  tests/
    test_flow.py
  Dockerfile
  requirements.txt
  requirements-ai.txt
```

## Run Locally

PowerShell:

```powershell
.\run.ps1
```

Open:

```text
http://127.0.0.1:7860
```

If FastAPI and Uvicorn are installed, `app.py` runs the FastAPI app. If they are
not installed, it automatically falls back to the stdlib local server.

## Run Tests

```powershell
& "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -m unittest discover -s tests -v
```

## Production / Docker

Build and run:

```powershell
docker build -t saviour .
docker run --rm -p 7860:7860 saviour
```

Railway deployment can use the included `Dockerfile`. Set these optional
environment variables when using LLM calls:

```text
SAVIOUR_LLM_PROVIDER=groq
GROQ_API_KEY=...
SAVIOUR_LLM_MODEL=llama3-70b-8192
```

For Gemini:

```text
SAVIOUR_LLM_PROVIDER=gemini
GEMINI_API_KEY=...
SAVIOUR_LLM_MODEL=gemini-1.5-flash
```

## Adding a Real XGBoost Model

Place your trained model here:

```text
scoring/xgboost_level_detector.pkl
```

The detector expects this feature order:

```text
sentiment, clarity, word_count, sentence_count, grammar, structure,
filler_ratio, expected_signal_hits, answer_score
```

If the file is absent, SAVIOUR continues using the deterministic fallback so the
demo never breaks.
