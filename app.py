# Website of Escale, the travel chatbot. Made with Streamlit.
# Run:  streamlit run app.py
# First page: a big photo, the chat box and a departures board with the best place of each month.
# Then: the chat on the left, and on the right the ideas or the chosen trip.
# Colors and fonts are in .streamlit/config.toml and style.css.

import os
import re
import warnings
from datetime import date, timedelta
from html import escape

import pydeck as pdk
import streamlit as st

from escale import links
from escale.credits import Credits
from escale.dialogue import TravelBot
from escale.geo import CITIES, COUNTRY
from escale.recommender import Trip, flight_hours
from escale.text import DAYS, KIND_NAMES, LANG_NAMES, MOMENTS, MONTH_NAMES, SEASON_NAMES, SHORT_MONTHS, T, TASTE_NAMES, date_range

warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
st.set_page_config(page_title='Escale', page_icon=':material/travel:', layout='wide', initial_sidebar_state='collapsed')

TABS = ['hotels', 'flights', 'activities', 'itinerary', 'weather']
WEATHER_ICONS = {'sun': 'sunny', 'partly': 'partly_cloudy_day', 'cloud': 'cloud', 'rain': 'rainy', 'snow': 'weather_snowy', 'storm': 'thunderstorm'}
KIND_ICONS = {'coffee': 'local_cafe', 'eat': 'restaurant', 'drink': 'local_bar', 'buy': 'shopping_bag', 'see': 'account_balance', 'do': 'directions_walk'}
DAY_COLORS = ['#FF4F2E', '#0E7C86', '#7A4FD0', '#D18A00', '#1E7F4F', '#C2317C', '#2F62C9', '#8A5A2B', '#4B6475', '#A32020']
# http://localhost:8501/?demo=1 replays this conversation, as a backup for the presentation
DEMO = ['A week of sun in February for two, 1500 euros', 'we love history and coffee shops', "let's go with the first one"]


@st.cache_resource(show_spinner='Boarding...')
def load_bot():
    # loading the data and training the models takes a few seconds, so I do it only once
    return TravelBot()


@st.cache_resource
def load_credits():
    # author and licence of each photo (data/photo_credits.csv, made by tools/get_photo_credits.py)
    return Credits()


@st.cache_data
def load_css(modified):
    with open(os.path.join(HERE, 'style.css'), encoding='utf-8') as f:
        return f.read()


def html(code):
    st.markdown(re.sub(r'\n\s*', ' ', code), unsafe_allow_html=True)


def tr(key, **values):
    # text of the website in the language of the conversation
    text = T[key].get(bot.lang, T[key]['en'])[0]
    return text.format(**values) if values else text


def icon(name):
    return f'<span class="ms">{name}</span>'


# ---------------------------------------------------------------------
# state of the conversation
# ---------------------------------------------------------------------
def start():
    lang = st.session_state.bot.lang if 'bot' in st.session_state else 'en'
    st.session_state.bot = load_bot().new_conversation()
    st.session_state.bot.lang = lang
    st.session_state.messages = []
    st.session_state.pop('shown_dates', None)


def send(text):
    b = st.session_state.bot
    st.session_state.messages.append({'role': 'user', 'text': text})
    st.session_state.messages.append({'role': 'assistant', 'text': b.answer(text), 'info': what_i_understood(b)})


def what_i_understood(b):
    p = b.last
    if not p:
        return ''
    details = {'language': p.lang, 'intent': f'{p.intent} ({p.confidence:.2f})', 'tab': p.ask, 'dates': {k: str(v) for k, v in p.dates.items()},
               'likes': p.likes, 'dislikes': p.dislikes, 'climate': p.climate, 'budget': p.budget and f'{p.budget} {p.budget_unit}', 'adults': p.adults,
               'children': p.children, 'destinations': p.destinations, 'zones': p.countries + p.regions, 'from': p.origin and p.origin[0], 'critiques': p.critiques,
               'group': '; '.join(f"{m['name']}: {', '.join(m['likes'])}" for m in p.members),
               'not': p.refused + p.refused_zones, 'max flight': p.max_hours and f'{p.max_hours:g} h'}
    return ' | '.join(f'{k}: {v}' for k, v in details.items() if v)


