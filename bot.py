import os
import sqlite3
from datetime import datetime, timezone
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from scoring import score_prediction

DB = os.getenv('DB_PATH', 'dermenak_cup.db')

def connect():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    c = connect()
    c.executescript('''
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT, telegram_id INTEGER UNIQUE, name TEXT, created_at TEXT);
    CREATE TABLE IF NOT EXISTS matches(id INTEGER PRIMARY KEY AUTOINCREMENT, week INTEGER, home TEXT, away TEXT, kickoff TEXT, home_score INTEGER, away_score INTEGER);
    CREATE TABLE IF NOT EXISTS predictions(user_id INTEGER, match_id INTEGER, home_score INTEGER, away_score INTEGER, created_at TEXT, PRIMARY KEY(user_id, match_id));
    ''')
    c.commit(); c.close()

def menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton('🎯 پیش‌بینی مسابقات', callback_data='predict')],
        [InlineKeyboardButton('📊 جدول رده‌بندی', callback_data='table')],
        [InlineKeyboardButton('👤 آمار من', callback_data='stats')],
        [InlineKeyboardButton('📅 مسابقات هفته', callback_data='matches')],
        [InlineKeyboardButton('📜 قوانین', callback_data='rules')],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    c = connect()
    c.execute('INSERT OR IGNORE INTO users(telegram_id,name,created_at) VALUES(?,?,?)', (u.id, u.full_name, datetime.now(timezone.utc).isoformat()))
    c.commit(); c.close()
    await update.message.reply_text(f'🏆 درمنک کاپ\n\nسلام {u.first_name}! خوش اومدی ⚽\n\nاز منوی زیر شروع کن:', reply_markup=menu())

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    if q.data == 'rules':
        text='📜 قوانین امتیازدهی درمنک کاپ\n\n🎯 نتیجه دقیق: ۱۰\n⚽ برنده + اختلاف گل درست: ۷\n🤝 مساوی درست، نتیجه دقیق اشتباه: ۷\n🏆 برنده درست، اختلاف گل اشتباه: ۵\n📝 صرف شرکت: ۲'
    elif q.data == 'matches':
        c=connect(); rows=c.execute('SELECT * FROM matches ORDER BY week,kickoff,id').fetchall(); c.close()
        text='📅 مسابقات\n\n' + ('\n'.join(f"هفته {r['week']}: {r['home']} — {r['away']} | {'⏳' if r['home_score'] is None else str(r['home_score'])+'-'+str(r['away_score'])}" for r in rows) if rows else 'هنوز مسابقه‌ای اضافه نشده است.')
    elif q.data == 'predict':
        text='🎯 بخش ثبت پیش‌بینی در مرحله بعد فعال می‌شود.\n\nموتور امتیازدهی آماده است.'
    elif q.data == 'table':
        c=connect(); rows=c.execute('SELECT u.name, COALESCE(SUM(CASE WHEN m.home_score IS NOT NULL THEN 2 ELSE 0 END),0) pts FROM users u LEFT JOIN predictions p ON p.user_id=u.id LEFT JOIN matches m ON m.id=p.match_id GROUP BY u.id ORDER BY pts DESC,u.name').fetchall(); c.close()
        text='🏆 جدول درمنک کاپ\n\n' + ('\n'.join(f'{i}. {r["name"]} — {r["pts"]} امتیاز' for i,r in enumerate(rows,1)) if rows else 'هنوز بازیکنی ثبت نشده است.')
    elif q.data == 'stats':
        c=connect(); u=c.execute('SELECT id,name FROM users WHERE telegram_id=?',(q.from_user.id,)).fetchone(); c.close()
        text=f'👤 آمار {u["name"]}\n\nدر نسخه بعد تعداد پیش‌بینی، نتایج دقیق و امتیاز کل نمایش داده می‌شود.' if u else 'ابتدا /start را بزن.'
    else: text='🏆 درمنک کاپ'
    await q.edit_message_text(text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton('🔙 منو', callback_data='home')]]))

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text('/start — شروع ربات\n/help — راهنما')

def main():
    token=os.getenv('BOT_TOKEN')
    if not token: raise RuntimeError('BOT_TOKEN is not set')
    init_db()
    app=Application.builder().token(token).build()
    app.add_handler(CommandHandler('start', start))
    app.add_handler(CommandHandler('help', help_cmd))
    app.add_handler(CallbackQueryHandler(buttons))
    app.run_polling()

if __name__=='__main__': main()
