import os
import logging
import threading
import subprocess
import re
import sys
import asyncio
import signal
import time
import json
import base64
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler

# --- ♡ DEVA LOVES DEVI | KEEP ALIVE ♡ ---
app = Flask(__name__)

@app.route('/')
def home():
    return "♡ 𝐃𝐄𝐕𝐀 × 𝐃𝐄𝐕𝐈 ♡  |  💗 𝐋𝐎𝐕𝐄 𝐒𝐘𝐒𝐓𝐄𝐌 𝐎𝐍𝐋𝐈𝐍𝐄"

def run_flask():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "10000")), debug=False, threaded=True)

def keep_alive():
    t = threading.Thread(target=run_flask)
    t.daemon = True
    t.start()

# --- 💗 DEVA LOVES DEVI | BOT LOGIC 💗 ---
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ♡ Add your Telegram bot token and private password below.
TOKEN = os.environ.get("9253645973:AAFHaCn69NKAT93NBwrkDbLgbLYocawWzFY", "").strip()
OWNER_ID = int(os.environ.get("8815643666", "0"))
PASSWORD = os.environ.get("デーヴァ パパ", "")
MENU_MEDIA_FILE = "menu_media.json"

# ♡ Encoded DEVA × DEVI watermark; decoded at runtime.
_WATERMARK_B64 = "4pmhIPCdkIPwnZCE8J2QlfCdkIAg8J2Qi/CdkI7wnZCV8J2QhPCdkJIg8J2Qg/CdkITwnZCV8J2QiCDimaE="
WATERMARK = base64.b64decode(_WATERMARK_B64).decode("utf-8")

def add_watermark(text):
    text = str(text)
    if WATERMARK not in text:
        return f"{text}\n\n{WATERMARK}"
    return text

