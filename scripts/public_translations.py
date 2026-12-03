"""Reviewed informational translations; no account or payment flow."""
LANGS = ("ru", "uk", "en")
LABELS = {"ru": "Русский", "uk": "Українська", "en": "English"}

# Each item: title, description, H1, introduction, sections.
UK = {
    "statistics": ("Статистика Lucky Jet: середнє й медіана", "Як тлумачити історичні коефіцієнти та розмір вибірки.", "Статистика коефіцієнтів", "Статистика описує спостереження, а не гарантує майбутній результат.", [
        ("Середнє", "Сума значень, поділена на їх кількість. Рідкісні великі значення можуть суттєво змінити середнє."),
        ("Медіана", "Середина впорядкованої вибірки, менш чутлива до окремих крайніх значень."),
        ("Розмір вибірки", "Порівнюючи періоди, враховуйте кількість спостережень та повноту збору.")]),
    "history": ("Історія раундів Lucky Jet: як читати дані", "Час спостереження, пропуски та межі історії коефіцієнтів.", "Історія раундів", "Історія — послідовність записаних завершених спостережень.", [
        ("Час", "Час запису може відрізнятися від часу події."),
        ("Пропуски", "Зупинка збору може призвести до пропусків. Неповну історію не можна вважати повною.")]),
    "records": ("Максимуми коефіцієнтів Lucky Jet", "Як визначати максимуми в історичній вибірці.", "Рекорди та максимуми", "Максимум — найбільше значення конкретної вибірки.", [
        ("Період", "Максимум за добу відрізняється від максимуму за весь період спостережень."),
        ("Обмеження", "Високий минулий коефіцієнт не визначає ймовірність наступного результату.")]),
    "distribution": ("Розподіл коефіцієнтів Lucky Jet", "Частоти завершених спостережень та межі їх тлумачення.", "Розподіл коефіцієнтів Lucky Jet", "Розподіл показує частоту потрапляння минулих значень до інтервалів.", [
        ("Частоти", "Якщо 30 зі 100 значень потрапили в інтервал від 2 до 5, частота дорівнює 30%. Це навчальний приклад, не дані гри."),
        ("Середнє та медіана", "Крайні значення можуть збільшувати середнє; медіана й частоти доповнюють опис."),
        ("Межі", "Нижня межа включена, верхня — ні. Останній інтервал не має верхньої межі."),
        ("Обмеження", "Мала або неповна вибірка не описує всі раунди й не гарантує майбутніх результатів.")]),
    "methodology": ("Методологія статистики Lucky Jet", "Джерело даних, час спостереження та обмеження вибірки.", "Методологія історичної статистики", "Показники описують завершені спостереження, а не майбутнє.", [
        ("Джерело", "Знімок формується із записів з позначкою luckyjet_real. Позначка не є незалежним доказом походження чи повноти."),
        ("Вибірка", "Розподіл використовує до 100 останніх записів; загальне середнє стосується накопиченої вибірки."),
        ("Час", "Час останнього запису наведено в UTC і може відрізнятися від часу події."),
        ("Доступність", "Якщо знімка немає або на момент генерації йому понад п'ять хвилин, поточні показники не публікуються."),
        ("Перевірка", "Для оцінки прогнозів потрібен повний журнал прогнозів до результату та всіх спостережень. Поточна статистика не є такою оцінкою.")]),
    "model-accuracy": ("Сигнали Lucky Jet: чи можна їм довіряти? | GOLDEN KEF", "Що означають сигнали Лакі Джет і чому минулі коефіцієнти не доводять точність прогнозу.", "Сигнали Лакі Джет: перевірка точності", "Опис завершених раундів не підтверджує можливості передбачення.", [
        ("Що називають сигналом Lucky Jet", "Це розрахункове значення моделі, а не відомий наперед результат раунду. Для сигналів GOLDEN KEF незалежно підтвердженої точності немає."),
        ("Перевірка", "Потрібно фіксувати прогноз до результату й зберігати всі наслідки, включно з помилками. Критерії задають заздалегідь."),
        ("Незалежна вибірка", "Дані налаштування моделі не є незалежною перевіркою."),
        ("Віртуальний баланс", "Симуляція не є реальним доходом. Початкові умови й вилучені записи можуть спотворювати підсумок."),
        ("Ризики", "Азартні ігри можуть призвести до фінансових втрат. Жодна модель не гарантує виграшу. 18+.")]),
    "mean-median": ("Середнє та медіана: приклади", "Як розраховувати середнє й медіану та тлумачити їх.", "Середнє та медіана", "Ці показники відповідають на різні запитання про минулу вибірку, а не прогнозують.", [
        ("Середнє", "Для навчальної вибірки 1, 1, 2, 3, 18 сума дорівнює 25, середнє — 5. Це не дані гри."),
        ("Медіана", "Третє значення дорівнює 2. Якщо замінити 18 на 98, середнє стане 21, медіана залишиться 2."),
        ("Парна кількість", "Для 1, 2, 4, 9 медіана становить (2 + 4) / 2 = 3."),
        ("Обмеження", "Середнє описує минуле і не визначає ймовірність наступного результату.")]),
    "sample-quality": ("Якість історичної вибірки", "Дублікати, пропуски, час та обмеження архіву.", "Як оцінювати якість вибірки", "Кількість записів не підтверджує повноту; важливі джерело та охоплення.", [
        ("Дублікати", "Повтор події не додає незалежного спостереження; суперечливі записи потребують перевірки."),
        ("Пропуски", "Навіть записи в кожній годині не виключають пропусків усередині години."),
        ("Доба", "Архів використовує календарну дату Києва; тривалість доби може змінюватися при переведенні годинника."),
        ("Фільтр", "Для завершеної доби початковий поріг — 100 унікальних допустимих записів у 18 різних місцевих годинах. Це не гарантія повноти."),
        ("Читання", "Оцініть розмір та охоплення. Відсутність звіту не доводить відсутності подій.")]),
    "randomness": ("Випадковість і помилка гравця", "Чому попередні серії не доводять майбутнього результату.", "Випадковість і помилка гравця", "Вигляд графіка сам по собі не доводить передбачуваності.", [
        ("Приклад", "Для незалежних підкидань чесної монети ймовірність герба після п'яти решок лишається 1/2. Це приклад, не опис Lucky Jet."),
        ("Помилка гравця", "Очікування високого значення після низьких без доказу залежності необґрунтоване."),
        ("Перевірка", "Випадкові збіги під час пошуку багатьох правил слід перевіряти на нових даних за наперед заданими критеріями."),
        ("Ризики", "Передбачуваність не підтверджена незалежно; історія не є підставою для ставки.")]),
    "faq": ("Лакі Джет та 1win: питання про сигнали | GOLDEN KEF", "Питання про сигнали Lucky Jet, партнерський зв’язок з 1win, дані та ризики.", "Поширені питання", "Основні відомості про ресурс.", [
        ("Чи є GOLDEN KEF офіційним сервісом 1win?", "Ні. Проєкт використовує партнерську схему з 1win для доступу до окремих функцій. Цей зв’язок не підтверджує точність сигналів."),
        ("Офіційний сайт?", "Ні, GOLDEN KEF — незалежний інформаційний проєкт."),
        ("Чи можна передбачити раунд?", "Минулі коефіцієнти не дають надійного прогнозу."),
        ("Чи можна втратити гроші?", "Так, азартні ігри можуть призвести до втрати всієї ставки. 18+, лише там, де це законно.")]),
    "about": ("Про GOLDEN KEF", "Мета й обмеження незалежного інформаційного проєкту.", "Про проєкт", "Ми пояснюємо історичну статистику та її тлумачення.", [
        ("Незалежність", "Сторонні назви описують тематику. Це не офіційний ресурс гри."),
        ("Відповідальне використання", "Матеріали інформаційні й не є рекомендацією робити ставки.")]),
}
EN = {
    "statistics": ("Lucky Jet statistics: mean and median", "How to interpret historical multipliers and sample size.", "Multiplier statistics", "Statistics describe observations; they do not guarantee future outcomes.", [
        ("Mean", "The sum divided by the number of observations. Rare large values can strongly affect the mean."),
        ("Median", "The middle of an ordered sample, less sensitive to extreme values."),
        ("Sample size", "Compare periods with attention to sample size and completeness.")]),
    "history": ("Lucky Jet round history: interpreting data", "Observation time, missing records and limitations of multiplier history.", "Round history", "History is a sequence of recorded completed observations.", [
        ("Observation time", "Recording time can differ from event time."),
        ("Missing records", "Collection interruptions can cause gaps. An incomplete history must not be treated as complete.")]),
    "records": ("Lucky Jet multiplier records: methodology", "How to define maxima in a historical sample.", "Records and maxima", "A maximum is the largest value in a particular sample.", [
        ("Period", "A daily maximum and an all-time observed maximum are different measures."),
        ("Limitations", "A high past multiplier does not establish the probability of the next outcome.")]),
    "distribution": ("Lucky Jet multiplier distribution", "Frequencies of completed observations and their limitations.", "Multiplier distribution", "A distribution shows how frequently recorded values fall into intervals.", [
        ("Frequencies", "If 30 of 100 values fall between 2 and 5, the observed frequency is 30%. This is an illustrative example, not game data."),
        ("Mean and median", "Extreme values can raise the mean; the median and interval frequencies complement it."),
        ("Interval bounds", "The lower bound is inclusive and the upper bound exclusive. The final interval has no upper bound."),
        ("Limitations", "A small or incomplete sample does not describe all rounds or guarantee future outcomes.")]),
    "methodology": ("Lucky Jet statistics methodology | GOLDEN KEF", "Data source, observation time, sample coverage and statistical limitations.", "Historical statistics methodology", "Published measures describe completed observations, not future results.", [
        ("Source", "The snapshot uses records labelled luckyjet_real. The label is not independent verification of provenance or completeness."),
        ("Sample", "Distribution uses up to 100 recent records; the overall mean uses a separate cumulative sample."),
        ("Time", "The latest observation time is in UTC and may differ from event time."),
        ("Availability", "Current statistics are omitted if the snapshot is absent or older than five minutes at generation time."),
        ("Verification", "Evaluating forecasts requires a full journal of predictions recorded before outcomes and all observations. Current statistics are not such an evaluation.")]),
    "model-accuracy": ("Lucky Jet signals: can they predict outcomes? | GOLDEN KEF", "What Lucky Jet signals mean, why historical multipliers do not establish accuracy, and what independent validation requires.", "Lucky Jet signals: accuracy and limitations", "Describing completed rounds does not establish predictability.", [
        ("What Lucky Jet signals mean", "A signal is a model-generated value, not advance knowledge of a round outcome. GOLDEN KEF has no independently validated predictive accuracy."),
        ("Evaluation", "Record predictions before outcomes and retain all results, including errors. Define evaluation criteria in advance."),
        ("Independent sample", "Training data cannot independently validate model accuracy."),
        ("Virtual balance", "Simulation is not actual income. Initial assumptions and omitted records can distort results."),
        ("Risks", "No model guarantees a win. Gambling can cause financial losses. Adults only.")]),
    "mean-median": ("Mean and median: examples", "How to calculate and interpret mean and median in a historical sample.", "Mean and median", "These measures answer different questions about past samples; neither is a forecast.", [
        ("Mean", "For the illustrative sample 1, 1, 2, 3, 18 the sum is 25 and the mean is 5. These are not game observations."),
        ("Median", "The third value is 2. Replacing 18 with 98 changes the mean to 21 but leaves the median at 2."),
        ("Even sample size", "For 1, 2, 4, 9 the median is (2 + 4) / 2 = 3."),
        ("Limitations", "The mean describes past data and does not establish the probability of the next outcome.")]),
    "sample-quality": ("Historical sample quality", "Missing records, duplicates, timestamps and archive limitations.", "Assessing sample quality", "Record count alone does not establish completeness; source and coverage matter.", [
        ("Duplicates", "Repeated records do not add independent observations. Conflicting records require review."),
        ("Gaps", "Even records in every hour do not exclude gaps within hours."),
        ("Day boundaries", "The archive uses Kyiv calendar dates; local day duration can change with daylight saving."),
        ("Filter", "The initial closed-day threshold is 100 distinct valid observations across 18 local clock hours. This does not guarantee completeness."),
        ("Interpretation", "Check sample size and coverage first. A missing report does not establish that no events occurred.")]),
    "randomness": ("Randomness and the gambler's fallacy", "Why past sequences do not establish future outcomes.", "Randomness and the gambler's fallacy", "A pattern in a chart alone does not establish predictability.", [
        ("Example", "For independent fair coin tosses, heads remains a 1/2 probability after five tails. This is an example, not a description of Lucky Jet."),
        ("Gambler's fallacy", "Expecting a high result after low results is unjustified without evidence of dependence."),
        ("Testing", "Searching many rules can produce chance patterns. Test on new data using predefined criteria."),
        ("Risks", "Predictability is not independently established. History is not a basis for wagering.")]),
    "faq": ("Lucky Jet and 1win: signals FAQ | GOLDEN KEF", "Questions about Lucky Jet signals, the 1win affiliate arrangement, historical data and gambling risks.", "Frequently asked questions", "Basic information about the resource.", [
        ("Is GOLDEN KEF an official 1win service?", "No. The project uses a 1win affiliate arrangement for access to certain features. This relationship does not establish signal accuracy."),
        ("Official game website?", "No. GOLDEN KEF is an independent informational project."),
        ("Can the next round be predicted?", "Historical multipliers cannot reliably predict the next outcome."),
        ("Can money be lost?", "Yes. Gambling can result in loss of the entire stake. Adults only where lawful.")]),
    "about": ("About GOLDEN KEF", "Purpose and limitations of the independent informational project.", "About the project", "We explain historical statistics and their interpretation.", [
        ("Independence", "Third-party names describe the subject. This is not an official game resource."),
        ("Responsible use", "Materials are informational, not recommendations to wager.")]),
}
TRANSLATIONS = {"uk": UK, "en": EN}
UI = {
    "uk": ("Навігація", "Мова", "Методологія", "Інші матеріали", "Незалежний інформаційний ресурс. 18+. Історичні дані не гарантують майбутніх результатів.", "Історичні звіти та поточні знімки наразі доступні російською.", "Відкрити джерело даних"),
    "en": ("Navigation", "Language", "Methodology", "Other materials", "Independent informational resource. Adults only. Historical data do not guarantee future outcomes.", "Dated reports and current snapshots are currently available in Russian.", "View the data source"),
}

