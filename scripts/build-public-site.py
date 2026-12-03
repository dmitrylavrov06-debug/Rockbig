#!/usr/bin/env python3
"""Generate public pages and the existing application entry points."""
from pathlib import Path
from html import escape
import sys
import re
import os
import sqlite3
import json
from public_history import collect_reports, report_sections, archive_links
from public_translations import LANGS, LABELS, TRANSLATIONS, UI, EDITORIAL, REFERENCES, SAFETY_PAGES, LOCALIZED_HOME, RETIRED_PUBLIC_LANGUAGES
from public_learning import CSS as LEARNING_CSS, learning_content
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
base="https://goldenkef.xyz"


def structured_data(url, title, desc, lang, kind="WebPage"):
    """Describe only published pages, without invented ratings or dates."""
    site = {"@type": "WebSite", "@id": base+"/#website",
            "url": base+"/", "name": "GOLDEN KEF"}
    page = {"@type": kind, "@id": url+"#webpage", "url": url,
            "name": title, "description": desc, "inLanguage": lang,
            "isPartOf": {"@id": site["@id"]}}
    graph = [site, page] if url == base+"/" else [page]
    payload = json.dumps({"@context": "https://schema.org", "@graph": graph},
                         ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    # JSON escapes avoid terminating an HTML script if editorial text changes.
    payload = payload.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    return '<script type="application/ld+json">'+payload+'</script>'

pages={
"":("Golden Kef — история коэффициентов Lucky Jet","Независимый информационный ресурс об исторической статистике Lucky Jet.","История в цифрах", "GOLDEN KEF — независимый информационный проект. Изучайте способы описания прошлых раундов, статистические показатели и ограничения исторических данных.", [("Что можно узнать из истории","История показывает уже завершённые раунды. Она не раскрывает результат следующего раунда."),("Как читать статистику","Среднее, медиана и распределение описывают выборку с разных сторон.")]),
"statistics":("Статистика Lucky Jet: среднее и медиана","Как интерпретировать исторические коэффициенты и размер выборки.","Статистика коэффициентов","Статистические показатели описывают наблюдения, а не гарантируют будущий результат.",[("Среднее","Сумма наблюдений, делённая на их количество. Редкие большие значения могут сильно менять среднее."),("Медиана","Середина упорядоченной выборки. Она менее чувствительна к отдельным экстремальным значениям."),("Размер выборки","При сравнении периодов важно учитывать количество наблюдений и полноту сбора.")]),
"history":("История раундов Lucky Jet — как читать данные","Что означает история коэффициентов, время наблюдения и пропуски.","История раундов","История — последовательность завершённых наблюдений.",[("Время наблюдения","Время записи может отличаться от времени самого события."),("Пропуски","При остановке сбора часть раундов может отсутствовать. Не следует считать неполную историю полной.")]),
"records":("Рекорды коэффициентов Lucky Jet — методология","Как определять максимумы в исторической выборке.","Рекорды и максимумы","Максимум — наибольшее значение в конкретной выборке.",[("Период","Рекорд за сутки и рекорд за всё время наблюдений — разные показатели."),("Ограничения","Высокий прошлый коэффициент не свидетельствует о вероятности такого результата в следующем раунде.")]),
"faq":("Лаки Джет и 1вин: вопросы о сигналах | GOLDEN KEF","Ответы о сигналах Lucky Jet, партнёрской связи с 1win, исторических данных и рисках." ,"Частые вопросы","Ответы на основные вопросы.",[("Это официальный сайт игры или 1win?","Нет. GOLDEN KEF — информационный проект, использующий партнёрскую схему с 1win для отдельных функций. Такая связь не подтверждает точность сигналов."),("Можно ли предсказать следующий раунд?","Исторические коэффициенты не позволяют надёжно предсказать следующий результат."),("Есть ли риск потери денег?","Да. Азартные игры могут привести к потере всей ставки. Только для совершеннолетних там, где это законно.")]),
"about":("О проекте GOLDEN KEF","Цели и ограничения независимого информационного проекта.","О проекте","Мы объясняем историческую статистику и способы её интерпретации.",[("Независимость","Названия сторонних продуктов используются для описания тематики. Сайт не является официальным ресурсом игры."),("Ответственное использование","Материалы носят информационный характер и не являются рекомендацией делать ставки.")])
}
pages.update({
    "distribution": (
        "Распределение коэффициентов Lucky Jet",
        "Частоты и распределение завершённых наблюдений Lucky Jet. Как интерпретировать размер выборки и редкие значения.",
        "Распределение коэффициентов Lucky Jet",
        "Распределение показывает, как часто значения попадали в разные интервалы в уже записанной выборке.",
        [
            ("Как читать частоты", "Если 30 из 100 наблюдений попали в интервал от 2 до 5, наблюдаемая частота равна 30%. Это пример расчёта, а не данные игры."),
            ("Почему среднее не равно типичному результату", "Несколько очень больших значений могут существенно увеличить среднее. Медиана и интервалы частот помогают описать форму распределения."),
            ("Границы интервалов", "В таблице нижняя граница включена, верхняя исключена. Последний интервал не имеет верхней границы."),
            ("Ограничения", "Малая или неполная выборка не описывает все раунды. Историческая частота не является гарантией будущего результата.")
        ]),
    "methodology": (
        "Методология статистики Lucky Jet | GOLDEN KEF",
        "Как GOLDEN KEF описывает исторические коэффициенты, время наблюдения, полноту выборки и ограничения статистики.",
        "Методология исторической статистики",
        "Публикуемые показатели описывают завершённые наблюдения из доступного источника, а не будущие результаты.",
        [
            ("Источник", "Публичный снимок формируется из записей сборщика, помеченных как luckyjet_real. Эта метка сама по себе не подтверждает происхождение или полноту данных независимо."),
            ("Размер выборки", "Распределение рассчитывается по доступным последним наблюдениям, до 100 записей. Среднее за весь период относится к отдельной накопленной выборке."),
            ("Время", "Время последней записи публикуется в UTC. Оно отражает момент наблюдения, который может отличаться от времени самого раунда."),
            ("Недоступность", "Если снимок отсутствует или данные старше пяти минут при генерации страницы, текущие показатели не публикуются. Время на странице относится к моменту генерации."),
            ("Проверяемость", "Для оценки прогнозов необходим полный журнал исходных наблюдений и прогнозов, зарегистрированных до появления результатов. Текущая статистика такой оценкой не является.")
        ]),
    "model-accuracy": (
        "Сигналы Лаки Джет: проверка точности | GOLDEN KEF",
        "Что означают сигналы Lucky Jet, почему история коэффициентов не доказывает точность прогноза и как оценивают модели.",
        "Сигналы Lucky Jet: точность и ограничения",
        "У исторической статистики и прогнозной модели разные задачи. Описание завершённых раундов не подтверждает возможность предсказать следующий.",
        [
            ("Что называют сигналом Лаки Джет", "Сигнал — расчётное значение модели, а не заранее известный результат раунда. Независимого подтверждения прогнозной точности GOLDEN KEF нет."),
            ("Что необходимо проверять", "Фиксировать каждый прогноз до наступления результата и сохранять все исходы, включая ошибки. Метод проверки и критерии успеха выбираются заранее."),
            ("Независимая выборка", "Данные, использованные при настройке модели, не подходят для независимого подтверждения её точности."),
            ("Виртуальный баланс", "Расчётная симуляция не является реальным доходом. Начальные условия и исключённые наблюдения могут искажать итог; без полного журнала эффективность модели не подтверждена."),
            ("Риски", "Ни история, ни сигнал модели не гарантируют выигрыш. Азартные игры могут привести к финансовым потерям; материалы предназначены для информационных целей, 18+.")
        ])
})
pages.update({
    "mean-median": (
        "Среднее и медиана коэффициентов: примеры",
        "Как рассчитать среднее и медиану исторической выборки, почему редкие значения меняют среднее и что эти показатели не показывают.",
        "Среднее и медиана: как различать показатели",
        "Среднее и медиана отвечают на разные вопросы о прошлой выборке. Ни одно из них не является прогнозом.",
        [
            ("Пример расчёта среднего", "Возьмём учебную выборку 1, 1, 2, 3 и 18. Сумма равна 25, а среднее — 5. Это условный пример, а не наблюдения Lucky Jet."),
            ("Пример расчёта медианы", "В той же упорядоченной выборке третье значение равно 2. Если заменить 18 на 98, среднее станет 21, а медиана останется 2."),
            ("Чётное число наблюдений", "Для выборки 1, 2, 4, 9 медиана равна (2 + 4) / 2 = 3. При сравнении периодов полезно показывать также число записей и распределение."),
            ("Почему нельзя переносить среднее на следующий раунд", "Среднее описывает прошлую выборку и может быть чувствительно к редким событиям. Оно не устанавливает вероятность следующего результата.")
        ]),
    "sample-quality": (
        "Как проверить качество исторической выборки",
        "Пропуски, дубликаты, время наблюдения и ограничения архива: как оценивать качество записанной статистики.",
        "Качество исторической выборки",
        "Количество записей само по себе не подтверждает, что история полная. Важны источник, границы периода и наличие пропусков.",
        [
            ("Дубликаты", "Повторная запись одного события не добавляет независимого наблюдения. При несовпадающих значениях одного идентификатора нельзя автоматически считать любое из них верным."),
            ("Пропуски", "Если сборщик отключался, выборка может не отражать все события. Даже наличие записей в каждом часу не исключает пропуски внутри часа."),
            ("Границы суток", "Архив группируется по календарной дате Киева. При переводе часов местные сутки могут отличаться по длительности; время записи также может отличаться от времени события."),
            ("Порог публикации", "При включённом архиве первоначальный фильтр допускает завершённые дни со 100 уникальными допустимыми наблюдениями и записями в 18 различных местных часах. Это технический фильтр, не гарантия репрезентативности."),
            ("Как читать отчёт", "Сначала оцените размер и охват выборки, затем сравнивайте показатели. Отсутствие отчёта не означает, что событий в этот день не было.")
        ]),
    "randomness": (
        "Случайность и ошибка игрока: как читать историю",
        "Почему серии прошлых результатов не доказывают приближение выигрыша. Независимые события, ошибка игрока и ограничения данных.",
        "Случайность и ошибка игрока",
        "Последовательность результатов может выглядеть закономерной даже там, где её элементы независимы. Сам вид графика не доказывает предсказуемость.",
        [
            ("Учебный пример", "При независимых подбрасываниях честной монеты вероятность орла остаётся 1/2 после пяти решек подряд. Это пример вероятности, а не утверждение о механизме Lucky Jet."),
            ("Ошибка игрока", "Ожидание, что после серии низких результатов обязательно наступит высокий, без доказанной зависимости необоснованно."),
            ("Поиск закономерностей задним числом", "Если перебрать много правил на одной выборке, некоторые совпадения могут возникнуть случайно. Проверка должна проводиться на новых данных с заранее заданными критериями."),
            ("Ограничения", "У проекта нет независимо подтверждённого доказательства предсказуемости игры. Азартные игры могут приводить к финансовым потерям. История не является основанием для ставки.")
        ])
})
pages.update(SAFETY_PAGES['ru'])
nav=[("","Главная"),("statistics","Статистика"),("history","История"),("records","Рекорды"),("distribution","Распределение"),("methodology","Методология"),("model-accuracy","Проверка модели"),("mean-median","Среднее и медиана"),("sample-quality","Качество выборки"),("randomness","Случайность"),("faq","FAQ"),("about","О проекте")]
css="""*{box-sizing:border-box}:root{color-scheme:dark;--text:#f5f3ff;--dim:#c1b9d9}body{margin:0;color:var(--text);font:16px/1.65 system-ui,sans-serif;background:radial-gradient(ellipse at 12% 5%,#33205c 0,transparent 45%),radial-gradient(ellipse at 90% 48%,#10294c 0,transparent 55%),#090914}body:before{content:"";position:fixed;inset:0;pointer-events:none;background-image:radial-gradient(circle,#fff9 1px,transparent 1.5px),radial-gradient(circle,#ad9cff88 1px,transparent 1.5px);background-size:83px 97px,137px 151px;opacity:.35}header,main,footer{position:relative;max-width:1100px;margin:auto;padding:24px}header{display:flex;gap:24px;align-items:center;flex-wrap:wrap;border-bottom:1px solid #533575}a{color:#eac780}a:focus-visible{outline:3px solid #ffdc91;outline-offset:4px}.brand{font:italic 950 clamp(27px,5vw,39px)/1 system-ui,sans-serif;color:#ffd23f;letter-spacing:-.075em;text-shadow:0 0 22px #f8bc5455;text-decoration:none}.brand span{color:#fff9e5}nav,.links{display:flex;gap:16px;flex-wrap:wrap;align-items:center}nav a{color:#d7c6ed;text-decoration:none}nav a[aria-current],.links a{background:#352454;color:#f1e8ff;border:1px solid #9275c5;border-radius:12px;padding:8px 12px;text-decoration:none}.links a:hover{background:#58358b}.hero{padding:0 24px 36px;border:1px solid #8d70bc;border-radius:32px;background:radial-gradient(ellipse at 50% 10%,#50347a,#17152d 65%);box-shadow:0 0 45px #8c42fa20;text-align:center;position:relative;isolation:isolate;overflow:hidden}.portrait{display:block;width:min(100%,650px);height:auto;aspect-ratio:2.7;object-fit:cover;object-position:center 6%;margin:0 auto 12px;mask-image:linear-gradient(#000 58%,transparent)}.eyebrow{letter-spacing:.22em;color:#e1bcff;font-size:.8rem}.hero h1{font-size:clamp(2rem,6vw,4rem);line-height:1.05;color:#ffe4a0;text-shadow:0 3px 0 #72512a,0 0 26px #bd8cff80;letter-spacing:-.055em;margin:20px 0;overflow-wrap:anywhere}.hero p{max-width:650px;font-size:1.2rem;margin:12px auto;color:var(--dim)}h2{line-height:1.2;color:#f0e9ff;overflow-wrap:anywhere}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:18px;margin:24px 0}.card{min-width:0;background:linear-gradient(145deg,#1d1834f5,#111729f5);border:1px solid #554576;border-radius:22px;padding:24px;box-shadow:0 8px 25px #08051055;overflow-wrap:anywhere}.card strong{color:#ffe4a0;font-variant-numeric:tabular-nums}footer{color:var(--dim);border-top:1px solid #493362;font-size:.9rem}@media(max-width:600px){header,main,footer{padding:16px}header{justify-content:center}nav{justify-content:center;gap:8px;font-size:13px}nav a,.links a{min-height:44px;display:inline-flex;align-items:center;padding:8px 12px}.hero{padding:0 16px 24px}.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.card{padding:14px}.card h2{font-size:16px}}@media(max-width:400px){.grid{grid-template-columns:1fr}}"""
nav.extend((slug, item[2]) for slug, item in SAFETY_PAGES['ru'].items())
css += ".editorial{margin:24px 0}.editorial p{max-width:76ch;line-height:1.75}.editorial li{margin:.4em 0}"
css += LEARNING_CSS
(out/"style.css").write_text(css,encoding="utf-8")

def editorial_content(slug, lang):
    if slug not in EDITORIAL:
        return ""
    title, body = EDITORIAL[slug][lang]
    source_heading = {"ru":"Источники и дополнительное чтение", "uk":"Джерела та додаткове читання", "en":"Sources and further reading", "pt-br":"Fontes e leituras adicionais", "es":"Fuentes y lecturas adicionales", "de":"Quellen und weiterführende Informationen", "fr":"Sources et informations complémentaires", "it":"Fonti e approfondimenti", "pl":"Źródła i dodatkowe informacje", "tr":"Kaynaklar ve ek bilgiler", "hi":"स्रोत और अतिरिक्त जानकारी"}[lang]
    references = REFERENCES.get(slug, ())
    sources = "".join(f'<li><a href="{escape(url, quote=True)}">{escape(label)}</a></li>' for label, url in references)
    extra = f'<h3>{source_heading}</h3><ul>{sources}</ul>' if sources else ""
    return f'<section class="card editorial"><h2>{escape(title)}</h2><p>{escape(body)}</p>{extra}</section>'

def public_stats():
    import json, math, statistics
    from datetime import datetime, timezone
    try:
        data=json.loads(Path(os.environ.get("GOLDENKEF_ROUND_VIEW", "/var/lib/luckyjet-history/round-view.json")).read_text(encoding="utf-8"))
        avg=data["average"]
        values=[float(row[1]) for row in data["chart_rounds"]]
        values=[v for v in values if math.isfinite(v) and v>=1]
        latest=datetime.fromisoformat(avg["latest"])
        if latest.tzinfo is None:
            raise ValueError("Missing timezone")
        age=(datetime.now(timezone.utc)-latest).total_seconds()
        if not values or not 0<=age<=300:
            return '<section class="card">Свежие данные временно недоступны.</section>'
        count=int(avg["count"])
        mean=float(avg["mean"])
        maximum=float(data["highs"]["all"]["value"])
        if count < len(values) or not math.isfinite(mean) or not math.isfinite(maximum) or not 1 <= mean <= maximum:
            raise ValueError("Invalid aggregate statistics")
        metrics=[("Записано раундов",str(count)),("Среднее за весь период",f'{float(avg["mean"]):.2f}×'),("Медиана последних наблюдений",f'{statistics.median(values):.2f}×'),("Максимум за весь период",f'{float(data["highs"]["all"]["value"]):.2f}×')]
        cards="".join(f'<article class="card"><h2>{escape(k)}</h2><strong style="font-size:2rem">{escape(v)}</strong></article>' for k,v in metrics)
        bands=[(1,2),(2,5),(5,10),(10,50),(50,math.inf)]
        rows="".join(f'<li>{lo}–{hi if math.isfinite(hi) else "∞"}×: {sum(lo<=v<hi for v in values)} ({100*sum(lo<=v<hi for v in values)/len(values):.1f}%)</li>' for lo,hi in bands)
        return f'<section class="grid">{cards}</section><section class="card"><h2>Распределение последних {len(values)} наблюдений</h2><ul>{rows}</ul><p>Последняя запись: {escape(latest.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"))}. Только завершённые наблюдения.</p></section>'
    except (OSError,ValueError,KeyError,TypeError,IndexError,OverflowError):
        return '<section class="card">Исторические данные временно недоступны.</section>'

stats=public_stats()

# Archive is opt-in until the collector schema and publication rights are verified.
reports={}
archive_db=os.environ.get("GOLDENKEF_HISTORY_DB")
if archive_db:
    try:
        reports=collect_reports(archive_db, days=int(os.environ.get("GOLDENKEF_ARCHIVE_DAYS", "90")))
    except (OSError, sqlite3.Error, ValueError) as exc:
        print(f"Archive generation aborted: {exc}", file=sys.stderr)
        raise SystemExit(1)
for day, report in reports.items():
    pages["history/"+day]=(
        f"История Lucky Jet за {day} | GOLDEN KEF",
        f"Сводка {report['count']} завершённых наблюдений за {day}: среднее, медиана и распределение выборки.",
        f"История коэффициентов за {day}",
        "Сводка записанных наблюдений за завершённый календарный день по времени Киева.",
        report_sections(report))
archive_html=archive_links(reports)

# Only equivalent informational articles receive hreflang.
translated_slugs=set().union(*(set(items) for items in TRANSLATIONS.values()))
assert translated_slugs <= pages.keys()
assert set(LANGS) == {"ru", *TRANSLATIONS}
def article_languages(slug):
    return [code for code in LANGS if code == "ru" or slug in TRANSLATIONS[code]]
def local_path(lang, slug):
    prefix = "/" if lang=="ru" else "/"+lang+"/"
    return prefix + (slug+"/" if slug else "")
def alternates(slug):
    if slug not in translated_slugs:
        return ""
    return "".join(f'<link rel="alternate" hreflang="{lang}" href="{base+local_path(lang,slug)}">' for lang in article_languages(slug))
def language_links(slug, lang):
    if slug not in translated_slugs:
        return ""
    label="Язык" if lang=="ru" else UI[lang][1]
    links="".join(f'<a href="{local_path(code,slug)}" lang="{code}" hreflang="{code}"'+(' aria-current="page"' if code==lang else "")+f'>{LABELS[code]}</a>' for code in article_languages(slug))
    return f'<nav aria-label="{label}">{links}</nav>'

for slug,(title,desc,h1,intro,sections) in pages.items():
 if not slug:
  continue
 url=base+("/"+slug+"/" if slug else "/")
 links="".join(f'<a href="/{k+"/" if k else ""}"'+(' aria-current="page"' if k==slug else '')+f'>{v}</a>' for k,v in nav)
 cards="".join(f'<article class="card"><h2>{escape(h)}</h2><p>{escape(p)}</p></article>' for h,p in sections)
 html=f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><meta name="description" content="{escape(desc)}"><link rel="canonical" href="{url}">{alternates(slug)}{structured_data(url,title,desc,"ru","AboutPage" if slug=="about" else "WebPage")}<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}"><meta property="og:url" content="{url}"><meta property="og:type" content="website"><link rel="stylesheet" href="/style.css"></head><body><header><a class="brand" href="/">GOLDEN <span>KEF</span></a><nav aria-label="Навигация">{links}</nav>{language_links(slug,"ru")}</header><main><section class="hero"><img class="portrait" src="/assets/golden-kef.webp" alt="GOLDEN KEF" width="650" height="241" fetchpriority="high" decoding="async"><span class="eyebrow">GOLDEN KEF / LUCKY SPACE</span><h1>{escape(h1)}</h1><p>{escape(intro)}</p><div class="links" style="justify-content:center"><a href="/methodology/">Как получены данные</a></div></section><section class="grid">{cards}</section>{editorial_content(slug,"ru")}{learning_content(slug,"ru")}{stats if slug in ("statistics","records","distribution") else ""}{archive_html if slug=="history" else ""}<section class="card"><h2>Другие материалы</h2><div class="links">{links}</div></section></main><footer>GOLDEN KEF · Независимый информационный ресурс. 18+. Исторические данные не гарантируют будущих результатов.</footer></body></html>'
 folder=out/slug
 folder.mkdir(exist_ok=True)
 tmp=folder/"index.html.tmp"
 (folder/"index.html.tmp").write_text(html,encoding="utf-8")
 tmp.replace(folder/"index.html")

