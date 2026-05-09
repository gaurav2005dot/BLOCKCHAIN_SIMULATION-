
# Simple Live Blockchain (Flask + SSE)

## Quick start

```bash
# 1) Create & activate venv (recommended)
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

# 2) Install requirements
pip install flask flask-cors

# 3) Run the server
python app.py
```

Open http://localhost:5000 in your browser. You will see:
- Live console with mining progress via Server‑Sent Events (SSE).
- Buttons to add transactions and mine a block.
- Full chain view that updates when a new block is mined.

## Let a friend mine
Expose your local server with a tunneling tool:
- **LocalTunnel**: `npx localtunnel --port 5000` then share the given URL.
- **ngrok**: `ngrok http 5000` then share the HTTPS URL.

Your friend just opens the URL in their browser, enters a miner name, and clicks **Mine**.
All miners see the live progress and new blocks in real time.

## API endpoints
- `GET /chain` — get full chain + validity.
- `POST /transaction` — body: `{ "sender": "...", "recipient": "...", "amount": 1.23 }`
- `POST /mine` — body: `{ "miner": "your_name" }` (adds coinbase reward of 1.0 and mines)

## Notes
- PoW difficulty is `hash(str(proof**2 - prev_proof**2)).startswith("0000")`. Increase zeros for harder mining.
- Dev server runs threaded to allow multiple miners + SSE clients.
- This is for learning only (not secure for production).
