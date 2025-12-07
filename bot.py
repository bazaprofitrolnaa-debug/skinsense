import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup
import logging
import sys
import json
import os
from datetime import datetime

# ================== ВСТАВЬ СВОЙ ТОКЕН СЮДА ==================
TOKEN = "8504505900:AAF5OZS9a7fzYEOz23OEoHgU8dGA6O07NIY"
# =============================================================

if TOKEN == "" or TOKEN == "ВСТАВЬ_СВОЙ_ТОКЕН_СЮДА":
    print("❌ Ошибка: токен не указан!")
    sys.exit(1)

bot = telebot.TeleBot(TOKEN, parse_mode="Markdown")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SkinSense")


# === ПАПКА ДАННЫХ ===

def ensure_userdata():
    if not os.path.exists("userdata"):
        os.makedirs("userdata")

def get_user_file(uid):
    ensure_userdata()
    return f"userdata/{uid}.json"

def load_user(uid):
    path = get_user_file(uid)
    if not os.path.isfile(path):
        return {"history": [], "premium": False}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_user(uid, data):
    ensure_userdata()
    path = get_user_file(uid)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


# === ЗОНЫ ===

ZONES = ["tzone", "cheeks", "chin"]

ZONE_NAMES = {
    "tzone": "T-зона",
    "cheeks": "S-зона",
    "chin": "O-зона"
}

COLOR_NAMES = {
    "red": "🔴 Красный",
    "yellow": "🟡 Жёлтый",
    "green": "🟢 Зелёный"
}


# === РЕКОМЕНДАЦИИ ===

CARE_RECOMMENDATIONS = {
    "tzone": {
        "green": {"desc": "T-зона в норме.", "advice": ["Лёгкий увлажняющий крем", "Мягкое очищение", "Энзимный пилинг 1 раз в неделю"]},
        "yellow": {"desc": "Умеренная жирность.", "advice": ["Матирующий флюид", "Ниацинамид 4–10%", "Глиняная маска"]},
        "red": {"desc": "Сильная жирность.", "advice": ["Гель с BHA", "Матирующие кремы", "Пилинг с салициловой кислотой"]}
    },
    "cheeks": {
        "green": {"desc": "S-зона в норме.", "advice": ["Крем с керамидами", "SPF", "Термальная вода"]},
        "yellow": {"desc": "Сухость/чувствительность.", "advice": ["Пантенол", "Центелла", "Без спирта"]},
        "red": {"desc": "Воспаления/жирность.", "advice": ["Азелаиновая кислота", "Пенка с кислородом", "Ниацинамид"]}
    },
    "chin": {
        "green": {"desc": "O-зона в норме.", "advice": ["Гель-крем", "Глиняная маска", "Мягкий уход"]},
        "yellow": {"desc": "Комбинированная зона.", "advice": ["Азелаиновая кислота", "Умывание с цинком", "Точечные маски"]},
        "red": {"desc": "Гормональные высыпания.", "advice": ["БПО 2.5%", "AHA/BHA", "Избегать тяжёлых кремов"]}
    }
}


# === АЛГОРИТМ ТИПА КОЖИ ===

def define_global_skin_type(zones):
    greens = sum(1 for c in zones.values() if c == "green")
    yellows = sum(1 for c in zones.values() if c == "yellow")
    reds = sum(1 for c in zones.values() if c == "red")

    if reds >= 2:
        return "Жирная / проблемная"
    if greens >= 2:
        return "Нормальная / сбалансированная"
    if yellows >= 2:
        return "Комбинированная"
    return "Смешанный тип"


# === СРАВНЕНИЕ ===

def compare_results(prev, current):
    changes = {}
    for zone in ZONES:
        b = prev["zones"][zone]
        n = current["zones"][zone]
        if b == n:
            diff = "➖ Без изменений"
        elif b == "red" and n == "green":
            diff = "🚀 Сильное улучшение"
        elif b == "green" and n == "red":
            diff = "❗ Сильное ухудшение"
        elif b == "yellow" and n == "green":
            diff = "📈 Улучшение"
        elif b == "green" and n == "yellow":
            diff = "⚠️ Ухудшение"
        else:
            diff = "Изменения"
        changes[zone] = {"before": b, "now": n, "diff": diff}
    return changes


# === ОПЕРАТИВНОЕ СОСТОЯНИЕ ===
user_state = {}


# === КЛАВИАТУРА ===

def main_keyboard(premium=False):
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("✨ Начать диагностику", "🔁 Повторить диагностику")
    kb.row("📈 Личный трекер", "💎 Премиум")
    kb.row("🔄 Перезапуск", "ℹ️ Помощь")
    return kb


# === СТАРТ ===

@bot.message_handler(commands=['start'])
def start(message):
    uid = message.from_user.id
    user = load_user(uid)
    bot.send_message(
        message.chat.id,
        "🌿 Добро пожаловать в *SkinSense*!",
        reply_markup=main_keyboard(user["premium"])
    )


# === ПОМОЩЬ ===