def pick(dest):
    # click on a card
    b = st.session_state.bot
    name = b.short_city(dest)
    st.session_state.messages.append({'role': 'user', 'text': name})
    st.session_state.messages.append({'role': 'assistant', 'text': b.choose(dest)})


def pick_month(dest, month):
    # click on a line of the departures board
    b = st.session_state.bot
    if not b.trip.start:
        b.trip.month = month
    pick(dest)


if 'bot' not in st.session_state:
    start()
    if st.query_params.get('demo'):
        for message in DEMO:
            send(message)
bot = st.session_state.bot
html(f"<style>{load_css(os.path.getmtime(os.path.join(HERE, 'style.css')))}</style>")


# ---------------------------------------------------------------------
# pieces used everywhere
# ---------------------------------------------------------------------
def photo_of(dest):
    return escape(bot.d.at[dest, 'photo'], quote=True)


def source_of(dest):
    # the Commons page of the photo of a destination (the cities added during the chat only have the photo link)
    d = bot.d.loc[dest]
    return d.get('source') or d['photo']


def credit_line(url):
    # visible credit on the big photos: author and licence, with a link to the Commons page
    _, _, page = load_credits().of(url)
    return f'<a class="credit" href="{escape(page, quote=True)}" target="_blank" rel="noopener">{escape(load_credits().text(url))}</a>' if page else ''


def credit_title(url):
    # on the small photos the credit is in the tooltip
    return escape(load_credits().text(url), quote=True)


def top_bar():
    # logo, language and new trip
    with st.container(key='topbar', horizontal=True, vertical_alignment='center'):
        html('<div class="brand">escale</div>')
        st.space('stretch')
        lang = st.segmented_control('Language', list(LANG_NAMES), default=bot.lang, format_func=lambda x: x.upper(), label_visibility='collapsed',
                                    key=f'lang_{bot.lang}')
        if lang and lang != bot.lang:
            bot.lang = lang
            st.rerun()
        if st.session_state.messages:
            st.button(tr('new'), on_click=start, icon=':material/add:', key='new_trip')


def destination_card(row, key, big=False):
    # the photo is in HTML and an invisible button covers the card, so the whole card is clickable
    dest = row['id']
    d = bot.d.loc[dest]
    month = int(row['month'])
    w = bot.rec.weather(dest, month)
    country = COUNTRY.get(d['country'], {}).get(bot.lang, d.get('country_name', ''))
    possible = bot.rec.open_tastes(dest, month)
    tastes = [x for x in bot.trip.likes if d[x] >= 4] or sorted(TASTE_NAMES['en'], key=lambda x: -possible[x])[:2]
    words = ', '.join(TASTE_NAMES[bot.lang][x] for x in tastes[:3])
    with st.container(key=f'card_{"big_" if big else ""}{key}_{dest}'):
        html(f'''<div class="dest"><img src="{photo_of(dest)}" alt="" title="{credit_title(source_of(dest))}" loading="lazy">
<div class="temp">{round(w['tmax'])}°<small>{SHORT_MONTHS[bot.lang][month - 1]}</small></div>
<div class="label"><b>{escape(bot.short_city(dest))}</b><span>{escape(str(country))}</span><i>{escape(words)}</i></div></div>''')
        st.button(f"{tr('choose')} {bot.short_city(dest)}", key=f'go_{key}_{dest}', on_click=pick, args=(dest,), width='stretch')


# ---------------------------------------------------------------------
# first page
# ---------------------------------------------------------------------
@st.cache_data
def best_of_months(today):
    # one different place for each of the next months, for the departures board
    b, used, rows = load_bot(), [], []
    wishes = [['beach'], ['snow'], ['culture', 'history'], ['food', 'nightlife'], ['nature'], ['romance']]
    for k in range(6):
        month = (today.month - 1 + k) % 12 + 1
        wish = wishes[k] if month in (12, 1, 2, 3) or k != 1 else ['nature']
        # the shared bot is enough here, there is no conversation
        row = b.rec.rank(Trip(month=month, likes=wish, refused=used), top=1).iloc[0]
        used.append(row['id'])
        rows.append((month, row['id']))
    return rows


@st.cache_data
def month_ideas(month):
    return load_bot().rec.rank(Trip(month=month), top=8).to_dict('records')


