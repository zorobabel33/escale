# escale

A travel chatbot. You tell it your dates or your wishes, it proposes places for this season, then hotels,
flights, places to visit, a plan for each day and the weather. It speaks English, French and Spanish.

## Start it

```
venv/bin/python -m streamlit run app.py
```

On a new computer (python 3.11), first:

```
python3.11 -m venv venv
venv/bin/pip install -r requirements.txt
```

`venv/bin/python chat_cli.py` is the same bot in the terminal.

## Files

- `app.py`, `style.css`: the website
- `escale/nlu.py`, `dates.py`, `geo.py`: understand the message (language, intent, dates, budget, tastes, places)
- `escale/recommender.py`: choose the destinations
- `escale/spots.py`: choose the places and build the plan of each day
- `escale/links.py`: the links to the booking sites with the filters
- `escale/dialogue.py`, `text.py`: the conversation and the sentences
- `escale/online.py`, `outside.py`: weather forecast, and cities that are not in my list
- `escale/evaluation.py`: the tests of the report (NLU on unseen sentences, simulated users, day plans)
- `notebooks/Escale_project.ipynb`: how each part works, with the tests and the results
- `report/`: the report in LaTeX (upload the folder to Overleaf and compile with pdfLaTeX)
- `tools/`: the scripts that made the files of `data/` (no need to run them again). Order: `get_climate.py`,
  `get_places.py`, `get_more_places.py`, `get_cafes.py`, `get_photos.py`, then `build_places.py`

## Good to know

- No key and no account needed. Without internet the bot works, but not the photos, the map and the forecast.
- The prices are my estimates. The real ones are on the sites behind the links.
- Data: Wikivoyage (CC BY-SA), Wikidata, OpenStreetMap, Open-Meteo, Wikimedia Commons.