@bot.message_handler(func=lambda m: m.text == "ℹ️ Помощь")
def help_msg(message):
    bot.send_message(
        message.chat.id,
        "📘 Бот анализирует кожу и отслеживает динамику.\n"
        "Премиум открывает доступ к личному трекеру состояния."
    )


# === ПРЕМИУМ (БЕЗ ОПЛАТЫ) ===

@bot.message_handler(func=lambda m: m.text == "💎 Премиум")
def premium(message):
    uid = message.from_user.id
    user = load_user(uid)

    user["premium"] = True
    save_user(uid, user)

    bot.send_message(
        message.chat.id,
        "💎 *Премиум активирован!*\nТеперь доступен:\n📈 *Личный трекер состояния кожи*.",
        reply_markup=main_keyboard(True)
    )


# === ТРЕКЕР СОСТОЯНИЯ КОЖИ ===

@bot.message_handler(func=lambda m: m.text == "📈 Личный трекер")
def tracker(message):
    uid = message.from_user.id
    user = load_user(uid)

    if not user["premium"]:
        bot.send_message(message.chat.id, "⛔ Трекер доступен только в *Премиум*.")
        return

    history = user["history"]
    if not history:
        bot.send_message(message.chat.id, "📭 История пуста. Пройди первую диагностику.")
        return

    text = "📈 *Личный трекер состояния кожи*\n\n"

    for entry in history:
        text += f"📅 {entry['date']}\n"
        text += f"Тип: {entry['global_type']}\n"
        for z, c in entry["zones"].items():
            text += f"- {ZONE_NAMES[z]}: {COLOR_NAMES[c]}\n"
        text += "\n"

    bot.send_message(message.chat.id, text)


# === ПЕРЕЗАПУСК ===

@bot.message_handler(func=lambda m: m.text == "🔄 Перезапуск")
def restart(message):
    user_state.pop(message.from_user.id, None)
    bot.send_message(message.chat.id, "♻ Диагностика сброшена.")


# === НАЧАТЬ ДИАГНОСТИКУ ===

@bot.message_handler(func=lambda m: m.text in ["✨ Начать диагностику", "🔁 Повторить диагностику"])
def start_diag(message):
    uid = message.from_user.id
    user_state[uid] = {"zones": {}, "idx": 0}
    ask_next_zone(message.chat.id, uid)


# === ВОПРОС О ЗОНЕ ===

def ask_next_zone(chat_id, uid):
    idx = user_state[uid]["idx"]
    if idx >= len(ZONES):
        return send_report(chat_id, uid)

    zone = ZONES[idx]

    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton("🔴", callback_data=f"set_red_{zone}"),
        InlineKeyboardButton("🟡", callback_data=f"set_yellow_{zone}"),
        InlineKeyboardButton("🟢", callback_data=f"set_green_{zone}")
    )

    bot.send_message(chat_id, f"📍 *{ZONE_NAMES[zone]}*\nВыбери состояние:", reply_markup=kb)


# === CALL — ВЫБОР ЦВЕТА ===

@bot.callback_query_handler(func=lambda c: c.data.startswith("set_"))
def choose_color(call):
    _, color, zone = call.data.split("_")
    uid = call.from_user.id

    user_state[uid]["zones"][zone] = color
    user_state[uid]["idx"] += 1

    bot.answer_callback_query(call.id)
    bot.delete_message(call.message.chat.id, call.message.message_id)

    ask_next_zone(call.message.chat.id, uid)


# === ФИНАЛЬНЫЙ ОТЧЁТ ===

def send_report(chat_id, uid):
    zones = user_state[uid]["zones"]
    global_type = define_global_skin_type(zones)

    current = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "zones": zones,
        "global_type": global_type
    }

    user = load_user(uid)
    history = user["history"]

    text = f"💎 *SkinSense — результаты диагностики*\n\n"
    text += f"🧬 Тип кожи: **{global_type}**\n"

    if history:
        text += "\n📊 *Динамика:*"
        diffs = compare_results(history[-1], current)
        for z, info in diffs.items():
            text += (
                f"\n\n*{ZONE_NAMES[z]}*:"
                f"\n{COLOR_NAMES[info['before']]} → {COLOR_NAMES[info['now']]}"
                f"\n{info['diff']}"
            )
    else:
        text += "\n🆕 Это первое измерение."

    text += "\n\n━━━━━━━━━━━━━━━━━━\n📌 *Рекомендации:*"

    for z, c in zones.items():
        block = CARE_RECOMMENDATIONS[z][c]
        text += f"\n\n📍 *{ZONE_NAMES[z]}* — {COLOR_NAMES[c]}"
        text += f"\n_{block['desc']}_"
        for item in block["advice"]:
            text += f"\n• {item}"

    user["history"].append(current)
    save_user(uid, user)

    bot.send_message(chat_id, text, reply_markup=main_keyboard(user["premium"]))

    user_state.pop(uid, None)


# === ЗАПУСК ===

if __name__ == "__main__":
    print("🟢 SkinSense запущен!")
    bot.infinity_polling()