def flaps(text, size):
    # one box for each letter, like the old boards of the airports
    text = text.upper()[:size].ljust(size)
    return ''.join(f'<i style="--n:{k}">{escape(c) if c != " " else "&nbsp;"}</i>' for k, c in enumerate(text))


def welcome():
    rows = best_of_months(date.today())
    hero = 'santorini'
    html(f'<div class="backdrop"><img src="{photo_of(hero)}" alt="">{credit_line(source_of(hero))}</div>')
    with st.container(key='hero'):
        left, right = st.columns([1.25, 1], gap='large', vertical_alignment='bottom')
        with left:
            html(f'<h1 class="big">{escape(tr("title"))}</h1><p class="lead">{escape(tr("subtitle"))}</p>')
            text = st.chat_input(tr('placeholder'), key='first_message')
            with st.container(key='examples', horizontal=True):
                for k in range(1, 5):
                    st.button(tr(f'ex_{k}'), on_click=send, args=(tr(f'ex_{k}'),), key=f'ex{k}')
        with right:
            with st.container(key='board'):
                for month, dest in rows:
                    t = round(bot.rec.weather(dest, month)['tmax'])
                    name = bot.short_city(dest)
                    with st.container(key=f'line_{dest}'):
                        html(f'''<div class="flaps"><span class="m">{flaps(SHORT_MONTHS[bot.lang][month - 1], 4)}</span>
<span class="c">{flaps(name, 11)}</span><span class="t">{flaps(f"{t}°", 3)}</span></div>''')
                        st.button(f"{tr('choose')} {name}", key=f'line_go_{dest}', on_click=pick_month, args=(dest, month), width='stretch')
    if text:
        send(text)
        st.rerun()

    with st.container(key='months'):
        names = [x.capitalize() for x in MONTH_NAMES[bot.lang]]
        order = [(date.today().month - 1 + k) % 12 for k in range(12)]
        month = st.pills('Month', order, default=order[1], format_func=lambda m: names[m], label_visibility='collapsed', key='month_pills')
        month = order[1] if month is None else month
        html(f'<h2 class="section">{escape(tr("good_in", m=MONTH_NAMES[bot.lang][month]))}</h2>')
        ideas = month_ideas(month + 1)
        for k in range(0, 8, 4):
            for column, row in zip(st.columns(4), ideas[k:k + 4]):
                with column:
                    destination_card(row, f'm{month}')
    html(f'<p class="credits">{escape(tr("credits"))}</p>')


# ---------------------------------------------------------------------
# left side: the chat
# ---------------------------------------------------------------------
def chat():
    with st.container(key='chat'):
        with st.container(height=560, border=False, key='talk'):
            for message in st.session_state.messages:
                with st.chat_message(message['role'], avatar=':material/travel:' if message['role'] == 'assistant' else ':material/person:'):
                    st.markdown(message['text'])
                    if st.session_state.get('show_info') and message.get('info'):
                        st.caption(message['info'])
        with st.container(key='chips', horizontal=True):
            for chip in bot.chips():
                st.button(tr(chip), on_click=send, args=(tr(chip),), key=f'chip_{chip}')
        text = st.chat_input(tr('placeholder_chat'), key='message')
        st.toggle(tr('understood'), key='show_info')
    if text:
        send(text)
        st.rerun()


# ---------------------------------------------------------------------
# right side: ideas
# ---------------------------------------------------------------------
def summary_line():
    words = bot.summary()
    if words:
        html('<div class="known">' + ''.join(f'<span>{escape(str(w))}</span>' for w in words) + '</div>')


