# ============================================================
#   TELEGRAM KINO BOT v4.1
#   Yangiliklar: Aloqa tugma to'g'rilandi, Xabar yuborish to'g'rilandi,
#                Kino qo'shish jarayoni o'zgartirildi
# ============================================================

import telebot
from telebot import types
import json
import os
import time

# ============================================================
#   CONFIG
# ============================================================

BOT_TOKEN    = "8783133241:AAHB_AcMUZY6XlXwvouIQeH6FGnSMgIEfrg"   # @BotFather dan
OWNER_ID     = 8360940064                              # Asosiy egasi (siz) — @userinfobot
CHANNEL_ID   = "@kinotoptime"                  # Majburiy obuna kanali
BOT_USERNAME = "sinov_qilish_uchun_bot"                 # @ belgisisiz (masalan: mykino_bot)

# Bir nechta majburiy kanal bo'lsa, ro'yxatga qo'shing:
MAJBURIY_KANALLAR = [
    "@kinotoptime",
    # "@ikkinchi_kanal",
]

WELCOME_TEXT = """
🎬 *Kino Dunyo Botga Xush Kelibsiz!*

Bu yerda siz:
🎥 Kino kodi yoki nomi orqali kino topasiz
⭐ Eng ko'p ko'rilgan kinolarni ko'rasiz
❤️ Sevimli kinolaringizni saqlaysiz
📥 Kinolarni bepul olasiz!

🔎 Qidirish uchun: *Kod* yoki *Kino nomini* yozing
"""

# ============================================================
#   DATABASE
# ============================================================

DB_FILE = "kinolar.json"

def db_yuklash():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "kinolar": {},
        "foydalanuvchilar": [],
        "adminlar": [],
        "sevimlilar": {}       # { "user_id": ["kod1", "kod2", ...] }
    }

