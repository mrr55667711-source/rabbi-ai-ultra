# 🔤 HTML Decode Bot (Telegram)

HTML entities, JavaScript escape এবং URL percent-encoding ডিকোড করার একটি সম্পূর্ণ
Telegram bot — Python 3 + `python-telegram-bot` v21+ দিয়ে তৈরি।

## ✨ ফিচার

| ফিচার | বিবরণ |
|---|---|
| 🤖 **Auto mode** | HTML entity + JS escape + URL encoding একসাথে ডিকোড |
| 🔤 **HTML entities** | `&amp;` `&#2319;` `&#x094d;` `&nbsp;` (double-encoded সহ) |
| 🧩 **JS escape** | `\n` `\t` `\"` `\u09A4` `\x41` |
| 🌐 **Unicode** | শুধু `\uXXXX` / `\xXX` |
| 🔗 **URL percent** | `%E0%A6%86%E0%A6%AA%E0%A6%A8%E0%A6%BF` → `আপনি` |
| ❝ **Quotes** | `&quot;` `&apos;` `&#39;` → আসল কোট |
| 📊 **Analyze** | entity count, unique types, char list |
| 🏷 **Plain text** | HTML ট্যাগ বাদ দিয়ে শুধু দৃশ্যমান টেক্সট |
| 📦 **Long text** | ৪০০০ অক্ষরের বেশি হলে অটো-চাংকিং |

## 📁 ফাইল স্ট্রাকচার

```
html_decode_bot/
├── bot.py            # Telegram bot (handlers, keyboards, flow)
├── decoder.py        # ডিকোডিং কোর লজিক (dependency-free, টেস্টেবল)
├── test_decoder.py   # ২৯টি functional unit test
├── requirements.txt
├── .env.example
├── run.sh
└── README.md
```

## 🚀 সেটআপ

### ১. ডিপেন্ডেন্সি ইনস্টল

```bash
pip3 install -r requirements.txt
```

### ২. Bot token নিন

Telegram-এ [@BotFather](https://t.me/BotFather) কে `/newbot` পাঠিয়ে token নিন।

### ৩. Token সেট করুন

`.env` ফাইল তৈরি করুন:

```bash
cp .env.example .env
nano .env          # BOT_TOKEN=... বসান
```

অথবা সরাসরি export:

```bash
export BOT_TOKEN="123456:ABC-your-token"
```

### ৪. চালান

```bash
python3 bot.py
```

অথবা সহজ স্ক্রিপ্ট দিয়ে:

```bash
./run.sh
```

## 🧪 টেস্ট

```bash
python3 test_decoder.py
```

## 💬 ব্যবহার

| ইনপুট | আউটপুট |
|---|---|
| `&lt;b&gt;Hello&lt;/b&gt;` | `<b>Hello</b>` |
| `&#2319;` | `ऋ` |
| `%E0%A6%86%E0%A6%AA%E0%A6%A8%E0%A6%BF` | `আপনি` |
| `&amp;amp;` | `&` |

### কমান্ড

- `/start` — শুরু
- `/mode` — ডিকোড মোড বদলান (inline button)
- `/decode <text>` — সরাসরি ডিকোড
- `/info` — আপনার সেটিংস
- `/reset` — রিসেট
- `/help` — সাহায্য

## 🛡️ নিরাপত্তা

- Token কখনো hardcode করা নেই — শুধু environment variable থেকে পড়া হয়
- ইনপুট সাইজ লিমিট ৫০,০০০ অক্ষর (DoS প্রতিরোধ)
- Markdown fail করলে plain-text fallback (কখনো silent drop হয় না)
- Global error handler — bot ক্র্যাশ করে না

---

**Developed by MD ALAMIN ISLAM (BD ALAMIN)** · [Telegram: @BDALAMINHACKER](https://t.me/BDALAMINHACKER)
