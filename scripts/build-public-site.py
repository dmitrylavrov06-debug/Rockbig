#!/usr/bin/env python3
"""Generate public informational pages; no account data or gambling links."""
from pathlib import Path
from html import escape
import sys
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
base="https://goldenkef.xyz"

# Plain-text overrides stored in the existing application database.
# The catalog contains defaults only, never credentials or account data.
import json
import os
import sqlite3
from contextlib import closing
from html import unescape
catalog = {}
overrides = {}
text_db = Path(os.environ.get("GOLDENKEF_TEXT_DB", "/opt/luckyjet/data.db"))
if text_db.exists():
    with closing(sqlite3.connect(text_db.resolve().as_uri() + "?mode=ro", uri=True, timeout=10)) as c:
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='site_text_override'").fetchone():
            overrides = dict(c.execute("SELECT key,value FROM site_text_override"))

def editable(key, default, label, locale):
    catalog[key] = {"default": default, "label": label, "locale": locale}
    return overrides.get(key, default)

def page_copy(prefix, locale, title, desc, heading, intro, sections):
    fields = (title, desc, heading, intro)
    keys = ("title", "description", "heading", "intro")
    labels = ("SEO: заголовок", "SEO: описание", "Заголовок", "Вступление")
    values = [editable(prefix+"."+k, v, prefix+" · "+label, locale) for k,v,label in zip(keys,fields,labels)]
    blocks = [(editable(f"{prefix}.block{i}.heading", h, f"{prefix} · блок {i+1}: заголовок",locale),
               editable(f"{prefix}.block{i}.body", p, f"{prefix} · блок {i+1}: текст",locale))
              for i,(h,p) in enumerate(sections)]
    return (*values, blocks)

# Extract visible source copy without exposing HTML, JavaScript or URLs for editing.
# Keys depend on the original text, not the administrator's edited value.
import re
import hashlib
from html.parser import HTMLParser

def copy_key(prefix, kind, default):
    return prefix+"."+kind+"."+hashlib.sha256(default.encode("utf-8")).hexdigest()[:20]

def visible_copy(prefix, label, default):
    # Keep risk, security and accuracy disclosures fixed.
    return (bool(re.search(r"[А-Яа-яЁё]", default)) or default in ("GOLDEN", "KEF", "LUCKY SPACE", "FAQ")) and not re.search(
        r"18\+|не гарантиру|не прогноз|не предсказ|не рекомендац|риск.*потер|потер.*всей|не отправляй парол|не повторяй платёж|случайный выбор|не говорит о вероятности|симуляци|Модель ставок|Старт — 1%|не игровой баланс|заёмные деньги|мог бы Выиграть|расчётная выплата",
        default, re.I)

def register_copy(prefix, kind, default, label):
    return editable(copy_key(prefix,kind,default), default, label+" · "+default[:100], "ru")

# Only the listed JS string literals are UI copy; identifiers, HTML, selectors,
# endpoints, account state, calculations and events are never translated.
APP_JS_COPY = (
    "Космические анимации","Звёзды и световые эффекты","Звуки интерфейса","Тихий звук переключения разделов","Вибрация","Тактильный отклик навигации",
    "Индикатор событий","Счётчик непрочитанных в меню","Экономичный режим","Отключает декоративные эффекты",
    "Войдите через Telegram, чтобы посмотреть свои уведомления.","Открыть поддержку","Уведомлений пока нет.","Не удалось загрузить уведомления.","Не удалось отметить уведомления.",
    "Гость","Вход через Telegram открывает профиль бота.","Войдите через Telegram для просмотра истории.","Пользователь","ID аккаунта: ","● Открыт","● Закрыт",
    "Подтверждена","Не подтверждена","Смена аккаунта","Нет записей","Не удалось загрузить профиль. Открой раздел повторно.",
    "Итог текущего цикла: ","Ожидаем первый расчёт.","Цикл ","Прибыль зафиксирована: +","Потеря: ","Баланс при закрытии: ",
    "История обновлена после четырёх полных потерь.","Завершённых циклов пока нет."," при цели ","Нет активной ставки.","Всего рассчитано: "," · Цель достигнута: "," · Пропущено ставок: ",
    "Ставки доступны после активации"," · раунд …","Ставка "," · цель "," · итог ","Первый результат появится после нового раунда.",
    "Выход робота: ","Цель "," не достигнута"," · Ставка "," · Выплата "," · Чистый итог ","Сохранённой ставки робота на этот раунд нет.","Сегодня пока нет записанных прибыльных ставок.",
    "Чистая прибыль · ставка "," · выход "," · выплата ","Последние "," из выбранных "," раундов","Нет данных","Медиана","Среднее","Минимум","Максимум","До 2×","50× и выше","Показано "," раундов · нажми на точку","Раунд …",
    "Открыть мой аккаунт ↗","Зарегистрироваться ↗","Ссылка пока недоступна","Открыть игру ↗","Начни с регистрации по своей ссылке. Подтверждение придёт в Telegram.",
    "Войди через Telegram, чтобы проверить доступ к сигналам.","Войти через Telegram","По всей истории · ","Пока нет статистики","Имя недоступно","Отозвать доступ","Активировать",
    "Не удалось изменить доступ.","Открой приложение из личного чата Telegram.","Доступ ожидает активации.","Открой приложение заново из Telegram.","Не удалось получить данные. Повторяем подключение…",
)
PROFILE_JS_COPY = (
    "Не удалось войти через Telegram. Попробуйте ещё раз.","Твой пропуск","Регистрация на 1win","Пополнение баланса","Сигналы открыты",
    "Создать аккаунт","Войти","Доступ приостановлен","Если у тебя есть вопрос по доступу, напиши в поддержку GOLDEN KEF.","🔓 Сигналы открыты!",
    "Заходи в ленту: там уже можно посмотреть сигнал модели, пролистать историю и сравнить коэффициенты за 10 и 100 раундов.",
    "✨ Кабинет готов, ","Теперь создай игровой аккаунт по своей ссылке. Так GOLDEN KEF свяжет его с этим кабинетом. Когда 1win подтвердит регистрацию, здесь появится следующий шаг.",
    "💳 Пополнение учтено","Для доступа учтено "," из 20 $. Осталось ",". Суммы складываются, а доступ открывается автоматически после подтверждения.",
    "✅ Аккаунт 1win привязан","Для доступа к сигналам нужны подтверждённые пополнения на общую сумму 20 $. Здесь можно следить за суммой — страница обновится автоматически.",
    "Открыть свой аккаунт 1win ↗","Создать аккаунт на 1win ↗","Сервис недоступен. Обновите страницу.","Скрыть","Показать",
    "Проверьте формат логина и пароля","Неверный логин или пароль","Логин недоступен","Слишком много попыток. Повторите через 15 минут.",
    "Ошибка сервера","Ошибка соединения","Зарегистрироваться","Не удалось выйти. Повторите попытку.",
)

