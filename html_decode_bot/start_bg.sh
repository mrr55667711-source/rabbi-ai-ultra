#!/data/data/com.termux/files/usr/bin/bash
# Bot কে background-এ চালু করে (Termux session বন্ধ করলেও চলবে)
cd "$(dirname "$0")"

LOG="bot.log"
PIDFILE="bot.pid"

if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  echo "⚠️  Bot ইতিমধ্যে চলছে (PID $(cat "$PIDFILE"))"
  echo "    বন্ধ করতে: ./stop_bot.sh"
  exit 1
fi

if [ ! -f .env ] && [ -z "$BOT_TOKEN" ]; then
  echo "❌ .env নেই বা BOT_TOKEN সেট নেই।"
  echo '   তৈরি করুন: cp .env.example .env && nano .env'
  exit 1
fi

echo "🚀 Bot চালু হচ্ছে background-এ..."
nohup python3 -u bot.py >> "$LOG" 2>&1 &
PID=$!
echo $PID > "$PIDFILE"
disown "$PID" 2>/dev/null || true

sleep 5

if kill -0 "$PID" 2>/dev/null; then
  echo "✅ Bot চালু হয়েছে! PID = $PID"
  echo "📄 Log     : $(pwd)/$LOG"
  echo "🛑 বন্ধ     : ./stop_bot.sh"
  echo "📊 অবস্থা   : ./status_bot.sh"
else
  echo "❌ Bot চালু হতে পারেনি। লগ:"
  tail -15 "$LOG"
  rm -f "$PIDFILE"
  exit 1
fi
