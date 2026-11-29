#!/usr/bin/env python3
"""Generate public informational pages; no account data or gambling links."""
from pathlib import Path
from html import escape
import sys
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
base="https://goldenkef.xyz"
pages={
"":("Golden Kef — история коэффициентов Lucky Jet","Независимый информационный ресурс об исторической статистике Lucky Jet.","История в цифрах", "GOLDEN KEF — независимый информационный проект. Изучайте способы описания прошлых раундов, статистические показатели и ограничения исторических данных.", [("Что можно узнать из истории","История показывает уже завершённые раунды. Она не раскрывает результат следующего раунда."),("Как читать статистику","Среднее, медиана и распределение описывают выборку с разных сторон.")]),
"statistics":("Статистика Lucky Jet: среднее и медиана","Как интерпретировать исторические коэффициенты и размер выборки.","Статистика коэффициентов","Статистические показатели описывают наблюдения, а не гарантируют будущий результат.",[("Среднее","Сумма наблюдений, делённая на их количество. Редкие большие значения могут сильно менять среднее."),("Медиана","Середина упорядоченной выборки. Она менее чувствительна к отдельным экстремальным значениям."),("Размер выборки","При сравнении периодов важно учитывать количество наблюдений и полноту сбора.")]),
"history":("История раундов Lucky Jet — как читать данные","Что означает история коэффициентов, время наблюдения и пропуски.","История раундов","История — последовательность завершённых наблюдений.",[("Время наблюдения","Время записи может отличаться от времени самого события."),("Пропуски","При остановке сбора часть раундов может отсутствовать. Не следует считать неполную историю полной.")]),
"records":("Рекорды коэффициентов Lucky Jet — методология","Как определять максимумы в исторической выборке.","Рекорды и максимумы","Максимум — наибольшее значение в конкретной выборке.",[("Период","Рекорд за сутки и рекорд за всё время наблюдений — разные показатели."),("Ограничения","Высокий прошлый коэффициент не свидетельствует о вероятности такого результата в следующем раунде.")]),
"faq":("Вопросы о Golden Kef и статистике Lucky Jet","Ответы о данных, независимости проекта и рисках.","Частые вопросы","Ответы на основные вопросы.",[("Это официальный сайт игры?","Нет. GOLDEN KEF — независимый информационный проект."),("Можно ли предсказать следующий раунд?","Исторические коэффициенты не позволяют надёжно предсказать следующий результат."),("Есть ли риск потери денег?","Да. Азартные игры могут привести к потере всей ставки. Только для совершеннолетних там, где это законно.")]),
"about":("О проекте GOLDEN KEF","Цели и ограничения независимого информационного проекта.","О проекте","Мы объясняем историческую статистику и способы её интерпретации.",[("Независимость","Названия сторонних продуктов используются для описания тематики. Сайт не является официальным ресурсом игры."),("Ответственное использование","Материалы носят информационный характер и не являются рекомендацией делать ставки.")])
}
nav=[("","Главная"),("statistics","Статистика"),("history","История"),("records","Рекорды"),("faq","FAQ"),("about","О проекте")]
css="""*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 80% 0,#36205b,transparent 48%),#100b20;color:#eee8fa;font:16px/1.65 system-ui,sans-serif}a{color:#eac780}header,main,footer{max-width:1100px;margin:auto;padding:24px}header{display:flex;gap:24px;align-items:center;flex-wrap:wrap}.brand{font-weight:900;letter-spacing:.18em;text-decoration:none}nav{display:flex;gap:18px;flex-wrap:wrap}nav a{text-decoration:none;color:#d7c6ed}nav a[aria-current]{color:#ffda8d}h1{font-size:clamp(2.5rem,7vw,5rem);line-height:1.05;color:#ffdc91;margin:20px 0}h2{line-height:1.2;color:#f1d18f}.hero{padding:clamp(24px,6vw,72px);border:1px solid #765399;border-radius:32px;background:radial-gradient(circle at 85% 25%,#a87cf344,transparent 35%),linear-gradient(140deg,#25183e,#140d28);position:relative;overflow:hidden}.eyebrow{letter-spacing:.22em;color:#cbb0f6;font-size:.8rem}.hero p{max-width:650px;font-size:1.2rem}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px;margin:24px 0}.card{background:#211632;border:1px solid #493362;border-radius:20px;padding:24px}.links{display:flex;gap:16px;flex-wrap:wrap}.links a{padding:10px 18px;border:1px solid #8d70b4;border-radius:12px;text-decoration:none}footer{color:#c3b5d7;border-top:1px solid #493362;font-size:.9rem}a:focus-visible{outline:3px solid #ffdc91;outline-offset:4px}@media(max-width:600px){header,main,footer{padding:16px}nav{gap:12px}}"""
css += """body{background:radial-gradient(ellipse at 50% 10%,#432477 0,transparent 55%),#100b20}.hero{min-height:330px;background:radial-gradient(ellipse at 85% 45%,#b364ff55,transparent 40%),linear-gradient(145deg,#30204f,#1a1032);box-shadow:0 0 45px #8c42fa20;border-color:#8855ca}.hero:after{content:"";position:absolute;right:-35px;bottom:-90px;width:260px;height:260px;border-radius:50%;border:2px solid #ad7bff66;box-shadow:0 0 35px #a55cff44,inset 0 0 70px #7138be55;pointer-events:none}.hero p,.hero h1,.eyebrow{position:relative;z-index:1}h1{color:#fff;text-shadow:0 0 30px #a85bff77}.brand{color:#fff;text-shadow:0 0 16px #bd77ff}.card{background:linear-gradient(150deg,#2d1c49,#1a122d);border-color:#694397;box-shadow:0 8px 25px #08051055}.links a{background:#38205b;border-color:#8754c7;color:#fff}.links a:hover{background:#58358b}nav a[aria-current]{color:#d8a8ff;border-bottom:2px solid #b878ff}.eyebrow{color:#e1bcff}h2{color:#e6c8ff}header{border-bottom:1px solid #533575}.hero{isolation:isolate}@media(max-width:600px){.hero{min-height:270px}.hero:after{width:150px;height:150px;bottom:-55px}}"""
(out/"style.css").write_text(css,encoding="utf-8")
def public_stats():
    import json, math, statistics
    from datetime import datetime, timezone
    try:
        data=json.loads(Path("/var/lib/luckyjet-history/round-view.json").read_text())
        avg=data["average"]
        values=[float(row[1]) for row in data["chart_rounds"]]
        values=[v for v in values if math.isfinite(v) and v>=1]
        latest=datetime.fromisoformat(avg["latest"])
        age=(datetime.now(timezone.utc)-latest).total_seconds()
        if not values or not 0<=age<=300:
            return '<section class="card">Свежие данные временно недоступны.</section>'
        metrics=[("Записано раундов",str(int(avg["count"]))),("Среднее за весь период",f'{float(avg["mean"]):.2f}×'),("Медиана последних наблюдений",f'{statistics.median(values):.2f}×'),("Максимум за весь период",f'{float(data["highs"]["all"]["value"]):.2f}×')]
        cards="".join(f'<article class="card"><h2>{escape(k)}</h2><strong style="font-size:2rem">{escape(v)}</strong></article>' for k,v in metrics)
        bands=[(1,2),(2,5),(5,10),(10,50),(50,math.inf)]
        rows="".join(f'<li>{lo}–{hi if math.isfinite(hi) else "∞"}×: {sum(lo<=v<hi for v in values)} ({100*sum(lo<=v<hi for v in values)/len(values):.1f}%)</li>' for lo,hi in bands)
        return f'<section class="grid">{cards}</section><section class="card"><h2>Распределение последних {len(values)} наблюдений</h2><ul>{rows}</ul><p>Последняя запись: {escape(latest.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"))}. Только завершённые наблюдения.</p></section>'
    except (OSError,ValueError,KeyError,TypeError,IndexError,OverflowError):
        return '<section class="card">Исторические данные временно недоступны.</section>'