class SiteCopyParser(HTMLParser):
    attrs_pattern = re.compile(r'''(?P<lead>\b(?:aria-label|placeholder|title|alt|content)\s*=\s*)(?P<q>["'])(?P<value>.*?)(?P=q)''', re.I|re.S)

    def __init__(self, prefix, label, js_copy=()):
        super().__init__(convert_charrefs=False)
        self.prefix, self.label = prefix, label
        self.parts = []
        self.raw = None
        self.js_pattern = re.compile("|".join(re.escape("'"+v+"'") for v in sorted(set(js_copy),key=len,reverse=True))) if js_copy else None

    def start(self, tag, attrs):
        raw = self.get_starttag_text()
        is_meta = tag == "meta" and dict(attrs).get("name",dict(attrs).get("property")) in ("description","og:title","og:description")
        def replace_attr(m):
            if "content" in m.group("lead").lower() and not is_meta:
                return m.group(0)
            value = unescape(m.group("value"))
            if not visible_copy(self.prefix,self.label,value): return m.group(0)
            new = register_copy(self.prefix,"attr",value,self.label)
            if new == value: return m.group(0)
            return m.group("lead")+m.group("q")+escape(new,quote=True)+m.group("q")
        self.parts.append(self.attrs_pattern.sub(replace_attr,raw))
        if tag in ("script","style"): self.raw=tag

    def handle_starttag(self,tag,attrs): self.start(tag,attrs)
    def handle_startendtag(self,tag,attrs): self.start(tag,attrs)
    def handle_endtag(self,tag):
        self.parts.append("</"+tag+">")
        if self.raw==tag: self.raw=None
    def handle_data(self,data):
        if self.raw=="script" and self.js_pattern:
            def replace_js(m):
                default=m.group(0)[1:-1]
                new=register_copy(self.prefix,"message",default,self.label+" · сообщение")
                if default==new: return m.group(0)
                # Preserve spacing around fragments concatenated with a number/name.
                if default.startswith(" ") and not new.startswith(" "): new=" "+new
                if default.endswith(" ") and not new.endswith(" "): new+=" "
                return json.dumps(new,ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
            self.parts.append(self.js_pattern.sub(replace_js,data))
        elif self.raw:
            self.parts.append(data)
        elif visible_copy(self.prefix,self.label,data.strip()):
            default=data.strip()
            new=register_copy(self.prefix,"text",default,self.label)
            if new==default: self.parts.append(data)
            else:
                lead=data[:len(data)-len(data.lstrip())]
                tail=data[len(data.rstrip()):]
                self.parts.append(lead+escape(new)+tail)
        else: self.parts.append(data)
    def handle_entityref(self,name): self.parts.append("&"+name+";")
    def handle_charref(self,name): self.parts.append("&#"+name+";")
    def handle_comment(self,data): self.parts.append("<!--"+data+"-->")
    def handle_decl(self,decl): self.parts.append("<!"+decl+">")
    def handle_pi(self,data): self.parts.append("<?"+data+">")

def render_copy(doc,prefix,label,js_copy=()):
    parser=SiteCopyParser(prefix,label,js_copy)
    parser.feed(doc)
    parser.close()
    return "".join(parser.parts)


pages={
"":("Golden Kef — история коэффициентов Lucky Jet","Независимый информационный ресурс об исторической статистике Lucky Jet.","История в цифрах", "GOLDEN KEF — независимый информационный проект. Изучайте способы описания прошлых раундов, статистические показатели и ограничения исторических данных.", [("Что можно узнать из истории","История показывает уже завершённые раунды. Она не раскрывает результат следующего раунда."),("Как читать статистику","Среднее, медиана и распределение описывают выборку с разных сторон.")]),
"aviator":("Aviator — демонстрационный режим | GOLDEN KEF","Демонстрационные коэффициенты Aviator и статистика тестовой выборки. Не прогноз результатов игры.","Aviator", "Отдельный раздел Aviator. Проверяйте режим данных на карточке ниже: демонстрационные значения не являются результатами игры.",[("Что показывает раздел","В деморежиме используются синтетические числа для проверки интерфейса. Они не отражают вероятность выигрыша."),("Отдельная история","Данные Aviator не смешиваются с Lucky Jet. Реальный источник требует отдельного подключения.")]),
"statistics":("Статистика Lucky Jet: среднее и медиана","Как интерпретировать исторические коэффициенты и размер выборки.","Статистика коэффициентов","Статистические показатели описывают наблюдения, а не гарантируют будущий результат.",[("Среднее","Сумма наблюдений, делённая на их количество. Редкие большие значения могут сильно менять среднее."),("Медиана","Середина упорядоченной выборки. Она менее чувствительна к отдельным экстремальным значениям."),("Размер выборки","При сравнении периодов важно учитывать количество наблюдений и полноту сбора.")]),
"history":("История раундов Lucky Jet — как читать данные","Что означает история коэффициентов, время наблюдения и пропуски.","История раундов","История — последовательность завершённых наблюдений.",[("Время наблюдения","Время записи может отличаться от времени самого события."),("Пропуски","При остановке сбора часть раундов может отсутствовать. Не следует считать неполную историю полной.")]),
"records":("Рекорды коэффициентов Lucky Jet — методология","Как определять максимумы в исторической выборке.","Рекорды и максимумы","Максимум — наибольшее значение в конкретной выборке.",[("Период","Рекорд за сутки и рекорд за всё время наблюдений — разные показатели."),("Ограничения","Высокий прошлый коэффициент не свидетельствует о вероятности такого результата в следующем раунде.")]),
"faq":("Вопросы о Golden Kef и статистике Lucky Jet","Ответы о данных, независимости проекта и рисках.","Частые вопросы","Ответы на основные вопросы.",[("Это официальный сайт игры?","Нет. GOLDEN KEF — независимый информационный проект."),("Можно ли предсказать следующий раунд?","Исторические коэффициенты не позволяют надёжно предсказать следующий результат."),("Есть ли риск потери денег?","Да. Азартные игры могут привести к потере всей ставки. Только для совершеннолетних там, где это законно.")]),
"about":("О проекте GOLDEN KEF","Цели и ограничения независимого информационного проекта.","О проекте","Мы объясняем историческую статистику и способы её интерпретации.",[("Независимость","Названия сторонних продуктов используются для описания тематики. Сайт не является официальным ресурсом игры."),("Ответственное использование","Материалы носят информационный характер и не являются рекомендацией делать ставки.")])
}
nav=[("","Главная"),("aviator","Aviator"),("statistics","Статистика"),("history","История"),("records","Рекорды"),("faq","FAQ"),("about","О проекте")]
nav=[(k,escape(editable("ru.nav."+(k or "home"),v,"Меню · "+v,"ru"))) for k,v in nav]
css="""*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 80% 0,#36205b,transparent 48%),#100b20;color:#eee8fa;font:16px/1.65 system-ui,sans-serif}a{color:#eac780}header,main,footer{max-width:1100px;margin:auto;padding:24px}header{display:flex;gap:24px;align-items:center;flex-wrap:wrap}.brand{font-weight:900;letter-spacing:.18em;text-decoration:none}nav{display:flex;gap:18px;flex-wrap:wrap}nav a{text-decoration:none;color:#d7c6ed}nav a[aria-current]{color:#ffda8d}h1{font-size:clamp(2.5rem,7vw,5rem);line-height:1.05;color:#ffdc91;margin:20px 0}h2{line-height:1.2;color:#f1d18f}.hero{padding:clamp(24px,6vw,72px);border:1px solid #765399;border-radius:32px;background:radial-gradient(circle at 85% 25%,#a87cf344,transparent 35%),linear-gradient(140deg,#25183e,#140d28);position:relative;overflow:hidden}.eyebrow{letter-spacing:.22em;color:#cbb0f6;font-size:.8rem}.hero p{max-width:650px;font-size:1.2rem}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px;margin:24px 0}.card{background:#211632;border:1px solid #493362;border-radius:20px;padding:24px}.links{display:flex;gap:16px;flex-wrap:wrap}.links a{padding:10px 18px;border:1px solid #8d70b4;border-radius:12px;text-decoration:none}footer{color:#c3b5d7;border-top:1px solid #493362;font-size:.9rem}a:focus-visible{outline:3px solid #ffdc91;outline-offset:4px}@media(max-width:600px){header,main,footer{padding:16px}nav{gap:12px}}"""
css += """body{background:radial-gradient(ellipse at 50% 10%,#432477 0,transparent 55%),#100b20}.hero{min-height:330px;background:radial-gradient(ellipse at 85% 45%,#b364ff55,transparent 40%),linear-gradient(145deg,#30204f,#1a1032);box-shadow:0 0 45px #8c42fa20;border-color:#8855ca}.hero:after{content:"";position:absolute;right:-35px;bottom:-90px;width:260px;height:260px;border-radius:50%;border:2px solid #ad7bff66;box-shadow:0 0 35px #a55cff44,inset 0 0 70px #7138be55;pointer-events:none}.hero p,.hero h1,.eyebrow{position:relative;z-index:1}h1{color:#fff;text-shadow:0 0 30px #a85bff77}.brand{color:#fff;text-shadow:0 0 16px #bd77ff}.card{background:linear-gradient(150deg,#2d1c49,#1a122d);border-color:#694397;box-shadow:0 8px 25px #08051055}.links a{background:#38205b;border-color:#8754c7;color:#fff}.links a:hover{background:#58358b}nav a[aria-current]{color:#d8a8ff;border-bottom:2px solid #b878ff}.eyebrow{color:#e1bcff}h2{color:#e6c8ff}header{border-bottom:1px solid #533575}.hero{isolation:isolate}@media(max-width:600px){.hero{min-height:270px}.hero:after{width:150px;height:150px;bottom:-55px}}"""
css += """:root{color-scheme:dark;--text:#f5f3ff;--dim:#c1b9d9;--line:#51436e}body{color:var(--text);background:radial-gradient(ellipse at 12% 5%,#33205c 0,transparent 45%),radial-gradient(ellipse at 90% 48%,#10294c 0,transparent 55%),#090914}body:before{content:"";position:fixed;inset:0;pointer-events:none;background-image:radial-gradient(circle,#fff9 1px,transparent 1.5px),radial-gradient(circle,#ad9cff88 1px,transparent 1.5px);background-size:83px 97px,137px 151px;opacity:.35;animation:spaceDrift 40s linear infinite}@keyframes spaceDrift{to{background-position:83px 97px,137px 151px}}header,main,footer{position:relative}.brand{font:italic 950 clamp(27px,5vw,39px)/1 system-ui,sans-serif;color:#ffd23f;letter-spacing:-.075em;text-shadow:0 0 22px #f8bc5455}.brand span{color:#fff9e5}.hero{background:radial-gradient(ellipse at 50% 10%,#50347a,#17152d 65%);border-color:#8d70bc;text-align:center;padding:0 24px 36px;min-height:0}.hero:after{display:none}.portrait{display:block;width:min(100%,650px);height:auto;aspect-ratio:2.7;object-fit:cover;object-position:center 6%;margin:0 auto 12px;mask-image:linear-gradient(#000 58%,transparent)}.hero p{margin:12px auto;color:#c1b9d9}.hero h1{color:#ffe4a0;text-shadow:0 3px 0 #72512a,0 0 26px #bd8cff80;font-size:clamp(2rem,6vw,4rem);letter-spacing:-.055em}.card{background:linear-gradient(145deg,#1d1834f5,#111729f5);border-color:#554576;border-radius:22px}.card strong{color:#ffe4a0;font-variant-numeric:tabular-nums}.card h2{color:#f0e9ff}.links a,nav a[aria-current]{background:#352454;color:#f1e8ff;border:1px solid #9275c5;border-radius:12px;padding:8px 12px}nav{align-items:center}footer{color:#c1b9d9}@media(max-width:600px){header{justify-content:center}nav{justify-content:center;gap:8px;font-size:13px}.hero{padding:0 16px 24px}.grid{grid-template-columns:1fr 1fr;gap:10px}.card{padding:14px}.card h2{font-size:16px}}@media(prefers-reduced-motion:reduce){body:before{animation:none}}"""
(out/"style.css").write_text(css,encoding="utf-8")
ru_stats_copy = {key: editable("ru.stats."+key, default, "Статистика · "+default, "ru") for key,default in (
    ("stale","Свежие данные временно недоступны."), ("unavailable","Исторические данные временно недоступны."),
    ("count","Записано раундов"), ("mean","Среднее за весь период"), ("median","Медиана последних наблюдений"),
    ("maximum","Максимум за весь период"), ("distribution","Распределение последних"), ("observations","наблюдений"), ("last","Последняя запись:"),
)}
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
            return '<section class="card">'+escape(ru_stats_copy["stale"])+'</section>'
        metrics=[(ru_stats_copy["count"],str(int(avg["count"]))),(ru_stats_copy["mean"],f'{float(avg["mean"]):.2f}×'),(ru_stats_copy["median"],f'{statistics.median(values):.2f}×'),(ru_stats_copy["maximum"],f'{float(data["highs"]["all"]["value"]):.2f}×')]
        cards="".join(f'<article class="card"><h2>{escape(k)}</h2><strong style="font-size:2rem">{escape(v)}</strong></article>' for k,v in metrics)
        bands=[(1,2),(2,5),(5,10),(10,50),(50,math.inf)]
        rows="".join(f'<li>{lo}–{hi if math.isfinite(hi) else "∞"}×: {sum(lo<=v<hi for v in values)} ({100*sum(lo<=v<hi for v in values)/len(values):.1f}%)</li>' for lo,hi in bands)
        return f'<section class="grid">{cards}</section><section class="card"><h2>{escape(ru_stats_copy["distribution"])} {len(values)} {escape(ru_stats_copy["observations"])}</h2><ul>{rows}</ul><p>{escape(ru_stats_copy["last"])} {escape(latest.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"))}. Только завершённые наблюдения.</p></section>'
    except (OSError,ValueError,KeyError,TypeError,IndexError,OverflowError):
        return '<section class="card">'+escape(ru_stats_copy["unavailable"])+'</section>'

def aviator_demo_html():
    return """<section class="card" id="aviator-demo">
<h2>ДЕМО · случайные тестовые данные</h2>
<p><strong>Не реальные раунды. Не прогноз и не рекомендация делать ставки.</strong></p>
<div class="grid">
<article class="card"><h2>Демо-сигнал (случайный пример)</h2><strong id="av-example" style="font-size:2rem">—</strong></article>
<article class="card"><h2>Среднее 10 демо-значений</h2><strong id="av-mean10">—</strong></article>
<article class="card"><h2>Среднее 100 демо-значений</h2><strong id="av-mean100">—</strong></article>
</div>
<h2>Синтетическая история</h2><p id="av-history">—</p>
<p>Новые тестовые значения каждые 20 секунд. 18+.</p>
<noscript>Для отображения демонстрационных значений нужен JavaScript.</noscript>
</section><script>
(() => {
  const mod = (a,m) => ((a % m) + m) % m;
  function sample(index) {
    let state = mod(index,2147483646)+1;
    for(let i=0;i<3;i++) state = state*48271 % 2147483647;
    return 100 + state % 901;
  }
  const fmt = cents => (cents/100).toFixed(2) + '×';
  let previous = null;
  function update() {
    const slot = Math.floor(Date.now()/20000);
    if(slot === previous) return;
    previous=slot;
    const values = Array.from({length:100}, (_,i)=>sample(slot-i));
    const mean = a => a.reduce((sum,v)=>sum+v,0)/a.length;
    document.getElementById('av-example').textContent=fmt(sample(slot+1000000));
    document.getElementById('av-mean10').textContent=fmt(mean(values.slice(0,10)));
    document.getElementById('av-mean100').textContent=fmt(mean(values));
    document.getElementById('av-history').textContent=values.slice(0,10).map(fmt).join(' · ');
  }
  update(); setInterval(update,1000);
})();
</script>"""


def aviator_stats():
    """Read a separate, explicitly identified snapshot of completed Aviator rounds."""
    import math
    import statistics
    from datetime import datetime, timezone
    if os.environ.get("GOLDENKEF_AVIATOR_MODE", "demo") != "real":
        return aviator_demo_html()
    unavailable = '<section class="card" role="status"><h2>Сигнал модели Aviator</h2><strong style="font-size:2rem">—</strong><p>Данные Aviator пока недоступны. Ожидается отдельный источник завершённых раундов.</p></section>'
    try:
        path = Path(os.environ.get("GOLDENKEF_AVIATOR_DATA", "/var/lib/aviator-history/round-view.json"))
        if path.stat().st_size > 2_000_000:
            return unavailable
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["game"] != "aviator" or not isinstance(data["rounds"], list):
            return unavailable
        latest = datetime.fromisoformat(data["updated_at"].replace("Z", "+00:00"))
        if latest.tzinfo is None:
            return unavailable
        age = (datetime.now(timezone.utc) - latest).total_seconds()
        if not 0 <= age <= 300:
            return '<section class="card" role="status"><h2>Сигнал модели Aviator</h2><strong style="font-size:2rem">—</strong><p>Данные устарели. Дождитесь обновления истории Aviator.</p></section>'
        values = []
        seen = set()
        for row in data["rounds"][:100]:
            if not isinstance(row, list) or len(row) != 2 or not isinstance(row[0], str) or not row[0] or row[0] in seen:
                return unavailable
            if isinstance(row[1], bool) or not isinstance(row[1], (int, float)):
                return unavailable
            v = float(row[1])
            if not math.isfinite(v) or v < 1:
                return unavailable
            seen.add(row[0])
            values.append(v)
        if not values:
            return unavailable
        def fmt(v):
            return f"{v:.2f}×"
        signal = fmt(statistics.median(values[:10])) if len(values) >= 10 else "—"
        mean10 = fmt(statistics.mean(values[:10])) if len(values) >= 10 else "—"
        mean100 = fmt(statistics.mean(values[:100])) if len(values) >= 100 else "—"
        cards = "".join(f'<article class="card"><h2>{label}</h2><strong style="font-size:2rem">{value}</strong></article>' for label, value in (
            ("Сигнал модели Aviator (демонстрационный)", signal),
            ("Среднее последних 10", mean10),
            ("Среднее последних 100", mean100),
            ("Раундов в выборке", str(len(values))),
        ))
        rows = "".join(f'<li>{fmt(v)}</li>' for v in values[:20])
        stamp = latest.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        return f'<section class="grid">{cards}</section><section class="card"><h2>История раундов Aviator</h2><p>Последняя запись: {stamp}. Снимок данных на момент сборки страницы, не онлайн-поток.</p><p>Ориентир описывает прошлую выборку и не предсказывает следующий результат. 18+.</p><ol>{rows}</ol></section>'
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
        return unavailable

stats=public_stats()

for slug,(title,desc,h1,intro,sections) in pages.items():
 if not slug:
  continue
 title,desc,h1,intro,sections=page_copy("ru."+slug,"ru",title,desc,h1,intro,sections)
 url=base+("/"+slug+"/" if slug else "/")
 links="".join(f'<a href="/{k+"/" if k else ""}"'+(' aria-current="page"' if k==slug else '')+f'>{v}</a>' for k,v in nav)
 cards="".join(f'<article class="card"><h2>{escape(h)}</h2><p>{escape(p)}</p></article>' for h,p in sections)
 html=f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><meta name="description" content="{escape(desc)}"><link rel="canonical" href="{url}"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}"><meta property="og:url" content="{url}"><meta property="og:type" content="website"><link rel="stylesheet" href="/style.css"></head><body><header><a class="brand" href="/">GOLDEN <span>KEF</span></a><nav aria-label="Навигация">{links}</nav></header><main><section class="hero"><img class="portrait" src="/assets/golden-kef.webp" alt="GOLDEN KEF" width="650" height="241"><span class="eyebrow">GOLDEN KEF / LUCKY SPACE</span><h1>{escape(h1)}</h1><p>{escape(intro)}</p><div class="links" style="justify-content:center"><a href="/app/">Открыть платформу</a></div></section><section class="grid">{cards}</section>{aviator_stats() if slug == "aviator" else stats if slug in ("","statistics","records") else ""}<section class="card"><h2>Другие материалы</h2><div class="links">{links}</div></section></main><footer>GOLDEN KEF · Независимый информационный ресурс. 18+. Исторические данные не гарантируют будущих результатов.</footer></body></html>'
 folder=out/slug
 folder.mkdir(exist_ok=True)
 tmp=folder/"index.html.tmp"
 (folder/"index.html.tmp").write_text(html,encoding="utf-8")
 tmp.replace(folder/"index.html")
