# All the sentences of the bot and of the website, in English, French and Spanish.
# say('hello', 'fr') picks one of the versions. To add a language: one more entry everywhere.

import random

LANG_NAMES = {'en': 'English', 'fr': 'Français', 'es': 'Español'}

MONTH_NAMES = {
    'en': 'January February March April May June July August September October November December'.split(),
    'fr': 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split(),
    'es': 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()}
SHORT_MONTHS = {
    'en': 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(),
    'fr': 'Janv Févr Mars Avr Mai Juin Juil Août Sept Oct Nov Déc'.split(),
    'es': 'Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic'.split()}
DAYS = {'en': 'Mon Tue Wed Thu Fri Sat Sun'.split(), 'fr': 'lun. mar. mer. jeu. ven. sam. dim.'.split(), 'es': 'lun mar mié jue vie sáb dom'.split()}
SEASON_NAMES = {'en': {'winter': 'Winter', 'spring': 'Spring', 'summer': 'Summer', 'autumn': 'Autumn'},
                'fr': {'winter': 'Hiver', 'spring': 'Printemps', 'summer': 'Été', 'autumn': 'Automne'},
                'es': {'winter': 'Invierno', 'spring': 'Primavera', 'summer': 'Verano', 'autumn': 'Otoño'}}
IN_SEASON = {'en': {'winter': 'in winter', 'spring': 'in spring', 'summer': 'in summer', 'autumn': 'in autumn'},
             'fr': {'winter': 'en hiver', 'spring': 'au printemps', 'summer': 'en été', 'autumn': 'en automne'},
             'es': {'winter': 'en invierno', 'spring': 'en primavera', 'summer': 'en verano', 'autumn': 'en otoño'}}
TASTE_NAMES = {
    'en': {'beach': 'beach', 'culture': 'culture', 'history': 'history', 'food': 'good food', 'nightlife': 'nightlife', 'nature': 'nature', 'adventure': 'adventure',
           'romance': 'romantic', 'family': 'family', 'shopping': 'shopping', 'coffee': 'coffee shops', 'relax': 'relaxing', 'snow': 'snow', 'art': 'art and museums'},
    'fr': {'beach': 'plage', 'culture': 'culture', 'history': 'histoire', 'food': 'bonne cuisine', 'nightlife': 'vie nocturne', 'nature': 'nature', 'adventure': 'aventure',
           'romance': 'romantique', 'family': 'famille', 'shopping': 'shopping', 'coffee': 'coffee shops', 'relax': 'détente', 'snow': 'neige', 'art': 'art et musées'},
    'es': {'beach': 'playa', 'culture': 'cultura', 'history': 'historia', 'food': 'buena comida', 'nightlife': 'vida nocturna', 'nature': 'naturaleza', 'adventure': 'aventura',
           'romance': 'romántico', 'family': 'familia', 'shopping': 'compras', 'coffee': 'cafeterías', 'relax': 'relax', 'snow': 'nieve', 'art': 'arte y museos'}}
KIND_NAMES = {
    'en': {'see': 'To see', 'do': 'To do', 'eat': 'Restaurant', 'drink': 'Bar', 'buy': 'Shopping', 'sleep': 'Hotel', 'coffee': 'Coffee shop'},
    'fr': {'see': 'À voir', 'do': 'À faire', 'eat': 'Restaurant', 'drink': 'Bar', 'buy': 'Shopping', 'sleep': 'Hôtel', 'coffee': 'Coffee shop'},
    'es': {'see': 'Para ver', 'do': 'Para hacer', 'eat': 'Restaurante', 'drink': 'Bar', 'buy': 'Compras', 'sleep': 'Hotel', 'coffee': 'Cafetería'}}
MOMENTS = {'en': {'morning': 'Morning', 'lunch': 'Lunch', 'afternoon': 'Afternoon', 'coffee': 'Coffee break', 'evening': 'Evening'},
           'fr': {'morning': 'Matin', 'lunch': 'Déjeuner', 'afternoon': 'Après-midi', 'coffee': 'Pause café', 'evening': 'Soir'},
           'es': {'morning': 'Mañana', 'lunch': 'Almuerzo', 'afternoon': 'Tarde', 'coffee': 'Pausa café', 'evening': 'Noche'}}

