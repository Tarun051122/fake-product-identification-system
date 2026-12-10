import hashlib, json, os
from datetime import datetime

def hash_data(data: str) -> str:
    return hashlib.sha256(data.encode()).hexdigest()

class Blockchain:
    def __init__(self, file_path="blockchain_data.json"):
        self.file = file_path
        if not os.path.exists(file_path):
            json.dump([], open(file_path, "w"))
        try:
            self.chain = json.load(open(file_path))
        except:
            self.chain = []
        if not self.chain:
            self.create_block(previous_hash="0")

    def create_block(self, previous_hash, product_hash=None, product_data=None):
        block = {
            "index": len(self.chain) + 1,
            "timestamp": str(datetime.now()),
            "product_hash": product_hash,
            "product_data": product_data,
            "previous_hash": previous_hash,
        }
        self.chain.append(block)
        json.dump(self.chain, open(self.file, "w"), indent=4)
        return block

    def get_last_hash(self):
        return self.chain[-1]["product_hash"] if self.chain else "0"

    def add_product(self, product_data):
        product_str = json.dumps(product_data, sort_keys=True)
        product_hash = hash_data(product_str)
        prev_hash = self.get_last_hash()
        self.create_block(prev_hash, product_hash, product_data)
        return product_hash

    def verify_product(self, product_data):
        product_str = json.dumps(product_data, sort_keys=True)
        product_hash = hash_data(product_str)
        for block in self.chain:
            if block["product_hash"] == product_hash:
                return True, block
        return False, None