(out/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+base+"/sitemap.xml\n",encoding="utf-8")
(out/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+"".join("<url><loc>"+base+("/"+k+"/" if k else "/")+"</loc></url>" for k in pages)+"</urlset>",encoding="utf-8")

# Publish the same app shell as Telegram, including its assets and tab logic.
app=out/"app"
app.mkdir(exist_ok=True)
source=Path(__file__).resolve()
template=source.with_name("mini-app.html")
if not template.exists():
    template=source.parents[1]/"index.html"
for destination in (app/"index.html",):
    tmp=destination.with_suffix(".html.tmp")
    source_doc=template.read_text(encoding="utf-8")
    marker='<script type="application/json" id="miniCopyCatalog">'
    mini=json.loads(source_doc.split(marker,1)[1].split("</script>",1)[0]) if marker in source_doc else {}
    catalog.update(mini)
    doc=render_copy(source_doc,"ru.app","Интерфейс приложения",APP_JS_COPY)
    encoded=json.dumps({k:v for k,v in overrides.items() if k in mini},ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    doc=doc.replace('<script type="application/json" id="miniCopyOverrides">{}</script>',
                    '<script type="application/json" id="miniCopyOverrides">'+encoded+'</script>',1)
    tmp.write_text(doc,encoding="utf-8")
    tmp.replace(destination)

# In demo mode publish the exact shared Mini App shell at the public Aviator route.
# Keep the static real-history route available when real mode is explicitly configured.
if os.environ.get("GOLDENKEF_AVIATOR_MODE", "demo") != "real":
    aviator_shell = (app/"index.html").read_text(encoding="utf-8")
    aviator_shell = aviator_shell.replace("<title>GOLDEN KEF · Раунды</title>", '<title>GOLDEN KEF · Aviator · История</title><meta name="description" content="Исторические наблюдения коэффициентов Aviator, график и описательная статистика. Не прогноз."><link rel="canonical" href="https://goldenkef.xyz/aviator/">', 1)
    tmp = out/"aviator/index.html.tmp"
    tmp.write_text(aviator_shell,encoding="utf-8")
    tmp.replace(out/"aviator/index.html")

entry_css=""" .scene{position:relative;isolation:isolate;overflow:hidden;margin:0}.scene::after{content:"";position:absolute;inset:0;background:linear-gradient(0deg,rgba(14,9,17,.92),rgba(14,9,17,.52) 26%,transparent 66%);pointer-events:none}.scene .caption{position:absolute;z-index:1;inset:auto 16px 12px;margin:0;color:#ffe3a0;text-shadow:0 2px 7px #100a10;font:italic 850 clamp(20px,5.2vw,29px)/1.12 system-ui;letter-spacing:-.035em}.stage-scene{border-radius:16px;margin-bottom:14px}.stage-scene img{display:block;width:100%;height:clamp(104px,18svh,170px);object-fit:cover}.entry .scene h1.caption{font-size:clamp(34px,9vw,58px);bottom:12px}.entry .scene+section{padding-top:6px}*{box-sizing:border-box}html{color-scheme:dark;background:#100f0e}body{min-height:100svh;margin:0;color:#fff6e7;background:radial-gradient(ellipse at 12% 0,#392a1b,transparent 55%),#100f0e;font:16px/1.5 system-ui,sans-serif}main{width:min(100%,510px);margin:auto;padding:clamp(16px,5vw,28px)}button,input,a{font:inherit}a{color:inherit}button{cursor:pointer}button:disabled{opacity:.55}a:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid #ffe096;outline-offset:3px}[hidden]{display:none!important}.primary,.signup,#getSignal,#unlocked a{display:block;width:100%;text-align:center;border:0;border-radius:12px;padding:15px 16px;color:#211707;background:linear-gradient(110deg,#ffe39c,#ffbb52);font-weight:800;text-decoration:none}.wordmark{font-weight:950;font-style:italic;letter-spacing:-.075em;color:#ffcf68}.wordmark span{color:#fff4df}"""
landing="""<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>GOLDEN KEF — сигналы Lucky Jet и Aviator, история коэффициентов</title><meta name="description" content="Сигналы модели Lucky Jet и Aviator, история коэффициентов и средние за 10 и 100 раундов. Историческая статистика не гарантирует результат."><link rel="canonical" href="https://goldenkef.xyz/"><style>"""+entry_css+"""
body{display:grid;align-items:center}.entry{overflow:hidden;border-radius:24px;background:#1b1814;border:1px solid #4e4031;box-shadow:0 24px 85px #0005}.entry img{width:100%;height:clamp(150px,31svh,260px);object-fit:cover;object-position:center 4%;display:block;mask-image:linear-gradient(#000 76%,transparent)}.entry section{padding:0 clamp(20px,6vw,32px) 24px}.entry h1{margin:0;font-size:clamp(44px,11vw,68px);line-height:1}.entry p{margin:8px 0 24px;color:#d7caba}.entry .telegram,.entry .signin{display:block;text-align:center;text-decoration:none}.entry .telegram{margin-top:10px;padding:13px;border:1px solid #6c5943;border-radius:12px;font-weight:650}.signin{padding:13px 4px 0;color:#cfbda5;font-size:14px}.guide{margin:22px 0 0;padding:4px 6px 24px;color:#d7caba}.guide h2{font-size:22px;line-height:1.2;letter-spacing:-.025em;color:#fff4df;margin:28px 0 12px}.guide p,.guide li{line-height:1.6}.guide ol{padding-left:24px}.guide li+li{margin-top:8px}.guide details{border-top:1px solid #4e4031;padding:13px 0}.guide summary{font-weight:650;color:#ffe1a4;cursor:pointer}.guide a{color:#ffcf68}</style></head><body><main><article class="entry"><div class="scene"><img src="/assets/stages/welcome.webp" alt="" fetchpriority="high"><h1 class="caption wordmark">GOLDEN <span>KEF</span></h1></div><section><p>Как менялся коэффициент в последних 10 раундах? Загляни в историю Lucky Jet, сравни её со средней за 100 раундов и посмотри сигнал модели на следующий раунд.</p><button id="getSignal" aria-controls="paths" aria-expanded="false">🚀 Получить сигнал</button><div id="paths" hidden><a class="signup" href="/app/profile/?mode=register">Зарегистрироваться на сайте</a><a class="telegram" href="https://t.me/goldenkef_robot">Открыть в Telegram ↗</a><a class="signin" href="/app/profile/">Уже есть аккаунт? Войти</a></div></section></article>
<article class="guide" aria-label="О сигналах и доступе">
<h2>Выбери игру</h2><p><a class="telegram" href="/app/">Lucky Jet — история и модель</a></p><p><a class="telegram" href="/aviator/">✈ Aviator — история коэффициентов</a></p>
<h2>Как считается сигнал Lucky Jet</h2>
<p>После записи очередного раунда GOLDEN KEF обновляет число в карточке сигнала. В обычном расчёте недавние коэффициенты имеют больший вес, а среднее по всей истории ограничивает влияние очень высоких значений.</p>
<p>У высоких целей другое правило: каждый двадцатый записанный раунд запускает случайный выбор числа от 60× до 200×. Появление такого числа само по себе ничего не говорит о вероятности высокого коэффициента в следующей игре.</p>
<h2>Что видно в истории раундов</h2>
<p>Открой график и сравни последние 10 раундов с последними 100. Один редкий результат заметнее меняет короткое среднее. Например, если девять раундов завершились на 1,00×, а десятый — на 21,00×, среднее составит 3,00×. При этом девять из десяти результатов оказались ниже среднего.</p>
<p>Во вкладке «Баланс Робота» можно посмотреть, как менялся расчётный баланс при ставках модели. Суммы в этом разделе относятся к симуляции.</p>
<h2>Как открыть доступ на сайте</h2>
<ol><li>Нажми «Получить сигнал» и создай аккаунт GOLDEN KEF. Если тебе удобнее Telegram, там же есть переход в бот.</li><li>Открой личную ссылку из кабинета и зарегистрируйся на 1win. По метке в ссылке сайт получает подтверждение твоей регистрации.</li><li>Для доступа должны быть подтверждены пополнения на общую сумму 20 USD. Когда подтверждения поступят, в кабинете появится кнопка «Открыть сигналы».</li></ol>
<h2>Частые вопросы</h2>
<details><summary>Есть ли плата за подписку?</summary><p>Отдельной платы за подписку GOLDEN KEF нет. Для доступа используется партнёрская ссылка, а пополнение поступает на игровой аккаунт 1win. Участие в игре связано с риском потери денег.</p></details>
<details><summary>Можно ли внести сумму частями?</summary><p>Да. Например, если по одному привязанному аккаунту подтверждены 5 USD и затем 15 USD, кабинет учтёт все 20 USD.</p></details>
<details><summary>Что делать, если регистрация ещё не появилась в кабинете?</summary><p>Проверь, что открывал 1win по личной ссылке из своего кабинета. Если статус долго остаётся прежним, сообщи поддержке логин GOLDEN KEF и примерное время регистрации.</p></details>
<details><summary>Где посмотреть прошлые коэффициенты Lucky Jet?</summary><p>В приложении открой вкладку «Сигнал» и прокрути до истории раундов. Подробности о показателях собраны в разделе <a href="/statistics/">«Статистика коэффициентов»</a>.</p></details>
</article></main>
<script>document.getElementById('getSignal').onclick=function(){this.hidden=true;this.setAttribute('aria-expanded','true');document.getElementById('paths').hidden=false;document.querySelector('.signup').focus()}</script></body></html>"""
landing=render_copy(landing,"ru.home","Главная страница")
tmp=out/"index.html.tmp"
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
profile_html=render_copy(profile_html,"ru.profile","Личный кабинет",PROFILE_JS_COPY)
tmp=profile/"index.html.tmp"
tmp.write_text(profile_html,encoding="utf-8")
tmp.replace(profile/"index.html")


# Hindi (India): independent informational journey, not a money-gaming funnel.
hi_root = out / "hi-in"
hi_root.mkdir(exist_ok=True)
hi_nav = [
    ("", "होम"), ("learn", "कैसे समझें"), ("statistics", "आँकड़े"),
    ("history", "राउंड का इतिहास"), ("faq", "सहायता"),
]
hi_nav = [(k,editable("hi.nav."+(k or "home"),v,"Меню (хинди) · "+v,"hi-IN")) for k,v in hi_nav]
hi_pages = {
    "": (
        "GOLDEN KEF — Lucky Jet के ऐतिहासिक आँकड़े हिंदी में",
        "पिछले राउंड के गुणक, औसत, मध्यिका और डेटा की सीमाएँ हिंदी में समझें।",
        "पिछले राउंड, आसान भाषा में",
        "GOLDEN KEF एक स्वतंत्र सूचना संसाधन है। पुराने गुणकों का अध्ययन करें और समझें कि आँकड़े क्या बताते हैं और क्या नहीं।",
        [
            ("राउंड का इतिहास", "समाप्त हो चुके राउंड का डेटा देखें। पिछला परिणाम अगले राउंड का परिणाम नहीं बताता।"),
            ("औसत और मध्यिका", "छोटे और बड़े नमूनों की तुलना करके समझें कि एक असामान्य मान औसत को कैसे बदल सकता है।"),
            ("सुरक्षित जानकारी", "यह भारतीय संस्करण केवल जानकारी और शिक्षा के लिए है। इसमें दाँव, जमा, भुगतान या नकद पुरस्कार की सुविधा नहीं है।"),
        ], "learn", "आँकड़े समझना शुरू करें",
    ),
    "learn": (
        "गुणक और औसत कैसे समझें — GOLDEN KEF",
        "ऐतिहासिक राउंड के गुणक, औसत और मध्यिका का उदाहरण।",
        "गुणकों को समझें",
        "किसी नमूने का औसत अगले राउंड का अनुमान नहीं है। नीचे दिए गए उदाहरण से अंतर समझें।",
        [
            ("औसत क्या है?", "सभी मानों का योग, मानों की संख्या से भाग देने पर औसत मिलता है।"),
            ("मध्यिका क्या है?", "मानों को क्रम में रखने पर बीच का मान मध्यिका कहलाता है। सम संख्या वाले नमूने में बीच के दो मानों का औसत लिया जाता है।"),
            ("उदाहरण", "मान लें कि दस काल्पनिक राउंड में नौ मान 1× और एक मान 21× है। औसत 3× है, लेकिन मध्यिका 1× है। यह केवल गणित का उदाहरण है, वास्तविक राउंड या भविष्यवाणी नहीं।"),
        ], "statistics", "ऐतिहासिक आँकड़े देखें",
    ),
    "statistics": (
        "ऐतिहासिक गुणकों के आँकड़े — GOLDEN KEF",
        "उपलब्ध ऐतिहासिक डेटा का औसत, मध्यिका और अधिकतम मान।",
        "आँकड़ों की जानकारी",
        "नीचे उपलब्ध ऐतिहासिक नमूने का सारांश है। ये मान भविष्य के परिणाम या जीत की संभावना नहीं बताते।",
        [
            ("नमूने का आकार", "अलग-अलग समयावधियों की तुलना करते समय नमूने का आकार और डेटा की पूर्णता ध्यान में रखें।"),
            ("अधिकतम मान", "अधिकतम मान केवल उस नमूने का सबसे बड़ा रिकॉर्ड है। इससे अगला परिणाम निर्धारित नहीं होता।"),
        ], "history", "राउंड का इतिहास समझें",
    ),
    "history": (
        "Lucky Jet का ऐतिहासिक राउंड डेटा — GOLDEN KEF",
        "पिछले राउंड, रिकॉर्डिंग का समय और अनुपलब्ध डेटा।",
        "राउंड का इतिहास",
        "इतिहास में केवल समाप्त हो चुके अवलोकन शामिल होते हैं।",
        [
            ("रिकॉर्डिंग का समय", "डेटा दर्ज करने का समय वास्तविक घटना के समय से अलग हो सकता है।"),
            ("डेटा में अंतराल", "डेटा संग्रह रुकने पर कुछ राउंड छूट सकते हैं। अधूरे रिकॉर्ड को पूरा इतिहास न समझें।"),
            ("परिणाम की अनिश्चितता", "पिछले मानों के क्रम, औसत या वितरण से अगले राउंड का विश्वसनीय अनुमान नहीं लगाया जा सकता।"),
        ], "faq", "सवाल और जवाब देखें",
    ),
    "faq": (
        "अक्सर पूछे जाने वाले सवाल — GOLDEN KEF",
        "परियोजना, डेटा, गोपनीयता और जोखिम के बारे में जानकारी।",
        "सहायता और सामान्य सवाल",
        "GOLDEN KEF का यह संस्करण केवल ऐतिहासिक जानकारी देता है।",
        [
            ("क्या यह आधिकारिक गेम वेबसाइट है?", "नहीं। GOLDEN KEF एक स्वतंत्र सूचना परियोजना है और गेम का आधिकारिक मंच नहीं है।"),
            ("क्या अगले राउंड की भविष्यवाणी संभव है?", "पुराने गुणकों से अगले राउंड का परिणाम विश्वसनीय रूप से नहीं बताया जा सकता। कोई भी निश्चित जीत का दावा विश्वसनीय नहीं है।"),
            ("क्या भारत में जमा या दाँव की सुविधा है?", "नहीं। इस संस्करण में पैसे जमा करने, दाँव लगाने, नकद पुरस्कार पाने या किसी गेमिंग खाते को जोड़ने की सुविधा नहीं है।"),
            ("क्या मुझे पंजीकरण करना होगा?", "नहीं। जानकारी पढ़ने के लिए खाता बनाने, पासवर्ड देने या भुगतान करने की आवश्यकता नहीं है।"),
            ("क्या यह डेटा पूर्ण है?", "डेटा संग्रह में रुकावट हो सकती है। ताज़ा जानकारी उपलब्ध न होने पर स्पष्ट संदेश दिखाया जाता है।"),
        ], "", "होम पर लौटें",
    ),
}

hi_css = """
:root{color-scheme:dark;--ink:#fff6e5;--muted:#d5c8b2;--gold:#ffcf70;--line:#655336}
*{box-sizing:border-box}html{background:#12100d}body{margin:0;color:var(--ink);font:16px/1.7 system-ui,"Noto Sans Devanagari",sans-serif;background:radial-gradient(ellipse at 50% 0,#44321a,transparent 58%),#12100d;min-height:100svh}
a{color:var(--gold)}a:focus-visible,summary:focus-visible{outline:3px solid var(--gold);outline-offset:4px}
header,main,footer{max-width:960px;margin:auto;padding:20px clamp(16px,4vw,36px)}
header{border-bottom:1px solid var(--line)}.brand{font-size:28px;font-weight:900;text-decoration:none;color:#ffcf70;letter-spacing:.015em}.brand span{color:var(--ink)}
nav{display:flex;flex-wrap:wrap;gap:6px 12px;margin-top:10px}nav a{display:inline-flex;align-items:center;min-height:44px;padding:5px 10px;text-decoration:none;color:var(--muted);border-radius:8px}nav a[aria-current=page]{background:#4c3922;color:var(--ink)}
.hero,.card,.notice{border:1px solid var(--line);border-radius:18px;padding:clamp(18px,4vw,30px);background:#211c15}
.hero{background:linear-gradient(145deg,#3b2a16,#1c1811);margin:12px 0 20px}.eyebrow{color:var(--gold);font-weight:650;font-size:.9rem}
h1{font-size:clamp(30px,5.5vw,48px);line-height:1.35;margin:12px 0 16px}h2{font-size:21px;line-height:1.45;margin:0 0 12px}p{margin:0 0 14px;color:var(--muted)}p:last-child{margin-bottom:0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:14px;margin:18px 0}.metric{font-size:28px;font-weight:800;color:var(--gold);font-variant-numeric:tabular-nums}
.cta{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:12px 20px;background:var(--gold);color:#211707;font-weight:800;border-radius:12px;text-decoration:none;margin-top:16px}
.notice{margin:20px 0;padding:16px;color:var(--muted)}footer{border-top:1px solid var(--line);font-size:14px;color:var(--muted)}
@media(max-width:480px){nav{gap:2px}nav a{padding:4px 8px}.cta{width:100%}}
"""

def hi_write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)

