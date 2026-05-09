
import hashlib
import json
from time import time
from typing import List, Dict, Any


class Blockchain:
    """
    A minimal, readable blockchain for learning. 
    - Blocks contain: index, timestamp, transactions, proof (nonce), previous_hash.
    - Proof of Work: find a proof such that SHA256(f"{proof**2 - previous_proof**2}") starts with '0000'.
    """
    def __init__(self):
        self.chain: List[Dict[str, Any]] = []
        self.pending_transactions: List[Dict[str, Any]] = []
        # Create the genesis block
        self.create_block(proof=1, previous_hash="0")

    def create_block(self, proof: int, previous_hash: str) -> Dict[str, Any]:
        block = {
            "index": len(self.chain) + 1,
            "timestamp": time(),
            "transactions": self.pending_transactions,
            "proof": proof,
            "previous_hash": previous_hash,
        }
        # Reset the list of pending transactions
        self.pending_transactions = []
        self.chain.append(block)
        return block

    def get_previous_block(self) -> Dict[str, Any]:
        return self.chain[-1]

    @staticmethod
    def hash(block: Dict[str, Any]) -> str:
        # Ensure keys are ordered, then hash
        encoded_block = json.dumps(block, sort_keys=True).encode()
        return hashlib.sha256(encoded_block).hexdigest()

    def add_transaction(self, sender: str, recipient: str, amount: float) -> int:
        self.pending_transactions.append({
            "sender": sender,
            "recipient": recipient,
            "amount": amount,
        })
        # Return the index of the block that will hold this transaction
        return self.get_previous_block()["index"] + 1

    @staticmethod
    def _valid_proof(proof: int, previous_proof: int) -> bool:
        candidate = f"{proof**2 - previous_proof**2}".encode()
        guess_hash = hashlib.sha256(candidate).hexdigest()
        return guess_hash.startswith("0000")

    def proof_of_work(self, previous_proof: int, progress_callback=None) -> int:
        proof = 1
        attempts = 0
        while not self._valid_proof(proof, previous_proof):
            proof += 1
            attempts += 1
            if progress_callback and attempts % 5000 == 0:
                # Send periodic progress updates
                progress_callback(attempts, proof)
        if progress_callback:
            progress_callback(attempts, proof)  # final update
        return proof

    def is_chain_valid(self, chain: List[Dict[str, Any]]) -> bool:
        if not chain:
            return False
        previous_block = chain[0]
        block_index = 1
        while block_index < len(chain):
            block = chain[block_index]
            # Check previous_hash
            if block["previous_hash"] != self.hash(previous_block):
                return False
            # Check PoW
            if not self._valid_proof(block["proof"], previous_block["proof"]):
                return False
            previous_block = block
            block_index += 1
        return True
