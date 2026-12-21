# Builds the links to the booking websites with the filters already in the address.
# I tested each format by hand in a browser (December 2026).

from urllib.parse import quote, quote_plus, urlencode


def children_ages(trip):
    return [8] * trip.children       # I don't ask the age, 8 is only a default value


def booking(place, trip, max_price=None, level=2, lang='en'):
    filters = ['review_score=80']
    if max_price:
        filters.append(f'price=EUR-min-{max_price}-1')
    if level == 3:
        filters += ['class=4', 'class=5']
    args = [('ss', place), ('checkin', trip.start), ('checkout', trip.end), ('group_adults', trip.adults),
            ('group_children', trip.children), ('no_rooms', rooms(trip)), ('selected_currency', 'EUR')]
    args += [('age', a) for a in children_ages(trip)] + [('nflt', ';'.join(filters))]
    page = {'fr': 'searchresults.fr.html', 'es': 'searchresults.es.html'}.get(lang, 'searchresults.html')
    return f'https://www.booking.com/{page}?' + urlencode(args, quote_via=quote)


def rooms(trip):
    return max(1, -(-trip.adults // 2))


def trivago(place, trip, max_price=None, level=2, lang='en'):
    # trivago has its own format: parts separated by ";", the price is in cents
    parts = [f'dr-{trip.start:%Y%m%d}-{trip.end:%Y%m%d}']
    if max_price:
        parts.append(f'pr-0-{max_price * 100}')
    parts += [f'qs-{quote("Hotels in " + place)}', f'rc-{rooms(trip)}-{max(1, -(-trip.adults // rooms(trip)))}']
    return 'https://www.trivago.com/en-GB/lm?search=' + ';'.join(parts)


def hotels_com(place, trip, max_price=None, level=2, lang='en'):
    args = [('destination', place), ('startDate', trip.start), ('endDate', trip.end), ('adults', trip.adults), ('rooms', rooms(trip))]
    if trip.children:
        args.append(('children', ','.join(f'1_{a}' for a in children_ages(trip))))
    if max_price:
        args += [('price', 0), ('price', max_price)]
    if level == 3:
        args += [('star', 40), ('star', 50)]
    return 'https://www.hotels.com/Hotel-Search?' + urlencode(args)


def airbnb(place, trip, max_price=None, level=2, lang='en'):
    args = {'checkin': trip.start, 'checkout': trip.end, 'adults': trip.adults, 'currency': 'EUR'}
    if trip.children:
        args['children'] = trip.children
    if max_price:
        args['price_max'] = max_price * max(1, (trip.end - trip.start).days)      # Airbnb filters on the total
    site = {'fr': 'www.airbnb.fr', 'es': 'www.airbnb.es'}.get(lang, 'www.airbnb.com')
    return f'https://{site}/s/{quote(place.replace(", ", "--").replace(" ", "-"))}/homes?' + urlencode(args)


HOTEL_SITES = {'Booking': booking, 'Trivago': trivago, 'Hotels.com': hotels_com, 'Airbnb': airbnb}


def google_flights(trip, code, lang='en'):
    # Google only understands this sentence in English, so hl=en for everybody
    people = f' for {trip.people} adults' if trip.people > 1 else ''
    q = f'Flights to {code} from {trip.origin[1]} on {trip.start} through {trip.end}{people}'
    return 'https://www.google.com/travel/flights?' + urlencode({'q': q, 'hl': 'en', 'curr': 'EUR'}, quote_via=quote)


SKYSCANNER_CITY = {'PAR': 'pari', 'LON': 'lond', 'ROM': 'rome', 'MIL': 'mila', 'NYC': 'nyca', 'BUE': 'buea', 'STO': 'stoc', 'YMQ': 'ymqa',
                   'TYO': 'tyoa', 'SEL': 'sela', 'RIO': 'rioa', 'OSA': 'osaa', 'CHI': 'chia', 'YTO': 'ytoa', 'ALG': 'alg'}


def skyscanner(trip, code, lang='en'):
    site = {'fr': 'www.skyscanner.fr', 'es': 'www.skyscanner.es'}.get(lang, 'www.skyscanner.net')
    a, b = [SKYSCANNER_CITY.get(c, c.lower()) for c in (trip.origin[1], code)]
    kids = '&childrenv2=' + '%7C'.join(map(str, children_ages(trip))) if trip.children else ''
    return f'https://{site}/transport/flights/{a}/{b}/{trip.start:%y%m%d}/{trip.end:%y%m%d}/?adultsv2={trip.adults}{kids}'


def kayak(trip, code, lang='en'):
    site = {'fr': 'www.kayak.fr', 'es': 'www.kayak.es'}.get(lang, 'www.kayak.com')
    kids = '/children' + ''.join(f'-{a}' for a in children_ages(trip)) if trip.children else ''
    return f'https://{site}/flights/{trip.origin[1]}-{code}/{trip.start}/{trip.end}/{trip.adults}adults{kids}?sort=bestflight_a'


FLIGHT_SITES = {'Google Flights': google_flights, 'Skyscanner': skyscanner, 'Kayak': kayak}


def map_search(name, city):
    return 'https://www.google.com/maps/search/?api=1&query=' + quote_plus(f'{name}, {city}')


def map_route(stops):
    # walking directions between the places of one day, in the good order
    points = [f'{s["lat"]},{s["lon"]}' for s in stops]
    if len(points) < 2:
        return map_search(stops[0]['name'], '') if stops else ''
    args = {'api': 1, 'origin': points[0], 'destination': points[-1], 'travelmode': 'walking'}
    if len(points) > 2:
        args['waypoints'] = '|'.join(points[1:-1][:8])
    return 'https://www.google.com/maps/dir/?' + urlencode(args)