hi_stats_copy = {key: editable("hi.stats."+key, default, "आँकड़े · "+default, "hi-IN") for key,default in (
    ("count","दर्ज राउंड"), ("mean","पूरे रिकॉर्ड का औसत"), ("median","हाल के अवलोकनों की मध्यिका"),
    ("maximum","पूरे रिकॉर्ड का अधिकतम"), ("unavailable","ऐतिहासिक डेटा अभी उपलब्ध नहीं है। कृपया बाद में देखें।"),
)}
def hi_public_stats():
    # Only aggregate historical observations; no targets or simulated wagers.
    import json
    import math
    import statistics
    from datetime import datetime, timezone
    try:
        data = json.loads(Path("/var/lib/luckyjet-history/round-view.json").read_text(encoding="utf-8"))
        avg = data["average"]
        values = [float(row[1]) for row in data["chart_rounds"]]
        values = [v for v in values if math.isfinite(v) and v >= 1]
        latest = datetime.fromisoformat(avg["latest"])
        age = (datetime.now(timezone.utc) - latest).total_seconds()
        mean = float(avg["mean"])
        maximum = float(data["highs"]["all"]["value"])
        count = int(avg["count"])
        if not values or count <= 0 or not 0 <= age <= 300 or not all(math.isfinite(v) and v >= 1 for v in (mean, maximum)):
            raise ValueError("Historical data unavailable")
        metrics = [
            (hi_stats_copy["count"], str(count)),
            (hi_stats_copy["mean"], f"{mean:.2f}×"),
            (hi_stats_copy["median"], f"{statistics.median(values):.2f}×"),
            (hi_stats_copy["maximum"], f"{maximum:.2f}×"),
        ]
        cards = "".join(f'<article class="card"><h2>{escape(label)}</h2><div class="metric">{escape(value)}</div></article>' for label,value in metrics)
        timestamp = latest.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        return f'<section aria-label="ऐतिहासिक आँकड़ों का सारांश"><div class="grid">{cards}</div><p>अंतिम रिकॉर्ड: {escape(timestamp)}। हाल के नमूने में {len(values)} अवलोकन हैं।</p></section>'
    except (OSError, ValueError, KeyError, TypeError, IndexError, OverflowError):
        return '<p class="notice" role="status">'+escape(hi_stats_copy["unavailable"])+'</p>'