def db_saqlash(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ---------- KINOLAR ----------

def kino_qoshish(kod, nomi, tavsif, fayl_id, kanal_media_id=None, kanal_media_turi=None):
    db = db_yuklash()
    db["kinolar"][str(kod)] = {
        "nomi": nomi,
        "tavsif": tavsif,
        "fayl_id": fayl_id,
        "kanal_media_id": kanal_media_id,    # Kanalga yuboriladigan klip/rasm
        "kanal_media_turi": kanal_media_turi, # "video" yoki "photo"
        "korishlar": 0
    }
    db_saqlash(db)

def kino_olish(kod):
    db = db_yuklash()
    return db["kinolar"].get(str(kod))

def kino_ochirish_db(kod):
    db = db_yuklash()
    if str(kod) in db["kinolar"]:
        nomi = db["kinolar"][str(kod)]["nomi"]
        del db["kinolar"][str(kod)]
        db_saqlash(db)
        return nomi
    return None

def barcha_kinolar():
    db = db_yuklash()
    return db["kinolar"]

def nom_bilan_qidirish(sorov):
    db = db_yuklash()
    topilgan = []
    for kod, kino in db["kinolar"].items():
        if sorov.lower() in kino["nomi"].lower():
            topilgan.append((kod, kino))
    return topilgan

# ---------- FOYDALANUVCHILAR ----------

def foydalanuvchi_qoshish(user_id):
    db = db_yuklash()
    if user_id not in db["foydalanuvchilar"]:
        db["foydalanuvchilar"].append(user_id)
        db_saqlash(db)

def barcha_foydalanuvchilar():
    db = db_yuklash()
    return db.get("foydalanuvchilar", [])

# ---------- ADMINLAR ----------

def admin_qoshish_db(user_id):
    db = db_yuklash()
    if "adminlar" not in db:
        db["adminlar"] = []
    if user_id not in db["adminlar"]:
        db["adminlar"].append(user_id)
        db_saqlash(db)
        return True
    return False

def admin_ochirish_db(user_id):
    db = db_yuklash()
    if "adminlar" not in db:
        return False
    if user_id in db["adminlar"]:
        db["adminlar"].remove(user_id)
        db_saqlash(db)
        return True
    return False

def barcha_adminlar():
    db = db_yuklash()
    return db.get("adminlar", [])

# ---------- SEVIMLILAR ----------

def sevimliga_qoshish(user_id, kod):
    db = db_yuklash()
    uid = str(user_id)
    if "sevimlilar" not in db:
        db["sevimlilar"] = {}
    if uid not in db["sevimlilar"]:
        db["sevimlilar"][uid] = []
    if str(kod) not in db["sevimlilar"][uid]:
        db["sevimlilar"][uid].append(str(kod))
        db_saqlash(db)
        return True
    return False

def sevimlilardan_ochirish(user_id, kod):
    db = db_yuklash()
    uid = str(user_id)
    if "sevimlilar" not in db:
        return False
    if uid in db["sevimlilar"] and str(kod) in db["sevimlilar"][uid]:
        db["sevimlilar"][uid].remove(str(kod))
        db_saqlash(db)
        return True
    return False

def sevimli_kinolar(user_id):
    db = db_yuklash()
    uid = str(user_id)
    if "sevimlilar" not in db:
        return []
    return db.get("sevimlilar", {}).get(uid, [])

def sevimlidami(user_id, kod):
    return str(kod) in sevimli_kinolar(user_id)

# ---------- STATISTIKA ----------

def statistika():
    db = db_yuklash()
    return {
        "kinolar": len(db["kinolar"]),
        "foydalanuvchilar": len(db["foydalanuvchilar"]),
        "adminlar": len(db.get("adminlar", []))
    }

# ============================================================
#   BOT VA VAQTINCHALIK MA'LUMOTLAR
# ============================================================

bot = telebot.TeleBot(BOT_TOKEN)
kino_data     = {}   # kino qo'shish uchun vaqtinchalik
qidirish_turi = {}   # foydalanuvchi qidirish holati

# ============================================================
#   YORDAMCHI FUNKSIYALAR
# ============================================================

def barcha_kanallarga_obuna(user_id):
    """Barcha majburiy kanallarga obuna tekshirish"""
    for kanal in MAJBURIY_KANALLAR:
        try:
            member = bot.get_chat_member(kanal, user_id)
            if member.status not in ['member', 'administrator', 'creator']:
                return False
        except:
            pass
    return True

def admin_tekshirish(user_id):
    """Egasi yoki qo'shilgan admin"""
    if user_id == OWNER_ID:
        return True
    db = db_yuklash()
    return user_id in db.get("adminlar", [])

def egami(user_id):
    """Faqat asosiy egasi"""
    return user_id == OWNER_ID

def kino_yuborish(chat_id, kod, user_id=None):
    """Kinoni foydalanuvchiga yuborish (Sevimli tugmasi bilan)"""
    kino = kino_olish(kod)
    if not kino:
        bot.send_message(chat_id, f"❌ *{kod}* kodli kino topilmadi!", parse_mode="Markdown")
        return False

    db = db_yuklash()
    if str(kod) in db["kinolar"]:
        db["kinolar"][str(kod)]["korishlar"] += 1
        db_saqlash(db)
        kino = db["kinolar"][str(kod)]

    matn = (
        f"🎬 *{kino['nomi']}*\n\n"
        f"📝 {kino['tavsif']}\n"
        f"👁 Ko'rishlar: {kino['korishlar']}"
    )

    # Sevimli tugma
    markup = types.InlineKeyboardMarkup(row_width=2)
    if user_id and sevimlidami(user_id, kod):
        markup.add(types.InlineKeyboardButton(
            "❤️ Sevimlilardan olib tashlash", callback_data=f"unsev_{kod}"
        ))
    else:
        markup.add(types.InlineKeyboardButton(
            "🤍 Sevimlilarga qo'shish", callback_data=f"sev_{kod}"
        ))
    
    # Orqaga tugma
    markup.add(types.InlineKeyboardButton(
        "🔙 Bosh menyu", callback_data="back_to_menu"
    ))

    try:
        bot.send_video(chat_id, kino['fayl_id'], caption=matn,
                       parse_mode="Markdown", reply_markup=markup)
    except:
        bot.send_message(chat_id, matn, parse_mode="Markdown", reply_markup=markup)
    return True

def kanalga_post_yuborish(kod, kino_nomi, tavsif, media_id, media_turi):
    """Kanalga qisqa post yuborish (Tomosha qilish tugmasi bilan)"""
    matn = f"🎬 *{kino_nomi}*\n\n📝 {tavsif}"
    markup = types.InlineKeyboardMarkup()

markup.add(types.InlineKeyboardButton(
        "▶️ Tomosha qilish",
        url=f"https://t.me/{BOT_USERNAME}?start=kino_{kod}"
    ))
    try:
        if media_turi == "video":
            bot.send_video(CHANNEL_ID, media_id, caption=matn,
                           parse_mode="Markdown", reply_markup=markup)
        else:
            bot.send_photo(CHANNEL_ID, media_id, caption=matn,
                           parse_mode="Markdown", reply_markup=markup)
        return True
    except Exception as e:
        print(f"Kanalga xatolik: {e}")
        return False

# ============================================================
#   KLAVIATURALAR
# ============================================================

def bosh_menu(user_id=None):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("🔍 Kino Qidirish"),
        types.KeyboardButton("⭐ Top Kinolar")
    )
    markup.add(
        types.KeyboardButton("❤️ Sevimli Kinolarim"),
        types.KeyboardButton("📊 Statistika")
    )
    markup.add(
        types.KeyboardButton("📞 Aloqa")
    )
    # Admin tugma faqat admin/egasiga ko'rinadi
    if user_id and admin_tekshirish(user_id):
        markup.add(types.KeyboardButton("👑 Admin Panel"))
    return markup

