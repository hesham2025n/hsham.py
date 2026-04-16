import subprocess
import sys
import importlib
import threading
import re
import json
import logging
import random
import os
import time

# تثبيت المكتبات
required = ["pyfiglet", "colorama", "requests", "instagrapi", "python-telegram-bot==13.7"]
for lib in required:
    try:
        importlib.import_module(lib.split("==")[0])
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", lib])

import pyfiglet
import requests
from colorama import Fore, init
from instagrapi import Client
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, ConversationHandler
from telegram import ParseMode

init(autoreset=True)

BOT_TOKEN = "8443811856:AAHsmuoMZnVZjT8WnHis2B6uFey3TalnE9w"
TARGET_INSTA = "f9x.x_"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

user_data = {}
WAITING_INSTA, WAITING_FAKE, WAITING_TARGET = range(3)

def check_instagram_follow(insta_username, insta_password):
    cl = Client()
    try:
        cl.login(insta_username, insta_password)
        target_user_id = cl.user_id_from_username(TARGET_INSTA)
        following = cl.user_following_status(target_user_id)
        return following, f"✅ أنت تتابع {TARGET_INSTA}" if following else f"❌ لا تتابع {TARGET_INSTA}"
    except Exception as e:
        return False, f"⚠️ خطأ: {str(e)[:100]}"

def verify_fake_account(u, p):
    session = requests.Session()
    data = {'username': u, 'password': p, 'userid': '', 'antiForgeryToken': 'ea041b572563a89fb15cadbeab2b252f'}
    try:
        r = session.post('https://medyahizmeti.com/member', data=data, timeout=10)
        if r.status_code == 200 and r.json().get('status') == 'success':
            return True, "✅ الحساب الوهمي صحيح"
        return False, "❌ بيانات خاطئة"
    except:
        return False, "⚠️ فشل الاتصال"

def extract_numbers(text):
    return ''.join(re.findall(r'\d+', text))

def send_from_site(sess, u, p, target, login_url, send_url):
    try:
        sess.headers.update({"User-Agent": "Mozilla/5.0"})
        data = {'username': u, 'password': p, 'userid': '', 'antiForgeryToken': '266abe02543bfe5bd7c83aa175830522'}
        sess.post(login_url, data=data, timeout=10)
        resp = sess.post(send_url, params={'formType': 'findUserID'}, data={'username': target}, timeout=10)
        uid = extract_numbers(resp.url)
        resp2 = sess.post(send_url, params={'formType': 'send'}, data={'adet': '1500', 'userID': uid, 'userName': target}, timeout=10)
        return 'success' in resp2.text.lower()
    except:
        return False

def run_one_round(u, p, target, chat_id, bot):
    sess = requests.Session()
    sites = [
        ('https://birtakipci.com/member', 'https://birtakipci.com/tools/send-follower'),
        ('https://hepsitakipci.com/member', 'https://hepsitakipci.com/tools/send-follower'),
        ('https://medyahizmeti.com/member', 'https://medyahizmeti.com/tools/send-follower'),
        ('https://takipciking.com/member', 'https://takipciking.com/tools/send-follower'),
        ('https://takipcitime.com/login', 'https://takipcitime.com/tools/send-follower'),
        ('https://takipfun.net/login', 'https://takipfun.net/tools/send-follower'),
        ('https://takipcibase.com/login', 'https://takipcibase.com/tools/send-follower'),
        ('https://takipcimx.com/member', 'https://takipcimx.com/tools/send-follower'),
        ('https://canlitakipci.com/login', 'https://canlitakipci.com/tools/send-follower'),
        ('https://takipzan.com/login', 'https://takipzan.com/tools/send-follower'),
        ('https://followersize.com/member', 'https://followersize.com/tools/send-follower'),
        ('https://bigtakip.com/member', 'https://bigtakip.com/tools/send-follower')
    ]
    total = 0
    for login, send in sites:
        if send_from_site(sess, u, p, target, login, send):
            total += 1500
            bot.send_message(chat_id, f"✅ 1500 من {login.split('/')[2]}")
        else:
            bot.send_message(chat_id, f"❌ فشل {login.split('/')[2]}")
        time.sleep(2)
    bot.send_message(chat_id, f"🎉 بالعافيه ع المتابعين وانتهينا! إجمالي المرسل: {total}")

def start(update, context):
    chat_id = update.effective_chat.id
    user_data[chat_id] = {}
    update.message.reply_text(f"👋 أهلاً! تابع {TARGET_INSTA} ثم أرسل بيانات انستقرام: username:password")
    return WAITING_INSTA

def receive_instagram(update, context):
    chat_id = update.effective_chat.id
    text = update.message.text.strip()
    if ":" not in text:
        update.message.reply_text("❌ أرسل username:password")
        return WAITING_INSTA
    u, p = text.split(":", 1)
    update.message.reply_text("🔄 جاري التحقق...")
    ok, msg = check_instagram_follow(u, p)
    if not ok:
        update.message.reply_text(f"{msg}\nأعد المحاولة.")
        return WAITING_INSTA
    user_data[chat_id]["insta"] = (u, p)
    update.message.reply_text(f"{msg}\nالآن أرسل بيانات الحساب الوهمي (username:password) أو 'same'")
    return WAITING_FAKE

def receive_fake(update, context):
    chat_id = update.effective_chat.id
    text = update.message.text.strip()
    if text.lower() == "same":
        u, p = user_data[chat_id]["insta"]
    elif ":" in text:
        u, p = text.split(":", 1)
    else:
        update.message.reply_text("❌ أرسل username:password أو same")
        return WAITING_FAKE
    update.message.reply_text("🔄 جاري التحقق من الحساب الوهمي...")
    ok, msg = verify_fake_account(u, p)
    if not ok:
        update.message.reply_text(f"{msg}\nأعد الإرسال.")
        return WAITING_FAKE
    user_data[chat_id]["fake"] = (u, p)
    update.message.reply_text(f"{msg}\nالآن أرسل الحساب المستهدف (بدون @)")
    return WAITING_TARGET

def receive_target(update, context):
    chat_id = update.effective_chat.id
    target = update.message.text.strip()
    if not target:
        update.message.reply_text("أدخل اسم مستخدم صحيح")
        return WAITING_TARGET
    update.message.reply_text(f"🚀 بدء إرسال المتابعين إلى {target}...")
    fake_user, fake_pass = user_data[chat_id]["fake"]
    threading.Thread(target=run_one_round, args=(fake_user, fake_pass, target, chat_id, context.bot), daemon=True).start()
    return ConversationHandler.END

def cancel(update, context):
    chat_id = update.effective_chat.id
    if chat_id in user_data:
        del user_data[chat_id]
    update.message.reply_text("🛑 تم الإلغاء. استخدم /start")
    return ConversationHandler.END

def main():
    big = pyfiglet.figlet_format("Hameed Bot", font="slant")
    for c in big:
        print(random.choice([Fore.RED,Fore.GREEN,Fore.YELLOW,Fore.BLUE,Fore.MAGENTA,Fore.CYAN])+c,end='')
    print(Fore.WHITE+"\n[✓] Bot running...")
    updater = Updater(BOT_TOKEN, use_context=True)
    dp = updater.dispatcher
    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            WAITING_INSTA: [MessageHandler(Filters.text & ~Filters.command, receive_instagram)],
            WAITING_FAKE: [MessageHandler(Filters.text & ~Filters.command, receive_fake)],
            WAITING_TARGET: [MessageHandler(Filters.text & ~Filters.command, receive_target)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    dp.add_handler(conv)
    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()