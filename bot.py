import telebot
from telebot import types
from config import TOKEN
from db_handler import init_db, add_user, save_daily_log, get_stats_week, clear_user_data
from analyzer import generate_insights, plot_mood_trend
import datetime

API_TOKEN = "8827226020:AAG5Wq5SKrEj6SVGiOkOmBktqR_vbfdqhbM"

bot = telebot.TeleBot("8827226020:AAG5Wq5SKrEj6SVGiOkOmBktqR_vbfdqhbM")


init_db()


user_data = {}

def get_main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn_add = types.KeyboardButton("➕ Записать день")
    btn_stats = types.KeyboardButton("📊 Статистика")
    btn_help = types.KeyboardButton("❓ Помощь")
    markup.add(btn_add, btn_stats, btn_help)
    return markup

def get_mood_markup():
    markup = types.InlineKeyboardMarkup(row_width=5)
    buttons = [
        types.InlineKeyboardButton("1 😞", callback_data="mood_1"),
        types.InlineKeyboardButton("2 😐", callback_data="mood_2"),
        types.InlineKeyboardButton("3 🙂", callback_data="mood_3"),
        types.InlineKeyboardButton("4 😊", callback_data="mood_4"),
        types.InlineKeyboardButton("5 🤩", callback_data="mood_5"),
    ]
    markup.add(*buttons)
    return markup

def get_quick_hours(type_data):
    markup = types.InlineKeyboardMarkup(row_width=4)
    if type_data == 'work':
        opts = ["0.5", "1", "2", "4", "Другое"]
    else:
        opts = ["6", "7", "8", "9", "Другое"]
    
    buttons = [types.InlineKeyboardButton(f"{o} ч", callback_data=f"{type_data}_{o}") for o in opts]
    markup.add(*buttons)
    return markup

@bot.message_handler(commands=['start'])
def send_welcome(message):
    add_user(message.from_user.id, message.from_user.username)
    bot.send_message(
        message.chat.id, 
        f"Привет, {message.from_user.first_name}! 👋\n\n"
        "Я помогу тебе отслеживать настроение и продуктивность.\n"
        "Нажми '➕ Записать день', чтобы начать.",
        reply_markup=get_main_menu()
    )

@bot.message_handler(commands=['help'])
def send_help(message):
    help_text = (
        "📝 <b>Как пользоваться:</b>\n"
        "1. <code>/add</code> или кнопка «Записать день» — ввод данных.\n"
        "2. <code>/stats</code> — просмотр графиков и выводов.\n"
        "3. <code>/clear</code> — удалить всю историю.\n\n"
        "Данные сохраняются надежно!"
    )
    bot.send_message(message.chat.id, help_text, parse_mode="HTML", reply_markup=get_main_menu())

@bot.message_handler(commands=['add'])
def cmd_add(message):
    start_add_process(message.chat.id)

@bot.message_handler(func=lambda message: message.text == "➕ Записать день")
def handle_add_button(message):
    start_add_process(message.chat.id)

def start_add_process(chat_id):
    user_data[chat_id] = {'step': 1}
    bot.send_message(chat_id, "Шаг 1/4: Оцени свое настроение сегодня (1 — ужасно, 5 — отлично):", reply_markup=get_mood_markup())

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    chat_id = call.message.chat.id
    
    if chat_id not in user_data:
        return

    data = call.data
    step = user_data[chat_id]['step']

    if step == 1 and data.startswith("mood_"):
        mood_val = int(data.split("_")[1])
        user_data[chat_id]['mood'] = mood_val
        user_data[chat_id]['step'] = 2
        
        bot.edit_message_text(
            f"✅ Настроение: {mood_val}. \n\nШаг 2/4: Сколько часов потратил на работу/учебу?", 
            chat_id, call.message.message_id,
            reply_markup=get_quick_hours('work')
        )

    elif step == 2 and data.startswith("work_"):
        val = data.split("_")[1]
        if val == "Другое":
            bot.edit_message_text("Напиши числом (например, 3.5):", chat_id, call.message.message_id, reply_markup=None)
            user_data[chat_id]['waiting_for_input'] = 'work'
        else:
            user_data[chat_id]['work'] = float(val)
            user_data[chat_id]['step'] = 3
            bot.edit_message_text(
                f"✅ Работа: {val} ч. \n\nШаг 3/4: Сколько часов ты спал?", 
                chat_id, call.message.message_id,
                reply_markup=get_quick_hours('sleep')
            )

    elif step == 3 and data.startswith("sleep_"):
        val = data.split("_")[1]
        if val == "Другое":
            bot.edit_message_text("Напиши числом (например, 7.5):", chat_id, call.message.message_id, reply_markup=None)
            user_data[chat_id]['waiting_for_input'] = 'sleep'
        else:
            user_data[chat_id]['sleep'] = float(val)
            user_data[chat_id]['step'] = 4
            bot.send_message(
                chat_id,
                f"✅ Сон: {val} ч.\n\n📝 Шаг 4/4: Добавь комментарий или нажми «Пропустить»",
                reply_markup=types.InlineKeyboardMarkup().add(
                    types.InlineKeyboardButton("Пропустить", callback_data="skip_comment")
                )
            )
            
    elif data == "skip_comment":
        finish_entry(chat_id, "")
        bot.answer_callback_query(call.id, "Сохранено!")

