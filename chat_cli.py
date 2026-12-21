# Talk to the bot in the terminal, without the website:  python chat_cli.py
from escale.dialogue import TravelBot

bot = TravelBot()
print('Bot:', bot.say('hello'))
while True:
    try:
        text = input('You: ')
    except (EOFError, KeyboardInterrupt):
        break
    print('Bot:', bot.answer(text))
    if bot.last and bot.last.intent == 'goodbye' and bot.last.confidence > 0.5:
        break
