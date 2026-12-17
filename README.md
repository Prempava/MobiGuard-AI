# MobiGuard AI
*The Intelligence Layer for Every Journey.*

## Run the app (Python 3.10+, nothing to install)
    python server.py
Open http://127.0.0.1:8000 (the map needs internet).

Make a moderator (register the name first, then in a second terminal):
    python server.py promote YOUR_NAME
Then log in again.

## Tests
    python -m unittest discover -s tests -t . -v

## Optional: Hindsight memory (not yet tested live)
    docker compose up -d hindsight
    pip install hindsight-client
Set HINDSIGHT_API_URL=http://localhost:8888 in your terminal, then start server.py.

## Limits
Local demo only (no HTTPS, rate limits or token expiry). Not built: routing, camera detection,
AI assistant, evidence, emergency, admin analytics, mobile app. FastAPI/PostGIS remain the planned production stack.

## AI assistant
Set ANTHROPIC_API_KEY in your terminal before `python server.py` (paid API key; your question and tool results,
including nearby hazards and places, are sent to Anthropic). Without it the assistant uses basic keyword rules.
    Windows PowerShell:  $env:ANTHROPIC_API_KEY="your-key"
    Mac/Linux:           export ANTHROPIC_API_KEY=your-key