# Localized articles share the public CSS; account flow is untouched.
for lang, translations in TRANSLATIONS.items():
    nav_label, lang_label, method, other, footer, notice, source_label=UI[lang]
    entry = ""
    method_link = (f'<div class="links" style="justify-content:center"><a href="{local_path(lang,"methodology")}">{escape(method)}</a></div>' if "methodology" in translations else "")
    for slug,(title,desc,h1,intro,sections) in translations.items():
        url=base+local_path(lang,slug)
        links="".join(f'<a href="{local_path(lang,k)}"'+(' aria-current="page"' if k==slug else "")+f'>{escape(item[2])}</a>' for k,item in translations.items())
        cards="".join(f'<article class="card"><h2>{escape(h)}</h2><p>{escape(p)}</p></article>' for h,p in sections)
        extra=(f'<section class="card"><p>{escape(notice)}</p><a href="{local_path("ru",slug)}" lang="ru" hreflang="ru">{escape(source_label)}</a></section>' if slug in ("statistics","history","records","distribution") else "")
        html=f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><meta name="description" content="{escape(desc)}"><link rel="canonical" href="{url}">{alternates(slug)}{structured_data(url,title,desc,lang,"AboutPage" if slug=="about" else "WebPage")}<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}"><meta property="og:url" content="{url}"><meta property="og:type" content="website"><link rel="stylesheet" href="/style.css"></head><body><header><a class="brand" href="{local_path(lang,entry)}">GOLDEN <span>KEF</span></a><nav aria-label="{nav_label}">{links}</nav>{language_links(slug,lang)}</header><main><section class="hero"><img class="portrait" src="/assets/golden-kef.webp" alt="GOLDEN KEF" width="650" height="241" fetchpriority="high" decoding="async"><h1>{escape(h1)}</h1><p>{escape(intro)}</p>{method_link}</section><section class="grid">{cards}</section>{editorial_content(slug,lang)}{learning_content(slug,lang)}{extra}<section class="card"><h2>{other}</h2><div class="links">{links}</div></section></main><footer>GOLDEN KEF · {footer}</footer></body></html>'
        folder=out/lang/slug
        folder.mkdir(parents=True,exist_ok=True)
        tmp=folder/"index.html.tmp"
        tmp.write_text(html,encoding="utf-8")
        tmp.replace(folder/"index.html")

