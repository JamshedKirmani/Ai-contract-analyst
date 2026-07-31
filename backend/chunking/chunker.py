"""
Chunking module — splits LlamaIndex Documents into smaller Nodes (chunks)
using SentenceSplitter.

Why SentenceSplitter (not a naive fixed-size splitter):
It splits on sentence boundaries first, and only falls back to splitting
mid-sentence if a single sentence exceeds chunk_size. This avoids cutting
a sentence in half — the same principle behind Project 1's "recursive
character splitting" (try paragraph -> sentence -> word, in that order),
just implemented via LlamaIndex's built-in component instead of raw code.

chunk_overlap exists so that a clause spanning a chunk boundary isn't lost
mid-sentence to the retriever — some trailing context from the previous
chunk carries into the next one.

Metadata (source_name, page_number, source_type) set on the parent Document
is automatically propagated to every child Node produced here — this is
what LlamaIndex handles for free that we did manually in Project 1's raw
pipeline.
"""

from typing import List
from llama_index.core import Document
from llama_index.core.schema import BaseNode
from llama_index.core.node_parser import SentenceSplitter

# Starting defaults — same "build first, measure, then tune" philosophy
# as Project 1. These will be benchmarked and adjusted once the pipeline
# is functional end-to-end.
DEFAULT_CHUNK_SIZE = 512
DEFAULT_CHUNK_OVERLAP = 50


def chunk_documents(
    documents: List[Document],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> List[BaseNode]:
    """
    Split a list of LlamaIndex Documents into chunked Nodes.
    Each returned Node carries forward its parent Document's metadata.
    """
    splitter = SentenceSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    nodes = splitter.get_nodes_from_documents(documents)
    return nodes
