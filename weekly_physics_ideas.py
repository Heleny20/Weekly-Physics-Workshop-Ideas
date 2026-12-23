import os
import smtplib
from email.message import EmailMessage
from datetime import datetime
import requests
from firecrawl import FirecrawlApp
from google import genai

# --- Ключи и настройки (лучше задавать через переменные окружения) ---
#KEENABLE_API_KEY = os.getenv("KEENABLE_API_KEY", "ВСТАВЬ_КЛЮЧ_KEENABLE")
#FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY", "ВСТАВЬ_КЛЮЧ_FIRECRAWL")
#GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "ВСТАВЬ_КЛЮЧ_GEMINI")

# Настройки почты (если хочешь получать письмо)
#EMAIL_SENDER = os.getenv("EMAIL_SENDER", "твой_адрес@gmail.com")
#EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "ПАРОЛЬ_ПРИЛОЖЕНИЯ_GMAIL")
#EMAIL_RECEIVER = os.getenv("EMAIL_RECEIVER", "твой_адрес@gmail.com")

# Поисковые запросы под 1,5-часовые воркшопы
QUERIES = [
    '"DIY physics project" kids 8-12 build calibrate 90 minutes',
    '"STEM engineering challenge" no soldering cheap materials group',
    'site:sciencebuddies.org physics engineering elementary middle build',
    'site:instructables.com simple physics toy mechanism kids',
]


def search_with_keenable(query: str, limit: int = 3) -> list[str]:
    """Ищет ссылки через Keenable API."""
    # Уточни актуальный endpoint в личном кабинете Keenable после регистрации
    url = "https://api.keenable.ai/v1/search"
    headers = {"Authorization": f"Bearer {KEENABLE_API_KEY}"}
    params = {"q": query, "num": limit}

    try:
        resp = requests.get(url, headers=headers, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        # Возвращаем список ссылок
        results = data.get("results", [])
        return [item["url"] for item in results if "url" in item]
    except Exception as e:
        print(f"Ошибка Keenable по запросу '{query}': {e}")
        return []


def scrape_with_firecrawl(url: str) -> str:
    """Вытаскивает чистый Markdown-текст со страницы через Firecrawl."""
    app = FirecrawlApp(api_key=FIRECRAWL_API_KEY)
    try:
        doc = app.scrape_url(url, params={"formats": ["markdown"]})
        markdown = doc.get("markdown", "")
        # Ограничиваем длину, чтобы не перегружать запрос к модели
        return markdown[:4500]
    except Exception as e:
        print(f"Ошибка Firecrawl для {url}: {e}")
        return ""


def analyze_with_gemini(raw_materials: str) -> str:
    """Просит Gemini отобрать 3 лучших проекта под воркшоп."""
    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = f"""
Ты помогаешь физику-преподавателю готовить воркшоп для группы из 15 детей 8–12 лет.
Перед тобой тексты нескольких найденных в сети проектов:

{raw_materials}

Выбери 5 лучших проекта и оформи короткую, удобную подборку на русском языке.
Строгие правила отбора:
- сборка, проверка и калибровка занимают около 1,5 часов;
- без пайки и термоклея; без использования канцелярского ножа;
- материалы простые, дешёвые и доступные на группу из 15 человек;
- внутри есть понятный и зрелищный физический принцип.

Для каждого проекта напиши:
1. Название и ссылку на источник.
2. Что именно соберут дети и какой эффект увидят.
3. Примерный список материалов.
4. Как разбить 90 минут (сборка, настройка, мини-испытание или игра).
5. На что обратить внимание преподавателю, чтобы всё точно сработало.
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return response.text


def send_email(subject: str, body: str):
    """Отправляет готовую подборку на почту."""
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = EMAIL_SENDER
    msg["To"] = EMAIL_RECEIVER
    msg.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(EMAIL_SENDER, EMAIL_PASSWORD)
        smtp.send_message(msg)


def main():
    all_urls = []
    for q in QUERIES:
        urls = search_with_keenable(q, limit=2)
        all_urls.extend(urls)

    # Убираем дубликаты ссылок
    unique_urls = list(dict.fromkeys(all_urls))[:8]
    print(f"Найдено уникальных ссылок: {len(unique_urls)}")

    collected_texts = []
    for url in unique_urls:
        text = scrape_with_firecrawl(url)
        if text:
            collected_texts.append(f"### ИСТОЧНИК: {url}\n{text}\n")

    if not collected_texts:
        print("Не удалось собрать тексты страниц.")
        return

    digest = analyze_with_gemini("\n---\n".join(collected_texts))
    today = datetime.now().strftime("%Y-%m-%d")
    subject = f"Идеи для воркшопа по физике ({today})"

    # Всегда сохраняем резервную копию в файл
    filename = f"physics_ideas_{today}.md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(digest)
    print(f"Подборка сохранена в {filename}")

    # Отправляем письмо, если заданы данные почты
    if EMAIL_SENDER != "твой_адрес@gmail.com":
        send_email(subject, digest)
        print("Письмо отправлено.")


if __name__ == "__main__":
    main()
