import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

BOT_TOKEN = "7676561168:AAHX8diiJWk95zUGenGxEmR1XtG6Rhc3zTY"
ADMIN_ID = 8135402151
AUTHORIZED_USERS = set()
VALID_KEYS = {"anan2011"}

COMMAND_LIST = """
/start - Botu başlatır
/key <anahtar> - Botu kullanmak için anahtar doğrulama
/puan <kart bilgisi> - Kart kontrol eder
/duyuru <mesaj> - (Sadece admin) Kullanıcılara duyuru gönderir
/addkey <yeni_key> - (Sadece admin) Yeni key ekler
"""

class CardChecker:
    def __init__(self):
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--no-sandbox")
        self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)

    def check_card(self, card_line: str) -> str:
        url = f"https://r4yzencheck.rf.gd/api.php?card={card_line}"
        self.driver.get(url)
        time.sleep(3)
        page_source = self.driver.page_source
        start = page_source.find("<body>") + 6
        end = page_source.find("</body>")
        if start < 6 or end < 0:
            return "Sayfa içeriği bulunamadı."
        return page_source[start:end].strip()

    def close(self):
        self.driver.quit()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in AUTHORIZED_USERS:
        await update.message.reply_text(
            "Botu kullanmak için admin tarafından verilen key ile /key <anahtar> yazmalısınız."
        )
        return
    await update.message.reply_text("Bot aktif. /puan ile kart kontrol edebilirsiniz.\n" + COMMAND_LIST)

async def key_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    args = context.args
    if not args:
        await update.message.reply_text("Lütfen /key <anahtar> şeklinde anahtarınızı girin.")
        return
    key = args[0]
    if key in VALID_KEYS:
        AUTHORIZED_USERS.add(user_id)
        await update.message.reply_text(
            "Başarıyla doğrulandınız. Artık botu kullanabilirsiniz.\n\nKomut listesi:\n" + COMMAND_LIST
        )
    else:
        await update.message.reply_text("Geçersiz anahtar!")

async def puan_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in AUTHORIZED_USERS:
        await update.message.reply_text("Önce geçerli bir anahtarla doğrulanmalısınız.")
        return
    card_line = update.message.text[6:].strip()
    if not card_line:
        await update.message.reply_text("Kart bilgisi yok.")
        return
    await update.message.reply_text("Kart kontrol ediliyor...")
    checker = CardChecker()
    try:
        result = checker.check_card(card_line)
        await update.message.reply_text(f"Sonuç:\n{result}")
    except Exception as e:
        await update.message.reply_text(f"Hata: {e}")
    finally:
        checker.close()

async def duyuru_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != ADMIN_ID:
        await update.message.reply_text("Bu komutu sadece admin kullanabilir.")
        return
    message = update.message.text.partition(' ')[2].strip()
    if not message:
        await update.message.reply_text("Duyuru mesajı boş olamaz.")
        return
    for user in AUTHORIZED_USERS:
        try:
            await context.bot.send_message(chat_id=user, text=f"📢 DUYURU:\n\n{message}")
        except Exception as e:
            print(f"Kullanıcıya mesaj gönderilemedi: {user} - {e}")
    await update.message.reply_text("Duyuru gönderildi.")

async def addkey_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != ADMIN_ID:
        await update.message.reply_text("Bu komutu sadece admin kullanabilir.")
        return
    args = context.args
    if not args:
        await update.message.reply_text("Lütfen eklemek istediğiniz keyi yazın. Kullanım: /addkey <yeni_key>")
        return
    new_key = args[0]
    if new_key in VALID_KEYS:
        await update.message.reply_text("Bu key zaten mevcut.")
        return
    VALID_KEYS.add(new_key)
    await update.message.reply_text(f"Yeni key başarıyla eklendi: {new_key}")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("key", key_command))
    app.add_handler(CommandHandler("puan", puan_command))
    app.add_handler(CommandHandler("duyuru", duyuru_command))
    app.add_handler(CommandHandler("addkey", addkey_command))
    print("Bot başlatıldı...")
    app.run_polling()

if __name__ == "__main__":
    main()