hi_write(hi_root / "style.css", hi_css)
hi_stats = hi_public_stats()
for slug, (title, desc, heading, intro, sections, next_slug, cta) in hi_pages.items():
    prefix = "hi."+ (slug or "home")
    title,desc,heading,intro,sections = page_copy(prefix,"hi-IN",title,desc,heading,intro,sections)
    cta = editable(prefix+".cta",cta,prefix+" · кнопка навигации","hi-IN")
    route = "/hi-in/" + (slug + "/" if slug else "")
    next_route = "/hi-in/" + (next_slug + "/" if next_slug else "")
    canonical = base + route
    nav_html = "".join(
        '<a href="/hi-in/' + (key + "/" if key else "") + '"' +
        (' aria-current="page"' if key == slug else "") + '>' + escape(label) + '</a>'
        for key, label in hi_nav
    )
    sections_html = "".join(
        f'<article class="card"><h2>{escape(h)}</h2><p>{escape(p)}</p></article>' for h,p in sections
    )
    doc = f'''<!doctype html><html lang="hi-IN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{escape(canonical)}"><meta property="og:locale" content="hi_IN">
<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}">
<meta property="og:url" content="{escape(canonical)}"><meta property="og:type" content="website">
<link rel="stylesheet" href="/hi-in/style.css"></head><body>
<header><a class="brand" href="/hi-in/">GOLDEN <span>KEF</span></a><nav aria-label="मुख्य नेविगेशन">{nav_html}</nav></header>
<main><section class="hero"><span class="eyebrow">हिंदी · भारत · ऐतिहासिक जानकारी</span>
<h1>{escape(heading)}</h1><p>{escape(intro)}</p>
<a class="cta" href="{escape(next_route)}">{escape(cta)}</a></section>
<div class="grid">{sections_html}</div>{hi_stats if slug == "statistics" else ""}
<aside class="notice">केवल शैक्षिक जानकारी। कोई दाँव, जमा, नकद पुरस्कार या अगले राउंड की भविष्यवाणी नहीं।</aside>
</main><footer>GOLDEN KEF · स्वतंत्र सूचना संसाधन · 18+ · ऐतिहासिक डेटा भविष्य के परिणाम की गारंटी नहीं देता।</footer>
</body></html>'''
    hi_write(hi_root / slug / "index.html", doc)

