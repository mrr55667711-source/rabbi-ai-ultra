#!/data/data/com.termux/files/usr/bin/bash
# HTML Decode Bot — সহজে চালানোর স্ক্রিপ্ট
set -e
cd "$(dirname "$0")"

echo "🔍 Syntax check..."
python3 -m py_compile decoder.py bot.py

echo "🧪 Decoder test চালানো হচ্ছে..."
python3 test_decoder.py | tail -3

if [ ! -f .env ] && [ -z "$BOT_TOKEN" ]; then
  echo
  echo "⚠️  .env ফাইল নেই এবং BOT_TOKEN সেট করা নেই।"
  echo "    cp .env.example .env   করে token বসান, অথবা:"
  echo '    export BOT_TOKEN="123456:ABC-xxxx"'
  exit 1
fi

echo
echo "🚀 Bot চালু হচ্ছে..."
python3 bot.py
