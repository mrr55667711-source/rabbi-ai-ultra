#!/data/data/com.termux/files/usr/bin/bash
# Bot চলছে কি না দেখায়
cd "$(dirname "$0")"
PIDFILE="bot.pid"

echo "═══════════ Bot Status ═══════════"
if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  echo "🟢 RUNNING  (PID $(cat "$PIDFILE"))"
  echo
  echo "--- শেষ ৬ লাইন লগ ---"
  tail -6 bot.log 2>/dev/null
else
  echo "🔴 STOPPED  (bot চলছে না)"
  if [ -s bot.log ]; then
    echo
    echo "--- সর্বশেষ লগ ---"
    tail -8 bot.log
  fi
fi
