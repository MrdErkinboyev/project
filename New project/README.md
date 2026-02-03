# Shaxsiy Messenjer (Flask + SQLite)

## Local ishga tushirish

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

## Railway deploy

1. Repo oching yoki papkani GitHub'ga yuklang.
2. Railway'da New Project -> Deploy from GitHub.
3. Environment variable qo'shing: `FLASK_SECRET_KEY`.
4. Deploy bo'lgach, domeningizda ishlaydi.

Eslatma: SQLite fayli `chat.db` loyihada saqlanadi. Railway free plan restart bo'lsa ma'lumotlar yo'qolishi mumkin.
