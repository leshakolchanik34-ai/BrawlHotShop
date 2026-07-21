import logging
import re
import requests
import json
import os
import time
import base64
import asyncio
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup, InputFile
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

# Библиотеки Google API
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

TOKEN = "8920844021:AAEY3zEunbgSZal_uEB0g5b3gUona9q1FrU"
BOT_USERNAME = "@BrawlSkupHotBot"
ADMIN_ID = 7493600596

API_KEY = "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzUxMiIsImtpZCI6IjI4YTMxOGY3LTAwMDAtYTFlYi03ZmExLTJjNzQzM2M2Y2NhNSJ9.eyJpc3MiOiJzdXBlcmNlbGwiLCJhdWQiOiJzdXBlcmNlbGw6Z2FtZWFwaSIsImp0aSI6IjMyN2YzMjVlLTg1MGYtNDQxZC1iNTk3LTY5MGU0MWQ4YTAzZiIsImlhdCI6MTc4NDMwNTY3OSwic3ViIjoiZGV2ZWxvcGVyL2EzYTZjMWYwLTlkYzMtNGViMC04NDc2LTBhMjU3MzQyZWM0ZSIsInNjb3BlcyI6WyJicmF3bHN0YXJzIl0sImxpbWl0cyI6W3sidGllciI6ImRldmVsb3Blci9zaWx2ZXIiLCJ0eXBlIjoidGhyb3R0bGluZyJ9LHsiY2lkcnMiOlsiMTg4LjE2My42OC4yMyJdLCJ0eXBlIjoiY2xpZW50In1dfQ.7JYKR8t6_vhUSkila_hEvIMWFWuv58VsUdrj20YcCH_6PMPbam00UhMyYjCFG1U2uoQjL55gouycd5-rncmJvg"

BASE_DIR = r"C:\Users\Павло\Desktop\bot"

EMAIL = "bleskaer@gmail.com"
EMAIL_PASSWORD = "Edgar2020@20"
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

CREDENTIALS_PATH = os.path.join(BASE_DIR, 'credentials.json')
TOKEN_PATH = os.path.join(BASE_DIR, 'token.json')
LOGS_FILE = os.path.join(BASE_DIR, "logs.json")

def load_logs():
    if os.path.exists(LOGS_FILE):
        with open(LOGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"sales": []}

def save_logs(logs):
    with open(LOGS_FILE, "w", encoding="utf-8") as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)

def generate_alias():
    base = EMAIL.replace("@gmail.com", "")
    return f"{base}+{int(time.time())}@gmail.com"

def parse_brawl_profile(tag):
    tag = tag.replace("#", "").upper()
    url = f"https://api.brawlstars.com/v1/players/%23{tag}"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            return None
        data = response.json()
    except:
        return None
    try:
        brawlers = data.get("brawlers", [])
        return {
            "trophies": data.get("trophies", 0),
            "max_brawlers": sum(1 for b in brawlers if b.get("power", 0) >= 11),
            "brawlers_1k_2k": sum(1 for b in brawlers if 1000 <= b.get("trophies", 0) < 2000),
            "brawlers_2k_3k": sum(1 for b in brawlers if 2000 <= b.get("trophies", 0) < 3000),
            "brawlers_3k_plus": sum(1 for b in brawlers if b.get("trophies", 0) >= 3000),
            "star_powers": sum(1 for b in brawlers if b.get("starPowers")),
            "gadgets": sum(1 for b in brawlers if b.get("gadgets")),
            "hypercharges": sum(1 for b in brawlers if b.get("hypercharges")),
            "total_brawlers": len(brawlers),
        }
    except:
        return None

def calculate_price(data):
    if not data:
        return 0, 0
    total_rub = int(
        data["trophies"] * 0.07 +
        data["total_brawlers"] * 15 +
        data["max_brawlers"] * 30 +
        data["gadgets"] * 5 +
        data["hypercharges"] * 20
    )
    total_uah = int(total_rub * 0.57)
    return total_rub, total_uah

def get_gmail_service():
    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_PATH):
                raise FileNotFoundError(f"Файл credentials.json не найден по пути: {CREDENTIALS_PATH}")
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_PATH, 'w') as token:
            token.write(creds.to_json())
    return build('gmail', 'v1', credentials=creds)

