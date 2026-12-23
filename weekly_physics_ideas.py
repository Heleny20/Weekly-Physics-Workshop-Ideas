import os
import smtplib
import time
from email.message import EmailMessage
from datetime import datetime
import requests
from firecrawl import FirecrawlApp
from google import genai

# --- Ключи и настройки (лучше задавать через переменные окружения) ---
KEENABLE_API_KEY = os.getenv("KEENABLE_API_KEY", "")
FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

EMAIL_SENDER = os.getenv("EMAIL_SENDER", "")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "")
EMAIL_RECEIVER = os.getenv("EMAIL_RECEIVER", "")

# Поисковые запросы под 1,5-часовые воркшопы
QUERIES = [
    'site:arvindguptatoys.com physics toy working model',
    'site:exploratorium.edu/snacks optics OR sound OR balance build',
    'site:instructables.com DIY kinetic toy OR optical illusion OR automata',
    'site:kvant.mccme.ru самоделки физика опыты',
    'site:elementy.ru эксперименты физика своими руками',
]

def search_with_keenable(query: str, limit: int = 2) -> list[str]:
    """Ищет ссылки через Keenable API."""
    url = "https://api.keenable.ai/v1/search"
    headers = {"Authorization": f"Bearer {KEENABLE_API_KEY}"}
    params = {"query": query, "max_results": limit}

    try:
        resp = requests.get(url, headers=headers, params=params, timeout=15)
        if resp.status_code != 200:
            print(f"Ошибка Keenable ({resp.status_code}): {resp.text}")
            return []
        data = resp.json()
        results = data.get("results", [])
        return [item["url"] for item in results if "url" in item]
    except Exception as e:
        print(f"Ошибка Keenable по запросу '{query}': {e}")
        return []


def scrape_with_firecrawl(url: str) -> str:
    """Вытаскивает чистый Markdown-текст со страницы через Firecrawl."""
    app = FirecrawlApp(api_key=FIRECRAWL_API_KEY)
    try:
        doc = app.scrape(url, formats=["markdown"])
        markdown = getattr(doc, "markdown", "") or ""
        # Ограничиваем длину, чтобы не перегружать запрос к модели
        return markdown[:5000]
    except Exception as e:
        print(f"Ошибка Firecrawl для {url}: {e}")
        return ""


MODELS_TO_TRY = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.7-flash",
    "gemini-3.8-flash",
    "gemma-4-26b-a4b-it",
    "gemma-4-31b-it",
]

def analyze_with_gemini(raw_materials: str) -> str:
    """Перебирает модели по списку, пока одна из них не вернёт ответ."""
    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = f"""
Ты помогаешь физику-преподавателю подбирать и придумывать НЕСТАНДАРТНЫЕ ИНДИВИДУАЛЬНЫЕ проекты для воркшопа (группа 15 детей 8–12 лет).
Перед тобой тексты найденных в сети страниц:

{raw_materials}

Подготовь подборку из 8 проектов на русском языке и раздели её на две равные части.

ЧАСТЬ 1: 4 проверенных проекта из найденных источников.
Выбери 4 лучших реальных описания со ссылками.

ЧАСТЬ 2: 4 авторских концепта (принцип из сети + новое исполнение).
Возьми интересные физические принципы из присланных текстов (например, резонанс, смещённый центр тяжести, инерцию, оптическую иллюзию, акустику, магнетизм) и придумай на их основе 4 совершенно новых индивидуальных поделки-игрушки из простых материалов. Честно укажи, на какой найденный источник или принцип опирается идея, и коротко отметь, что именно стоит заранее проверить руками на столе (трение, баланс, вес бумаги).

ЖЕСТКИЕ ПРАВИЛА ДЛЯ ВСЕХ 8 ПРОЕКТОВ:
- ТОЛЬКО индивидуальные поделки: каждый из 15 детей делает свой собственный экземпляр, калибрует его и забирает домой. Никаких командных соревнований и общих установок.
- Это должна быть рабочая физическая игрушка, оптический прибор, звуковой механизм или хитрая балансировочная модель.
- Сборка и настройка занимают около 1,5 часов.
- Без пайки, термоклея, канцелярских ножей, стекла и кипятка.
- Материалы дешёвые и простые (подручные или недорогая закупка на 15 штук).
- ЗАПРЕЩЕНО предлагать: бумажные башни, мосты из спагетти, машинки на резиномоторе, спуск шарика по желобу, катапульты, DrawBot, подвесные гондолы и платные материалы с TeachersPayTeachers.

ПРАВИЛА ОФОРМЛЕНИЯ:
- Пиши обычным чистым текстом в кодировке Unicode.
- СТРОГО ЗАПРЕЩЕНО использовать Markdown-символы: никаких звёздочек (*) и никаких решёток (#).
- Для списков используй нумерацию (1., 2.) или обычный дефис (—).
- Между проектами делай разделитель линией из знаков ──────────.

Для каждого из 8 проектов напиши:
1. Название (и ссылку на источник — либо на оригинал, либо на источник вдохновения).
2. Что именно сделает каждый ребёнок и в чём физический фокус (почему это удивит).
3. Список материалов из расчёта на 15 индивидуальных комплектов.
4. План на 90 минут (сборка, личная калибровка, проверка/игра).
5. На что обратить внимание преподавателю, чтобы поделка точно заработала у каждого (для авторских идей — что проверить перед занятием).
"""


    last_error = None
    for model_name in MODELS_TO_TRY:
        try:
            print(f"Пробую модель: {model_name}...")
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            if response and response.text:
                print(f"Успешно сработала модель: {model_name}")
                clean_text = response.text.replace("*", "").replace("#", "")
                return clean_text
                #return response.text
            print(f"Модель {model_name} вернула пустой ответ, пробую следующую.")
        except Exception as e:
            last_error = e
            print(f"Ошибка с {model_name}: {e}")
            time.sleep(2)

    raise RuntimeError(f"Ни одна из моделей не ответила. Последняя ошибка: {last_error}")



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
        urls = search_with_keenable(q, limit=3)
        all_urls.extend(urls)

    # Убираем дубликаты ссылок
    unique_urls = list(dict.fromkeys(all_urls))[:15]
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
