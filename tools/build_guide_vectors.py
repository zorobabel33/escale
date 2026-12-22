# Computes once the vectors of the passages of every travel guide (data/guides.csv) with the
# multilingual sentence model, and saves them in data/guide_vectors.npz (used by escale/meaning.py).
# Run it again only if the guides change:  venv\Scripts\python tools\build_guide_vectors.py
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from escale.data import load_destinations  # noqa: E402
from escale.meaning import MODEL_NAME, VECTORS, chunks, encode, load_model  # noqa: E402


def main():
    d = load_destinations()
    model = load_model()
    if model is None:
        sys.exit('sentence-transformers or the model is missing: pip install -r requirements.txt')
    texts, owner = [], []
    for k, dest in enumerate(d.index):
        parts = chunks(d.at[dest, 'intro'] + ' ' + d.at[dest, 'text'])
        texts += parts
        owner += [k] * len(parts)
    start = time.time()
    vectors = encode(model, texts)
    # float16 is enough for a cosine similarity and makes the file 2 times smaller
    np.savez_compressed(VECTORS, vectors=vectors.astype(np.float16), owner=np.array(owner, dtype=np.int16),
                        ids=np.array(d.index, dtype=str), model=np.array(MODEL_NAME))
    print(f'{len(texts)} passages of {len(d)} guides in {time.time() - start:.0f} s, saved in {VECTORS}')


if __name__ == '__main__':
    main()
