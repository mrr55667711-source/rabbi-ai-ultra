#!/data/data/com.termux/files/usr/bin/bash
# set_token.sh — nano ছাড়াই BotFather token সেট করার সহজ স্ক্রিপ্ট
#
# ব্যবহার:  ./set_token.sh 9210211322:AAGxxxxxxxx
#
# কেন দরকার?  `cp .env.example .env` করলে ফাইলে ভুয়া ডেমো টোকেন
# (123456:ABC-DEF_your_real_token_here) বসে যায়। সেটা দিয়ে bot চলবে না।
# এই স্ক্রিপ্ট দিয়ে এক লাইনে আসল টোকেন বসানো যায়।

cd "$(dirname "$0")"

if [ -z "$1" ]; then
  echo "📌 ব্যবহার:  ./set_token.sh <BOT_TOKEN>"
  echo "            উদাহরণ: ./set_token.sh 9210211322:AAGxxxxxxxx"
  echo
  echo "টোকেন পাবেন: টেলিগ্রামে @BotFather -> /mybots -> API Token"
  exit 1
fi

TOKEN="$1"

# সুরক্ষা: টোকেনে ':' থাকা বাধ্যতামূলক (Telegram-এর ফরম্যাট: <id>:<secret>)
case "$TOKEN" in
  *:*) : ;;
  *)   echo "❌ টোকেনে ':' নেই — সম্ভবত ভুল। BotFather-এর টোকেন আবার কপি করুন।"
       exit 1 ;;
esac

# সুরক্ষা: placeholder টোকেন ধরে ফেলা
case "$TOKEN" in
  123456:*|*your_real_token*)
       echo "❌ এটা ডেমো/placeholder টোকেন — Telegram গ্রহণ করবে না।"
       echo "   BotFather থেকে আসল টোকেন নিন।"
       exit 1 ;;
esac

printf 'BOT_TOKEN=%s\nADMIN_IDS=\n' "$TOKEN" > .env
chmod 600 .env 2>/dev/null || true

echo "✅ টোকেন সেভ হয়েছে (.env ফাইলে)"
echo "   .env permission: 600 (শুধু আপনি পড়তে পারবেন)"
echo
echo "▶️  এখন চালান:  ./run.sh"