def load_menu_media():
    try:
        with open(MENU_MEDIA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return {"video": data.get("video"), "image": data.get("image")}
    except (OSError, ValueError, TypeError):
        return {"video": None, "image": None}

menu_media = load_menu_media()

def save_menu_media():
    with open(MENU_MEDIA_FILE, "w", encoding="utf-8") as f:
        json.dump(menu_media, f, ensure_ascii=False, indent=2)

async def reply_menu(update, context, text, main=False, **kwargs):
    # Every menu panel receives the decoded watermark.
    text = add_watermark(text)
    # Main menu uses the configured video; other menu panels use the configured image.
    if main and menu_media.get("video"):
        await update.message.reply_video(menu_media["video"], caption=text, **kwargs)
    elif not main and menu_media.get("image"):
        await update.message.reply_photo(menu_media["image"], caption=text, **kwargs)
    else:
        await update.message.reply_text(text, **kwargs)

async def set_menu_media(update: Update, context: ContextTypes.DEFAULT_TYPE, media_type: str):
    user_id = update.effective_user.id
    if user_id != OWNER_ID:
        await update.message.reply_text(add_watermark("🔒 𝐎𝐖𝐍𝐄𝐑 𝐎𝐍𝐋𝐘 — Only 𝐃𝐄𝐕𝐀 can change our menu media. ♡"))
        return
    replied = update.message.reply_to_message
    if not replied:
        await update.message.reply_text(add_watermark(f"↩️ Reply to a {media_type} with /set{media_type} 💗"))
        return
    if media_type == "vid":
        if not replied.video:
            await update.message.reply_text(add_watermark("🎬 𝐃𝐄𝐀𝐑 𝐃𝐄𝐕𝐀, reply directly to a video. ♡"))
            return
        menu_media["video"] = replied.video.file_id
        label = "♡ 𝐇𝐎𝐌𝐄 𝐌𝐄𝐍𝐔 𝐕𝐈𝐃𝐄𝐎"
    else:
        if not replied.photo:
            await update.message.reply_text(add_watermark("🖼️ 𝐃𝐄𝐀𝐑 𝐃𝐄𝐕𝐀, reply directly to a picture. ♡"))
            return
        menu_media["image"] = replied.photo[-1].file_id
        label = "♡ 𝐋𝐎𝐕𝐄 𝐏𝐀𝐍𝐄𝐋 𝐈𝐌𝐀𝐆𝐄"
    save_menu_media()
    await update.message.reply_text(add_watermark(f"✅ {label} updated successfully! 💗"))

# Store running processes: {user_id: [process_info, ...]}
running_scripts = {}
# Store approved users: {user_id: True}
approved_users = {}

def scan_python_dependencies(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        imports = re.findall(r'^(?:from|import)\s+([a-zA-Z0-9_]+)', content, re.MULTILINE)
        return list(set(imports))
    except Exception as e:
        logger.error(f"Error scanning python deps: {e}")
        return []

def scan_js_dependencies(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        requires = re.findall(r'require\([\'"](.+?)[\'"]\)', content)
        imports = re.findall(r'from\s+[\'"](.+?)[\'"]', content)
        return list(set(requires + imports))
    except Exception as e:
        logger.error(f"Error scanning js deps: {e}")
        return []

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != OWNER_ID and user_id not in approved_users:
        await update.message.reply_text(add_watermark("🔐 𝐏𝐑𝐈𝐕𝐀𝐓𝐄 𝐀𝐂𝐂𝐄𝐒𝐒 ♡\nPlease enter the password to unlock the love panel. 💗"))
        return

    user = update.effective_user
    welcome_text = (
        f"♡ 𝐃𝐄𝐕𝐀 𝐋𝐎𝐕𝐄𝐒 𝐃𝐄𝐕𝐈 ♡\n\n💗 Welcome, {user.first_name}! Stay lovely. ♡\n\n"
        f"🆔 𝐘𝐎𝐔𝐑 𝐈𝐃: {user.id}\n"
        f"🌸 𝐘𝐎𝐔𝐑 𝐔𝐒𝐄𝐑𝐍𝐀𝐌𝐄: @{user.username if user.username else 'Not set'}\n"
        f"💞 𝐌𝐄𝐌𝐁𝐄𝐑𝐒𝐇𝐈𝐏: 🆓 𝐅𝐑𝐄𝐄 𝐋𝐎𝐕𝐄\n"
        f"📂 𝐅𝐈𝐋𝐄𝐒 𝐔𝐏𝐋𝐎𝐀𝐃𝐄𝐃: 0 / 10\n\n"
        f"✨ Host Python (.py) or JavaScript (.js) files with a little love. ♡\n"
        f"Send a script or ZIP archive to get started. 💌\n\n"
        f"♡ 𝐂𝐇𝐎𝐎𝐒𝐄 𝐘𝐎𝐔𝐑 𝐎𝐏𝐓𝐈𝐎𝐍 𝐅𝐑𝐎𝐌 𝐓𝐇𝐄 𝐏𝐀𝐍𝐄𝐋 𝐁𝐄𝐋𝐎𝐖 ♡"
    )
    
    inline_keyboard = [[InlineKeyboardButton("💌 𝐃𝐄𝐕𝐀 × 𝐃𝐄𝐕𝐈 𝐔𝐏𝐃𝐀𝐓𝐄𝐒", url="https://t.me/devaowns")]]
    inline_markup = InlineKeyboardMarkup(inline_keyboard)
    
    reply_keyboard = [
        [KeyboardButton("💌 𝐔𝐩𝐥𝐨𝐚𝐝 𝐋𝐨𝐯𝐞 𝐅𝐢𝐥𝐞𝐬 ♡"), KeyboardButton("🧸 𝐌𝐲 𝐅𝐢𝐥𝐞𝐬 ˚₊‧")],
        [KeyboardButton("💓 𝐁𝐨𝐭 𝐇𝐞𝐚𝐫𝐭𝐛𝐞𝐚𝐭 ♡"), KeyboardButton("🌷 𝐋𝐨𝐯𝐞 𝐒𝐭𝐚𝐭𝐬 ♡")],
        [KeyboardButton("💬 𝐂𝐨𝐦𝐦𝐚𝐧𝐝 𝐂𝐨𝐫𝐧𝐞𝐫 ♡"), KeyboardButton("🫶 𝐂𝐨𝐧𝐭𝐚𝐜𝐭 𝐃𝐞𝐯𝐚 ♡")],
        [KeyboardButton("🩷 𝐒𝐭𝐨𝐩 𝐅𝐢𝐥𝐞 ˚₊‧")]
    ]
    reply_markup = ReplyKeyboardMarkup(reply_keyboard, resize_keyboard=True)
    
    await reply_menu(update, context, welcome_text, main=True, reply_markup=reply_markup)
    await reply_menu(update, context, "💗 𝐃𝐄𝐕𝐀 × 𝐃𝐄𝐕𝐈 𝐋𝐎𝐕𝐄 𝐏𝐀𝐍𝐄𝐋 💗\n\n🌷 Pick an option and let the magic begin. ♡", reply_markup=inline_markup)

async def clear_menu_media(update: Update, media_type: str):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text(add_watermark("🔒 𝐎𝐖𝐍𝐄𝐑 𝐎𝐍𝐋𝐘 — Only 𝐃𝐄𝐕𝐀 can change our menu media. ♡"))
        return
    menu_media[media_type] = None
    save_menu_media()
    label = "♡ 𝐇𝐎𝐌𝐄 𝐌𝐄𝐍𝐔 𝐕𝐈𝐃𝐄𝐎" if media_type == "video" else "♡ Other menu image"
    await update.message.reply_text(add_watermark(f"🗑️ {label} removed successfully. ♡"))

async def stop_script(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != OWNER_ID and user_id not in approved_users:
        await update.message.reply_text(add_watermark("🔒 𝐀𝐂𝐂𝐄𝐒𝐒 𝐋𝐎𝐂𝐊𝐄𝐃 ♡ — Enter the password first. 💗"))
        return

    scripts = running_scripts.get(user_id, [])
    
    if not scripts:
        await update.message.reply_text(add_watermark("🌸 No active files found. Upload a file to get started. ♡"))
        return
    
    script_to_stop = None
    if context.args:
        script_to_stop = context.args[0]
    
    if not script_to_stop:
        keyboard = []
        for i, s in enumerate(scripts):
            if s["proc"].poll() is None:
                keyboard.append([InlineKeyboardButton(f"🩷 𝐒𝐭𝐨𝐩 {s['name']} ♡", callback_data=f"stop_{i}")])
        
        if not keyboard:
            await update.message.reply_text(add_watermark("♡ All files are already stopped. 💗"))
            return
            
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(add_watermark("🩷 𝐂𝐡𝐨𝐨𝐬𝐞 𝐚 𝐅𝐢𝐥𝐞 𝐭𝐨 𝐒𝐭𝐨𝐩 ♡"), reply_markup=reply_markup)
    else:
        found = False
        for i, s in enumerate(scripts):
            if s["name"] == script_to_stop:
                found = True
                if s["proc"].poll() is None:
                    try:
                        # Windows friendly stop command
                        s["proc"].terminate()
                        s["log"].close()
                        await update.message.reply_text(add_watermark(f"✅ 🤍 Stopped `{script_to_stop}`."))
                    except Exception as e:
                        await update.message.reply_text(add_watermark(f"❌ Error stopping `{script_to_stop}`: {str(e)}"))
                else:
                    await update.message.reply_text(add_watermark(f"ℹ️ `{script_to_stop}` is already stopped."))
                break
        if not found:
            await update.message.reply_text(add_watermark(f"❌ Script `{script_to_stop}` not found."))

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = update.effective_user.id
    
    if user_id != OWNER_ID and user_id not in approved_users:
        await query.edit_message_text(text=add_watermark("🔒 𝐀𝐂𝐂𝐄𝐒𝐒 𝐋𝐎𝐂𝐊𝐄𝐃 ♡ — Enter the password first. 💗"))
        return

    if query.data.startswith('stop_'):
        index = int(query.data.split('_')[1])
        scripts = running_scripts.get(user_id, [])
        if 0 <= index < len(scripts):
            script = scripts[index]
            if script["proc"].poll() is None:
                try:
                    # Windows friendly stop command
                    script["proc"].terminate()
                    script["log"].close()
                    await query.edit_message_text(text=add_watermark(f"✅ 🤍 Stopped `{script['name']}`."))
                except Exception as e:
                    await query.edit_message_text(text=add_watermark(f"❌ Error stopping `{script['name']}`: {str(e)}"))
            else:
                await query.edit_message_text(text=add_watermark(f"ℹ️ `{script['name']}` is already stopped."))
        else:
            await query.edit_message_text(text=add_watermark("❌ Script index not found."))

async def install_module(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != OWNER_ID and user_id not in approved_users:
        await update.message.reply_text(add_watermark("🔒 𝐀𝐂𝐂𝐄𝐒𝐒 𝐋𝐎𝐂𝐊𝐄𝐃 ♡ — Enter the password first. 💗"))
        return

    if not context.args:
        await update.message.reply_text(add_watermark("💗 𝐔𝐒𝐀𝐆𝐄: /install <package_name> ♡"))
        return
    package = context.args[0]
    if package.lower() == "telegram":
        package = "python-telegram-bot"
        
    await update.message.reply_text(add_watermark(f"💗 Installing `{package}`... please wait ♡"))
    try:
        process = subprocess.run([sys.executable, "-m", "pip", "install", package, "--no-cache-dir"], capture_output=True, text=True)
        if process.returncode == 0:
            await update.message.reply_text(add_watermark(f"💞 Successfully installed `{package}`! ♡"))
        else:
            await update.message.reply_text(add_watermark(f"💔 Could not install `{package}`:\n`{process.stderr[:500]}`"))
    except Exception as e:
        await update.message.reply_text(add_watermark(f"💔 Something went wrong: {str(e)}"))

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text or ""
    user_id = update.effective_user.id
    
    if user_id != OWNER_ID and user_id not in approved_users:
        if text == PASSWORD:
            approved_users[user_id] = True
            await update.message.reply_text(add_watermark("💗 Password accepted! You are now approved. Send /start to open the love panel. ♡"))
        else:
            await update.message.reply_text(add_watermark("🔐 Incorrect password. Please try again to unlock access. ♡"))
        return

    if text in ("💌 𝐔𝐩𝐥𝐨𝐚𝐝 𝐋𝐨𝐯𝐞 𝐅𝐢𝐥𝐞𝐬 ♡", "📤 𝐔𝐏𝐋𝐎𝐀𝐃 𝐅𝐈𝐋𝐄𝐒", "𝐔𝐏𝐋𝐎𝐀𝐃 𝐅𝐈𝐋𝐄𝐒 🕊️", "𝐔𝐏𝐋𝐎𝐀𝐃 𝐅𝐈𝐋𝐄𝐒 🦢"):
        await reply_menu(update, context, "💌 𝐋𝐨𝐯𝐞𝐥𝐲 𝐅𝐢𝐥𝐞 𝐃𝐫𝐨𝐩 ♡\n\nSend a Python (.py), JavaScript (.js), or ZIP (.zip) file. 🌷")
    elif text == "🧸 𝐌𝐲 𝐅𝐢𝐥𝐞𝐬 ˚₊‧":
        scripts = running_scripts.get(user_id, [])
        if not scripts:
            await reply_menu(update, context, "🌸 No active files yet. Send a script to get started. ♡")
        else:
            status_msg = "🧸 𝐘𝐨𝐮𝐫 𝐅𝐢𝐥𝐞 𝐒𝐭𝐚𝐭𝐮𝐬 ♡\n"
            for s in scripts:
                status = "💚 Running" if s["proc"].poll() is None else "🤍 Stopped"
                status_msg += f"- {s['name']}: {status}\n"
            await reply_menu(update, context, status_msg)
    elif text == "💓 𝐁𝐨𝐭 𝐇𝐞𝐚𝐫𝐭𝐛𝐞𝐚𝐭 ♡":
        try:
            started = time.perf_counter()
            await context.bot.get_me()
            latency_ms = (time.perf_counter() - started) * 1000
            await reply_menu(update, context, f"💓 𝐇𝐞𝐚𝐫𝐭𝐛𝐞𝐚𝐭 𝐂𝐡𝐞𝐜𝐤 ♡\n\n🌐 Telegram API: {latency_ms:.0f} ms\n💚 Status: Online")
        except Exception as e:
            await update.message.reply_text(add_watermark(f"💔 Heartbeat test failed: {e}"))
    elif text in ("🌷 𝐋𝐨𝐯𝐞 𝐒𝐭𝐚𝐭𝐬 ♡", "📊 Statistics"):
        total = sum(len(v) for v in running_scripts.values())
        await reply_menu(update, context, f"🌷 𝐓𝐨𝐭𝐚𝐥 𝐅𝐢𝐥𝐞𝐬:  {total} ♡")
    elif text in ("💬 𝐂𝐨𝐦𝐦𝐚𝐧𝐝 𝐂𝐨𝐫𝐧𝐞𝐫 ♡", "📩 Send Command"):
        await reply_menu(update, context, "💌 This feature is still being prepared. Stay tuned. ♡")
    elif text in ("🫶 𝐂𝐨𝐧𝐭𝐚𝐜𝐭 𝐃𝐞𝐯𝐚 ♡", "📞 Contact Owner"):
        await reply_menu(update, context, "🫶 𝐂𝐨𝐧𝐭𝐚𝐜𝐭 𝐃𝐞𝐯𝐚 ♡: @devaowns ♡")
    elif text == "🩷 𝐒𝐭𝐨𝐩 𝐅𝐢𝐥𝐞 ˚₊‧":
        await stop_script(update, context)
    elif update.message.document:
        doc = update.message.document
        file_name = doc.file_name
        os.makedirs("downloads", exist_ok=True)
        file_path = os.path.join("downloads", file_name)
        
        msg = await update.message.reply_text(f"💌 Your file `{file_name}` is arriving... hold on, dear ♡")
        
        try:
            new_file = await context.bot.get_file(doc.file_id)
            await new_file.download_to_drive(file_path)
            
            await msg.edit_text(f"🪄 Checking `{file_name}` and its little helpers... ♡")
            deps = []
            if file_name.endswith('.py'):
                deps = scan_python_dependencies(file_path)
                cmd = [sys.executable, file_path]
                pkg_mgr = "pip"
            elif file_name.endswith('.js'):
                deps = scan_js_dependencies(file_path)
                cmd = ["node", "--max-old-space-size=512", file_path]
                pkg_mgr = "npm"
            elif file_name.endswith('.zip'):
                await msg.edit_text("📦 ZIP file received. ZIP extraction is not available in this version yet. ♡")
                return
            else:
                await msg.edit_text("💔 Unsupported file type. Please send a .py or .js file. ♡")
                return

            if deps:
                await msg.edit_text(f"🎀 Preparing {len(deps)} required packages with care... ♡")
                for dep in deps:
                    if dep == "telegram" and pkg_mgr == "pip":
                        dep = "python-telegram-bot"
                    try:
                        subprocess.run(([sys.executable, "-m", "pip", "install", dep, "--no-cache-dir"] if pkg_mgr == "pip" else ["npm", "install", dep]), capture_output=True, timeout=60)
                    except Exception as e:
                        logger.error(f"Failed to install {dep}: {e}")
            
                        await msg.edit_text(f"💞 Starting `{file_name}`... made with love ♡")
            
            # 1. Force UTF-8 Environment create karein
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            env["PYTHONLEGACYWINDOWSSTDIO"] = "utf-8"

            # 2. Log file ko UTF-8 me open karein (Ye zaroori hai Emojis ke liye)
            log_file = open(f"{file_path}.log", "w", encoding="utf-8", errors="ignore")
            
            # 3. Process start karte waqt 'env' aur 'encoding' pass karein
            proc = subprocess.Popen(
                cmd, 
                stdout=log_file, 
                stderr=log_file, 
                text=True, 
                start_new_session=True,
                env=env,              # Environment fix
                encoding='utf-8',     # Process encoding fix
                errors='replace'      # Agar koi corrupt character ho to crash na ho
            )
            
            if user_id not in running_scripts:

                running_scripts[user_id] = []
            running_scripts[user_id].append({"name": file_name, "proc": proc, "log": log_file})
            
            await asyncio.sleep(4)
            if proc.poll() is not None:
                log_file.close()
                # Encoding fix yahan bhi zaroori hai
                with open(f"{file_path}.log", "r", encoding="utf-8", errors="ignore") as f:

                    error_log = f.read()[-500:]
                await msg.edit_text(f"🥺 `{file_name}` could not start. Details:\n`{error_log}`")
            else:
                await msg.edit_text(f"💖 `{file_name}` is now hosted and running smoothly! ♡")
                
        except Exception as e:
            await msg.edit_text(f"🥺 File handling error: {str(e)}")
    else:
        await update.message.reply_text(add_watermark("🌷 Tap a lovely button below or send your `.py` / `.js` file. ♡"))


async def setup_command_menu(application):
    """Publish all supported commands in Telegram's command menu."""
    from telegram import BotCommand
    commands = [
        BotCommand("start", "💗 Open our lovely home panel ♡"),
        BotCommand("install", "🎀 Install a package with care ♡"),
        BotCommand("stop", "🩷 Stop a running file ♡"),
        BotCommand("setvid", "🎬 Set our home video ♡"),
        BotCommand("rmvid", "🥺 Remove home video ♡"),
        BotCommand("setimg", "🌸 Set our menu picture ♡"),
        BotCommand("rmimg", "🥺 Remove menu picture ♡"),
    ]
    await application.bot.set_my_commands(commands)


if __name__ == '__main__':
    if not TOKEN:
        raise SystemExit("💗 Please set your Telegram bot token in TOKEN near the top of this file. ♡")
    if not PASSWORD:
        raise SystemExit("Please set your private password in PASSWORD near the top of this file. ♡")
    keep_alive()
    application = ApplicationBuilder().token(TOKEN).connect_timeout(60).read_timeout(60).write_timeout(60).post_init(setup_command_menu).build()
    application.add_handler(CommandHandler('start', start))
    application.add_handler(CommandHandler('install', install_module))
    application.add_handler(CommandHandler('stop', stop_script))
    application.add_handler(CommandHandler('setvid', lambda u, c: set_menu_media(u, c, 'vid')))
    application.add_handler(CommandHandler('setimg', lambda u, c: set_menu_media(u, c, 'img')))
    application.add_handler(CommandHandler('rmvid', lambda u, c: clear_menu_media(u, 'video')))
    application.add_handler(CommandHandler('rmimg', lambda u, c: clear_menu_media(u, 'image')))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.Document.ALL | filters.TEXT & (~filters.COMMAND), handle_message))
    print("♡ 𝐃𝐄𝐕𝐀 × 𝐃𝐄𝐕𝐈 𝐁𝐎𝐓 𝐈𝐒 𝐒𝐓𝐀𝐑𝐓𝐈𝐍𝐆... 💗")
    application.run_polling()