def get_code_from_email_api(target_email=None):
    try:
        service = get_gmail_service()
        query = 'from:noreply@id.supercell.com'
        if target_email:
            query += f' to:{target_email}'
        results = service.users().messages().list(userId='me', q=query, maxResults=5).execute()
        messages = results.get('messages', [])
        if not messages:
            return None
        for msg_info in messages:
            txt = service.users().messages().get(userId='me', id=msg_info['id'], format='full').execute()
            payload = txt.get('payload', {})
            headers = payload.get('headers', [])
            subject = ""
            for header in headers:
                if header.get('name') == 'Subject':
                    subject = header.get('value', '')
                    break
            code_match = re.search(r'\b(\d{3})\s?(\d{3})\b', subject)
            if code_match:
                return f"{code_match.group(1)}{code_match.group(2)}"
            body = ""
            if 'parts' in payload:
                for part in payload['parts']:
                    if part['mimeType'] in ['text/plain', 'text/html']:
                        data = part['body'].get('data', '')
                        if data:
                            body += base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
            else:
                data = payload.get('body', {}).get('data', '')
                if data:
                    body = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
            code_match = re.search(r'\b(\d{3})\s?(\d{3})\b', body)
            if code_match:
                return f"{code_match.group(1)}{code_match.group(2)}"
        return None
    except Exception as e:
        print(f"Gmail API ошибка: {e}")
        return None

def check_rebind(target_email=None):
    try:
        service = get_gmail_service()
        query = 'from:noreply@id.supercell.com subject:"Supercell ID"'
        if target_email:
            query += f' to:{target_email}'
        results = service.users().messages().list(userId='me', q=query, maxResults=5).execute()
        messages = results.get('messages', [])
        if not messages:
            return False
        for msg_info in messages:
            txt = service.users().messages().get(userId='me', id=msg_info['id'], format='full').execute()
            payload = txt.get('payload', {})
            headers = payload.get('headers', [])
            subject = ""
            for header in headers:
                if header.get('name') == 'Subject':
                    subject = header.get('value', '')
                    break
            if "подтверждён" in subject.lower() or "changed" in subject.lower():
                return True
        return False
    except Exception as e:
        print(f"Ошибка проверки перепривязки: {e}")
        return False

