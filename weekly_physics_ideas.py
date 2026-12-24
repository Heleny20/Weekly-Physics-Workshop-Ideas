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
    'site:exploratorium.edu/snacks optics OR light OR sound OR magnetism',
    'site:arvindguptatoys.com physics toy working model',
    'site:tinkering.exploratorium.edu light OR shadow OR mechanism OR automaton',
    'site:instructables.com paper circuit OR LED card OR polarization OR moire',
    'site:instructables.com DIY optical toy OR kinetic card OR automaton paper',
    'site:robives.com mechanism OR cam OR gear OR automata',
    'site:grand-illusions.com optical OR balance OR illusion toy',
    'site:optics4kids.org diffraction OR polarization OR illusion project',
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
        return markdown[:10000]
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
Ты помогаешь физику-преподавателю подбирать и придумывать СТИЛЬНЫЕ, ТАКТИЛЬНЫЕ И СОВРЕМЕННЫЕ индивидуальные проекты для воркшопа (группа 15 детей 8–12 лет).
Перед тобой тексты найденных в сети страниц:

{raw_materials}

Подготовь подборку из 10 проектов на русском языке и раздели её на две равные части.

ЧАСТЬ 1: 5 проверенных проекта из найденных источников (или их аккуратная переработка под современные материалы).
ЧАСТЬ 2: 5 авторских концепта (принцип из сети + новое эстетичное исполнение). Возьми идеи и физические принципы из присланных текстов (оптика, свет, звук, баланс, магнетизм, механика, иллюзии) и придумай 4 свежих поделки, которые выглядят как готовый красивый подарок. Укажи источник вдохновения и что проверить руками перед занятием.

ГЛАВНЫЙ ПРИНЦИП — ЭСТЕТИКА И ТАКТИЛЬНОСТЬ:
— НИКАКИХ «мусорных» поделок из 90-х! Строго запрещены: пластиковые бутылки, старые диски, спагетти, бумажные башни, мосты, машинки на резинке, катапульты и спуск шарика.
— Избегай проектов с батарейками.
— Каждый проект должен выглядеть как стильный сувенир, арт-объект, гаджет или хитрая головоломка, которую ребёнок с гордостью подарит или заберёт домой.
— Проект должен быть универсальным и визуально привлекательным и для девочек, и для мальчиков (без грубой «гаражной» техники).

ДОСТУПНЫЕ РЕСУРСЫ И МАТЕРИАЛЫ (в ограниченном количестве):
— Чёрно-белая лазерная печать (плотные детали, шаблоны, трафареты с экономией тонера).
— Ламинатор и плёнка для ламинации (из них получаются прочные, глянцевые, долговечные, водостойкие детали, окошки, прозрачные линзы-кармашки, красивые карточки).
— Современные STEM мелочи с AliExpress в бюджете до 30–40 шекелей на всю группу из 15 человек.
— Плотный картон, цветная/белая бумага, акриловые маркеры, деревянные палочки, фетр, нитки, двусторонний скотч, клей, крышки от соды Schweppes.
— Dremel, дрель.

ТЕХНИЧЕСКИЕ ОГРАНИЧЕНИЯ:
— ТОЛЬКО индивидуальные поделки: каждый из 15 детей делает свой собственный экземпляр, калибрует его и уносит домой.
— Почти полная самостоятельность детей: дети 8–12 лет охотно идут по шагам сами (в листе с инструкцией нет длинного текста, сложные этапы и нарезка готовы до начала воркшопа).
— Время сборки, настройки и игры — 90-120 минут (1,5-2 часа).
— Безопасно: без пайки, термоклея, канцелярских ножей, стекла и кипятка.

ПРАВИЛА ОФОРМЛЕНИЯ:
— Пиши обычным чистым текстом в кодировке Unicode.
— СТРОГО ЗАПРЕЩЕНО использовать Markdown-символы: никаких звёздочек (*) и никаких решёток (#).
— Для списков используй нумерацию (1., 2.) или дефис (—).
— Между проектами ставь разделитель: ──────────.

Для каждого из 8 проектов напиши:
1. Название (и ссылку на источник или источник вдохновения).
2. В чём физический фокус и почему эта вещь выглядит красиво и приятно на ощупь.
3. Точный список материалов на 15 детей (с разделением: что печатаем и ламинируем, что докупаем на AliExpress в пределах 30–40 шекелей на группу).
4. План на 90-120 минут (сборка, настройка, финальный момент запуска или презентации).
5. На что обратить внимание преподавателю, чтобы у всех 15 детей подарок получился аккуратным и рабочим.

— ОБЯЗАТЕЛЬНЫЕ ССЫЛКИ: для каждого проекта из Части 1 указывай ПОЛНУЮ, точную ссылку (https://...), взятую строго из присланных текстов. Не пиши просто название сайта или файла.
— ОБЯЗАТЕЛЬНЫЕ ССЫЛКИ: для каждого проекта из Части 2 указывай ПОЛНЫЕ, точные ссылки (https://...) всех референсов, взятые строго из присланных текстов. Не пиши просто название сайта или файла.
— ЧЕСТНЫЙ БЮДЖЕТ (30–40 шекелей на ВСЮ группу из 15 человек): это всего 2–2,5 шекеля на ребёнка. Не предлагай проекты, где на одного ребёнка нужно много медной проволоки, дорогие подшипники, по 2–4 крупных неодимовых магнита или лазерные указки.
— БЕЗОПАСНОСТЬ: никаких лазерных указок (опасно для глаз) и никакого вырезания из алюминиевых банок (острые края).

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
        urls = search_with_keenable(q, limit=6)
        all_urls.extend(urls)

    # Убираем дубликаты ссылок
    unique_urls = list(dict.fromkeys(all_urls))[:30]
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