# Original explanatory material. Examples are deliberately illustrative, never
# presented as collected observations or a validated game model.
EDITORIAL = {
    "statistics": {
        "ru": ("Как сравнивать разные периоды", "Начните с размера выборки и временных границ. Например, в условном периоде A зарегистрировано 20 значений, из которых 4 лежат в интервале 2–5; в периоде B — 200 значений, из которых 40 лежат там же. В обоих случаях наблюдаемая доля равна 20%, но объём информации различается в десять раз. Одинаковые доли не доказывают одинаковый механизм. На GOLDEN KEF накопленное среднее и медиана недавних наблюдений относятся к разным окнам: их нельзя трактовать как два показателя одного набора без проверки охвата."),
        "uk": ("Як порівнювати періоди", "Спершу перевірте розмір вибірки та часові межі. У навчальному прикладі період A містить 20 значень, з яких 4 у межах 2–5; період B — 200 значень, з яких 40 у тому самому інтервалі. Частка в обох випадках 20%, але обсяг інформації різниться вдесятеро. Однакові частки не доводять однакового механізму. Накопичене середнє та медіана недавніх записів GOLDEN KEF належать до різних вікон спостережень."),
        "en": ("Comparing observation periods", "Start with sample sizes and time boundaries. In an illustrative period A, 4 of 20 values fall in the 2–5 interval; in period B, 40 of 200 do. Both observed shares are 20%, but the information available differs tenfold. Equal shares do not establish an identical mechanism. GOLDEN KEF's cumulative mean and recent median refer to different observation windows, so do not interpret them as measures of a single sample without checking coverage."),
    },
    "history": {
        "ru": ("Как читать архив без ложной точности", "Проверьте дату отчёта, число уникальных записей, часы с наблюдениями и крайние отметки времени. Если отчёт охватывает 18 местных часов, это означает наличие хотя бы одной записи в каждом из них, а не 18 часов непрерывной регистрации. Интервал между записями может отражать остановку сборщика или задержку источника; без независимой ленты нельзя определить точное число пропущенных раундов. Текущие сутки не входят в дневной архив, а отсутствующая дата не означает, что игра в этот день не проводилась."),
        "uk": ("Як читати архів без хибної точності", "Перевірте дату звіту, кількість унікальних записів, години зі спостереженнями та крайні часові позначки. Охоплення 18 місцевих годин означає наявність запису в кожній із них, а не безперервний збір протягом 18 годин. Проміжок може свідчити про зупинку збирача або затримку джерела; без незалежної стрічки кількість пропущених раундів невідома. Поточна доба не входить до денного архіву, а відсутність дати не доводить відсутності гри."),
        "en": ("Reading an archive without false precision", "Check the report date, unique record count, clock-hour coverage and first and last timestamps. Coverage of 18 local hours means at least one record in each hour, not 18 hours of continuous recording. A gap could reflect a collector interruption or source delay; without an independent event feed the exact number of missed rounds is unknown. The current day is excluded from daily reports. A missing date does not establish that the game was inactive."),
    },
    "records": {
        "ru": ("Что доказывает и чего не доказывает максимум", "В учебных наборах A = 1, 2, 3 и B = 1, 2, 3, 40 максимум второго набора равен 40 вместо 3. Это факт о записях, но не доказательство изменения механизма. При росте числа наблюдений максимум не может уменьшаться, если старые записи остаются в выборке. Поэтому сравнивайте рекорды с указанием периода и объёма данных. Максимум GOLDEN KEF относится к доступному набору, а не ко всем раундам игры в мире; виртуальная выплата не является доказательством реальной выплаты."),
        "uk": ("Що доводить максимум", "У навчальних наборах A = 1, 2, 3 та B = 1, 2, 3, 40 максимум другого набору дорівнює 40 замість 3. Це факт про записи, а не доказ зміни механізму. Якщо старі записи залишаються у вибірці, максимум зі зростанням її обсягу не зменшується. Порівнюйте рекорди з урахуванням періоду та розміру вибірки. Максимум GOLDEN KEF стосується доступних записів, а не всіх раундів у світі; віртуальна виплата не доводить реальної виплати."),
        "en": ("What a maximum establishes", "For illustrative samples A = 1, 2, 3 and B = 1, 2, 3, 40, the latter maximum is 40 rather than 3. That describes the records, not a change in the mechanism. A sample maximum cannot decrease when observations are added without removing old ones. Compare records alongside period and sample size. GOLDEN KEF's maximum applies to available observations, not every round worldwide; a simulated payout is not evidence of an actual payment."),
    },
    "distribution": {
        "ru": ("Проверка таблицы частот", "В условной выборке 1; 1,5; 2; 4; 5; 12; 50; 70 восемь значений. В интервалы [1; 2), [2; 5), [5; 10), [10; 50) и от 50 включительно попадают соответственно 2, 2, 1, 1 и 2 записи, то есть 25%, 25%, 12,5%, 12,5% и 25%. Сумма частот равна восьми, сумма долей — 100%. При округлении опубликованных процентов сумма может немного отличаться от 100%. Интервалы неодинаковой ширины, поэтому доли описывают количество записей, а не плотность вероятности."),
        "uk": ("Перевірка таблиці частот", "У навчальній вибірці 1; 1,5; 2; 4; 5; 12; 50; 70 вісім значень. До інтервалів [1; 2), [2; 5), [5; 10), [10; 50) та від 50 включно належать відповідно 2, 2, 1, 1 і 2 записи: 25%, 25%, 12,5%, 12,5% та 25%. Сума частот — вісім, часток — 100%; округлення може дати невелику відмінність. Інтервали мають різну ширину, тому частки описують кількість записів, а не щільність імовірності."),
        "en": ("Checking a frequency table", "Consider eight illustrative values: 1, 1.5, 2, 4, 5, 12, 50, 70. The intervals [1, 2), [2, 5), [5, 10), [10, 50) and 50 or above contain 2, 2, 1, 1 and 2 observations: 25%, 25%, 12.5%, 12.5% and 25%. Counts total eight and shares total 100%; rounding can cause minor discrepancies. These bins have unequal widths, so their shares describe counts rather than probability density."),
    },
    "methodology": {
        "ru": ("Границы проверяемости и актуальности", "Архив строится из SQLite только при включённом источнике. Записи с некорректными значениями, пустыми идентификаторами или временем без часового пояса исключаются; одинаковые дубликаты внутри дня сворачиваются, а конфликтующие записи одного идентификатора исключают день из публикации. Это фильтр качества, не аудит полноты поставщика. Снимок на публичной странице является статическим: даже если он был свежим при сборке, позже он может устареть. Ориентируйтесь на указанное время наблюдения, а не на момент открытия страницы. Независимая проверка происхождения данных ещё не проведена."),
        "uk": ("Межі перевірки й актуальності", "Архів будується зі SQLite лише за ввімкненого джерела. Записи з некоректними значеннями, порожніми ідентифікаторами або часом без часового поясу вилучаються; однакові дублікати в межах доби об'єднуються, а суперечливі записи одного ідентифікатора виключають добу з публікації. Це фільтр, а не аудит повноти постачальника. Публічний знімок статичний і може застаріти після побудови. Перевіряйте час спостереження, а не час відкриття сторінки. Незалежної перевірки походження ще немає."),
        "en": ("Verification and freshness boundaries", "The archive is built from SQLite only when the source is enabled. Invalid values, empty identifiers and timezone-less timestamps are excluded; identical duplicates within a day are collapsed and conflicting records for one identifier exclude that day. This is a quality filter, not an audit of supplier completeness. The public snapshot is static: even if fresh at build time, it can become stale later. Check the observation timestamp rather than the time you opened the page. Independent provenance verification has not been completed."),
    },
    "model-accuracy": {
        "ru": ("Почему красивого результата недостаточно", "Если правило было подобрано после просмотра истории, совпадения на той же истории могут отражать подгонку. Пропущенные наблюдения, неполная история и выборочное представление удачных периодов дополнительно затрудняют проверку. Для независимой оценки необходим заранее определённый протокол и данные, недоступные в момент настройки. На момент подготовки материалов такой независимой оценки GOLDEN KEF нет. Даже доля совпадений модели не равна реальной доходности: симуляция не учитывает все условия исполнения и не подтверждает получение денег."),
        "uk": ("Чому вдалого результату недостатньо", "Правило, підібране після перегляду історії, може збігатися з нею через підгонку. Пропуски, неповна історія та вибіркове представлення вдалих періодів ускладнюють перевірку. Незалежна оцінка потребує заздалегідь визначеного протоколу й даних, недоступних під час налаштування. Такої незалежної оцінки GOLDEN KEF наразі немає. Частка збігів не дорівнює реальній дохідності: симуляція не враховує всі умови виконання й не підтверджує отримання грошей."),
        "en": ("Why a good-looking result is insufficient", "A rule selected after examining history may match that history through overfitting. Missing observations, incomplete logs and selective reporting of favorable periods make evaluation harder. Independent evaluation requires a predefined protocol and data unavailable during development. GOLDEN KEF does not currently have such independent validation. A match rate is not actual profitability: simulation omits execution conditions and does not establish receipt of money."),
    },
    "mean-median": {
        "ru": ("Одинаковое среднее, разные выборки", "Рассмотрим два условных набора: A = 1, 1, 1, 9 и B = 3, 3, 3, 3. Среднее обоих равно 3, но медиана A равна 1, а медиана B — 3. В первом наборе есть крайнее значение, во втором разброс отсутствует. Одно число не сохраняет всю информацию о выборке. Поэтому в отчётах полезно показывать среднее и медиану вместе с количеством наблюдений, минимумом, максимумом и частотами. При сравнении двух отчётов убедитесь, что показатели относятся к одинаковым временным окнам."),
        "uk": ("Однакове середнє, різні вибірки", "Розгляньмо умовні набори A = 1, 1, 1, 9 та B = 3, 3, 3, 3. Середнє обох дорівнює 3, але медіана A — 1, а B — 3. У першому є крайнє значення, у другому розкиду немає. Одне число не зберігає всієї інформації про вибірку. Тому середнє й медіану варто подавати разом із кількістю спостережень, мінімумом, максимумом і частотами. Порівнюйте показники за однакові часові вікна."),
        "en": ("Equal means, different samples", "Consider illustrative samples A = 1, 1, 1, 9 and B = 3, 3, 3, 3. Both means equal 3, but A has median 1 and B has median 3. A contains an extreme value, while B has no variation. One number cannot preserve all sample information. Report the mean and median alongside counts, minimum, maximum and frequencies. When comparing reports, ensure the measures use equivalent time windows."),
    },
    "sample-quality": {
        "ru": ("Пример проверки одной даты", "Пусть в учебной выгрузке есть 110 допустимых строк с уникальными идентификаторами, распределённых по 18 часам, и ещё 10 точных повторов. После сворачивания повторов остаётся 110 наблюдений, а не 120. Такая дата проходит числовые пороги архива, но при обнаружении конфликтующих записей одного идентификатора она исключается. Если данные охватывают только 17 часов, порог не пройден даже при большом количестве записей. Отсутствие независимого эталона не позволяет определить процент всех реально состоявшихся событий."),
        "uk": ("Приклад перевірки дати", "Припустімо, навчальна вибірка містить 110 допустимих рядків з унікальними ідентифікаторами у 18 годинах і ще 10 точних повторів. Після об'єднання повторів залишається 110 спостережень, а не 120. Дата долає числові пороги архіву, але суперечливі записи одного ідентифікатора виключають її. Якщо охоплено лише 17 годин, поріг не пройдено навіть за великої кількості записів. Без незалежного еталона неможливо визначити частку всіх фактичних подій."),
        "en": ("A worked date-quality check", "Suppose an illustrative export contains 110 valid rows with unique identifiers across 18 hours and 10 exact duplicates. Deduplication leaves 110 observations, not 120. The day meets the numeric archive thresholds, but conflicting records for one identifier exclude it. Coverage of only 17 hours fails the threshold even with many observations. Without an independent reference feed, the proportion of all actual events captured cannot be determined."),
    },
    "randomness": {
        "ru": ("Серия и следующее событие — разные вопросы", "В учебном примере вероятность заранее заданной последовательности из четырёх орлов честной независимой монеты равна (1/2)^4 = 1/16. Если четыре орла уже выпали, вероятность орла в пятом броске по-прежнему 1/2. Первое число описывает всю последовательность до эксперимента, второе — следующий независимый бросок. Это не модель механики Lucky Jet. Для утверждения о зависимости реальных результатов нужны отдельные доказательства; визуальный узор или серия сами по себе ими не являются."),
        "uk": ("Серія та наступна подія — різні питання", "У навчальному прикладі ймовірність наперед заданої послідовності чотирьох гербів чесної незалежної монети дорівнює (1/2)^4 = 1/16. Якщо чотири герби вже випали, ймовірність герба в п'ятому підкиданні залишається 1/2. Перше число описує всю послідовність до експерименту, друге — наступне незалежне підкидання. Це не модель механіки Lucky Jet. Твердження про залежність потребує окремих доказів, а не лише візуального узору."),
        "en": ("A sequence and the next event are different questions", "For an illustrative fair independent coin, the probability of a prespecified sequence of four heads is (1/2)^4 = 1/16. Once four heads have occurred, the probability of heads on the fifth toss is still 1/2. The first number concerns the entire sequence before the experiment; the second concerns the next independent toss. This is not a model of Lucky Jet mechanics. Evidence of dependence requires more than a visually striking pattern or streak."),
    },
    "faq": {
        "ru": ("Почему цифры отличаются и что делать при ошибке?", "Среднее за всю доступную историю может отличаться от медианы последних записей, поскольку это разные показатели и разные наборы. Даты архива определяются по Киеву, а время наблюдения может отображаться в UTC. Если значение не выглядит правдоподобным, зафиксируйте адрес страницы, показатель и время наблюдения; не передавайте пароль, платёжные сведения или персональные данные. Отсутствующий отчёт или задержка данных не следует восполнять догадками. Если азартная игра мешает обязательным расходам или вызывает потерю контроля, прекратите игру и обратитесь за поддержкой."),
        "uk": ("Чому цифри різняться і що робити з помилкою?", "Середнє за доступну історію може відрізнятися від медіани останніх записів: це різні показники й набори. Дати архіву визначаються за Києвом, а час спостереження може бути в UTC. За підозрілої цифри зафіксуйте адресу сторінки, показник і час; не передавайте пароль, платіжні чи персональні дані. Не замінюйте відсутній звіт здогадками. Якщо азартна гра шкодить обов'язковим витратам або контролю, припиніть гру та зверніться по підтримку."),
        "en": ("Why do figures differ, and how should errors be reported?", "The cumulative mean can differ from the recent median because they measure different things in different samples. Archive dates use Kyiv time, while observations may be displayed in UTC. For a suspected error, record the page URL, metric and observation time; do not send passwords, payment information or personal data. Do not replace missing reports with guesses. If gambling interferes with essential expenses or leads to loss of control, stop and seek support."),
    },
    "about": {
        "ru": ("Редакционные принципы и коммерческий контекст", "GOLDEN KEF предоставляет образовательные пояснения к описательной статистике. Материалы отличают учебные примеры от записанных наблюдений, указывают временные границы и не представляют виртуальные суммы как реальные доходы. Проект также использует партнёрскую схему с 1win для доступа к отдельным функциям; это коммерческий контекст, а не свидетельство независимой экспертизы или качества игры. Публичные статьи можно читать без регистрации. Внешняя проверка источника наблюдений и прогнозной эффективности пока не завершена. Не указаны вымышленные авторы, профессиональные квалификации или сертификаты."),
        "uk": ("Редакційні принципи та комерційний контекст", "GOLDEN KEF надає навчальні пояснення описової статистики. Матеріали відрізняють приклади від записаних спостережень, зазначають часові межі й не видають віртуальні суми за реальні доходи. Проєкт також використовує партнерську схему з 1win для доступу до окремих функцій; це комерційний контекст, а не доказ незалежної експертизи чи якості гри. Публічні статті доступні без реєстрації. Зовнішня перевірка джерела та прогнозної ефективності не завершена. Вигадані автори, кваліфікації й сертифікати не зазначаються."),
        "en": ("Editorial principles and commercial context", "GOLDEN KEF provides educational explanations of descriptive statistics. Materials distinguish illustrative examples from recorded observations, state time boundaries and do not treat virtual amounts as actual income. The project also uses a 1win affiliate arrangement for access to certain features; this is a commercial context, not evidence of independent expertise or game quality. Public articles are accessible without registration. External verification of observation provenance and predictive performance is incomplete. No fictitious authors, qualifications or certifications are claimed."),
    },
}

REFERENCES = {
    "statistics": (("NIST — Measures of Location", "https://www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm"),),
    "mean-median": (("NIST — Measures of Location", "https://www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm"),),
    "distribution": (("NIST — Histogram", "https://www.itl.nist.gov/div898/handbook/eda/section3/histogra.htm"),),
    "model-accuracy": (("scikit-learn — Common pitfalls and recommended practices", "https://scikit-learn.org/stable/common_pitfalls.html"),),
    "randomness": (("UNSW — The hot hand and the gambler's fallacy", "https://www.unsw.edu.au/newsroom/news/2025/01/the-hot-hand-and-the-gamblers-fallacy-why-our-brains-struggle-to-believe-in-randomness"),),
    "faq": (("WHO — Gambling", "https://www.who.int/news-room/fact-sheets/detail/gambling"),),
    "about": (("WHO — Gambling", "https://www.who.int/news-room/fact-sheets/detail/gambling"),),
}