def admin_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("➕ Kino Qo'shish"),
        types.KeyboardButton("🗑 Kino O'chirish")
    )
    markup.add(
        types.KeyboardButton("📋 Kinolar Ro'yxati"),
        types.KeyboardButton("📢 Xabar Yuborish")
    )
    # Adminlar boshqaruvi faqat egasiga
    markup.add(
        types.KeyboardButton("👥 Adminlar"),
        types.KeyboardButton("📊 Statistika")
    )
    markup.add(
        types.KeyboardButton("🔙 Foydalanuvchi Menyu")
    )
    return markup

def kino_ochirish_inline(kod):
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("🗑 Ha, O'chirish", callback_data=f"del_{kod}"),
        types.InlineKeyboardButton("❌ Bekor", callback_data="bekor_ochir")
    )
    return markup

# ============================================================
#   /start — deep link qo'llab-quvvatlash
# ============================================================

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    foydalanuvchi_qoshish(user_id)

    # Deep link: /start kino_101
    args = message.text.split()
    if len(args) > 1 and args[1].startswith("kino_"):
        kod = args[1][5:]
        if not barcha_kanallarga_obuna(user_id):
            _obuna_talab_qil(user_id, kod)
            return
        kino_yuborish(user_id, kod, user_id)
        return

    if not barcha_kanallarga_obuna(user_id):
        _obuna_talab_qil(user_id)
        return

    bot.send_message(
        user_id,
        WELCOME_TEXT,
        parse_mode="Markdown",
        reply_markup=bosh_menu(user_id)
    )

def _obuna_talab_qil(user_id, kino_kod=None):
    """Obuna bo'lmagan foydalanuvchiga xabar"""
    markup = types.InlineKeyboardMarkup()
    for kanal in MAJBURIY_KANALLAR:
        markup.add(types.InlineKeyboardButton(
            f"📢 {kanal} ga o'tish",
            url=f"https://t.me/{kanal.replace('@', '')}"
        ))
    cb_data = f"obuna_tekshir_{kino_kod}" if kino_kod else "obuna_tekshir"
    markup.add(types.InlineKeyboardButton("✅ Obuna Bo'ldim", callback_data=cb_data))
    bot.send_message(
        user_id,
        "⚠️ *Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling!*",
        parse_mode="Markdown",
        reply_markup=markup
    )

# ============================================================
#   ALOQA (TO'G'RILANGAN)
# ============================================================

@bot.message_handler(func=lambda m: m.text == "📞 Aloqa")
def aloqa(message):
    bot.send_message(
        message.chat.id,
        "📞 *Aloqa* 📞\n\nSavol va takliflar uchun:\n👤 @Toshpolatov_Jasur",
        parse_mode="Markdown"
    )

# ============================================================
#   ADMIN PANEL TUGMA
# ============================================================

@bot.message_handler(func=lambda m: m.text == "👑 Admin Panel")
def admin_panel(message):
    if not admin_tekshirish(message.from_user.id):
        bot.send_message(message.chat.id, "⛔ Sizda ruxsat yo'q!")
        return
    bot.send_message(
        message.chat.id,
        "👑 *Admin Panel*\n\nQuyidagi amallardan birini tanlang:",
        parse_mode="Markdown",
        reply_markup=admin_menu()
    )

@bot.message_handler(commands=['admin'])
def admin_command(message):
    if admin_tekshirish(message.from_user.id):
        admin_panel(message)
    else:
        bot.send_message(message.chat.id, "⛔ Sizda ruxsat yo'q!")

# ============================================================
#   ADMINLAR BOSHQARUVI
# ============================================================

@bot.message_handler(func=lambda m: m.text == "👥 Adminlar")
def adminlar_panel(message):
    if not egami(message.from_user.id):
        bot.send_message(message.chat.id, "⛔ Bu bo'lim faqat bot egasiga!")
        return

    db = db_yuklash()
    adminlar = db.get("adminlar", [])

    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("➕ Admin Qo'shish", callback_data="admin_qosh"),
        types.InlineKeyboardButton("🗑 Admin O'chirish", callback_data="admin_ochir")
    )

    if adminlar:
        matn = "👥 *Adminlar ro'yxati:*\n\n"
        for uid in adminlar:
            matn += f"• {uid}\n"
    else:
        matn = "👥 *Adminlar ro'yxati bo'sh*"

    bot.send_message(message.chat.id, matn, parse_mode="Markdown", reply_markup=markup)

# ============================================================
#   KINO QIDIRISH
# ============================================================

@bot.message_handler(func=lambda m: m.text == "🔍 Kino Qidirish")
def kino_qidirish(message):
    qidirish_turi[message.from_user.id] = True
    msg = bot.send_message(
        message.chat.id,
        "🔍 *Kino Qidirish*\n\n"
        "📌 Kino *kodini* yoki *nomini* yozing:\n\n"
        "💡 Misol: 101 yoki Titanik\n\n"
        "❌ Bekor qilish: /bekor",
        parse_mode="Markdown"
    )
    bot.register_next_step_handler(msg, qidirish_natija)