# Retire only known generated locale files, never arbitrary directories or assets.
for retired in RETIRED_PUBLIC_LANGUAGES:
    for article in ("", *[key for key in pages if key and "/" not in key]):
        folder = out / retired / article
        old = folder / "index.html"
        if not old.is_file() or old.is_symlink() or folder.is_symlink() or (out / retired).is_symlink():
            continue
        canonical = base + local_path(retired, article)
        previous = old.read_text(encoding="utf-8")
        if f'<html lang="{retired}">' in previous and f'<link rel="canonical" href="{canonical}">' in previous and "GOLDEN KEF" in previous:
            old.unlink()
            if folder != out / retired and not any(folder.iterdir()):
                folder.rmdir()
    root_locale = out / retired
    if root_locale.is_dir() and not root_locale.is_symlink() and not any(root_locale.iterdir()):
        root_locale.rmdir()

# Remove only obsolete generated date pages, never unrelated files.
for old in (out/"history").glob("????-??-??/index.html"):
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}",old.parent.name) and old.parent.name not in reports:
        if old.is_file() and not old.is_symlink() and not old.parent.is_symlink():
            previous=old.read_text(encoding="utf-8")
            if f'<link rel="canonical" href="{base}/history/{old.parent.name}/">' in previous and "Сводка записанных наблюдений за завершённый календарный день" in previous:
                old.unlink()
