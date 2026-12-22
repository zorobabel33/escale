# Similarity of meaning between the words of the user and the travel guides, in any language.
# The guides are in English: with TF-IDF, "ruines antiques" never matched "ancient ruins", so the
# same wish gave other cities in French or Spanish. A multilingual sentence model (SBERT) puts a
# sentence and its translation at the same place, so the language does not change the result.
# The vectors of the guides are computed once by tools/build_guide_vectors.py.
import os
import threading

import numpy as np

from .data import DATA

MODEL_NAME = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
VECTORS = os.path.join(DATA, 'guide_vectors.npz')
CHUNK_WORDS = 80          # the model reads 128 tokens at most, about 80 English words
TOP_PASSAGES = 3          # a destination is close when several passages of its guide are close


def load_model():
    """The sentence model, or None when it is not installed. The local copy is used first (works offline)."""
    os.environ.setdefault('HF_HUB_DISABLE_PROGRESS_BARS', '1')
    try:
        from sentence_transformers import SentenceTransformer
        from transformers.utils import logging
    except ImportError:
        return None
    logging.set_verbosity_error()
    logging.disable_progress_bar()
    for local in (True, False):
        try:
            return SentenceTransformer(MODEL_NAME, device='cpu', local_files_only=local)
        except Exception:
            continue
    return None


class Loader:
    """Loads the model in a thread; model() waits for it the first time it is really needed."""

    def __init__(self):
        self.result = None
        self.thread = threading.Thread(target=self.load, daemon=True)
        self.thread.start()

    def load(self):
        self.result = load_model()

    def model(self):
        self.thread.join()
        return self.result


def chunks(text, size=CHUNK_WORDS):
    words = text.split()
    return [' '.join(words[i:i + size]) for i in range(0, len(words), size)] or ['']


def encode(model, texts):
    return model.encode(texts, normalize_embeddings=True, batch_size=64, show_progress_bar=False).astype(np.float32)


def guide_vectors(model, guide_text):
    """The vectors of the passages of one guide (used for the cities added during the conversation)."""
    return encode(model, chunks(guide_text))


def load_vectors(ids):
    """Passage vectors and the destination of each passage, in the order of ids. None if the file is missing."""
    if not os.path.exists(VECTORS):
        return None
    f = np.load(VECTORS, allow_pickle=False)
    if f['model'].item() != MODEL_NAME or set(f['ids']) != set(ids):
        return None
    # the rows of the file follow its own list of ids, I renumber them in the order of the table
    position = {dest: k for k, dest in enumerate(ids)}
    owner = np.array([position[f['ids'][j]] for j in f['owner']])
    return f['vectors'].astype(np.float32), owner


def scores(query_vector, vectors, owner, n_dest):
    """For each destination, the mean similarity of its TOP_PASSAGES closest passages."""
    sims = vectors @ query_vector
    out = np.zeros(n_dest)
    for k in range(n_dest):
        mine = np.sort(sims[owner == k])[::-1][:TOP_PASSAGES]
        out[k] = mine.mean() if len(mine) else 0
    return out