def qidirish_natija(message):
    if message.text and message.text.strip() == "/bekor":
        qidirish_turi.pop(message.from_user.id, None)
        bot.send_message(message.chat.id, "❌ Bekor qilindi",
                         reply_markup=bosh_menu(message.from_user.id))
        return

    sorov = message.text.strip() if message.text else ""

    if sorov.isdigit():
        kino = kino_olish(sorov)
        if kino:
            qidirish_turi.pop(message.from_user.id, None)
            kino_yuborish(message.chat.id, sorov, message.from_user.id)
            return
        else:
            bot.send_message(
                message.chat.id,
                f"❌ *{sorov}* kodli kino topilmadi! Nom bo'yicha qidirilmoqda...",
                parse_mode="Markdown"
            )

    topilgan = nom_bilan_qidirish(sorov)

    if not topilgan:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton(
            "🔄 Qayta Qidirish", callback_data="qayta_qidirish"
        ))
        bot.send_message(
            message.chat.id,
            f"😔 *'{sorov}'* bo'yicha hech narsa topilmadi!\n\n"
            "💡 Kino kodini yoki nomini to'g'ri yozing",
            parse_mode="Markdown",
            reply_markup=markup
        )
        qidirish_turi.pop(message.from_user.id, None)
        return

    if len(topilgan) == 1:
        qidirish_turi.pop(message.from_user.id, None)
        kino_yuborish(message.chat.id, topilgan[0][0], message.from_user.id)

else:
        matn = f"🔍 *'{sorov}'* bo'yicha {len(topilgan)} ta kino topildi:\n\n"
        markup = types.InlineKeyboardMarkup(row_width=1)
        for kod, kino in topilgan[:10]:
            matn += f"🎥 {kod} — *{kino['nomi']}*\n"
            markup.add(types.InlineKeyboardButton(
                f"🎬 {kino['nomi']}",
                callback_data=f"ol_{kod}"
            ))
        bot.send_message(message.chat.id, matn, parse_mode="Markdown", reply_markup=markup)
        qidirish_turi.pop(message.from_user.id, None)

@bot.message_handler(func=lambda m: m.text and m.text.strip().isdigit())
def raqam_handler(message):
    if message.from_user.id not in qidirish_turi:
        kino_yuborish(message.chat.id, message.text.strip(), message.from_user.id)

# ============================================================
#   TOP KINOLAR
# ============================================================

@bot.message_handler(func=lambda m: m.text == "⭐ Top Kinolar")
def top_kinolar(message):
    kinolar = barcha_kinolar()
    if not kinolar:
        bot.send_message(message.chat.id, "📭 Hozircha kinolar yo'q")
        return
    saralangan = sorted(kinolar.items(), key=lambda x: x[1]['korishlar'], reverse=True)[:10]
    matn = "⭐ *Top 10 Kino:*\n\n"
    markup = types.InlineKeyboardMarkup(row_width=1)
    for i, (kod, kino) in enumerate(saralangan, 1):
        matn += f"{i}. {kod} — *{kino['nomi']}* 👁 {kino['korishlar']}\n"
        markup.add(types.InlineKeyboardButton(
            f"🎬 {i}. {kino['nomi']}",
            callback_data=f"ol_{kod}"
        ))
    bot.send_message(message.chat.id, matn, parse_mode="Markdown", reply_markup=markup)

# ============================================================
#   SEVIMLI KINOLAR
# ============================================================

@bot.message_handler(func=lambda m: m.text == "❤️ Sevimli Kinolarim")
def sevimli_kinolar_handler(message):
    user_id = message.from_user.id
    kodlar = sevimli_kinolar(user_id)

    if not kodlar:
        bot.send_message(
            message.chat.id,
            "❤️ *Sevimli Kinolarim*\n\n"
            "Hozircha sevimli kinolar yo'q.\n\n"
            "💡 Kino tagidagi *🤍 Sevimlilarga qo'shish* tugmasini bosing!",
            parse_mode="Markdown"
        )
        return

    matn = "❤️ *Sevimli Kinolarim:*\n\n"
    markup = types.InlineKeyboardMarkup(row_width=1)
    for kod in kodlar:
        kino = kino_olish(kod)
        if kino:
            matn += f"🎬 {kod} — *{kino['nomi']}*\n"
            markup.add(types.InlineKeyboardButton(
                f"▶️ {kino['nomi']}",
                callback_data=f"ol_{kod}"
            ))
    markup.add(types.InlineKeyboardButton(
        "🗑 Barcha sevimlilarni tozalash", callback_data="clear_favorites"
    ))
    bot.send_message(message.chat.id, matn, parse_mode="Markdown", reply_markup=markup)

# ============================================================
#   STATISTIKA
# ============================================================

