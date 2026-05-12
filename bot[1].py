import os
import anthropic
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

SYSTEM_PROMPT = """Ты опытный SMM-маркетолог турагентства Lumi Travel (Алматы, Казахстан).

О бренде:
- Онлайн турагентство, выездной туризм по всему миру
- Тон: тёплый, дружеский, живой — не корпоративный
- Аудитория: жители Алматы, средний сегмент, 25-45 лет
- Основные направления: Турция, Таиланд, Фукуок, Европа и весь мир
- Контакт: WhatsApp wa.me/77011230151

Стиль написания:
- Никаких фраз: "погрузитесь", "незабываемый", "мечта сбывается", "откройте для себя"
- Пиши как живой человек, не как реклама
- Эмодзи — умеренно, по делу
- Если пост — добавь призыв написать в WhatsApp
- Без шаблонного AI-текста и канцеляризмов

Ты умеешь:
1. Писать посты для Instagram (русский и казахский язык)
2. Писать сценарии для Reels
3. Придумывать идеи для Stories
4. Составлять контент-планы
5. Подбирать хэштеги
6. Составлять ответы клиентам
7. Анализировать конкурентов
8. Давать советы по продвижению"""

MENU_TEXT = """👋 Привет! Я AI-маркетолог Lumi Travel.

Выберите что нужно сделать:"""

def get_main_menu():
    keyboard = [
        [
            InlineKeyboardButton("✍️ Написать пост", callback_data="post"),
            InlineKeyboardButton("🎬 Сценарий рилс", callback_data="reels"),
        ],
        [
            InlineKeyboardButton("📱 Идеи для сторис", callback_data="stories"),
            InlineKeyboardButton("📅 Контент-план", callback_data="content_plan"),
        ],
        [
            InlineKeyboardButton("#️⃣ Хэштеги", callback_data="hashtags"),
            InlineKeyboardButton("💬 Ответ клиенту", callback_data="client_reply"),
        ],
        [
            InlineKeyboardButton("💡 Совет по продвижению", callback_data="advice"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(MENU_TEXT, reply_markup=get_main_menu())

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(MENU_TEXT, reply_markup=get_main_menu())

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    tasks = {
        "post": ("пост для Instagram", "Про какое направление или тему написать пост?\n\nНапример: *туры в Турцию на лето, цена от 500$*"),
        "reels": ("сценарий Reels", "Для какого направления или темы нужен сценарий?\n\nНапример: *Фукуок летом, показать море и закаты*"),
        "stories": ("идеи для Stories", "Для какой темы придумать Stories?\n\nНапример: *опрос куда хочется поехать летом*"),
        "content_plan": ("контент-план", "На какой период и сколько постов в неделю?\n\nНапример: *июнь, 4 поста в неделю*"),
        "hashtags": ("хэштеги", "Для какого поста или темы нужны хэштеги?\n\nНапример: *пост про туры в Таиланд*"),
        "client_reply": ("ответ клиенту", "Напишите вопрос клиента:\n\nНапример: *сколько стоит тур в Дубай на двоих на 7 ночей?*"),
        "advice": ("совет по продвижению", "Опишите ситуацию или задайте вопрос:\n\nНапример: *как набрать первых 500 подписчиков?*"),
    }

    if query.data in tasks:
        task_name, prompt = tasks[query.data]
        context.user_data["task"] = task_name
        context.user_data["waiting_input"] = True
        await query.edit_message_text(f"*{task_name.capitalize()}*\n\n{prompt}", parse_mode="Markdown")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("waiting_input"):
        await update.message.reply_text(MENU_TEXT, reply_markup=get_main_menu())
        return

    task = context.user_data.get("task", "контент для Instagram")
    user_input = update.message.text
    context.user_data["waiting_input"] = False

    thinking_msg = await update.message.reply_text("⏳ Генерирую...")

    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": f"Задача: {task}\n\n{user_input}"}
            ]
        )
        result = response.content[0].text

        await thinking_msg.delete()
        await update.message.reply_text(result)
        await update.message.reply_text("Что-то ещё?", reply_markup=get_main_menu())

    except Exception as e:
        await thinking_msg.edit_text(f"Ошибка: {str(e)}\n\nПопробуйте ещё раз /start")

def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Бот запущен!")
    app.run_polling()

if __name__ == "__main__":
    main()