@bot.message_handler(content_types=['text'])
def handle_text_input(message):
    chat_id = message.chat.id
    
    if chat_id in user_data:
        current_step = user_data[chat_id].get('step', 0)
        
        if user_data[chat_id].get('waiting_for_input'):
            field = user_data[chat_id]['waiting_for_input']
            try:
                val = float(message.text.replace(',', '.'))
                user_data[chat_id][field] = val
                user_data[chat_id]['waiting_for_input'] = None
                
                if field == 'work':
                    user_data[chat_id]['step'] = 3
                    bot.send_message(chat_id, f"Записал {val} ч работы. Теперь сколько спал?", reply_markup=get_quick_hours('sleep'))
                elif field == 'sleep':
                    user_data[chat_id]['step'] = 4
                    bot.send_message(chat_id, f"Записал {val} ч сна. Добавишь комментарий?", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("Пропустить", callback_data="skip_comment")))
            except ValueError:
                bot.send_message(chat_id, "Пожалуйста, введи число (например, 5.5).")
            return

        if current_step == 4:
            comment = message.text
            finish_entry(chat_id, comment)
            return

    if message.text == "📊 Статистика":
        show_stats(chat_id)
    elif message.text == "❓ Помощь":
        send_help(message)
    elif message.text == "➕ Записать день":
        start_add_process(chat_id)

def finish_entry(chat_id, comment):
    data = user_data[chat_id]
    save_daily_log(
        user_id=chat_id,
        mood=data['mood'],
        work_hours=data['work'],
        sleep_hours=data['sleep'],
        comment=comment
    )
    
    bot.send_message(chat_id, "✅ Данные за сегодня сохранены! Отличная работа.", reply_markup=get_main_menu())
    del user_data[chat_id]

@bot.message_handler(func=lambda message: message.text == "📊 Статистика")
def handle_stats_button(message):
    show_stats(message.chat.id)

@bot.message_handler(commands=['stats'])
def cmd_stats(message):
    show_stats(message.chat.id)

def show_stats(chat_id):
    insights = generate_insights(chat_id)
    bot.send_message(chat_id, f"🔍 <b>Твои инсайты:</b>\n{insights}", parse_mode="HTML")
    
    img_buf = plot_mood_trend(chat_id)
    if img_buf:
        bot.send_photo(chat_id, img_buf, caption="📈 График твоего настроения")
    else:
        bot.send_message(chat_id, "Пока нечего строить на графике.")

@bot.message_handler(commands=['clear'])
def clear_data(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Да, удалить всё", callback_data="confirm_clear"))
    markup.add(types.InlineKeyboardButton("Нет, отмена", callback_data="cancel_clear"))
    bot.send_message(message.chat.id, "⚠️ Удалить всю историю?", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data in ["confirm_clear", "cancel_clear"])
def handle_clear_confirm(call):
    if call.data == "confirm_clear":
        clear_user_data(call.message.chat.id)
        bot.answer_callback_query(call.id, "Удалено")
        bot.edit_message_text("🗑 История очищена.", call.message.chat.id, call.message.message_id)
    else:
        bot.answer_callback_query(call.id, "Отменено")
        bot.edit_message_text("Отменено.", call.message.chat.id, call.message.message_id)

if __name__ == '__main__':
    print("🤖 Бот запущен...")
    bot.infinity_polling()