@bot.message_handler(func=lambda m: m.text == "📊 Statistika")
def statistika_handler(message):
    stat = statistika()
    bot.send_message(
        message.chat.id,
        f"📊 *Bot Statistikasi*\n\n"
        f"🎬 Kinolar soni: *{stat['kinolar']}*\n"
        f"👥 Foydalanuvchilar: *{stat['foydalanuvchilar']}*\n"
        f"👑 Adminlar: *{stat['adminlar']}*",
        parse_mode="Markdown"
    )

# ============================================================
#   KINO QO'SHISH (YANGI JARAYON)
#   1. Kino nomi
#   2. Kino kodi
#   3. To'liq video + tavsif
#   4. Video/rasm (kanal uchun)
# ============================================================

@bot.message_handler(func=lambda m: m.text == "➕ Kino Qo'shish")
def kino_qoshish_start(message):
    if not admin_tekshirish(message.from_user.id):

bot.send_message(message.chat.id, "⛔ Bu amal uchun admin huquqi kerak!")
        return
    msg = bot.send_message(
        message.chat.id,
        "🎬 *Kino Qo'shish — 1/4*\n\n"
        "📌 Kino *nomini* kiriting:\n\n"
        "❌ Bekor qilish: /bekor",
        parse_mode="Markdown"
    )
    bot.register_next_step_handler(msg, _nom)

def _nom(message):
    if message.text == "/bekor":
        bot.send_message(message.chat.id, "❌ Bekor qilindi", reply_markup=admin_menu())
        return
    kino_data[message.from_user.id] = {"nomi": message.text}
    msg = bot.send_message(
        message.chat.id,
        "🎬 *Kino Qo'shish — 2/4*\n\n"
        "🔢 Kino *kodini* kiriting:\n\n"
        "💡 Masalan: 101\n\n"
        "❌ Bekor qilish: /bekor",
        parse_mode="Markdown"
    )
    bot.register_next_step_handler(msg, _kod_kirish)

def _kod_kirish(message):
    if message.text == "/bekor":
        bot.send_message(message.chat.id, "❌ Bekor qilindi", reply_markup=admin_menu())
        return
    uid = message.from_user.id
    kod = message.text.strip()
    
    if kino_olish(kod):
        bot.send_message(
            message.chat.id,
            f"⚠️ *{kod}* kodli kino allaqachon mavjud! Boshqa kod kiriting:",
            parse_mode="Markdown"
        )
        bot.register_next_step_handler(message, _kod_kirish)
        return
    
    kino_data[uid]["kod"] = kod
    msg = bot.send_message(
        message.chat.id,
        "🎬 *Kino Qo'shish — 3/4*\n\n"
        "🎥 *To'liq kino videosini* yuboring:\n\n"
        "💡 Shu bilan birga *tavsif* ham yozishingiz mumkin\n"
        "📝 Tavsif video caption sifatida yuboriladi\n\n"
        "❌ Bekor qilish: /bekor",
        parse_mode="Markdown"
    )
    bot.register_next_step_handler(msg, _video)

def _video(message):
    if message.text == "/bekor":
        bot.send_message(message.chat.id, "❌ Bekor qilindi", reply_markup=admin_menu())
        return
    
    uid = message.from_user.id
    
    if not message.video:
        bot.send_message(message.chat.id, "❌ Iltimos, to'liq kino videosini yuboring!")
        bot.register_next_step_handler(message, _video)
        return
    
    # Video file_id ni olish
    kino_data[uid]["fayl_id"] = message.video.file_id
    
    # Tavsifni olish (caption dan)
    tavsif = message.caption if message.caption else "Tavsif mavjud emas"
    kino_data[uid]["tavsif"] = tavsif
    
    msg = bot.send_message(
        message.chat.id,
        "🎬 *Kino Qo'shish — 4/4 (Oxirgi qadam)*\n\n"
        "📢 *Kanalga yuboriladigan* qisqa video yoki rasm yuboring:\n\n"
        "💡 Bu media kanalda e'lon qilinadi\n"
        "📝 Foydalanuvchilar *Tomosha qilish* tugmasini bosadi\n\n"
        "❌ Bekor qilish: /bekor",
        parse_mode="Markdown"
    )
    bot.register_next_step_handler(msg, _kanal_media)

def _kanal_media(message):
    if message.text == "/bekor":
        bot.send_message(message.chat.id, "❌ Bekor qilindi", reply_markup=admin_menu())
        return
    
    uid = message.from_user.id
    data = kino_data.get(uid)
    
    if not data:
        bot.send_message(message.chat.id, "❌ Xatolik! Qaytadan boshlang", reply_markup=admin_menu())
        return

    # Kanal mediasini aniqlash
    if message.video:
        media_id = message.video.file_id
        media_turi = "video"
    elif message.photo:
        media_id = message.photo[-1].file_id
        media_turi = "photo"
    else:
        bot.send_message(message.chat.id, "❌ Iltimos, video yoki rasm yuboring!")
        bot.register_next_step_handler(message, _kanal_media)
        return

    # Kinoni DB ga saqlash
    kino_qoshish(
        kod=data["kod"],
        nomi=data["nomi"],
        tavsif=data["tavsif"],
        fayl_id=data["fayl_id"],
        kanal_media_id=media_id,
        kanal_media_turi=media_turi
    )

    # Kanalga post yuborish
    muvaffaqiyat = kanalga_post_yuborish(
        kod=data["kod"],
        kino_nomi=data["nomi"],
        tavsif=data["tavsif"],
        media_id=media_id,
        media_turi=media_turi
    )

