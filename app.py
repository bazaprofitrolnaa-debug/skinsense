# app.py — Flask сервер для Telegram webhook
from flask import Flask, request
import telebot
from bot import bot, TOKEN  # импортируешь бота из bot.py

app = Flask(__name__)

@app.route(f"/{TOKEN}", methods=["POST"])
def webhook():
    json_data = request.data.decode("utf-8")
    update = telebot.types.Update.de_json(json_data)
    bot.process_new_updates([update])
    return "OK", 200

@app.route("/")
def index():
    return "SkinSense bot is running!", 200

if __name__ == "__main__":
    bot.remove_webhook()
    bot.set_webhook("https://YOUR_USERNAME.pythonanywhere.com/" + TOKEN)
    app.run(host="0.0.0.0", port=8000)



