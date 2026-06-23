import telebot
import json
import os
from datetime import datetime
from telebot import types  # ← добавили для кнопок

# ==============================
# НАСТРОЙКИ
# ==============================
TOKEN = os.environ.get('TOKEN', '8940925911:AAGk7ykyYIVgIpdfxotkhpU17g3OzGOqUzE')
ADMIN_USERNAME = "gulnara_013"  # ваш username без @

bot = telebot.TeleBot(TOKEN)

# ==============================
# ХРАНЕНИЕ ДАННЫХ
# ==============================
user_states = {}   # chat_id → текущий шаг диалога
user_data = {}     # chat_id → собранные данные
admin_chat_id = None  # заполнится когда вы напишете боту /start

# ← НОВОЕ: хранит данные заявок для кнопки подтверждения
pending_confirmations = {}  # message_id → данные заявки (chat_id клиента + его данные)

STATES = {
    "idle": "idle",
    "name": "wait_parent_name",
    "child": "wait_child_info",
    "phone": "wait_phone",
}

def get_state(chat_id):
    return user_states.get(chat_id, "idle")

def set_state(chat_id, state):
    user_states[chat_id] = state

def save_registration(data):
    """Сохраняет заявку в файл registrations.json"""
    registrations = []
    if os.path.exists("registrations.json"):
        with open("registrations.json", "r", encoding="utf-8") as f:
            registrations = json.load(f)
    data["timestamp"] = datetime.now().strftime("%d.%m.%Y %H:%M")
    registrations.append(data)
    with open("registrations.json", "w", encoding="utf-8") as f:
        json.dump(registrations, f, ensure_ascii=False, indent=2)
    print(f"✅ Новая заявка сохранена: {data}")

# ==============================
# ТЕКСТ О КУРСЕ
# ==============================
COURSE_INFO = (
    "📚 *Курс профориентации «КТО Я»*\n\n"
    "Помогаем школьникам 8–11 классов открыть свои таланты "
    "и выбрать профессию, которая принесёт радость и успех.\n\n"
    "🎯 *Что входит в курс:*\n"
    "• Тест на тип личности (MBTI + Холланд)\n"
    "• Анализ ценностей и интересов\n"
    "• Карта профессий под ваш профиль\n"
    "• Интерактивная рабочая тетрадь\n"
    "• Методический разбор с педагогом\n\n"
    "⏱ Формат: 4 онлайн-занятия\n"
    "👨‍🎓 Возраст: 14–17 лет\n\n"
    "Напишите /start чтобы записаться!"
)

# Ключевые слова для FAQ
FAQ = {
    "цена": "💰 Стоимость курса уточняется индивидуально. Запишитесь через /start и мы всё расскажем!",
    "стоим": "💰 Стоимость курса уточняется индивидуально. Напишите /start для записи.",
    "онлайн": "✅ Да, курс полностью онлайн — можно заниматься из любого города.",
    "возраст": "👨‍🎓 Курс для школьников 14–17 лет (8–11 класс).",
    "результат": "🎯 Ребёнок получит персональный профиль профессий и понимание своих сильных сторон.",
    "расписан": "📅 Занятия проходят в удобное для вас время. Уточним при записи!",
    "сколько": "⏱ Курс состоит из 4 занятий по 1,5 часа.",
    "формат": "💻 Курс проходит онлайн. 4 занятия, индивидуальный подход.",
}

# ==============================
# КОМАНДЫ
# ==============================

@bot.message_handler(commands=['start'])
def cmd_start(message):
    global admin_chat_id

    # Если пишет администратор — регистрируем
    if message.from_user.username == ADMIN_USERNAME:
        admin_chat_id = message.chat.id
        bot.send_message(
            message.chat.id,
            "✅ Вы подключены как администратор!\n"
            "Теперь буду присылать вам уведомления о каждой новой заявке. 🔔"
        )
        return

    # Обычный пользователь — начинаем сбор заявки
    set_state(message.chat.id, "wait_parent_name")
    user_data[message.chat.id] = {}

    bot.send_message(
        message.chat.id,
        "👋 Привет! Я помогу записать вашего ребёнка на курс профориентации *«КТО Я»*.\n\n"
        "Это займёт всего 1 минуту 🙂\n\n"
        "Для начала скажите — как вас зовут?",
        parse_mode="Markdown"
    )

@bot.message_handler(commands=['info'])
def cmd_info(message):
    bot.send_message(message.chat.id, COURSE_INFO, parse_mode="Markdown")

@bot.message_handler(commands=['help'])
def cmd_help(message):
    bot.send_message(
        message.chat.id,
        "🤖 *Что я умею:*\n\n"
        "/start — записаться на курс\n"
        "/info — подробнее о курсе\n"
        "/help — эта справка\n\n"
        "Или просто напишите свой вопрос — я отвечу!",
        parse_mode="Markdown"
    )

# ==============================
# ДИАЛОГ ДЛЯ СБОРА ЗАЯВКИ
# ==============================