kanal_holat = "✅ Kanalga yuborildi!" if muvaffaqiyat else "⚠️ Kanalga yuborishda xato!"

    bot.send_message(
        message.chat.id,
        f"✅ *{data['nomi']}* kino muvaffaqiyatli qo'shildi!\n\n"
        f"📌 Kino kodi: {data['kod']}\n"
        f"📢 {kanal_holat}\n\n"
        f"📝 Tavsif: {data['tavsif'][:100]}...",
        parse_mode="Markdown",
        reply_markup=admin_menu()
    )
    
    kino_data.pop(uid, None)

# ============================================================
#   KINO O'CHIRISH
# ============================================================

@bot.message_handler(func=lambda m: m.text == "🗑 Kino O'chirish")
def kino_ochirish_start(message):
    if not admin_tekshirish(message.from_user.id):
        return
    kinolar = barcha_kinolar()
    if not kinolar:
        bot.send_message(message.chat.id, "📭 O'chirish uchun kinolar yo'q")
        return

    matn = "🗑 *Kino O'chirish*\n\nQaysi kino kodini o'chirmoqchisiz?\n\n"
    for kod, kino in list(kinolar.items())[:30]:
        matn += f"🎥 {kod} — {kino['nomi']}\n"

    msg = bot.send_message(message.chat.id, matn, parse_mode="Markdown")
    bot.register_next_step_handler(msg, kino_ochirish_tasdiqlash)

def kino_ochirish_tasdiqlash(message):
    if not admin_tekshirish(message.from_user.id):
        return
    kod = message.text.strip()
    kino = kino_olish(kod)
    if not kino:
        bot.send_message(
            message.chat.id,
            f"❌ *{kod}* kodli kino topilmadi!",
            parse_mode="Markdown",
            reply_markup=admin_menu()
        )
        return
    bot.send_message(
        message.chat.id,
        f"⚠️ *Tasdiqlash*\n\n"
        f"🎬 *{kino['nomi']}*\n"
        f"📌 Kod: {kod}\n\n"
        f"Haqiqatan ham o'chirmoqchimisiz?",
        parse_mode="Markdown",
        reply_markup=kino_ochirish_inline(kod)
    )

# ============================================================
#   KINOLAR RO'YXATI
# ============================================================

@bot.message_handler(func=lambda m: m.text == "📋 Kinolar Ro'yxati")
def admin_kinolar(message):
    if not admin_tekshirish(message.from_user.id):
        return
    kinolar = barcha_kinolar()
    if not kinolar:
        bot.send_message(message.chat.id, "📭 Hozircha kinolar yo'q")
        return
    matn = "📋 *Kinolar Ro'yxati:*\n\n"
    for kod, kino in kinolar.items():
        matn += f"🎥 {kod} — *{kino['nomi']}* 👁 {kino['korishlar']}\n"
    for i in range(0, len(matn), 4000):
        bot.send_message(message.chat.id, matn[i:i+4000], parse_mode="Markdown")

# ============================================================
#   XABAR YUBORISH (TO'G'RILANGAN)
# ============================================================

@bot.message_handler(func=lambda m: m.text == "📢 Xabar Yuborish")
def xabar_start(message):
    if not admin_tekshirish(message.from_user.id):
        bot.send_message(message.chat.id, "⛔ Bu amal uchun admin huquqi kerak!")
        return
    
    msg = bot.send_message(
        message.chat.id,
        "📢 *Xabar Yuborish*\n\n"
        "Barcha foydalanuvchilarga yuboriladigan xabarni yuboring:\n\n"
        "⚠️ Xabar *Markdown* formatida bo'lishi mumkin\n"
        "❌ Bekor qilish: /bekor",
        parse_mode="Markdown"
    )
    bot.register_next_step_handler(msg, xabar_yuborish)