def ideas_board():
    if bot.view == 'seasons':
        html(f'<h2 class="section">{escape(tr("board_seasons"))}</h2>')
        summary_line()
        for season, rows in bot.seasons.items():
            if not rows:
                continue
            html(f'<h3 class="season {season}">{escape(SEASON_NAMES[bot.lang][season])}</h3>')
            for column, row in zip(st.columns(2), rows):
                with column:
                    destination_card(row, season)
        return
    html(f'<h2 class="section">{escape(tr("board_ideas"))}</h2>')
    summary_line()
    for column, row in zip(st.columns(2), bot.ideas[:2]):
        with column:
            destination_card(row, 'idea', big=True)
            html('<p class="because">' + escape(bot.reasons(row)) + '</p>')
    for k in range(2, len(bot.ideas), 3):
        for column, row in zip(st.columns(3), bot.ideas[k:k + 3]):
            with column:
                destination_card(row, 'idea')
    points = [{'name': bot.short_city(r['id']), 'lat': float(bot.d.at[r['id'], 'lat']), 'lon': float(bot.d.at[r['id'], 'lon']), 'color': [255, 79, 46]} for r in bot.ideas]
    draw_map(points, height=300, labels=True)


def draw_map(points, height=360, labels=False, paths=None):
    points = [p for p in points if p['lat'] == p['lat'] and p['lat']]
    if not points:
        return
    view = pdk.data_utils.compute_view([[p['lon'], p['lat']] for p in points], view_proportion=0.95) if len(points) > 1 \
        else pdk.ViewState(longitude=points[0]['lon'], latitude=points[0]['lat'], zoom=12)
    view.zoom = max(0.6, min(14, view.zoom - 0.4))
    layers = []
    if paths:
        layers.append(pdk.Layer('PathLayer', paths, get_path='path', get_color='color', width_min_pixels=3, get_width=4, opacity=0.7))
    layers.append(pdk.Layer('ScatterplotLayer', points, get_position='[lon, lat]', get_fill_color='color', get_line_color=[255, 255, 255], stroked=True,
                            radius_min_pixels=9 if not labels else 7, radius_max_pixels=12, line_width_min_pixels=2, pickable=True))
    if points[0].get('text'):
        layers.append(pdk.Layer('TextLayer', points, get_position='[lon, lat]', get_text='text', get_size=11, get_color=[255, 255, 255], font_weight=700))
    if labels:
        layers.append(pdk.Layer('TextLayer', points, get_position='[lon, lat]', get_text='name', get_size=13, get_color=[11, 31, 51], get_pixel_offset=[0, -18],
                                font_weight=700, character_set=pdk.types.String('auto')))
    st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=view, map_style='light', tooltip={'text': '{name}'}), height=height)


# ---------------------------------------------------------------------
# right side: one trip
# ---------------------------------------------------------------------
def rgb(color):
    return [int(color[k:k + 2], 16) for k in (1, 3, 5)]


def trip_controls():
    # the same details as in the chat, for the people who prefer to click
    t = bot.trip
    if st.session_state.get('shown_dates') != (t.start, t.end):
        st.session_state.shown_dates = (t.start, t.end)
        st.session_state.w_dates = (max(t.start, date.today()), t.end)
    st.session_state.w_adults, st.session_state.w_children = t.adults, t.children
    cities = sorted({(c[3], c[0], c[1], c[2]) for c in CITIES.values()})
    names = [c[0] for c in cities]
    st.session_state.w_origin = t.origin[0] if t.origin[0] in names else 'Paris'

    def dates_changed():
        value = st.session_state.w_dates
        if len(value) == 2 and value[1] > value[0]:
            bot.set_dates(*value)
            st.session_state.shown_dates = value

    def people_changed():
        t.adults, t.children, t.people_known = st.session_state.w_adults, st.session_state.w_children, True

    def origin_changed():
        t.origin, t.origin_known = cities[names.index(st.session_state.w_origin)], True

    with st.container(key='controls'):
        a, b, c, d = st.columns([2.1, 1, 1, 1.4])
        a.date_input(tr('arrive'), key='w_dates', min_value=date.today(), max_value=date.today() + timedelta(days=700), format='DD/MM/YYYY', on_change=dates_changed)
        b.number_input(tr('adults'), 1, 12, key='w_adults', on_change=people_changed)
        c.number_input(tr('children'), 0, 6, key='w_children', on_change=people_changed)
        d.selectbox(tr('leave_from'), names, key='w_origin', on_change=origin_changed)


