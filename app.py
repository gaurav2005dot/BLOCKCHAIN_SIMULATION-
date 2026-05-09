
from flask import Flask, jsonify, request, Response, stream_with_context, send_from_directory
from flask_cors import CORS
from queue import SimpleQueue
import json
import time
from threading import Lock
from blockchain import Blockchain

app = Flask(__name__, static_url_path="", static_folder="frontend")
CORS(app)

blockchain = Blockchain()

# For Server-Sent Events broadcasting
subscribers = []
subs_lock = Lock()

def broadcast(event: str, data: dict):
    payload = f"event: {event}\ndata: {json.dumps(data)}\n\n"
    with subs_lock:
        for q in list(subscribers):
            try:
                q.put(payload)
            except Exception:
                # Best-effort; if a queue errors, we'll drop it later
                pass

@app.route("/")
def root():
    # Serve the frontend
    return send_from_directory("frontend", "index.html")

@app.get("/chain")
def get_chain():
    response = {
        "chain": blockchain.chain,
        "length": len(blockchain.chain),
        "valid": blockchain.is_chain_valid(blockchain.chain),
    }
    return jsonify(response), 200

@app.post("/transaction")
def add_transaction():
    values = request.get_json(force=True, silent=True) or {}
    required = ["sender", "recipient", "amount"]
    if not all(k in values for k in required):
        return jsonify({"error": "Missing values. Required: sender, recipient, amount"}), 400

    index = blockchain.add_transaction(values["sender"], values["recipient"], float(values["amount"]))
    tx = {"sender": values["sender"], "recipient": values["recipient"], "amount": float(values["amount"])}
    broadcast("new_tx", {"transaction": tx, "will_be_in_block": index})
    return jsonify({"message": f"Transaction will be added to Block {index}", "transaction": tx}), 201

@app.post("/mine")
def mine_block():
    body = request.get_json(force=True, silent=True) or {}
    miner = body.get("miner", "anonymous")
    previous_block = blockchain.get_previous_block()
    previous_proof = previous_block["proof"]
    previous_hash = blockchain.hash(previous_block)

    # Coinbase transaction (block reward)
    reward_tx = {"sender": "network", "recipient": miner, "amount": 1.0}
    blockchain.pending_transactions.append(reward_tx)
    broadcast("coinbase", {"tx": reward_tx})

    def progress_callback(attempts, current_proof):
        broadcast("mining_progress", {
            "miner": miner,
            "attempts": attempts,
            "current_proof": current_proof,
            "prev_proof": previous_proof
        })

    start = time.time()
    proof = blockchain.proof_of_work(previous_proof, progress_callback=progress_callback)
    block = blockchain.create_block(proof, previous_hash)
    duration = time.time() - start

    event = {
        "message": "New block mined",
        "index": block["index"],
        "transactions": block["transactions"],
        "proof": block["proof"],
        "previous_hash": block["previous_hash"],
        "duration_sec": round(duration, 3),
        "miner": miner
    }
    broadcast("new_block", event)
    return jsonify(event), 200

@app.get("/stream")
def stream():
    """
    Server-Sent Events endpoint. Frontend subscribes here to receive:
    - new_tx
    - coinbase
    - mining_progress
    - new_block
    """
    q = SimpleQueue()
    with subs_lock:
        subscribers.append(q)

    def event_stream():
        # Send a hello message
        yield f"event: hello\ndata: {json.dumps({'msg': 'connected'})}\n\n"
        try:
            while True:
                msg = q.get()
                yield msg
        except GeneratorExit:
            # Client disconnected
            pass
        finally:
            with subs_lock:
                if q in subscribers:
                    subscribers.remove(q)

    return Response(stream_with_context(event_stream()), mimetype="text/event-stream")

if __name__ == "__main__":
    # Run threaded to allow SSE + mining from multiple clients
    app.run(host="0.0.0.0", port=5000, debug=True, threaded=True)