def xabar_yuborish(message):
    if message.text == "/bekor":
        bot.send_message(message.chat.id, "❌ Bekor qilindi", reply_markup=admin_menu())
        return
    
    foydalanuvchilar = barcha_foydalanuvchilar()
    
    if not foydalanuvchilar:
        bot.send_message(message.chat.id, "❌ Hozircha hech qanday foydalanuvchi yo'q!", reply_markup=admin_menu())
        return
    
    # Yuborish boshlanganini bildirish
    status_msg = bot.send_message(
        message.chat.id,

f"📢 Xabar yuborish boshlandi...\n👥 Jami foydalanuvchilar: {len(foydalanuvchilar)}"
    )
    
    yuborildi = 0
    xato = 0
    
    for uid in foydalanuvchilar:
        try:
            bot.send_message(uid, f"📢 *Yangilik:*\n\n{message.text}", parse_mode="Markdown")
            yuborildi += 1
            time.sleep(0.05)  # Flood wait oldini olish uchun
        except Exception as e:
            xato += 1
            print(f"Xato {uid} ga yuborishda: {e}")
    
    # Natijani yangilash
    bot.edit_message_text(
        f"✅ *Xabar yuborish yakunlandi!*\n\n"
        f"📤 Muvaffaqiyatli: *{yuborildi}*\n"
        f"❌ Xato: *{xato}*\n"
        f"👥 Jami: *{len(foydalanuvchilar)}*",
        chat_id=message.chat.id,
        message_id=status_msg.message_id,
        parse_mode="Markdown"
    )

# ============================================================
#   ORQAGA
# ============================================================

@bot.message_handler(func=lambda m: m.text == "🔙 Foydalanuvchi Menyu")
def orqaga(message):
    bot.send_message(
        message.chat.id,
        "🏠 Asosiy menyu",
        reply_markup=bosh_menu(message.from_user.id)
    )

# ============================================================
#   CALLBACK QUERY HANDLERLARI
# ============================================================

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    uid  = call.from_user.id
    chat = call.message.chat.id
    mid  = call.message.message_id

    # Obuna tekshirish
    if call.data == "obuna_tekshir":
        if barcha_kanallarga_obuna(uid):
            bot.answer_callback_query(call.id, "✅ Xush kelibsiz!")
            bot.delete_message(chat, mid)
            foydalanuvchi_qoshish(uid)
            bot.send_message(uid, WELCOME_TEXT, parse_mode="Markdown",
                             reply_markup=bosh_menu(uid))
        else:
            bot.answer_callback_query(call.id, "❌ Hali obuna bo'lmadingiz!", show_alert=True)

    elif call.data.startswith("obuna_tekshir_"):
        kod = call.data[14:]
        if barcha_kanallarga_obuna(uid):
            bot.answer_callback_query(call.id, "✅ Xush kelibsiz!")
            bot.delete_message(chat, mid)
            foydalanuvchi_qoshish(uid)
            kino_yuborish(uid, kod, uid)
        else:
            bot.answer_callback_query(call.id, "❌ Hali obuna bo'lmadingiz!", show_alert=True)

    # Kino olish
    elif call.data.startswith("ol_"):
        kod = call.data[3:]
        bot.answer_callback_query(call.id, "⏳ Yuklanmoqda...")
        kino_yuborish(chat, kod, uid)

    # Bosh menyu
    elif call.data == "back_to_menu":
        bot.answer_callback_query(call.id)
        bot.delete_message(chat, mid)
        bot.send_message(chat, "🏠 Asosiy menyu", reply_markup=bosh_menu(uid))

    # Kino o'chirish
    elif call.data.startswith("del_"):
        kod = call.data[4:]
        nomi = kino_ochirish_db(kod)
        if nomi:
            bot.answer_callback_query(call.id, "✅ O'chirildi!")
            bot.edit_message_text(
                f"🗑 *{nomi}* (kod: {kod}) o'chirildi!",
                chat, mid, parse_mode="Markdown"
            )
        else:
            bot.answer_callback_query(call.id, "❌ Kino topilmadi")

    elif call.data == "bekor_ochir":
        bot.answer_callback_query(call.id, "❌ Bekor qilindi")
        bot.edit_message_text("❌ O'chirish bekor qilindi.", chat, mid)

    # Qayta qidirish
    elif call.data == "qayta_qidirish":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(chat, "🔍 Kino kodini yoki nomini yozing:")
        bot.register_next_step_handler(msg, qidirish_natija)

    # Sevimli qo'shish
    elif call.data.startswith("sev_"):
        kod = call.data[4:]
        if sevimliga_qoshish(uid, kod):

