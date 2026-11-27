#!/data/data/com.termux/files/usr/bin/bash
# Background bot নিরাপদে বন্ধ করে (শুধু নিজের PID)
cd "$(dirname "$0")"
PIDFILE="bot.pid"

if [ ! -f "$PIDFILE" ]; then
  echo "⚠️  PID ফাইল নেই — bot চলছে না।"
  exit 0
fi

PID=$(cat "$PIDFILE")
if kill -0 "$PID" 2>/dev/null; then
  kill "$PID" 2>/dev/null
  sleep 2
  kill -0 "$PID" 2>/dev/null && kill -9 "$PID" 2>/dev/null
  echo "🛑 Bot বন্ধ করা হয়েছে (PID $PID)"
else
  echo "⚠️  Bot চালু ছিল না (PID $PID আগেই শেষ)"
fi
rm -f "$PIDFILE"