# ===== ОБРАБОТЧИКИ =====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "Давно хотели продать свой аккаунт по хорошей цене ❓\n\n"
        "Тогда вам в BrawlHotShop! 🧸\n\n"
        "Скупаем по самой хорошей цене 🎁\n\n"
        "Имеем много отзывов ✅ 😎\n\n"
        "Обращайся В наш Лучший Бот по скупкам : @BrawlSkupHotBot"
    )
    
    photo_path = os.path.join(BASE_DIR, "brawl_photo.jpg")
    if os.path.exists(photo_path):
        try:
            photo = InputFile(photo_path)
            await update.message.reply_photo(photo=photo, caption=text)
        except Exception as e:
            print(f"Ошибка отправки фото: {e}")
            await update.message.reply_text(text)
    else:
        await update.message.reply_text(text)
    
    # Отправляем кнопку для Brawl Stars (только одна игра)
    keyboard = [["Brawl Stars"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("Выберите игру для продажи аккаунта:", reply_markup=reply_markup)

async def handle_game_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text == "Brawl Stars":
        await update.message.reply_text("Укажите свой тег (Пример: 2C9CPP2900):")
        context.user_data['game'] = 'brawl'
    else:
        await update.message.reply_text("Пожалуйста, выберите Brawl Stars.")

async def handle_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tag = update.message.text.strip().upper()
    if not re.match(r'^[A-Z0-9]+$', tag):
        await update.message.reply_text("Неверный формат. Введите только буквы и цифры (например: 2C9CPP2900)")
        return

    await update.message.reply_text("Анализируем твой аккаунт в Brawl Stars... 😊")
    data = parse_brawl_profile(tag)
    if not data or data.get("trophies", 0) == 0:
        await update.message.reply_text("❌ Не удалось найти аккаунт по этому тегу. Проверьте правильность ввода.")
        return

    price_rub, price_uah = calculate_price(data)
    context.user_data['tag'] = tag
    context.user_data['data'] = data
    context.user_data['price_rub'] = price_rub
    context.user_data['price_uah'] = price_uah

    text = f"""darkangel
{tag}

🏆 Кубков на аккаунте: {data['trophies']}

🪨 Бравлеров с максимальной силой: {data['max_brawlers']}
🌏 Бравлеров от 1к до 2к: {data['brawlers_1k_2k']}
🌑 Бравлеров от 2к до 3к: {data['brawlers_2k_3k']}
☄️ Бравлеров от 3к: {data['brawlers_3k_plus']}

⭐️ Звездных сил: {data['star_powers']}
😀 Гаджетов: {data['gadgets']}
⚡️ Гиперзарядов: {data['hypercharges']}

😀 Всего бравлеров: {data['total_brawlers']}

😀 Мы готовы выкупить его у тебя за: {price_rub} ₽
💱 Примерно по курсу (RUB→):
• AZN: ~{int(price_rub * 0.0218)}
• UAH: ~{price_uah}"""

    keyboard = [[InlineKeyboardButton("Продать аккаунт", callback_data=f"sell_{tag}")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(text, reply_markup=reply_markup)

async def sell_account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    tag = query.data.split('_')[1]
    generated_email = generate_alias()
    context.user_data['generated_email'] = generated_email

    text = """🔖 Отправьте нам свои платежные реквизиты!

➡️ Пожалуйста, укажите информацию в следующем формате:

📌 Название платежной системы/банка - реквизиты

⬇️ Пример:
😀 Visa/MasterCard – 1234 5678 9012 3456
😀 СБП - +7777777777 ВТБ
😀 Kaspi Bank – 4400 1234 5678 9012"""
    
    await query.message.reply_text(text)
    context.user_data['awaiting_payment'] = True
    await query.message.edit_reply_markup(reply_markup=None)

async def handle_payment_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get('awaiting_payment'):
        return

    details = update.message.text
    generated_email = context.user_data.get('generated_email', 'неизвестно')
    
    logs = load_logs()
    logs["sales"].append({
        "user_id": update.effective_user.id,
        "tag": context.user_data.get('tag', 'неизвестно'),
        "price_uah": context.user_data.get('price_uah', 0),
        "email": generated_email,
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    save_logs(logs)

    text = f"""✅ Ваши реквизиты сохранены!  
Деньги поступят сразу после продажи!  

❗️ Уважаемый клиент, я выступаю в роли вашего персонального менеджера. Ниже представлена инструкция по выполнению перепривязки учетной записи после получения электронного письма:

1. Войдите в игру и перейдите в раздел «Supercell ID».
2. Нажмите кнопку «Сменить почту».
3. Введите в игре код, полученный на вашу электронную почту.
4. Введите новый адрес электронной почты ({generated_email}).
5. Система запросит код с новой почты; его можно получить, нажав кнопку «Получить код»."""

    keyboard = [
        [InlineKeyboardButton("Получить код", callback_data="get_code")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(text, reply_markup=reply_markup)
    context.user_data['awaiting_payment'] = False

async def get_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("📧 Проверяю почту... Ожидайте.")

    target_email = context.user_data.get('generated_email')

    code = None
    for _ in range(4):
        code = get_code_from_email_api(target_email)
        if code:
            break
        await asyncio.sleep(3)
    
    if code:
        await query.edit_message_text(
            f"✅ Код найден: `{code}`\n\nВведите его в игре.\n\nПосле ввода нажмите кнопку «Подтвердить».",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Подтвердить", callback_data="confirm")]])
        )
    else:
        await query.edit_message_text(
            f"❌ Код не найден.\n\nПроверьте:\n- Вы отправили код на адрес: {target_email}\n- Письмо уже дошло от Supercell.\n\nПопробуйте нажать кнопку ещё раз через 15-20 секунд.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Получить код", callback_data="get_code")]])
        )

async def confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("🔍 Проверяем, что аккаунт перепривязан... Это может занять до минуты.")

    target_email = context.user_data.get('generated_email')

    for _ in range(6):
        if check_rebind(target_email):
            await query.edit_message_text(
                "✅ Аккаунт успешно перепривязан!\n\n"
                "Средства будут зачислены в течение 5–15 минут.\n"
                "Спасибо, что воспользовались нашим сервисом! 🙌"
            )
            return
        await asyncio.sleep(10)

    await query.edit_message_text(
        "❌ Письмо о перепривязке пока не найдено.\n\n"
        f"Проверьте, что вы ввели код в игре для почты: {target_email}\n"
        "Если вы уверены, что перепривязка выполнена, нажмите кнопку ещё раз.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Подтвердить", callback_data="confirm")]])
    )

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Нет прав.")
        return
    logs = load_logs()
    await update.message.reply_text(
        f"📊 Сделок: {len(logs['sales'])}\n"
        f"💰 Заработано: {sum(s.get('price_uah', 0) for s in logs['sales'])} UAH"
    )

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(MessageHandler(filters.Regex('^(Brawl Stars)$'), handle_game_choice))
    app.add_handler(MessageHandler(filters.Regex(r'^[A-Z0-9]+$'), handle_tag))
    app.add_handler(CallbackQueryHandler(sell_account, pattern="sell_"))
    app.add_handler(CallbackQueryHandler(get_code, pattern="get_code"))
    app.add_handler(CallbackQueryHandler(confirm, pattern="confirm"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_payment_details))
    print("🚀 Бот запущен с проверкой почты через официальный Gmail API!")
    app.run_polling()

if __name__ == "__main__":
    main()
