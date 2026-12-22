# escale

A travel chatbot. You tell it your dates or your wishes, it proposes places for this season, then hotels,
flights, places to visit, a plan for each day and the weather. It speaks English, French and Spanish.

## Start it

Python 3.12 (tested on Windows 11, the versions are pinned in `requirements.txt`).

Windows:

```
py -3.12 -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python -m streamlit run app.py
```

macOS / Linux:

```
python3.12 -m venv venv
venv/bin/python -m pip install -r requirements.txt
venv/bin/python -m streamlit run app.py
```

The first start downloads the multilingual sentence model (about 460 MB, once). To keep it off the C: drive,
set the environment variable `HF_HOME` (for example `D:\cache\huggingface`) before the first start.

The site opens on http://localhost:8501 (`http://localhost:8501/?demo=1` replays a demo conversation).
`python chat_cli.py` (with the venv python) is the same bot in the terminal.

## Files

- `app.py`, `style.css`: the website
- `escale/nlu.py`, `dates.py`, `geo.py`: understand the message (language, intent, dates, budget, tastes, places)
- `escale/recommender.py`: choose the destinations, and say why one is not proposed (`blockers`)
- `escale/group.py`: groups of friends, who wants what, and the strategies to combine them (least misery by default)
- `escale/meaning.py`: compare the meaning of the wishes with the travel guides, in any language (multilingual SBERT)
- `escale/spots.py`: choose the places and build the plan of each day
- `escale/links.py`: the links to the booking sites with the filters
- `escale/dialogue.py`, `text.py`: the conversation and the sentences
- `escale/online.py`, `outside.py`: weather forecast, and cities that are not in our list
- `escale/evaluation.py`: the tests of the report (NLU on unseen sentences, simulated users and groups, day plans, languages, "why not X?")
- `tests/`: unit tests of the fixed bugs and of the new features (`python -m pytest tests`, with the venv python)
- `experiments/`: the scripts that chose the settings (group strategy, threshold of the text part, fidelity of "why not X?")
- `notebooks/Escale_project.ipynb`: how each part works, with the tests and the results
- `report/`: the report in LaTeX (upload the folder to Overleaf and compile with pdfLaTeX)
- `tools/`: the scripts that made the files of `data/` (no need to run them again). Order: `get_climate.py`,
  `get_places.py`, `get_more_places.py`, `get_cafes.py`, `get_photos.py`, then `build_places.py`, then `get_photo_credits.py`; `build_guide_vectors.py` computes
  `data/guide_vectors.npz` (the vectors of the guides for the sentence model)

## Good to know

- No key and no account needed. Without internet the bot works, but not the photos, the map and the forecast.
- The prices are our estimates. The real ones are on the sites behind the links.

## Licences of the data

- Places and guides: Wikivoyage, CC BY-SA 3.0. `data/places.csv` and `data/guide_vectors.npz` are made from it,
  so they are shared under the same licence.
- Wikidata (names, how famous a place is): CC0. Wikipedia (the city stories, read online): CC BY-SA.
- Coffee shops: OpenStreetMap contributors, ODbL.
- Weather: Open-Meteo, CC BY 4.0.
- Photos: Wikimedia Commons. Each photo has its own author and licence: they are shown on the big photos and in the
  tooltip of the small ones, listed for the destinations in `docs/PHOTO_CREDITS.md`, and all in `data/photo_credits.csv`
  (`tools/get_photo_credits.py`). The photos are not copied, the site links them.
- Sentence model `paraphrase-multilingual-MiniLM-L12-v2`: Apache 2.0.
- Map tiles: CARTO, OpenStreetMap contributors.