(out/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+base+"/sitemap.xml\n",encoding="utf-8")
(out/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+"".join("<url><loc>"+base+("/"+k+"/" if k else "/")+"</loc></url>" for k in [*pages, *LOCALIZED_HOME, *(lang+"/"+slug for lang,items in TRANSLATIONS.items() for slug in items)])+"</urlset>",encoding="utf-8")

# Publish the same app shell as Telegram, including its assets and tab logic.
app=out/"app"
app.mkdir(exist_ok=True)
source=Path(__file__).resolve()
template=source.with_name("mini-app.html")
if not template.exists():
    template=source.parents[1]/"index.html"
for destination in (app/"index.html",):
    tmp=destination.with_suffix(".html.tmp")
    shell=template.read_bytes()
    if not re.search(br'<meta\b[^>]*\bname\s*=\s*["\']robots["\']', shell, re.I):
        shell, count=re.subn(br"<head\b[^>]*>", lambda match: match.group(0)+b'\n<meta name="robots" content="noindex">', shell, count=1, flags=re.I)
        if count != 1:
            raise ValueError("Application template has no head")
    tmp.write_bytes(shell)
    tmp.replace(destination)

entry_css=""" .scene{position:relative;isolation:isolate;overflow:hidden;margin:0}.scene::after{content:"";position:absolute;inset:0;background:linear-gradient(0deg,rgba(14,9,17,.92),rgba(14,9,17,.52) 26%,transparent 66%);pointer-events:none}.scene .caption{position:absolute;z-index:1;inset:auto 16px 12px;margin:0;color:#ffe3a0;text-shadow:0 2px 7px #100a10;font:italic 850 clamp(20px,5.2vw,29px)/1.12 system-ui;letter-spacing:-.035em}.stage-scene{border-radius:16px;margin-bottom:14px}.stage-scene img{display:block;width:100%;height:clamp(104px,18svh,170px);object-fit:cover}.entry .scene h1.caption{font-size:clamp(34px,9vw,58px);bottom:12px}.entry .scene+section{padding-top:6px}*{box-sizing:border-box}html{color-scheme:dark;background:#100f0e}body{min-height:100svh;margin:0;color:#fff6e7;background:radial-gradient(ellipse at 12% 0,#392a1b,transparent 55%),#100f0e;font:16px/1.5 system-ui,sans-serif}main{width:min(100%,510px);margin:auto;padding:clamp(16px,5vw,28px)}button,input,a{font:inherit}a{color:inherit}button{cursor:pointer}button:disabled{opacity:.55}a:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid #ffe096;outline-offset:3px}[hidden]{display:none!important}.primary,.signup,#getSignal,#unlocked a{display:block;width:100%;text-align:center;border:0;border-radius:12px;padding:15px 16px;color:#211707;background:linear-gradient(110deg,#ffe39c,#ffbb52);font-weight:800;text-decoration:none}.wordmark{font-weight:950;font-style:italic;letter-spacing:-.075em;color:#ffcf68}.wordmark span{color:#fff4df}"""
landing="""<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>GOLDEN KEF — сигналы Lucky Jet: статистика и риски</title><meta name="description" content="Сигналы Лаки Джет: что означает расчётная модель, как читать историю коэффициентов Lucky Jet и почему точность прогнозов не подтверждена."><link rel="canonical" href="https://goldenkef.xyz/"><meta property="og:title" content="GOLDEN KEF — сигналы Lucky Jet: статистика и риски"><meta property="og:description" content="История наблюдений и объяснение ограничений статистики."><meta property="og:url" content="https://goldenkef.xyz/"><meta property="og:type" content="website"><style>"""+entry_css+"""
body{display:grid;align-items:center}.entry{overflow:hidden;border-radius:24px;background:#1b1814;border:1px solid #4e4031;box-shadow:0 24px 85px #0005}.entry img{width:100%;height:clamp(150px,31svh,260px);object-fit:cover;object-position:center 4%;display:block;mask-image:linear-gradient(#000 76%,transparent)}.entry section{padding:0 clamp(20px,6vw,32px) 24px}.entry h1{margin:0;font-size:clamp(44px,11vw,68px);line-height:1}.entry p{margin:8px 0 24px;color:#d7caba}.entry .telegram,.entry .signin{display:block;text-align:center;text-decoration:none}.entry .telegram{margin-top:10px;padding:13px;border:1px solid #6c5943;border-radius:12px;font-weight:650}.signin{padding:13px 4px 0;color:#cfbda5;font-size:14px}.guide{margin:22px 0 0;padding:4px 6px 24px;color:#d7caba}.guide h2{font-size:22px;line-height:1.2;letter-spacing:-.025em;color:#fff4df;margin:28px 0 12px}.guide p,.guide li{line-height:1.6}.guide ol{padding-left:24px}.guide li+li{margin-top:8px}.guide details{border-top:1px solid #4e4031;padding:13px 0}.guide summary{font-weight:650;color:#ffe1a4;cursor:pointer}.guide a{color:#ffcf68}</style></head><body><main><nav aria-label="Язык" style="display:flex;justify-content:center;flex-wrap:wrap;gap:12px;margin-bottom:16px"><a href="/" lang="ru" aria-current="page">Русский</a><a href="/hi/" lang="hi">हिन्दी</a><a href="/pt-br/" lang="pt-br">Português (Brasil)</a></nav><article class="entry"><div class="scene"><img src="/assets/stages/welcome.webp" alt="" fetchpriority="high" decoding="async"><h1 class="caption wordmark">GOLDEN <span>KEF</span></h1></div><section><p>Как менялся коэффициент в последних 10 раундах? Загляни в историю Lucky Jet, сравни её со средней за 100 раундов и посмотри сигнал модели на следующий раунд.</p><button id="getSignal" aria-controls="paths" aria-expanded="false">🚀 Получить сигнал</button><div id="paths" hidden><a class="signup" href="/app/profile/?mode=register">Зарегистрироваться на сайте</a><a class="telegram" href="https://t.me/goldenkef_robot">Открыть в Telegram ↗</a><a class="signin" href="/app/profile/">Уже есть аккаунт? Войти</a></div></section></article>
<article class="guide" aria-label="История, статистика и ограничения">
<h2>Статистика и история Lucky Jet</h2>
<p>GOLDEN KEF — независимый ресурс. Исторические коэффициенты не позволяют надёжно предсказать следующий раунд. Расчётная модель не имеет подтверждённой прогнозной эффективности. 18+. Азартные игры могут привести к потере денег.</p>
<nav aria-label="Языки"><a href="/" lang="ru" aria-current="page">Русский</a> · <a href="/hi/" lang="hi">हिन्दी</a> · <a href="/pt-br/" lang="pt-br">Português (Brasil)</a></nav>
<nav aria-label="Информационные разделы"><ul><li><a href="/statistics/">Статистика коэффициентов</a></li><li><a href="/history/">История наблюдений</a></li><li><a href="/records/">Рекорды выборки</a></li><li><a href="/distribution/">Распределение коэффициентов</a></li><li><a href="/methodology/">Методология и источник данных</a></li><li><a href="/model-accuracy/">Сигналы Lucky Jet: точность и ограничения</a></li><li><a href="/mean-median/">Примеры среднего и медианы</a></li><li><a href="/sample-quality/">Качество выборки</a></li><li><a href="/randomness/">Случайность и ошибка игрока</a></li><li><a href="/faq/">Частые вопросы</a></li><li><a href="/about/">О проекте</a></li><li><a href="/regional-restrictions/">Региональные ограничения</a></li><li><a href="/responsible-gaming/">Риски азартных игр</a></li><li><a href="/disclaimer/">Ограничения расчётной модели</a></li></ul></nav>
<h2>Как пользоваться открытыми материалами</h2>
<p>Начните с <a href="/methodology/">методологии</a>: она объясняет, откуда берутся записи и почему источник пока не подтверждён независимой проверкой. В <a href="/sample-quality/">разделе о качестве выборки</a> разобраны пропуски и дубликаты, а <a href="/mean-median/">примеры среднего и медианы</a> помогают отличить типичное значение от редкого максимума.</p>
<p>Все числовые учебные примеры в статьях обозначены отдельно от наблюдений. Публичные снимки могут устаревать после сборки, поэтому проверяйте время записи. Открытые материалы доступны без регистрации. Отдельные функции используют партнёрскую схему доступа; это не подтверждает точность модели. Подробнее — <a href="/about/">о проекте и коммерческом контексте</a>. О рисках для здоровья и финансов можно прочитать в <a href="https://www.who.int/ru/news-room/fact-sheets/detail/gambling">материале ВОЗ об азартных играх</a>.</p>
<h2>Что означают сигналы Лаки Джет</h2>
<p>Под сигналами Lucky Jet здесь понимаются расчётные числа демонстрационной модели, а не заранее известные коэффициенты. Независимого подтверждения точности нет. Подробнее — <a href="/model-accuracy/">проверка точности сигналов</a>.</p>
<h2>Как считается сигнал Lucky Jet</h2>
<p>После записи очередного раунда GOLDEN KEF обновляет число в карточке сигнала. В обычном расчёте недавние коэффициенты имеют больший вес, а среднее по всей истории ограничивает влияние очень высоких значений.</p>
<p>У высоких целей другое правило: каждый двадцатый записанный раунд запускает случайный выбор числа от 60× до 200×. Появление такого числа само по себе ничего не говорит о вероятности высокого коэффициента в следующей игре.</p>
<h2>Что видно в истории раундов</h2>
<p>Открой график и сравни последние 10 раундов с последними 100. Один редкий результат заметнее меняет короткое среднее. Например, если девять раундов завершились на 1,00×, а десятый — на 21,00×, среднее составит 3,00×. При этом девять из десяти результатов оказались ниже среднего.</p>
<p>Во вкладке «Баланс Робота» можно посмотреть, как менялся расчётный баланс при ставках модели. Суммы в этом разделе относятся к симуляции.</p>
<h2>Как открыть доступ на сайте</h2>
<ol><li>Нажми «Получить сигнал» и создай аккаунт GOLDEN KEF. Если тебе удобнее Telegram, там же есть переход в бот.</li><li>Открой личную ссылку из кабинета и зарегистрируйся на 1win. По метке в ссылке сайт получает подтверждение твоей регистрации.</li><li>Для доступа должны быть подтверждены пополнения на общую сумму 20 USD. Когда подтверждения поступят, в кабинете появится кнопка «Открыть сигналы».</li></ol>
<h2>Частые вопросы</h2>
<details><summary>GOLDEN KEF и 1вин — это один сервис?</summary><p>Нет. GOLDEN KEF не является официальным сайтом 1win или игры. Для отдельных функций используется партнёрская схема с 1win; она не подтверждает точность расчётной модели. <a href="/faq/">Подробнее о данных и рисках</a>.</p></details>
<details><summary>Есть ли плата за подписку?</summary><p>Отдельной платы за подписку GOLDEN KEF нет. Для доступа используется партнёрская ссылка, а пополнение поступает на игровой аккаунт 1win. Участие в игре связано с риском потери денег.</p></details>
<details><summary>Можно ли внести сумму частями?</summary><p>Да. Например, если по одному привязанному аккаунту подтверждены 5 USD и затем 15 USD, кабинет учтёт все 20 USD.</p></details>
<details><summary>Что делать, если регистрация ещё не появилась в кабинете?</summary><p>Проверь, что открывал 1win по личной ссылке из своего кабинета. Если статус долго остаётся прежним, сообщи поддержке логин GOLDEN KEF и примерное время регистрации.</p></details>
<details><summary>Где посмотреть прошлые коэффициенты Lucky Jet?</summary><p>В приложении открой вкладку «Сигнал» и прокрути до истории раундов. Подробности о показателях собраны в разделе <a href="/statistics/">«Статистика коэффициентов»</a>.</p></details>
</article></main>
<script>document.getElementById('getSignal').onclick=function(){this.hidden=true;this.setAttribute('aria-expanded','true');document.getElementById('paths').hidden=false;document.querySelector('.signup').focus()}</script></body></html>"""
# The translated entry pages are informational, not equivalents of the
# commercial Russian landing. Do not emit misleading homepage hreflang.
assert set(LOCALIZED_HOME) == set(TRANSLATIONS)
for lang, (title, desc, register, unavailable, materials, caveat) in LOCALIZED_HOME.items():
    url = base + local_path(lang, "")
    nav_label, lang_label, _, _, footer, _, _ = UI[lang]
    language_menu = "".join(f'<a href="{local_path(code,"")}" lang="{code}"'+(' aria-current="page"' if code==lang else '')+f'>{escape(LABELS[code])}</a>' for code in LANGS)
    resources = "".join(f'<a href="{local_path(lang,slug)}">{escape(item[2])}</a>' for slug,item in TRANSLATIONS[lang].items())
    html = f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><meta name="description" content="{escape(desc)}"><link rel="canonical" href="{url}">{structured_data(url,title,desc,lang)}<link rel="stylesheet" href="/style.css"></head><body><header><a class="brand" href="{local_path(lang,"")}">GOLDEN <span>KEF</span></a><nav aria-label="{escape(lang_label)}">{language_menu}</nav></header><main><section class="hero"><img class="portrait" src="/assets/golden-kef.webp" alt="GOLDEN KEF" width="650" height="241" fetchpriority="high" decoding="async"><h1>{escape(title)}</h1><p>{escape(desc)}</p><p>{escape(caveat)}</p><button type="button" disabled aria-describedby="registration-notice" style="font:inherit;font-weight:700;color:#f1e8ff;background:#352454;border:1px solid #9275c5;border-radius:12px;padding:12px 20px">{escape(register)}</button><p id="registration-notice">{escape(unavailable)}</p></section><section class="card" style="margin-top:24px"><h2>{escape(materials)}</h2><nav aria-label="{escape(nav_label)}" class="links">{resources}</nav></section></main><footer>GOLDEN KEF · {escape(footer)}</footer></body></html>'
    folder = out / lang
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / "index.html.tmp"
    tmp.write_text(html, encoding="utf-8")
    tmp.replace(folder / "index.html")