def trip_board():
    dest, t = bot.dest, bot.trip
    d = bot.d.loc[dest]
    cost = bot.costs()
    country = COUNTRY.get(d['country'], {}).get(bot.lang, d.get('country_name', ''))
    km = bot.rec.km(dest, t)
    code = d['iata'] if len(d['iata']) == 3 else d['iata'][:3].upper()
    middle = f'{flight_hours(km):.0f} h' if km >= 350 else f'{km:.0f} km'
    html(f'''<div class="cover"><img src="{photo_of(dest)}" alt="">{credit_line(source_of(dest))}<div class="place"><h2>{escape(bot.short_city())}</h2><span>{escape(str(country))}</span></div></div>
<div class="pass"><div class="route"><b>{escape(t.origin[1])}</b><span class="line">{icon("flight")}<small>{middle}</small></span><b>{escape(code)}</b></div>
<div><small>{escape(tr("arrive"))}</small><strong>{t.start:%d/%m} - {t.end:%d/%m}</strong></div>
<div><small>{escape(tr("estimate", p=bot.people()))}</small><strong>{cost["total"]:.0f} €</strong></div></div>''')
    trip_controls()
    tab = st.segmented_control('Tab', TABS, default=bot.tab, format_func=lambda x: tr('tab_' + x), label_visibility='collapsed', key=f'tab_{dest}_{bot.tab}_{bot.lang}',
                               width='stretch')
    if tab and tab != bot.tab:
        bot.tab = tab
        st.rerun()
    {'hotels': hotels_tab, 'flights': flights_tab, 'activities': activities_tab, 'itinerary': itinerary_tab, 'weather': weather_tab}[bot.tab]()


def hotels_tab():
    t, city = bot.trip, bot.search_name()
    price = bot.night_price()
    filters = [date_range(t.start, t.end, bot.lang), bot.people()]
    if price:
        filters.append(tr('max_price', x=price).strip(', '))
    cards = ''
    for name, build in links.HOTEL_SITES.items():
        mine = filters + ([tr('best_hotels')] if t.level == 3 and name in ('Booking', 'Hotels.com') else []) + ([tr('good_rating')] if name == 'Booking' else [])
        url = build(city, t, price, t.level, bot.lang)
        cards += f'''<a class="site {name.split('.')[0].lower()}" href="{escape(url, quote=True)}" target="_blank" rel="noopener"><b>{name}</b>
<small>{escape(tr("filters_ready"))}</small><ul>{"".join(f"<li>{escape(x)}</li>" for x in mine)}</ul><span class="go">{escape(tr("search_on", x=name))} {icon("arrow_outward")}</span></a>'''
    html(f'<div class="sites">{cards}</div>')
    hotels = bot.spots.hotels(bot.dest, t, 8)
    if hotels:
        html(f'<h3 class="sub">{escape(tr("guide_hotels"))}</h3>')
        rows = ''
        for h in hotels:
            level = f'<em>{escape(tr("level_" + str(h["level"])))}</em>' if h['level'] else ''
            text = (h['text'] if bot.lang == 'en' else h.get('desc_' + bot.lang, '')) or h['address']
            site = f'<a href="{escape(h["url"], quote=True)}" target="_blank" rel="noopener">{escape(tr("website"))}</a>' if h['url'] else ''
            place = escape(links.map_search(h['name'], city), quote=True)
            rows += f'''<div class="hotel"><div><b>{escape(h['name'])}</b>{level}<p>{escape(text)}</p></div>
<div class="links">{site}<a href="{place}" target="_blank" rel="noopener">{escape(tr("map"))}</a></div></div>'''
        html(f'<div class="hotels">{rows}</div>')