@bot.message_handler(func=lambda m: True)
def handle_text(message):
    chat_id = message.chat.id
    text = message.text.strip()
    state = get_state(chat_id)

    # Проверяем FAQ-ключевые слова
    text_lower = text.lower()
    for keyword, answer in FAQ.items():
        if keyword in text_lower and state == "idle":
            bot.send_message(chat_id, answer)
            return

    # Шаг 1: имя родителя
    if state == "wait_parent_name":
        user_data[chat_id]["parent_name"] = text
        set_state(chat_id, "wait_child_info")
        bot.send_message(
            chat_id,
            f"Приятно познакомиться, {text}! 😊\n\n"
            "Как зовут вашего ребёнка и в каком классе он учится?\n"
            "_(например: Маша, 9 класс)_",
            parse_mode="Markdown"
        )

    # Шаг 2: данные ребёнка
    elif state == "wait_child_info":
        user_data[chat_id]["child_info"] = text
        set_state(chat_id, "wait_phone")
        bot.send_message(
            chat_id,
            "Отлично! 👍\n\nУкажите ваш номер телефона, чтобы мы могли с вами связаться:"
        )

    # Шаг 3: телефон → отправляем заявку
    elif state == "wait_phone":
        user_data[chat_id]["phone"] = text
        set_state(chat_id, "idle")

        # Формируем данные заявки
        data = user_data[chat_id].copy()
        username = message.from_user.username
        data["telegram"] = f"@{username}" if username else f"id:{chat_id}"
        data["client_chat_id"] = chat_id  # ← НОВОЕ: запоминаем chat_id клиента

        # Сохраняем в файл
        save_registration(data)

        # Подтверждение пользователю
        bot.send_message(
            chat_id,
            "✅ *Ваша заявка принята!*\n\n"
            f"👤 Родитель: {data['parent_name']}\n"
            f"👧 Ребёнок: {data['child_info']}\n"
            f"📞 Телефон: {data['phone']}\n\n"
            "Мы свяжемся с вами в ближайшее время.\n"
            "Если есть вопросы — просто напишите! 😊",
            parse_mode="Markdown"
        )

        # Уведомление администратору — ТЕПЕРЬ С КНОПКОЙ
        if admin_chat_id:

            # ← НОВОЕ: создаём кнопку «Подтвердить»
            markup = types.InlineKeyboardMarkup()
            confirm_btn = types.InlineKeyboardButton(
                "✅ Подтвердить заявку",
                callback_data=f"confirm_{chat_id}"
            )
            markup.add(confirm_btn)

            # Отправляем уведомление с кнопкой
            sent = bot.send_message(
                admin_chat_id,
                f"🔔 *Новая заявка на курс!*\n\n"
                f"👤 Родитель: {data['parent_name']}\n"
                f"👧 Ребёнок: {data['child_info']}\n"
                f"📞 Телефон: {data['phone']}\n"
                f"💬 Telegram: {data['telegram']}\n"
                f"🕐 Время: {data['timestamp']}",
                parse_mode="Markdown",
                reply_markup=markup  # ← кнопка прикреплена к сообщению
            )

            # ← НОВОЕ: сохраняем данные заявки — нужны когда нажмёте кнопку
            pending_confirmations[sent.message_id] = {
                "client_chat_id": chat_id,
                "parent_name": data["parent_name"],
                "child_info": data["child_info"],
            }

        else:
            print(f"⚠️ Нет admin_chat_id — отправьте /start боту с аккаунта @{ADMIN_USERNAME}")

    # Неизвестное сообщение
    else:
        bot.send_message(
            chat_id,
            "Привет! 👋\n\n"
            "• /start — записаться на курс\n"
            "• /info — о курсе\n"
            "• /help — помощь"
        )


# ==============================
# ← НОВОЕ: ОБРАБОТКА КНОПКИ «ПОДТВЕРДИТЬ»
# ==============================

@bot.callback_query_handler(func=lambda call: call.data.startswith("confirm_"))
def handle_confirm(call):
    # Получаем chat_id клиента из кнопки
    client_chat_id = int(call.data.split("_")[1])

    # Находим данные заявки
    data = None
    for msg_id, d in pending_confirmations.items():
        if d["client_chat_id"] == client_chat_id:
            data = d
            break

    if data:
        # Пишем клиенту
        bot.send_message(
            client_chat_id,
            "🎉 *Отличная новость!*\n\n"
            f"Ваша заявка на курс *«КТО Я»* подтверждена!\n\n"
            f"Гульнара свяжется с вами в ближайшее время для уточнения деталей.\n\n"
            "Если есть вопросы — просто напишите здесь 😊",
            parse_mode="Markdown"
        )

        # Обновляем сообщение у администратора — убираем кнопку, ставим отметку
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=call.message.text + "\n\n✅ *Подтверждено* — клиент уведомлён",
            parse_mode="Markdown"
        )

        # Убираем кнопку
        bot.edit_message_reply_markup(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=None
        )

        # Отвечаем на нажатие кнопки (убирает индикатор загрузки)
        bot.answer_callback_query(call.id, "✅ Клиент уведомлён!")

    else:
        bot.answer_callback_query(call.id, "⚠️ Заявка не найдена")


# ==============================
# ЗАПУСК
# ==============================
print("🤖 Бот запущен! Нажмите Ctrl+C чтобы остановить.")
print(f"📨 Ссылка на бота: https://t.me/KtoYaProforientaciya_bot")
print(f"⚠️  Не забудьте написать боту /start с аккаунта @{ADMIN_USERNAME}")
bot.polling(none_stop=True, interval=1)