tmp=out/"index.html.tmp"
landing=landing.replace("</head>", structured_data(base+"/", "GOLDEN KEF — сигналы Lucky Jet: статистика и риски", "Сигналы Лаки Джет: что означает расчётная модель, как читать историю коэффициентов Lucky Jet и почему точность прогнозов не подтверждена.", "ru")+"</head>", 1)

tmp.write_text(landing,encoding="utf-8")
tmp.replace(out/"index.html")

profile=app/"profile"
profile.mkdir(exist_ok=True)
profile_html="""<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>GOLDEN KEF · Личный кабинет</title><style>"""+entry_css+"""
main{padding-top:clamp(24px,6svh,60px)}.topline{display:flex;align-items:center;justify-content:space-between}.topline a{font-size:14px;color:#d7caba;text-decoration:none}.wordmark{font-size:24px}h1{margin:32px 0 16px;font-size:clamp(30px,8vw,42px);line-height:1.1;letter-spacing:-.045em}.card{padding:clamp(17px,5vw,26px);background:#1d1a16;border:1px solid #493f33;border-radius:20px}.auth-tabs{display:flex;gap:4px;padding:4px;background:#100f0d;border-radius:12px;margin-bottom:20px}.auth-tabs button{flex:1;background:transparent;color:#c7baa9;border:0;border-radius:9px;padding:11px 3px}.auth-tabs button[aria-pressed=true]{background:#3a3023;color:#ffdf98;font-weight:750}form{display:grid;gap:10px}label{display:grid;gap:6px;font-size:14px;color:#ddd1c2}input{width:100%;min-height:48px;background:#131210;border:1px solid #625443;color:#fff;border-radius:10px;padding:12px}.password-wrap{position:relative}.password-wrap input{padding-right:94px}.password-wrap button{position:absolute;right:3px;top:3px;bottom:3px;padding:0 10px;border:0;color:#e6c994;background:transparent}.hint,#name{font-size:14px;color:#c9bca8;margin:0}.primary{margin-top:6px}#telegram-login{text-align:center;border-top:1px solid #453a2d;margin-top:19px;padding-top:19px}#step{font-size:27px;line-height:1.12;margin:8px 0}#progress{color:#ddd0bf}#logout{display:block;margin:18px auto 0;background:transparent;border:0;padding:9px;color:#c8baa9}#status{color:#ffe099}#status:empty{display:none}</style></head><body><main><div class="topline"><div class="wordmark">GOLDEN <span>KEF</span></div><a href="/">← На главную</a></div><h1>Твой кабинет GOLDEN KEF</h1><figure id="stageScene" class="scene stage-scene" hidden><img id="stageArt" alt=""><figcaption id="stageCaption" class="caption"></figcaption></figure><section class="card"><p id="status" role="status">Проверка сессии…</p><div id="guest" hidden><div class="auth-tabs" role="group" aria-label="Способ входа"><button id="tab-login" type="button" aria-pressed="true">Вход</button><button id="tab-register" type="button" aria-pressed="false">Регистрация</button></div><form id="credentials"><label>Логин<input id="login" autocomplete="username" minlength="4" maxlength="32" pattern="[A-Za-z0-9_]{4,32}" required placeholder="Латиница, цифры, _"></label><label for="password">Пароль</label><div class="password-wrap"><input id="password" type="password" autocomplete="current-password" minlength="8" maxlength="128" required aria-describedby="password-hint"><button id="show-password" type="button" aria-pressed="false">Показать</button></div><p class="hint" id="password-hint" hidden>Логин: 4–32 символа, пароль: от 8 символов.</p><button class="primary" id="submit" type="submit">Войти</button></form><div id="telegram-login" hidden><script async src="https://telegram.org/js/telegram-widget.js?22" data-telegram-login="GoldenKef_Robot" data-size="large" data-onauth="loginTelegram(user)"></script></div></div><div id="member" hidden><p id="name"></p><h2 id="step"></h2><p id="progress"></p><form id="partnerStep" method="post" action="/api/site/account/partner" target="_blank" rel="noopener"><button class="primary" id="partnerAction">Зарегистрироваться на 1win ↗</button></form><div class="links" id="unlocked" hidden><a href="/app/">🚀 Открыть сигналы</a></div><button id="logout">Выйти из аккаунта</button></div></section></main><script>
const el=id=>document.getElementById(id);let mode='login';
async function loginTelegram(user){try{const r=await fetch('/api/site/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(user)});if(!r.ok)throw Error();location.replace('/app/')}catch{status('Не удалось войти через Telegram. Попробуйте ещё раз.')}}
function status(s){el('status').textContent=s}
const sceneTitles={account:'Твой пропуск',registration:'Регистрация на 1win',deposit:'Пополнение баланса',access:'Сигналы открыты'};
function stageArt(stage){
 const image=el('stageArt');
 el('stageScene').hidden=!stage;
 el('stageCaption').textContent=sceneTitles[stage]||'';
 if(stage && image.dataset.stage!==stage){image.dataset.stage=stage;image.src='/assets/stages/'+stage+'.webp'}
}
function setMode(m){stageArt('account');mode=m;el('telegram-login').hidden=m!=='login';el('tab-login').setAttribute('aria-pressed',String(m==='login'));el('tab-register').setAttribute('aria-pressed',String(m==='register'));el('password-hint').hidden=m!=='register';el('submit').textContent=m==='register'?'Создать аккаунт':'Войти';el('password').autocomplete=m==='register'?'new-password':'current-password';status('')}
function showMember(p){
 stageArt(p.mode==='closed'?null:p.active?'access':p.registered?'deposit':'registration');
 el('guest').hidden=true;el('member').hidden=false;el('telegram-login').hidden=true;
 el('name').textContent=p.login;
 const credited=p.credited??p.cents;
 const usd=cents=>(cents/100).toLocaleString('ru-RU',{maximumFractionDigits:2})+' $';
 let heading,description;
 if(p.mode==='closed'){
  heading='Доступ приостановлен';
  description='Если у тебя есть вопрос по доступу, напиши в поддержку GOLDEN KEF.';
 }else if(p.active){
  heading='🔓 Сигналы открыты!';
  description='Заходи в ленту: там уже можно посмотреть сигнал модели, пролистать историю и сравнить коэффициенты за 10 и 100 раундов.';
 }else if(!p.registered){
  heading='✨ Кабинет готов, '+p.login+'!';
  description='Теперь создай игровой аккаунт по своей ссылке. Так GOLDEN KEF свяжет его с этим кабинетом. Когда 1win подтвердит регистрацию, здесь появится следующий шаг.';
 }else if(credited>0){
  heading='💳 Пополнение учтено';
  description='Для доступа учтено '+usd(credited)+' из 20 $. Осталось '+usd(Math.max(0,2000-credited))+'. Суммы складываются, а доступ открывается автоматически после подтверждения.';
 }else{
  heading='✅ Аккаунт 1win привязан';
  description='Для доступа к сигналам нужны подтверждённые пополнения на общую сумму 20 $. Здесь можно следить за суммой — страница обновится автоматически.';
 }
 el('step').textContent=heading;el('progress').textContent=description;
 el('partnerAction').textContent=p.registered?'Открыть свой аккаунт 1win ↗':'Создать аккаунт на 1win ↗';
 el('partnerStep').hidden=p.active||p.mode==='closed';el('unlocked').hidden=!p.active;status('')
}
async function refresh(){try{const r=await fetch('/api/site/account/profile',{cache:'no-store'});if(r.status===401){el('guest').hidden=false;el('member').hidden=true;setMode(new URLSearchParams(location.search).get('mode')==='register'?'register':'login');return}if(!r.ok)throw Error();showMember(await r.json())}catch(e){status('Сервис недоступен. Обновите страницу.');el('guest').hidden=true}}
el('tab-login').onclick=()=>setMode('login');el('tab-register').onclick=()=>setMode('register');el('show-password').onclick=()=>{const visible=el('password').type==='password';el('password').type=visible?'text':'password';el('show-password').textContent=visible?'Скрыть':'Показать';el('show-password').setAttribute('aria-pressed',String(visible))};
el('credentials').onsubmit=async e=>{e.preventDefault();el('submit').disabled=true;el('tab-login').disabled=true;el('tab-register').disabled=true;el('submit').innerHTML='<span class="spinner" aria-hidden="true"></span>Обработка…';status('');try{const r=await fetch('/api/site/account/auth/'+mode,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({login:el('login').value,password:el('password').value})});if(!r.ok){status(({400:'Проверьте формат логина и пароля',401:'Неверный логин или пароль',409:'Логин недоступен',429:'Слишком много попыток. Повторите через 15 минут.'})[r.status]||'Ошибка сервера');return}el('password').value='';await refresh()}catch(e){status('Ошибка соединения')}finally{el('submit').disabled=false;el('tab-login').disabled=false;el('tab-register').disabled=false;el('submit').textContent=mode==='register'?'Зарегистрироваться':'Войти'}};
el('logout').onclick=async()=>{el('logout').disabled=true;try{const r=await fetch('/api/site/account/logout',{method:'POST'});if(!r.ok)throw Error();await refresh()}catch(e){status('Не удалось выйти. Повторите попытку.')}finally{el('logout').disabled=false}};
refresh();setInterval(()=>{if(!document.hidden&&!el('member').hidden)refresh()},5000);document.addEventListener('visibilitychange',()=>{if(!document.hidden&&!el('member').hidden)refresh()});</script></body></html>"""
tmp=profile/"index.html.tmp"
tmp.write_text(profile_html,encoding="utf-8")
tmp.replace(profile/"index.html")