def flights_tab():
    t, d = bot.trip, bot.d.loc[bot.dest]
    known_airport = len(d['iata']) == 3
    cards = ''
    for name, build in links.FLIGHT_SITES.items():
        if not known_airport and name != 'Google Flights':
            continue
        url = build(t, d['iata'], bot.lang)
        cards += f'''<a class="site fly" href="{escape(url, quote=True)}" target="_blank" rel="noopener"><b>{name}</b><small>{escape(tr("filters_ready"))}</small>
<ul><li>{escape(t.origin[1])} - {escape(d["iata"])}</li><li>{escape(date_range(t.start, t.end, bot.lang))}</li><li>{escape(bot.people())}</li></ul>
<span class="go">{escape(tr("search_on", x=name))} {icon("arrow_outward")}</span></a>'''
    html(f'<div class="sites three">{cards}</div>')
    c = bot.costs()
    parts = [('e_flight', c['flight'], '#FF4F2E'), ('e_hotel', c['hotel'], '#0E7C86'), ('e_life', c['life'], '#D18A00')]
    bars = ''.join(f'<i style="width:{100 * v / max(1, c["total"]):.1f}%;background:{color}"></i>' for _, v, color in parts)
    legend = ''.join(f'<div><span style="background:{color}"></span>{escape(tr(k))}<b>{v:.0f} €</b></div>' for k, v, color in parts)
    html(f'<h3 class="sub">{escape(tr("estimate", p=bot.people()))}: {c["total"]:.0f} €</h3><div class="bars">{bars}</div><div class="legend">{legend}</div>')
    points = [{'name': t.origin[0], 'lat': t.origin[2], 'lon': t.origin[3], 'color': [11, 31, 51]},
              {'name': bot.short_city(), 'lat': float(d['lat']), 'lon': float(d['lon']), 'color': [255, 79, 46]}]
    layer_view = pdk.data_utils.compute_view([[p['lon'], p['lat']] for p in points], view_proportion=1)
    layer_view.zoom = max(0.5, layer_view.zoom - 0.9)
    layer_view.pitch = 30
    arc = pdk.Layer('ArcLayer', [{'a': [points[0]['lon'], points[0]['lat']], 'b': [points[1]['lon'], points[1]['lat']]}], get_source_position='a',
                    get_target_position='b', get_source_color=[11, 31, 51], get_target_color=[255, 79, 46], get_width=4, great_circle=True)
    st.pydeck_chart(pdk.Deck(layers=[arc], initial_view_state=layer_view, map_style='light'), height=300)


def describe(p):
    # the long texts of the guide are in English, Wikidata has a short one in French and Spanish
    if bot.lang == 'en':
        return p['text'] or p['desc_en']
    return p['desc_' + bot.lang] or p['address']


def kind_of(p):
    return KIND_NAMES[bot.lang]['coffee' if 'coffee' in p['tags'] and p['kind'] in ('drink', 'eat') else p['kind']]


def activities_tab():
    available = bot.spots.available_tags(bot.dest)
    mine = [x for x in bot.trip.likes if x in available]
    options = ['all'] + list(dict.fromkeys(mine + [x for x in ('history', 'coffee', 'art', 'food', 'nature', 'nightlife', 'beach', 'shopping', 'adventure', 'family', 'relax') if x in available]))
    current = bot.spot_tag if bot.spot_tag in options else 'all'
    tag = st.pills('Type', options, default=current, format_func=lambda x: tr('all') if x == 'all' else TASTE_NAMES[bot.lang][x].capitalize(),
                   label_visibility='collapsed', key=f'spots_{bot.dest}_{current}')
    if tag and tag != current:
        bot.spot_tag = None if tag == 'all' else tag
        st.rerun()
    found = bot.spots.best(bot.dest, bot.trip, bot.spot_tag, 12)
    cards = ''
    for p in found:
        link = escape(links.map_search(p['name'], bot.search_name()), quote=True)
        kind = 'coffee' if 'coffee' in p['tags'] and p['kind'] in ('drink', 'eat') else p['kind']
        image = f'<img src="{escape(p["photo"], quote=True)}" alt="" title="{credit_title(p["photo"])}" loading="lazy">' if p['photo'] else f'<div class="blank {kind}">{icon(KIND_ICONS[kind])}</div>'
        text = describe(p)
        hours = f'<small>{escape(p["hours"])}</small>' if p['hours'] and len(p['hours']) < 60 else ''
        cards += f'''<a class="spot" href="{link}" target="_blank" rel="noopener">{image}<div><em>{escape(kind_of(p))}</em><b>{escape(bot.place_name(p))}</b>
<p>{escape(text)}</p>{hours}</div></a>'''
    # most small cafes have no free photo: in this case a compact list looks better than big empty squares
    plain = sum(1 for p in found if p['photo']) < len(found) / 3
    html(f'<div class="spots{" plain" if plain else ""}">{cards}</div>')
    draw_map([{'name': bot.place_name(p), 'lat': p['lat'], 'lon': p['lon'], 'color': [255, 79, 46]} for p in found])


