# Talk to the bot in the terminal, without the website:  python chat_cli.py
import re
import warnings

from escale.dialogue import TravelBot

warnings.filterwarnings('ignore', category=FutureWarning)    # library notices, not for the user


def plain(text):
    # the answers are written for the website (markdown): no ** in the terminal
    return re.sub(r'\*\*(.+?)\*\*', r'\1', text).strip()


bot = TravelBot(screen=False)
print('Bot:', plain(bot.say('hello')))
while True:
    try:
        text = input('You: ')
    except (EOFError, KeyboardInterrupt):
        break
    print('Bot:', plain(bot.answer(text)))
    if bot.last and bot.last.intent == 'goodbye' and bot.last.confidence > 0.5:
        break