stats=public_stats()

for slug,(title,desc,h1,intro,sections) in pages.items():
 url=base+("/"+slug+"/" if slug else "/")
 links="".join(f'<a href="/{k+"/" if k else ""}"'+(' aria-current="page"' if k==slug else '')+f'>{v}</a>' for k,v in nav)
 cards="".join(f'<article class="card"><h2>{escape(h)}</h2><p>{escape(p)}</p></article>' for h,p in sections)
 html=f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><meta name="description" content="{escape(desc)}"><link rel="canonical" href="{url}"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}"><meta property="og:url" content="{url}"><meta property="og:type" content="website"><link rel="stylesheet" href="/style.css"></head><body><header><a class="brand" href="/">GOLDEN KEF</a><nav aria-label="Навигация">{links}</nav></header><main><section class="hero"><span class="eyebrow">GOLDEN KEF / LUCKY SPACE</span><h1>{escape(h1)}</h1><p>{escape(intro)}</p></section><section class="grid">{cards}</section>{stats if slug in ("","statistics","records") else ""}<section class="card"><h2>Другие материалы</h2><div class="links">{links}</div></section></main><footer>GOLDEN KEF · Независимый информационный ресурс. 18+. Исторические данные не гарантируют будущих результатов.</footer></body></html>'
 folder=out/slug
 folder.mkdir(exist_ok=True)
 tmp=folder/"index.html.tmp"
 (folder/"index.html.tmp").write_text(html,encoding="utf-8")
 tmp.replace(folder/"index.html")
(out/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+base+"/sitemap.xml\n",encoding="utf-8")
(out/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+"".join("<url><loc>"+base+("/"+k+"/" if k else "/")+"</loc></url>" for k in pages)+"</urlset>",encoding="utf-8")