def itinerary_tab():
    plan, weather = bot.plan(), bot.weather_days()
    if not plan:
        return
    points, paths = [], []
    for k, day in enumerate(plan):
        color = rgb(DAY_COLORS[k % len(DAY_COLORS)])
        stops = [p for _, p in day]
        points += [{'name': f'{tr("day", n=k + 1)}: {bot.place_name(p)}', 'lat': p['lat'], 'lon': p['lon'], 'color': color, 'text': str(k + 1)} for p in stops]
        paths.append({'path': [[p['lon'], p['lat']] for p in stops], 'color': color})
    draw_map(points, 380, paths=paths)
    for k, day in enumerate(plan):
        color = DAY_COLORS[k % len(DAY_COLORS)]
        when = bot.trip.start + timedelta(days=k)
        w = weather[k] if k < len(weather) else None
        sky = f'<span class="sky">{icon(WEATHER_ICONS[w["icon"]])} {w["tmax"]}° <small>{escape(tr("forecast" if w["real"] else "usual"))}</small></span>' if w else ''
        stops = ''
        for moment, p in day:
            link = escape(links.map_search(p['name'], bot.search_name()), quote=True)
            thumb = f'<img src="{escape(p["photo"], quote=True)}" alt="" title="{credit_title(p["photo"])}" loading="lazy">' if p['photo'] else '<i></i>'
            text = describe(p)
            stops += f'''<a class="stop" href="{link}" target="_blank" rel="noopener"><span>{escape(MOMENTS[bot.lang][moment])}</span>{thumb}
<div><b>{escape(bot.place_name(p))}</b><p>{escape(text[:150] + ("..." if len(text) > 150 else ""))}</p></div></a>'''
        route = escape(links.map_route([p for _, p in day]), quote=True)
        html(f'''<div class="day" style="--day:{color}"><div class="head"><b>{escape(tr("day", n=k + 1))}</b><span>{DAYS[bot.lang][when.weekday()]} {when.day} {MONTH_NAMES[bot.lang][when.month - 1]}</span>{sky}</div>
{stops}<a class="route" href="{route}" target="_blank" rel="noopener">{icon("route")} {escape(tr("route"))}</a></div>''')


def weather_tab():
    days = bot.weather_days()
    if days:
        cells = ''.join(f'''<div class="{"real" if w["real"] else ""}"><small>{DAYS[bot.lang][w["date"].weekday()]} {w["date"].day}</small>{icon(WEATHER_ICONS[w["icon"]])}
<b>{w["tmax"]}°</b><span>{w["tmin"]}°</span></div>''' for w in days[:14])
        html(f'<div class="week">{cells}</div><p class="note">{escape(tr("forecast" if days[0]["real"] else "usual").capitalize())}</p>')
    year = [bot.rec.weather(bot.dest, m) for m in range(1, 13)]
    top, low = max(w['tmax'] for w in year), min(0, min(w['tmax'] for w in year))
    bars = ''
    for m, w in enumerate(year, start=1):
        height = 12 + 88 * (w['tmax'] - low) / max(1, top - low)
        now = 'now' if m == bot.trip.start.month else ''
        bars += f'<div class="{now}"><b>{round(w["tmax"])}°</b><i style="height:{height:.0f}%"></i><small>{SHORT_MONTHS[bot.lang][m - 1]}</small></div>'
    html(f'<h3 class="sub">{escape(tr("year"))}</h3><div class="year">{bars}</div>')


# ---------------------------------------------------------------------
# the page
# ---------------------------------------------------------------------
top_bar()
if not st.session_state.messages:
    welcome()
else:
    left, right = st.columns([1, 1.65], gap='large')
    with left:
        chat()
    with right:
        if bot.view == 'trip' and bot.dest:
            trip_board()
        elif bot.ideas:
            ideas_board()
        else:
            month = date.today().month % 12 + 1
            html(f'<h2 class="section">{escape(tr("good_in", m=MONTH_NAMES[bot.lang][month - 1]))}</h2>')
            for k in range(0, 6, 3):
                for column, row in zip(st.columns(3), month_ideas(month)[k:k + 3]):
                    with column:
                        destination_card(row, 'start')
        html(f'<p class="credits">{escape(tr("credits"))}</p>')
