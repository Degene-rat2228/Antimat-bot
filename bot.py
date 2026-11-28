import os
import re
import time
import telebot

# Токен берётся из переменных окружения Render
TOKEN = os.environ.get("9006848946:AAFf4Vh9mnyq1h81caN_l91hFiGo9-OP5Qk")

if not TOKEN:
    raise ValueError("Токен не найден! Добавь переменную TELEGRAM_TOKEN в настройках Render.")

OWNER_ID = 6678832408  # твой ID — полный доступ

bot = telebot.TeleBot(TOKEN)

# Список запрещённых слов (впиши свои)
BAD_WORDS = ["гондон", "ебанный в рот", "ебливая", "ебливый", "пидорас", "пидор", "уебище", "блять"]

def build_pattern(word):
    pattern = ""
    for ch in word:
        if ch.isalpha():
            pattern += f"[{ch.lower()}{ch.upper()}@*1!0оа]"
        else:
            pattern += re.escape(ch)
    return re.compile(pattern)

BAD_PATTERNS = [build_pattern(w) for w in BAD_WORDS]

# Хранилище: {user_id: {"warnings": N, "nick": "..."}}
users = {}

def is_admin(chat_id, user_id):
    try:
        member = bot.get_chat_member(chat_id, user_id)
        return member.status in ("administrator", "creator")
    except Exception:
        return False

def add_warning(chat_id, user_id, name):
    data = users.setdefault(user_id, {"warnings": 0, "nick": name})
    data["warnings"] += 1
    if data["warnings"] >= 3:
        bot.restrict_chat_member(chat_id, user_id, can_send_messages=False,
                                 until_date=int(time.time()) + 600)
        bot.send_message(chat_id, f"{name}, 3 предупреждения — мут на 10 минут 🔇")
        data["warnings"] = 0
    else:
        bot.send_message(chat_id, f"⚠️ {name}, предупреждение {data['warnings']}/3 за мат!")

# ---------- АВТОМАТИЧЕСКАЯ ПРОВЕРКА НА МАТ ----------

@bot.message_handler(content_types=["text"])
def check_message(message):
    if message.chat.type == "private":
        # В личке отвечаем только владельцу
        if message.from_user.id == OWNER_ID:
            bot.reply_to(message, "Я на связи! Пиши команды в группе: /warn, /mute, /kick")
        return

    if is_admin(message.chat.id, message.from_user.id):
        handle_admin_commands(message)
        return

    text = message.text or ""
    for pattern in BAD_PATTERNS:
        if pattern.search(text):
            try:
                bot.delete_message(message.chat.id, message.message_id)
                add_warning(message.chat.id, message.from_user.id,
                            message.from_user.first_name)
            except Exception as e:
                print(f"Ошибка: {e}")
            return

# ---------- КОМАНДЫ АДМИНА ----------

def handle_admin_commands(message):
    if message.from_user.id != OWNER_ID:
        return  # команды работают только у тебя

    parts = message.text.split()
    cmd = parts[0].lower()

    # Команды работают как ответ на чужое сообщение (reply)
    target = message.reply_to_message
    if not target:
        bot.reply_to(message, "Ответь этой командой на сообщение нарушителя.")
        return

    target_id = target.from_user.id
    target_name = target.from_user.first_name

    try:
        if cmd == "/warn":
            bot.delete_message(message.chat.id, message.message_id)
            bot.delete_message(message.chat.id, target.message_id)
            add_warning(message.chat.id, target_id, target_name)

        elif cmd == "/mute":
            minutes = int(parts[1]) if len(parts) > 1 else 10
            bot.restrict_chat_member(message.chat.id, target_id,
                                     can_send_messages=False,
                                     until_date=int(time.time()) + minutes * 60)
            bot.send_message(message.chat.id,
                             f"🔇 {target_name} в муте на {minutes} мин.")

        elif cmd == "/kick":
            bot.ban_chat_member(message.chat.id, target_id)
            bot.unban_chat_member(message.chat.id, target_id, only_if_banned=True)
            bot.send_message(message.chat.id, f"👋 {target_name} удалён из чата.")

    except Exception as e:
        bot.reply_to(message, f"Не получилось: {e}")

print("Бот запущен, жду сообщений...")
bot.polling(none_stop=True)