# Preserve existing sitemap entries and add the isolated Hindi informational routes.
sitemap_path = out / "sitemap.xml"
sitemap = sitemap_path.read_text(encoding="utf-8")
hi_urls = "".join("<url><loc>" + base + "/hi-in/" + (slug + "/" if slug else "") + "</loc></url>" for slug in hi_pages)
hi_write(sitemap_path, sitemap.replace("</urlset>", hi_urls + "</urlset>"))


# Reuse the existing support HTML (without importing the running application).
import ast
support_source = source.parents[1] / "main.py"
if not support_source.is_file():
    support_source = Path("/opt/luckyjet/main.py")
if support_source.is_file():
    for statement in ast.parse(support_source.read_text(encoding="utf-8")).body:
        if isinstance(statement,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="SUPPORT_HTML" for t in statement.targets):
            support_html = ast.literal_eval(statement.value)
            support_js = (
                "Откройте поддержку из Telegram.","Слишком много сообщений. Попробуйте позже.","Ошибка запроса: ",
                "Фото больше 15 МБ","Фото слишком большое после сжатия","Не удалось загрузить фото",
                "Всего: "," · Открыто: "," · Закрыто: ","Панель администратора","Центр поддержки","Закрыто","Открыто",
                "Поддержка","Пользователь","Фото","Новое обращение","Обращение №","Клиент","Закрыть обращение?",
            )
            hi_write(out / ".site-support.html", render_copy(support_html,"ru.support","Поддержка",support_js))
            break

# Admin reads this server-generated whitelist; it is not served by nginx's dotfile rule.
hi_write(out / ".site-text-catalog.json", json.dumps(catalog, ensure_ascii=False, sort_keys=True))
