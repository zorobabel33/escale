# Loads the files of the data folder.
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')


def load_destinations():
    df = pd.read_csv(os.path.join(DATA, 'destinations.csv'), sep='|', keep_default_na=False, index_col='id')
    photos = pd.read_csv(os.path.join(DATA, 'photos.csv'), keep_default_na=False, index_col='id')
    guides = pd.read_csv(os.path.join(DATA, 'guides.csv'), keep_default_na=False, index_col='id')
    return df.join(photos[['photo', 'place', 'source']]).join(guides)


def load_climate():
    # one row for each destination and month
    return pd.read_csv(os.path.join(DATA, 'climate.csv')).set_index(['id', 'month'])


def load_places():
    df = pd.read_csv(os.path.join(DATA, 'places.csv'), keep_default_na=False)
    df['tags'] = df['tags'].str.split()
    df[['lat', 'lon']] = df[['lat', 'lon']].apply(pd.to_numeric)
    return {k: g.reset_index(drop=True) for k, g in df.groupby('id')}