T = {
    # ---- conversation ----
    'hello': {'en': ["Hi! When are you off, or what are you in the mood for? Dates, beach, history, budget: start with whatever you know.",
                     "Hello! Tell me your dates or just what you feel like, and I'll find the right place for the season."],
              'fr': ["Salut ! Tu pars quand, ou tu as envie de quoi ? Dates, plage, histoire, budget : commence par ce que tu sais.",
                     "Bonjour ! Donne-moi tes dates ou juste tes envies, et je te trouve le bon endroit pour la saison."],
              'es': ["¡Hola! ¿Cuándo te vas, o qué te apetece? Fechas, playa, historia, presupuesto: empieza por lo que sepas.",
                     "¡Hola! Dime tus fechas o solo lo que te apetece y te busco el lugar ideal para la temporada."]},
    'hello_again': {'en': ["Hi again! Where were we?"], 'fr': ["Re ! On en était où ?"], 'es': ["¡Hola otra vez! ¿Por dónde íbamos?"]},
    'how_are_you': {'en': ["Great, I've been looking at maps all day. And you, where do you want to go?"],
                    'fr': ["Très bien, j'ai passé la journée dans les cartes. Et toi, tu as envie d'aller où ?"],
                    'es': ["Muy bien, llevo todo el día mirando mapas. ¿Y tú, adónde quieres ir?"]},
    'bot_info': {'en': ["I'm a travel chatbot. I have never been on a plane, but I know the climate of {n} destinations month by month and thousands of places to visit. I can't book for you: I prepare the links with your dates and filters."],
                 'fr': ["Je suis un chatbot de voyage. Je n'ai jamais pris l'avion, mais je connais le climat de {n} destinations mois par mois et des milliers de lieux à visiter. Je ne réserve pas à ta place : je prépare les liens avec tes dates et tes filtres."],
                 'es': ["Soy un chatbot de viajes. Nunca he subido a un avión, pero conozco el clima de {n} destinos mes a mes y miles de lugares para visitar. No reservo por ti: preparo los enlaces con tus fechas y filtros."]},
    'help': {'en': ["Talk to me like to a friend who knows travel:\n- dates: \"from 10 to 17 February\", \"a week in summer\"\n- wishes: \"beach and nightlife, not too expensive\"\n- people and budget: \"we are 2, 1200 euros\"\n- then pick a place and ask for hotels, flights, coffee shops or a day by day plan\n- not happy? \"cheaper\", \"warmer\", \"closer\", \"something else\""],
             'fr': ["Parle-moi comme à un ami qui s'y connaît en voyage :\n- les dates : « du 10 au 17 février », « une semaine en été »\n- les envies : « plage et vie nocturne, pas trop cher »\n- les personnes et le budget : « on est 2, 1200 euros »\n- ensuite choisis un endroit et demande les hôtels, les vols, les coffee shops ou le programme jour par jour\n- pas convaincu ? « moins cher », « plus chaud », « plus près », « autre chose »"],
             'es': ["Háblame como a un amigo que sabe de viajes:\n- fechas: «del 10 al 17 de febrero», «una semana en verano»\n- gustos: «playa y vida nocturna, no muy caro»\n- personas y presupuesto: «somos 2, 1200 euros»\n- luego elige un lugar y pide hoteles, vuelos, cafeterías o un plan día a día\n- ¿no te convence? «más barato», «más calor», «más cerca», «otra cosa»"]},
    'thanks': {'en': ["You're welcome!", "Anytime!"], 'fr': ["Avec plaisir !", "De rien !"], 'es': ["¡De nada!", "¡Un placer!"]},
    'thanks_trip': {'en': ["You're welcome! Enjoy {city}."], 'fr': ["Avec plaisir ! Profite bien de {city}."], 'es': ["¡De nada! Disfruta de {city}."]},
    'bye': {'en': ["Bye, and safe travels!"], 'fr': ["À bientôt, et bon voyage !"], 'es': ["¡Hasta pronto y buen viaje!"]},
    'compliment': {'en': ["Glad you like it!"], 'fr': ["Content que ça te plaise !"], 'es': ["¡Me alegro de que te guste!"]},
    'insult': {'en': ["Ouch. I may have misunderstood. Tell me what you want in a few words, for example \"a sunny week in March, 800 euros\"."],
               'fr': ["Aïe. J'ai sûrement mal compris. Dis-moi ce que tu veux en quelques mots, par exemple « une semaine au soleil en mars, 800 euros »."],
               'es': ["Ay. Seguramente he entendido mal. Dime lo que quieres en pocas palabras, por ejemplo «una semana de sol en marzo, 800 euros»."]},
    'fallback': {'en': ["I didn't get that. Give me a month, a wish or a city: \"sun in January\", \"history and coffee shops\", \"hotels in Rome\".",
                        "Sorry, I'm lost. Can you say it another way? For example \"cheaper\", \"a week in May\" or \"show me the hotels\"."],
                 'fr': ["Je n'ai pas compris. Donne-moi un mois, une envie ou une ville : « du soleil en janvier », « histoire et coffee shops », « hôtels à Rome ».",
                        "Désolé, je suis perdu. Tu peux le dire autrement ? Par exemple « moins cher », « une semaine en mai » ou « montre les hôtels »."],
                 'es': ["No lo he entendido. Dame un mes, un gusto o una ciudad: «sol en enero», «historia y cafeterías», «hoteles en Roma».",
                        "Perdona, me he perdido. ¿Puedes decirlo de otra forma? Por ejemplo «más barato», «una semana en mayo» o «enséñame los hoteles»."]},
    'only_languages': {'en': ["I recognize your language, but I only speak English, French and Spanish for now. Which one do you prefer?"]},
    'language_ok': {'en': ["Sure, let's continue in English."], 'fr': ["Pas de souci, on continue en français."], 'es': ["Claro, seguimos en español."]},
    'reset': {'en': ["Blank page. Where do we start: your dates or your wishes?"], 'fr': ["On repart de zéro. On commence par tes dates ou par tes envies ?"],
              'es': ["Empezamos de cero. ¿Primero tus fechas o tus gustos?"]},

    # ---- destinations ----
    'ideas': {'en': ["{when}{wish} I would go to **{a}** or **{b}**.", "{when}{wish} my two favorites are **{a}** and **{b}**."],
              'fr': ["{when}{wish} je pense à deux endroits : **{a}** ou **{b}**.", "{when}{wish} mes deux préférées sont **{a}** et **{b}**."],
              'es': ["{when}{wish} yo iría a **{a}** o **{b}**.", "{when}{wish} mis dos favoritos son **{a}** y **{b}**."]},
    'idea_one': {'en': ["{when}{wish} only one place fits: **{a}**."], 'fr': ["{when}{wish} un seul endroit colle vraiment : **{a}**."], 'es': ["{when}{wish} solo encaja un lugar: **{a}**."]},
    'with_wish': {'en': ["with {wish} in mind,"], 'fr': ["avec {wish} en tête,"], 'es': ["pensando en {wish},"]},
    'no_wish': {'en': [""], 'fr': [""], 'es': [""]},
    'seasons': {'en': ["It depends on when you go{wish}:"], 'fr': ["Ça dépend de quand tu pars{wish} :"], 'es': ["Depende de cuándo vayas{wish}:"]},
    'for_wish': {'en': [" for {wish}"], 'fr': [" pour {wish}"], 'es': [" para {wish}"]},
    'season_line': {'en': ["- **{season}**: rather {a} or {b}"], 'fr': ["- **{season}** : plutôt {a} ou {b}"], 'es': ["- **{season}**: mejor {a} o {b}"]},
    'season_one': {'en': ["- **{season}**: {a}"], 'fr': ["- **{season}** : {a}"], 'es': ["- **{season}**: {a}"]},
    'more_on_board': {'en': ["The others are on the right, click on the one you like."], 'fr': ["Les autres sont à droite, clique sur celle qui te plaît."], 'es': ["Los demás están a la derecha, haz clic en el que te guste."]},
    'no_result': {'en': ["Nothing fits all of that. I relaxed the last limits, here is the closest."], 'fr': ["Rien ne colle à tout ça. J'ai assoupli les dernières limites, voici le plus proche."],
                  'es': ["Nada encaja con todo eso. He relajado los últimos límites, esto es lo más parecido."]},
    'no_cheaper': {'en': ["I have nothing cheaper that still fits the rest of your wishes, these are the best prices."],
                   'fr': ["Je n'ai rien de moins cher qui respecte le reste de tes envies, ce sont les meilleurs prix."],
                   'es': ["No tengo nada más barato que respete el resto de tus deseos, estos son los mejores precios."]},
    'weak_beach': {'en': ["Honestly, {month} is too cool for swimming: {t}° in {city}."],
                   'fr': ["Honnêtement, en {month} il fait trop frais pour se baigner : {t}° à {city}."],
                   'es': ["Sinceramente, en {month} hace demasiado fresco para bañarse: {t}° en {city}."]},
    'weak_rain': {'en': ["Honestly, {month} is a rainy month in {city}: about {n} days of rain."],
                  'fr': ["Honnêtement, {month} est un mois pluvieux à {city} : environ {n} jours de pluie."],
                  'es': ["Sinceramente, {month} es un mes lluvioso en {city}: unos {n} días de lluvia."]},
    'weak_warm': {'en': ["Honestly, it will not be very warm in {month}: {t}° in {city}."],
                  'fr': ["Honnêtement, il ne fera pas très chaud en {month} : {t}° à {city}."],
                  'es': ["Sinceramente, no hará mucho calor en {month}: {t}° en {city}."]},
    'weak_snow': {'en': ["Honestly, there is little chance of snow in {city} in {month}."],
                  'fr': ["Honnêtement, il y a peu de chances d'avoir de la neige à {city} en {month}."],
                  'es': ["Sinceramente, hay pocas posibilidades de nieve en {city} en {month}."]},
    'better_idea': {'en': ["{city} fits better for that ({t}°)."], 'fr': ["{city} y correspond mieux ({t}°)."],
                    'es': ["{city} encaja mejor para eso ({t}°)."]},
    'better_month': {'en': ["There, {month} would be much better."], 'fr': ["Là-bas, {month} serait bien mieux."],
                     'es': ["Allí, {month} sería mucho mejor."]},
    'guide_in_english': {'fr': ["Sans internet, je n'ai pas l'histoire en français : voici le début du guide, en anglais."],
                         'es': ["Sin internet no tengo la historia en español: aquí tienes el principio de la guía, en inglés."]},
    'more_in_terminal': {'en': ["Other ideas: {x}. Say a name to see it."], 'fr': ["Autres idées : {x}. Dis un nom pour la voir."],
                         'es': ["Otras ideas: {x}. Di un nombre para verla."]},
    'group_ok': {'en': ["Got it, a group with different wishes ({who}). I look for places where nobody is left out."],
                 'fr': ["C'est noté, un groupe aux envies différentes ({who}). Je cherche des endroits où personne n'est oublié."],
                 'es': ["Entendido, un grupo con gustos distintos ({who}). Busco lugares donde nadie se quede fuera."]},
    'me_subject': {'en': ["you"], 'fr': ["toi"], 'es': ["tú"]},
    'me_after': {'en': ["you"], 'fr': ["toi"], 'es': ["ti"]},
    'r_member': {'en': ["{taste} {n}/5 for {who}"], 'fr': ["{taste} {n}/5 pour {who}"], 'es': ["{taste} {n}/5 para {who}"]},
    'nothing': {'en': ["I have nothing for this combination. Can you change the region or one of the wishes?"], 'fr': ["Je n'ai rien pour cette combinaison. Tu peux changer la région ou une des envies ?"],
                'es': ["No tengo nada para esta combinación. ¿Puedes cambiar la región o alguno de los gustos?"]},
    'r_weather': {'en': ["{t}° in {month}"], 'fr': ["{t}° en {month}"], 'es': ["{t}° en {month}"]},
    'r_snow': {'en': ["snow in {month}"], 'fr': ["neige en {month}"], 'es': ["nieve en {month}"]},
    'r_taste': {'en': ["strong for {x}"], 'fr': ["au top pour : {x}"], 'es': ["ideal para: {x}"]},
    'r_flight': {'en': ["about {h} h flight from {city}"], 'fr': ["environ {h} h de vol depuis {city}"], 'es': ["unas {h} h de vuelo desde {city}"]},
    'r_near': {'en': ["{km} km from {city}"], 'fr': ["à {km} km de {city}"], 'es': ["a {km} km de {city}"]},
    'r_cost': {'en': ["around {x} € in total"], 'fr': ["environ {x} € au total"], 'es': ["unos {x} € en total"]},
    'crit_cheaper': {'en': ["Cheaper, got it."], 'fr': ["Moins cher, c'est noté."], 'es': ["Más barato, entendido."]},
    'crit_warmer': {'en': ["More heat coming up."], 'fr': ["Plus de chaleur, ça marche."], 'es': ["Más calor, vamos allá."]},
    'crit_cooler': {'en': ["Something cooler then."], 'fr': ["Plus frais alors."], 'es': ["Algo más fresco entonces."]},
    'crit_closer': {'en': ["Closer to home."], 'fr': ["Plus près de chez toi."], 'es': ["Más cerca de casa."]},
    'crit_farther': {'en': ["Let's go further away."], 'fr': ["On part plus loin."], 'es': ["Nos vamos más lejos."]},
    'crit_quieter': {'en': ["Away from the crowds."], 'fr': ["Loin de la foule."], 'es': ["Lejos de las multitudes."]},
    'crit_livelier': {'en': ["More life, okay."], 'fr': ["Plus d'ambiance, d'accord."], 'es': ["Más ambiente, vale."]},
    'others': {'en': ["No problem, here are other ideas."], 'fr': ["Pas de souci, voici d'autres idées."], 'es': ["Sin problema, aquí tienes otras ideas."]},
    'refused': {'en': ["Okay, I forget {x}."], 'fr': ["D'accord, j'oublie {x}."], 'es': ["Vale, me olvido de {x}."]},
    'compare': {'en': ["**{a}** or **{b}**? {pick}"], 'fr': ["**{a}** ou **{b}** ? {pick}"], 'es': ["¿**{a}** o **{b}**? {pick}"]},
    'pick': {'en': ["For you I would take **{x}**: {why}."], 'fr': ["Pour toi je prendrais **{x}** : {why}."], 'es': ["Para ti elegiría **{x}**: {why}."]},

    # ---- questions ----
    'q_dates': {'en': ["When can you leave?", "Do you already have dates?"], 'fr': ["Tu peux partir quand ?", "Tu as déjà des dates ?"], 'es': ["¿Cuándo puedes salir?", "¿Ya tienes fechas?"]},
    'q_tastes': {'en': ["What do you enjoy on holiday: beach, history, food, nature, nightlife?"], 'fr': ["Tu aimes quoi en vacances : plage, histoire, cuisine, nature, sorties ?"],
                 'es': ["¿Qué te gusta en vacaciones: playa, historia, comida, naturaleza, fiesta?"]},
    'q_budget': {'en': ["Do you have a total budget in mind?"], 'fr': ["Tu as un budget total en tête ?"], 'es': ["¿Tienes un presupuesto total en mente?"]},
    'q_people': {'en': ["How many of you are going?"], 'fr': ["Vous partez à combien ?"], 'es': ["¿Cuántos sois?"]},

    # ---- one destination ----
    'chosen': {'en': ["**{city}**, good choice! {dates}, {weather}.", "**{city}** it is! {dates}, {weather}."], 'fr': ["**{city}**, bon choix ! {dates}, {weather}.", "Va pour **{city}** ! {dates}, {weather}."],
               'es': ["¡**{city}**, buena elección! {dates}, {weather}.", "¡Pues **{city}**! {dates}, {weather}."]},
    'chosen_cost': {'en': ["Count about **{total} €** for {people} with flights and hotel (my estimate)."], 'fr': ["Compte environ **{total} €** pour {people} avec vols et hôtel (mon estimation)."],
                    'es': ["Calcula unos **{total} €** para {people} con vuelos y hotel (mi estimación)."]},
    'over': {'en': ["That is above your budget of {x} €, so I lowered the price filter of the hotels."], 'fr': ["C'est au-dessus de ton budget de {x} €, alors j'ai baissé le filtre de prix des hôtels."],
             'es': ["Supera tu presupuesto de {x} €, así que he bajado el filtro de precio de los hoteles."]},
    'example_dates': {'en': ["You only gave me the month, so I took {dates} as an example. You can change the dates on the right."], 'fr': ["Tu m'as donné seulement le mois, alors j'ai pris {dates} comme exemple. Tu peux changer les dates à droite."],
                      'es': ["Solo me diste el mes, así que tomé {dates} como ejemplo. Puedes cambiar las fechas a la derecha."]},
    'no_dates': {'en': ["You have no dates yet, so I took the best month there as an example: {dates}. Tell me yours when you know."], 'fr': ["Tu n'as pas encore de dates, alors j'ai pris le meilleur mois sur place comme exemple : {dates}. Dis-moi les tiennes quand tu sais."],
                 'es': ["Aún no tienes fechas, así que tomé el mejor mes allí como ejemplo: {dates}. Dime las tuyas cuando las sepas."]},
    'next_steps': {'en': ["The hotel links already have your dates and filters. Next: flights, things to do, or the day by day plan?"], 'fr': ["Les liens des hôtels ont déjà tes dates et tes filtres. On regarde ensuite les vols, les activités ou le programme jour par jour ?"],
                   'es': ["Los enlaces de hoteles ya tienen tus fechas y filtros. ¿Seguimos con los vuelos, las actividades o el plan día a día?"]},
    'w_real': {'en': ["the forecast says up to {t}°"], 'fr': ["la météo annonce jusqu'à {t}°"], 'es': ["el pronóstico anuncia hasta {t}°"]},
    'w_usual': {'en': ["usually {t}° in the afternoon and {r} days of rain in the month"], 'fr': ["en général {t}° l'après-midi et {r} jours de pluie dans le mois"], 'es': ["normalmente {t}° por la tarde y {r} días de lluvia al mes"]},
    'bad_season': {'en': ["Honestly it is not the best period there: {month} would be better."], 'fr': ["Honnêtement ce n'est pas la meilleure période là-bas : {month} serait mieux."], 'es': ["Sinceramente no es la mejor época allí: {month} sería mejor."]},
    'hotels': {'en': ["Here are the hotel searches for **{city}**, {dates}, {people}{price}, good ratings only. One click and the filters are already set."], 'fr': ["Voici les recherches d'hôtels pour **{city}**, {dates}, {people}{price}, bien notés seulement. Un clic et les filtres sont déjà mis."],
               'es': ["Aquí tienes las búsquedas de hoteles en **{city}**, {dates}, {people}{price}, solo bien valorados. Un clic y los filtros ya están puestos."]},
    'max_price': {'en': [", up to {x} € per night"], 'fr': [", jusqu'à {x} € la nuit"], 'es': [", hasta {x} € por noche"]},
    'hotel_names': {'en': ["I also added some addresses from the Wikivoyage guide, like {x}."], 'fr': ["J'ai aussi ajouté des adresses du guide Wikivoyage, comme {x}."], 'es': ["También añadí direcciones de la guía Wikivoyage, como {x}."]},
    'flights': {'en': ["From {origin} it takes about {h} hours. I'd expect around {x} € per person for a return ticket, but check the real prices, the searches are ready."], 'fr': ["Depuis {origin} il faut environ {h} heures. Je dirais autour de {x} € par personne aller-retour, mais vérifie les vrais prix, les recherches sont prêtes."],
                'es': ["Desde {origin} son unas {h} horas. Calculo unos {x} € por persona ida y vuelta, pero mira los precios reales, las búsquedas están listas."]},
    'no_flight': {'en': ["{city} is only {km} km from {origin}, a train or a car is probably better than a plane."], 'fr': ["{city} est à seulement {km} km de {origin}, le train ou la voiture sera sûrement mieux que l'avion."], 'es': ["{city} está a solo {km} km de {origin}, mejor el tren o el coche que el avión."]},
    'origin_guess': {'en': ["I assumed you leave from Paris, tell me if it's another city."], 'fr': ["J'ai supposé que tu pars de Paris, dis-moi si c'est une autre ville."], 'es': ["He supuesto que sales de París, dime si es otra ciudad."]},
    'spots': {'en': ["For {wish} in **{city}**, start with {x}."], 'fr': ["**{city}** côté {wish} : commence par {x}."], 'es': ["Para {wish} en **{city}**, empieza por {x}."]},
    'spots_all': {'en': ["In **{city}** I would not miss {x}."], 'fr': ["**{city}** : je ne raterais pas {x}."], 'es': ["En **{city}** no me perdería {x}."]},
    'spots_end': {'en': ["They are all on the map. Do you want me to turn this into a day by day plan?"], 'fr': ["Tout est sur la carte. Tu veux que j'en fasse un programme jour par jour ?"], 'es': ["Todo está en el mapa. ¿Quieres que lo convierta en un plan día a día?"]},
    'no_spots': {'en': ["I have no {wish} address there in my guide, but look at the other places on the right."], 'fr': ["Je n'ai pas d'adresse {wish} là-bas dans mon guide, mais regarde les autres lieux à droite."], 'es': ["No tengo direcciones de {wish} allí en mi guía, pero mira los otros lugares a la derecha."]},
    'plan': {'en': ["Here is your plan for {n} days in **{city}**. Day 1 starts with {x}. The places of a same day are close to each other."], 'fr': ["**{city}** en {n} jours, voilà ton programme. Le jour 1 commence par {x}. Les lieux d'une même journée sont proches."],
             'es': ["Aquí está tu plan de {n} días en **{city}**. El día 1 empieza con {x}. Los lugares de un mismo día están cerca."]},
    'plan_rain': {'en': ["Rain is expected on {x}, so I put more indoor visits there."], 'fr': ["De la pluie est prévue {x}, alors j'y ai mis plus de visites en intérieur."], 'es': ["Se espera lluvia el {x}, así que puse más visitas de interior."]},
    'weather': {'en': ["In {month}, **{city}** has {a}° in the afternoon, {b}° at night, about {r} days of rain and {s} hours of sun per day."], 'fr': ["**{city}** en {month} : {a}° l'après-midi, {b}° la nuit, environ {r} jours de pluie et {s} heures de soleil par jour."],
                'es': ["En {month}, **{city}** tiene {a}° por la tarde, {b}° por la noche, unos {r} días de lluvia y {s} horas de sol al día."]},
    'weather_real': {'en': ["The real forecast for your dates: between {a}° and {b}°, {r} rainy days."], 'fr': ["La vraie prévision pour tes dates : entre {a}° et {b}°, {r} jours de pluie."], 'es': ["El pronóstico real para tus fechas: entre {a}° y {b}°, {r} días de lluvia."]},
    'weather_far': {'en': ["Your trip is too far away for a real forecast, it arrives 16 days before."], 'fr': ["Ton voyage est trop loin pour une vraie prévision, elle arrive 16 jours avant."], 'es': ["Tu viaje está demasiado lejos para un pronóstico real, llega 16 días antes."]},
    'budget': {'en': ["For {people} and {n} nights in **{city}** I estimate **{total} €**: flights {f} €, hotel {h} €, food and visits {l} €. It's an average, the real prices are behind the links."], 'fr': ["**{city}** pour {people} et {n} nuits : j'estime **{total} €**, soit vols {f} €, hôtel {h} €, repas et visites {l} €. C'est une moyenne, les vrais prix sont derrière les liens."],
               'es': ["Para {people} y {n} noches en **{city}** calculo **{total} €**: vuelos {f} €, hotel {h} €, comida y visitas {l} €. Es una media, los precios reales están en los enlaces."]},
    'practical': {'en': ["In {country} people speak {speak} and pay in {money}. For visas and safety, check the official page of your government before booking, it changes often."], 'fr': ["{country} : on y parle {speak} et on paie en {money}. Pour le visa et la sécurité, regarde la page officielle de ton gouvernement avant de réserver, ça change souvent."],
                  'es': ["{country}: se habla {speak} y se paga en {money}. Para visados y seguridad, mira la página oficial de tu gobierno antes de reservar, cambia a menudo."]},
    'about_more': {'en': ["[Read more on Wikipedia]({url})"], 'fr': ["[Lire la suite sur Wikipédia]({url})"], 'es': ["[Leer más en Wikipedia]({url})"]},
    'choose_first': {'en': ["First we need a place. {ideas}"], 'fr': ["Il nous faut d'abord un endroit. {ideas}"], 'es': ["Primero necesitamos un lugar. {ideas}"]},
    'why': {'en': ["I chose **{city}** because: {why}."], 'fr': ["J'ai choisi **{city}** parce que : {why}."], 'es': ["Elegí **{city}** porque: {why}."]},
    'updated': {'en': ["Done, I updated your trip to **{city}**: {x}."], 'fr': ["C'est fait, j'ai mis à jour ton voyage (**{city}**) : {x}."], 'es': ["Listo, he actualizado tu viaje a **{city}**: {x}."]},
    'noted': {'en': ["Noted: {x}."], 'fr': ["C'est noté : {x}."], 'es': ["Anotado: {x}."]},
    'recap': {'en': ["So far: {x}."], 'fr': ["Pour l'instant : {x}."], 'es': ["Hasta ahora: {x}."]},
    'recap_empty': {'en': ["I know nothing about your trip yet."], 'fr': ["Je ne sais encore rien de ton voyage."], 'es': ["Todavía no sé nada de tu viaje."]},
    'city_unknown': {'en': ["I don't know **{x}** well enough to guide you. I can do this: {ideas}"], 'fr': ["Je ne connais pas assez **{x}** pour te guider. Je peux te proposer ceci : {ideas}"], 'es': ["No conozco **{x}** lo suficiente para guiarte. Puedo proponerte esto: {ideas}"]},
    'city_added': {'en': ["**{x}** was not in my list, so I just read its travel guide."], 'fr': ["**{x}** n'était pas dans ma liste, alors je viens de lire son guide de voyage."], 'es': ["**{x}** no estaba en mi lista, así que acabo de leer su guía de viaje."]},
    'you_live': {'en': ["But you leave from there! Tell me where you want to go."], 'fr': ["Mais tu pars de là-bas ! Dis-moi où tu veux aller."], 'es': ["¡Pero si sales de allí! Dime adónde quieres ir."]},
    'ok_no': {'en': ["Okay. Tell me what you'd like to change."], 'fr': ["D'accord. Dis-moi ce que tu veux changer."], 'es': ["Vale. Dime qué quieres cambiar."]},

    # ---- small words ----
    'people_1': {'en': ['1 person'], 'fr': ['1 personne'], 'es': ['1 persona']},
    'people_n': {'en': ['{n} people'], 'fr': ['{n} personnes'], 'es': ['{n} personas']},
    'kids': {'en': ['{a} adults and {c} children'], 'fr': ['{a} adultes et {c} enfants'], 'es': ['{a} adultos y {c} niños']},
    'and': {'en': ['and'], 'fr': ['et'], 'es': ['y']},
    'in_month': {'en': ['In {m}'], 'fr': ['En {m}'], 'es': ['En {m}']},
    'nights': {'en': ['{n} nights'], 'fr': ['{n} nuits'], 'es': ['{n} noches']},
    'from_city': {'en': ['from {x}'], 'fr': ['au départ de {x}'], 'es': ['desde {x}']},
    'max_flight': {'en': ['{h} h flight at most'], 'fr': ['{h} h de vol maximum'], 'es': ['{h} h de vuelo como máximo']},
    'no_x': {'en': ['no {x}'], 'fr': ['sans {x}'], 'es': ['sin {x}']},
    'c_warm': {'en': ['sun and warmth'], 'fr': ['soleil et chaleur'], 'es': ['sol y calor']},
    'c_cool': {'en': ['cool weather'], 'fr': ['du frais'], 'es': ['fresco']},
    'c_noheat': {'en': ['not too hot'], 'fr': ['pas trop chaud'], 'es': ['sin mucho calor']},
    'l_1': {'en': ['low budget'], 'fr': ['petit budget'], 'es': ['bajo presupuesto']},
    'l_3': {'en': ['luxury'], 'fr': ['luxe'], 'es': ['lujo']},
    'u_total': {'en': ['{x} € in total'], 'fr': ['{x} € au total'], 'es': ['{x} € en total']},
    'u_person': {'en': ['{x} € per person'], 'fr': ['{x} € par personne'], 'es': ['{x} € por persona']},
    'u_night': {'en': ['{x} € per night'], 'fr': ['{x} € la nuit'], 'es': ['{x} € por noche']},
    'u_day': {'en': ['{x} € per day'], 'fr': ['{x} € par jour'], 'es': ['{x} € al día']},

    # ---- website ----
    'title': {'en': ["Where does the season take you?"], 'fr': ["Où t'emmène la saison ?"], 'es': ["¿Adónde te lleva la temporada?"]},
    'subtitle': {'en': ["Say your dates or your wishes. You get the right places for that time of year, then hotels, flights and a plan for each day."],
                 'fr': ["Dis tes dates ou tes envies. Tu as les bons endroits pour cette période, puis les hôtels, les vols et un programme pour chaque jour."],
                 'es': ["Di tus fechas o tus gustos. Recibes los lugares ideales para esa época, y luego hoteles, vuelos y un plan para cada día."]},
    'placeholder': {'en': ["A week of sun in February for two, 1200 euros..."], 'fr': ["Une semaine au soleil en février à deux, 1200 euros..."], 'es': ["Una semana de sol en febrero para dos, 1200 euros..."]},
    'placeholder_chat': {'en': ["Write to your travel agent"], 'fr': ["Écris à ton agent de voyage"], 'es': ["Escribe a tu agente de viajes"]},
    'good_in': {'en': ["Good to go in {m}"], 'fr': ["Où partir en {m}"], 'es': ["Adónde ir en {m}"]},
    'board_ideas': {'en': ["Places for you"], 'fr': ["Des endroits pour toi"], 'es': ["Lugares para ti"]},
    'board_seasons': {'en': ["The right place for each season"], 'fr': ["Le bon endroit pour chaque saison"], 'es': ["El lugar ideal para cada temporada"]},
    'choose': {'en': ["Choose"], 'fr': ["Choisir"], 'es': ["Elegir"]},
    'back': {'en': ["Other places"], 'fr': ["Autres endroits"], 'es': ["Otros lugares"]},
    'new': {'en': ["New trip"], 'fr': ["Nouveau voyage"], 'es': ["Nuevo viaje"]},
    'tab_hotels': {'en': ["Hotels"], 'fr': ["Hôtels"], 'es': ["Hoteles"]},
    'tab_flights': {'en': ["Flights"], 'fr': ["Vols"], 'es': ["Vuelos"]},
    'tab_activities': {'en': ["Things to do"], 'fr': ["À faire"], 'es': ["Qué hacer"]},
    'tab_itinerary': {'en': ["Day by day"], 'fr': ["Jour par jour"], 'es': ["Día a día"]},
    'tab_weather': {'en': ["Weather"], 'fr': ["Météo"], 'es': ["Clima"]},
    'arrive': {'en': ["Dates"], 'fr': ["Dates"], 'es': ["Fechas"]},
    'adults': {'en': ["Adults"], 'fr': ["Adultes"], 'es': ["Adultos"]},
    'children': {'en': ["Children"], 'fr': ["Enfants"], 'es': ["Niños"]},
    'leave_from': {'en': ["From"], 'fr': ["Départ"], 'es': ["Salida"]},
    'search_on': {'en': ["Search on {x}"], 'fr': ["Chercher sur {x}"], 'es': ["Buscar en {x}"]},
    'filters_ready': {'en': ["Filters already set"], 'fr': ["Filtres déjà mis"], 'es': ["Filtros ya puestos"]},
    'good_rating': {'en': ["rated 8 or more"], 'fr': ["noté 8 ou plus"], 'es': ["nota de 8 o más"]},
    'best_hotels': {'en': ["4 and 5 stars"], 'fr': ["4 et 5 étoiles"], 'es': ["4 y 5 estrellas"]},
    'guide_hotels': {'en': ["Addresses from the guide"], 'fr': ["Adresses du guide"], 'es': ["Direcciones de la guía"]},
    'level_1': {'en': ["Budget"], 'fr': ["Petit prix"], 'es': ["Económico"]},
    'level_2': {'en': ["Mid-range"], 'fr': ["Milieu de gamme"], 'es': ["Precio medio"]},
    'level_3': {'en': ["Splurge"], 'fr': ["Haut de gamme"], 'es': ["De lujo"]},
    'website': {'en': ["Website"], 'fr': ["Site web"], 'es': ["Sitio web"]},
    'map': {'en': ["Map"], 'fr': ["Carte"], 'es': ["Mapa"]},
    'all': {'en': ["For you"], 'fr': ["Pour toi"], 'es': ["Para ti"]},
    'day': {'en': ["Day {n}"], 'fr': ["Jour {n}"], 'es': ["Día {n}"]},
    'route': {'en': ["Open the route in Google Maps"], 'fr': ["Ouvrir le trajet dans Google Maps"], 'es': ["Abrir la ruta en Google Maps"]},
    'usual': {'en': ["usual weather"], 'fr': ["temps habituel"], 'es': ["tiempo habitual"]},
    'forecast': {'en': ["forecast"], 'fr': ["prévision"], 'es': ["pronóstico"]},
    'year': {'en': ["Afternoon temperature, month by month"], 'fr': ["Température de l'après-midi, mois par mois"], 'es': ["Temperatura de la tarde, mes a mes"]},
    'estimate': {'en': ["Estimate for {p}"], 'fr': ["Estimation pour {p}"], 'es': ["Estimación para {p}"]},
    'e_flight': {'en': ["Flights"], 'fr': ["Vols"], 'es': ["Vuelos"]},
    'e_hotel': {'en': ["Hotel"], 'fr': ["Hôtel"], 'es': ["Hotel"]},
    'e_life': {'en': ["On site"], 'fr': ["Sur place"], 'es': ["En destino"]},
    'e_total': {'en': ["Total"], 'fr': ["Total"], 'es': ["Total"]},
    'per_day': {'en': ["{x} € per day"], 'fr': ["{x} € par jour"], 'es': ["{x} € al día"]},
    'credits': {'en': ["Places: Wikivoyage (CC BY-SA), Wikidata, OpenStreetMap. Weather: Open-Meteo. Photos: Wikimedia Commons. Prices are estimates."], 'fr': ["Lieux : Wikivoyage (CC BY-SA), Wikidata, OpenStreetMap. Météo : Open-Meteo. Photos : Wikimedia Commons. Les prix sont des estimations."],
                'es': ["Lugares: Wikivoyage (CC BY-SA), Wikidata, OpenStreetMap. Clima: Open-Meteo. Fotos: Wikimedia Commons. Los precios son estimaciones."]},
    'understood': {'en': ["Show what the bot understood"], 'fr': ["Montrer ce que le bot a compris"], 'es': ["Mostrar lo que entendió el bot"]},

    # ---- buttons under the chat: they send the same sentence to the bot ----
    'b_hotels': {'en': ["Show me the hotels"], 'fr': ["Montre-moi les hôtels"], 'es': ["Enséñame los hoteles"]},
    'b_flights': {'en': ["And the flights?"], 'fr': ["Et les vols ?"], 'es': ["¿Y los vuelos?"]},
    'b_activities': {'en': ["What can we do there?"], 'fr': ["Qu'est-ce qu'on peut faire là-bas ?"], 'es': ["¿Qué podemos hacer allí?"]},
    'b_coffee': {'en': ["The best coffee shops"], 'fr': ["Les meilleurs coffee shops"], 'es': ["Las mejores cafeterías"]},
    'b_itinerary': {'en': ["Plan my days"], 'fr': ["Planifie mes journées"], 'es': ["Planifica mis días"]},
    'b_about': {'en': ["Tell me about this city"], 'fr': ["Parle-moi de cette ville"], 'es': ["Háblame de esta ciudad"]},
    'b_cheaper': {'en': ["Cheaper"], 'fr': ["Moins cher"], 'es': ["Más barato"]},
    'b_warmer': {'en': ["Warmer"], 'fr': ["Plus chaud"], 'es': ["Más calor"]},
    'b_closer': {'en': ["Closer"], 'fr': ["Plus près"], 'es': ["Más cerca"]},
    'b_other': {'en': ["Something else"], 'fr': ["Autre chose"], 'es': ["Otra cosa"]},
    'b_winter': {'en': ["In winter"], 'fr': ["En hiver"], 'es': ["En invierno"]},
    'b_summer': {'en': ["In summer"], 'fr': ["En été"], 'es': ["En verano"]},
    'ex_1': {'en': ["A sunny week in February for two"], 'fr': ["Une semaine au soleil en février à deux"], 'es': ["Una semana de sol en febrero para dos"]},
    'ex_2': {'en': ["History and coffee shops, small budget"], 'fr': ["Histoire et coffee shops, petit budget"], 'es': ["Historia y cafeterías, poco dinero"]},
    'ex_3': {'en': ["Snow with the kids at Christmas"], 'fr': ["La neige avec les enfants à Noël"], 'es': ["Nieve con los niños en Navidad"]},
    'ex_4': {'en': ["Beach and nightlife this summer"], 'fr': ["Plage et soirées cet été"], 'es': ["Playa y fiesta este verano"]},
}


def say(key, lang, **values):
    options = T[key].get(lang) or T[key]['en']
    return random.choice(options).format(**values) if values else random.choice(options)


def join(words, lang):
    words = [str(w) for w in words]
    if len(words) < 2:
        return ''.join(words)
    return ', '.join(words[:-1]) + f" {T['and'][lang][0]} " + words[-1]


def short_date(d, lang, year=False):
    m = MONTH_NAMES[lang][d.month - 1]
    text = {'en': f'{d.day} {m}', 'fr': f'{"1er" if d.day == 1 else d.day} {m}', 'es': f'{d.day} de {m}'}[lang]
    return text + (f' {d.year}' if year else '')


def date_range(a, b, lang):
    if a.month == b.month:
        first = '1er' if a.day == 1 and lang == 'fr' else str(a.day)
    else:
        first = short_date(a, lang)
    return {'en': '{} to {}', 'fr': 'du {} au {}', 'es': 'del {} al {}'}[lang].format(first, short_date(b, lang))
