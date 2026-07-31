"""
Node persistence — BM25Retriever needs direct access to actual Node
objects at query time (it builds its own in-memory index from them), it
can't read from ChromaDB the way the vector retriever does. So the same
Nodes produced during chunking need to be saved to disk separately, and
reloaded later for the BM25 half of the hybrid retriever — otherwise
every query-time script would need to re-run chunking from scratch.

Uses pickle since Node objects contain non-trivial nested structure
(metadata, relationships) that doesn't round-trip cleanly through JSON
without custom serialization.
"""

import pickle
from typing import List
from llama_index.core.schema import BaseNode

DEFAULT_NODES_PATH = "./chroma_db/nodes.pkl"


def save_nodes(nodes: List[BaseNode], path: str = DEFAULT_NODES_PATH) -> None:
    with open(path, "wb") as f:
        pickle.dump(nodes, f)


def load_nodes(path: str = DEFAULT_NODES_PATH) -> List[BaseNode]:
    with open(path, "rb") as f:
        return pickle.load(f)