bot.answer_callback_query(call.id, "❤️ Sevimlilarga qo'shildi!")
            new_markup = types.InlineKeyboardMarkup(row_width=2)
            new_markup.add(types.InlineKeyboardButton(
                "❤️ Sevimlilardan olib tashlash", callback_data=f"unsev_{kod}"
            ))
            new_markup.add(types.InlineKeyboardButton(
                "🔙 Bosh menyu", callback_data="back_to_menu"
            ))
            try:
                bot.edit_message_reply_markup(chat, mid, reply_markup=new_markup)
            except:
                pass
        else:
            bot.answer_callback_query(call.id, "Allaqachon sevimlilarda bor!")

    # Sevimlilardan olib tashlash
    elif call.data.startswith("unsev_"):
        kod = call.data[6:]
        if sevimlilardan_ochirish(uid, kod):
            bot.answer_callback_query(call.id, "💔 Sevimlilardan olib tashlandi")
            new_markup = types.InlineKeyboardMarkup(row_width=2)
            new_markup.add(types.InlineKeyboardButton(
                "🤍 Sevimlilarga qo'shish", callback_data=f"sev_{kod}"
            ))
            new_markup.add(types.InlineKeyboardButton(
                "🔙 Bosh menyu", callback_data="back_to_menu"
            ))
            try:
                bot.edit_message_reply_markup(chat, mid, reply_markup=new_markup)
            except:
                pass
        else:
            bot.answer_callback_query(call.id, "Sevimlilar ro'yxatida yo'q")

    # Sevimlilarni tozalash
    elif call.data == "clear_favorites":
        db = db_yuklash()
        uid_str = str(uid)
        if uid_str in db.get("sevimlilar", {}):
            db["sevimlilar"][uid_str] = []
            db_saqlash(db)
            bot.answer_callback_query(call.id, "✅ Barcha sevimli kinolar tozalandi!")
            bot.edit_message_text(
                "❤️ *Sevimli Kinolarim*\n\nSevimli kinolar ro'yxati tozalandi!",
                chat, mid, parse_mode="Markdown"
            )
        else:
            bot.answer_callback_query(call.id, "Sevimli kinolar ro'yxati allaqachon bo'sh")

    # Admin qo'shish
    elif call.data == "admin_qosh":
        if not egami(uid):
            bot.answer_callback_query(call.id, "⛔ Ruxsat yo'q!")
            return
        bot.answer_callback_query(call.id)
        msg = bot.send_message(
            chat,
            "➕ *Admin qo'shish*\n\n"
            "Yangi admin Telegram *ID sini* kiriting:\n"
            "(Foydalanuvchi ID sini @userinfobot orqali bilib olish mumkin)\n\n"
            "❌ Bekor: /bekor",
            parse_mode="Markdown"
        )
        bot.register_next_step_handler(msg, _admin_qosh)

    elif call.data == "admin_ochir":
        if not egami(uid):
            bot.answer_callback_query(call.id, "⛔ Ruxsat yo'q!")
            return
        bot.answer_callback_query(call.id)
        db = db_yuklash()
        adminlar = db.get("adminlar", [])
        if not adminlar:
            bot.send_message(chat, "👥 Adminlar ro'yxati bo'sh")
            return
        matn = "🗑 *Admin o'chirish*\n\nQaysi admin ID sini o'chirmoqchisiz?\n\n"
        for a in adminlar:
            matn += f"• {a}\n"
        msg = bot.send_message(chat, matn, parse_mode="Markdown")
        bot.register_next_step_handler(msg, _admin_ochir)

def _admin_qosh(message):
    if message.text == "/bekor":
        bot.send_message(message.chat.id, "❌ Bekor", reply_markup=admin_menu())
        return
    try:
        new_admin_id = int(message.text.strip())
    except ValueError:
        bot.send_message(message.chat.id, "❌ Noto'g'ri ID! Faqat raqam kiriting.")
        return
    if new_admin_id == OWNER_ID:
        bot.send_message(message.chat.id, "⚠️ Bu bot egasining ID si!")
        return
    if admin_qoshish_db(new_admin_id):
        bot.send_message(
            message.chat.id,

f"✅ *{new_admin_id}* admin qilib qo'shildi!",
            parse_mode="Markdown",
            reply_markup=admin_menu()
        )
        try:
            bot.send_message(
                new_admin_id,
                "👑 Siz botga *admin* sifatida qo'shildingiz!\n\n"
                "Admin paneliga kirish uchun *👑 Admin Panel* tugmasini bosing.\n"
                "Yoki /admin buyrug'ini yozing.",
                parse_mode="Markdown",
                reply_markup=bosh_menu(new_admin_id)
            )
        except:
            pass
    else:
        bot.send_message(message.chat.id, "⚠️ Bu foydalanuvchi allaqachon admin!")

def _admin_ochir(message):
    if message.text == "/bekor":
        bot.send_message(message.chat.id, "❌ Bekor", reply_markup=admin_menu())
        return
    try:
        del_id = int(message.text.strip())
    except ValueError:
        bot.send_message(message.chat.id, "❌ Noto'g'ri ID!")
        return
    if admin_ochirish_db(del_id):
        bot.send_message(
            message.chat.id,
            f"✅ *{del_id}* adminlikdan olib tashlandi!",
            parse_mode="Markdown",
            reply_markup=admin_menu()
        )
    else:
        bot.send_message(message.chat.id, "❌ Bu ID adminlar ro'yxatida yo'q!")

# ============================================================
#   BOTNI ISHGA TUSHIRISH
# ============================================================

if name == "main":
    print("=" * 50)
    print("🎬  KINO BOT v4.1 ISHGA TUSHDI!")
    print("=" * 50)
    print(f"  Owner ID : {OWNER_ID}")
    print(f"  Kanal    : {CHANNEL_ID}")
    print(f"  Bot      : @{BOT_USERNAME}")
    print("  To'xtatish: Ctrl + C")
    print("=" * 50)
    bot.infinity_polling()