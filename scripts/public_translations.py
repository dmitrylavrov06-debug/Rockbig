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

# Additional locales may cover a subset of the public articles.
# Only equivalent articles are linked with hreflang; no affiliate CTAs.
LANGS += ("pt-br", "es")
LABELS.update({"pt-br": "Português (Brasil)", "es": "Español"})
UI.update({
    "pt-br": ("Navegação", "Idioma", "Metodologia", "Outros materiais", "Recurso informativo. 18+. Dados históricos não garantem resultados futuros.", "Relatórios datados e dados atuais estão disponíveis em russo.", "Ver a fonte dos dados"),
    "es": ("Navegación", "Idioma", "Metodología", "Otros materiales", "Recurso informativo. Solo adultos. Los datos históricos no garantizan resultados futuros.", "Los informes por fecha y los datos actuales están disponibles en ruso.", "Consultar la fuente de datos"),
})
TRANSLATIONS.update({
    "pt-br": {
        "methodology": ("Metodologia das estatísticas de Lucky Jet | GOLDEN KEF", "Origem dos dados, horários de observação e limites da amostra histórica.", "Metodologia das estatísticas históricas", "As medidas publicadas descrevem observações concluídas, não resultados futuros.", [
            ("Origem dos dados", "O coletor identifica os registros como luckyjet_real. Essa identificação não comprova de forma independente a origem nem a cobertura."),
            ("Amostra", "A distribuição usa até 100 observações recentes. A média acumulada se refere a outra janela de dados."),
            ("Atualização", "O horário do último registro é exibido em UTC. Se o arquivo estiver ausente ou tiver mais de cinco minutos no momento da geração, as medidas atuais não são publicadas."),
            ("Verificação", "Para avaliar previsões, é necessário registrar cada previsão antes do resultado e conservar todos os resultados.")]),
        "model-accuracy": ("Sinais de Lucky Jet: precisão e limitações | GOLDEN KEF", "Entenda o que são os sinais de Lucky Jet e por que os multiplicadores anteriores não comprovam a precisão das previsões.", "Sinais de Lucky Jet: é possível prever o resultado?", "Um sinal é um valor calculado por um modelo, não o conhecimento antecipado do resultado. A precisão preditiva do GOLDEN KEF não foi validada de forma independente.", [
            ("Avaliação", "Registre previsões antes dos resultados e preserve todos os casos, inclusive os erros. Os critérios devem ser definidos previamente."),
            ("Amostra independente", "Dados usados para ajustar o modelo não constituem uma validação independente."),
            ("Simulação", "Um saldo virtual não é renda real. Omissões e condições iniciais podem distorcer os resultados."),
            ("Riscos", "Nenhum sinal garante ganho. Jogos de azar podem causar perdas financeiras. Apenas para adultos.")]),
        "faq": ("Lucky Jet e 1win: perguntas sobre sinais | GOLDEN KEF", "Respostas sobre dados históricos, sinais de Lucky Jet, relação comercial e riscos.", "Perguntas frequentes", "Informações básicas sobre a interpretação dos dados.", [
            ("O GOLDEN KEF é um serviço oficial da 1win?", "Não. Há uma relação comercial de afiliado para certas funções. Isso não comprova a precisão do modelo."),
            ("Os sinais antecipam o próximo multiplicador?", "Os dados históricos não demonstram capacidade de prever o próximo resultado."),
            ("Há risco de perda?", "Sim. É possível perder todo o valor apostado. O conteúdo não é uma recomendação de aposta.")]),
        "about": ("Sobre o GOLDEN KEF | Português do Brasil", "Objetivos, limitações e contexto comercial do recurso informativo GOLDEN KEF.", "Sobre o projeto", "Explicamos estatísticas históricas e sua interpretação.", [
            ("Independência", "Os nomes de terceiros identificam o tema. Este não é um site oficial do jogo nem da 1win."),
            ("Contexto comercial", "O projeto utiliza uma relação de afiliado para determinadas funções. Isso não constitui evidência da qualidade do jogo ou da precisão do modelo."),
            ("Uso responsável", "Os textos públicos são informativos e não recomendam apostas. A disponibilidade de conteúdo não implica autorização local para jogar.")]),
    },
    "es": {
        "methodology": ("Metodología de las estadísticas de Lucky Jet | GOLDEN KEF", "Origen de los datos, horarios de observación y límites de la muestra histórica.", "Metodología de las estadísticas históricas", "Las medidas publicadas describen observaciones finalizadas, no resultados futuros.", [
            ("Origen", "El recolector etiqueta los registros como luckyjet_real. La etiqueta no verifica de manera independiente el origen ni la cobertura."),
            ("Muestra", "La distribución utiliza hasta 100 observaciones recientes. La media acumulada corresponde a otra ventana de datos."),
            ("Actualización", "La hora del último registro se indica en UTC. Si la instantánea no existe o tiene más de cinco minutos al generarse la página, no se publican las medidas actuales."),
            ("Verificación", "Evaluar pronósticos exige registrarlos antes del resultado y conservar todos los resultados.")]),
        "model-accuracy": ("Señales de Lucky Jet: precisión y límites | GOLDEN KEF", "Qué significan las señales de Lucky Jet y por qué los multiplicadores anteriores no demuestran su precisión.", "Señales de Lucky Jet: ¿se puede predecir el resultado?", "Una señal es un valor calculado por un modelo, no un resultado conocido de antemano. La capacidad predictiva de GOLDEN KEF no cuenta con validación independiente.", [
            ("Evaluación", "Registra cada pronóstico antes del resultado y conserva todos los casos, incluidos los errores. Define los criterios de antemano."),
            ("Muestra independiente", "Los datos usados para ajustar el modelo no sirven como validación independiente."),
            ("Simulación", "El saldo virtual no es un ingreso real. Las omisiones y las condiciones iniciales pueden distorsionar el resultado."),
            ("Riesgos", "Ninguna señal garantiza ganancias. Los juegos de azar pueden causar pérdidas económicas. Solo adultos.")]),
        "faq": ("Lucky Jet y 1win: preguntas sobre señales | GOLDEN KEF", "Respuestas sobre señales de Lucky Jet, datos históricos, relación comercial y riesgos.", "Preguntas frecuentes", "Información básica para interpretar los datos.", [
            ("¿GOLDEN KEF es un servicio oficial de 1win?", "No. Existe una relación comercial de afiliación para ciertas funciones. No demuestra la precisión del modelo."),
            ("¿Se puede anticipar el siguiente multiplicador?", "Los datos históricos no demuestran capacidad de predecir el siguiente resultado."),
            ("¿Existe riesgo de pérdidas?", "Sí. Es posible perder todo lo apostado. El contenido no recomienda apostar.")]),
        "about": ("Acerca de GOLDEN KEF | Español", "Objetivos, limitaciones y contexto comercial del recurso informativo GOLDEN KEF.", "Acerca del proyecto", "Explicamos las estadísticas históricas y su interpretación.", [
            ("Independencia", "Los nombres de terceros identifican el tema. No es un sitio oficial del juego ni de 1win."),
            ("Contexto comercial", "El proyecto utiliza una relación de afiliación para determinadas funciones. No constituye evidencia de calidad del juego ni de precisión predictiva."),
            ("Uso responsable", "Los artículos públicos son informativos y no recomiendan apostar. La disponibilidad del contenido no implica autorización local para jugar.")]),
    },
})
EDITORIAL["methodology"].update({
    "pt-br": ("Cobertura e atualidade", "Um arquivo histórico só é gerado quando a fonte está habilitada. Registros inválidos são excluídos e duplicatas idênticas são consolidadas. Registros conflitantes do mesmo identificador excluem o dia. Esses filtros não demonstram cobertura completa. Verifique a hora da observação: uma página estática pode ficar desatualizada depois de ser gerada."),
    "es": ("Cobertura y actualidad", "El archivo histórico solo se genera si la fuente está habilitada. Se excluyen registros inválidos y se consolidan duplicados idénticos. Los registros contradictorios del mismo identificador excluyen el día. Estos filtros no demuestran una cobertura completa. Comprueba la hora de observación: una página estática puede quedar desactualizada."),
})
EDITORIAL["model-accuracy"].update({
    "pt-br": ("Por que um bom resultado aparente não basta", "Uma regra ajustada aos dados passados pode apenas reproduzir padrões dessa amostra. É preciso um protocolo prévio, dados independentes e um registro completo, incluindo falhas. Não há validação independente do GOLDEN KEF. Mesmo uma taxa de acertos não comprova lucro real."),
    "es": ("Por qué un buen resultado aparente no basta", "Una regla ajustada a datos pasados puede reproducir patrones de esa muestra. Hace falta un protocolo previo, datos independientes y un registro completo, incluidos los fallos. GOLDEN KEF no dispone de validación independiente. Una tasa de aciertos tampoco demuestra rentabilidad real."),
})
EDITORIAL["faq"].update({
    "pt-br": ("Por que as medidas diferem?", "A média acumulada e a mediana recente podem usar amostras diferentes. Os relatórios por data usam o horário de Kyiv, e as observações podem aparecer em UTC. Se houver um erro, informe a página, a medida e o horário, sem compartilhar senhas ou dados financeiros. Se o jogo prejudicar despesas essenciais ou o controle pessoal, pare e procure apoio."),
    "es": ("¿Por qué difieren las medidas?", "La media acumulada y la mediana reciente pueden usar muestras distintas. Los informes por fecha utilizan la hora de Kyiv y las observaciones pueden mostrarse en UTC. Si detectas un error, comunica la página, la medida y la hora, sin compartir contraseñas ni datos financieros. Si el juego perjudica los gastos esenciales o el autocontrol, deja de jugar y busca apoyo."),
})
EDITORIAL["about"].update({
    "pt-br": ("Critérios editoriais", "Distinguimos exemplos didáticos de observações registradas e saldos virtuais de rendimentos reais. Os artigos públicos não exigem cadastro. A origem dos dados e a capacidade preditiva ainda não foram verificadas de forma independente. A relação comercial não substitui essa verificação."),
    "es": ("Criterios editoriales", "Distinguimos los ejemplos didácticos de las observaciones registradas y los saldos virtuales de los ingresos reales. Los artículos públicos no requieren registro. El origen de los datos y la capacidad predictiva aún no se han verificado de forma independiente. La relación comercial no sustituye esa verificación."),
})


# Neutral safety notices; no operator attribution or legal compliance claims.
SAFETY_PAGES = {
    "ru": {
        "regional-restrictions": [
            "Региональные ограничения | GOLDEN KEF",
            "Доступ к веб-сервису из Украины ограничен по IP-адресу.",
            "Региональные ограничения",
            "На веб-доменах GOLDEN KEF ограничены запросы, отнесённые базой IP-геолокации к Украине.",
            [
                [
                    "Точность определения региона",
                    "IP-геолокация может ошибаться. Не пытайтесь обходить региональные ограничения."
                ],
                [
                    "Доступность и законность",
                    "Доступность сайта в другой стране не означает, что азартные игры или связанные услуги там разрешены. Ограничение веб-сайта не подтверждает блокировку Telegram-бота."
                ]
            ]
        ],
        "responsible-gaming": [
            "Риски азартных игр | GOLDEN KEF",
            "Финансовые риски, признаки потери контроля и обращение за помощью.",
            "Риски азартных игр",
            "Азартные игры могут причинять финансовый вред и вред здоровью. Не рассматривайте игру как источник дохода.",
            [
                [
                    "Признаки риска",
                    "Попытки отыграть потери, займы для игры, сокрытие расходов и невозможность остановиться — поводы прекратить игру."
                ],
                [
                    "Помощь",
                    "Если игра мешает повседневной жизни, прекратите игру и обратитесь к специалисту по зависимостям или местной службе помощи. Не используйте деньги на необходимые расходы для ставок."
                ]
            ]
        ],
        "disclaimer": [
            "Ограничения расчётной модели | GOLDEN KEF",
            "Почему сигналы и виртуальный баланс не доказывают будущий выигрыш.",
            "Ограничения расчётной модели",
            "Сигналы GOLDEN KEF — расчётные значения, а не заранее известные результаты. Независимого подтверждения прогнозной точности нет.",
            [
                [
                    "Виртуальный баланс",
                    "Суммы симуляции не являются реальными средствами, доходом или доказательством прибыльности."
                ],
                [
                    "Исторические данные",
                    "Записи могут быть неполными или устаревшими. Прошлые коэффициенты не гарантируют будущий результат. Материалы не являются рекомендацией делать ставки."
                ]
            ]
        ]
    },
    "uk": {
        "regional-restrictions": [
            "Регіональні обмеження | GOLDEN KEF",
            "Доступ до вебсервісу з України обмежено за IP-адресою.",
            "Регіональні обмеження",
            "На вебдоменах GOLDEN KEF обмежено запити, віднесені базою IP-геолокації до України.",
            [
                [
                    "Точність визначення регіону",
                    "IP-геолокація може помилятися. Не намагайтеся обходити обмеження."
                ],
                [
                    "Доступність і законність",
                    "Доступність сайту в іншій країні не означає, що азартні ігри чи пов'язані послуги там дозволені. Обмеження вебсайту не підтверджує блокування Telegram-бота."
                ]
            ]
        ],
        "responsible-gaming": [
            "Ризики азартних ігор | GOLDEN KEF",
            "Фінансові ризики, ознаки втрати контролю та звернення по допомогу.",
            "Ризики азартних ігор",
            "Азартні ігри можуть завдати фінансової шкоди та шкоди здоров'ю. Не сприймайте гру як джерело доходу.",
            [
                [
                    "Ознаки ризику",
                    "Намагання відіграти втрати, позики для гри, приховування витрат і неможливість зупинитися — причини припинити гру."
                ],
                [
                    "Допомога",
                    "Якщо гра заважає повсякденному життю, припиніть гру та зверніться до фахівця із залежностей або місцевої служби допомоги. Не використовуйте кошти на необхідні витрати для ставок."
                ]
            ]
        ],
        "disclaimer": [
            "Обмеження розрахункової моделі | GOLDEN KEF",
            "Чому сигнали та віртуальний баланс не доводять майбутнього виграшу.",
            "Обмеження розрахункової моделі",
            "Сигнали GOLDEN KEF — розрахункові значення, а не відомі наперед результати. Незалежного підтвердження прогнозної точності немає.",
            [
                [
                    "Віртуальний баланс",
                    "Суми симуляції не є реальними коштами, доходом або доказом прибутковості."
                ],
                [
                    "Історичні дані",
                    "Записи можуть бути неповними чи застарілими. Минулі коефіцієнти не гарантують майбутнього результату. Матеріали не є рекомендацією робити ставки."
                ]
            ]
        ]
    },
    "en": {
        "regional-restrictions": [
            "Regional restrictions | GOLDEN KEF",
            "Web access from Ukraine is restricted by IP address.",
            "Regional restrictions",
            "GOLDEN KEF web domains restrict requests classified as Ukrainian by an IP geolocation database.",
            [
                [
                    "Geolocation accuracy",
                    "IP geolocation can be inaccurate. Do not attempt to circumvent regional restrictions."
                ],
                [
                    "Availability and legality",
                    "Availability in another country does not establish that gambling or related services are permitted there. Website restrictions do not establish that the Telegram bot is blocked."
                ]
            ]
        ],
        "responsible-gaming": [
            "Gambling risks | GOLDEN KEF",
            "Financial harm, signs of loss of control and seeking support.",
            "Gambling risks",
            "Gambling can cause financial and health harm. Do not treat gambling as a source of income.",
            [
                [
                    "Warning signs",
                    "Chasing losses, borrowing to gamble, hiding spending and inability to stop are reasons to stop gambling."
                ],
                [
                    "Seeking help",
                    "If gambling interferes with daily life, stop and contact an addiction specialist or local support service. Do not use money needed for essential expenses to gamble."
                ]
            ]
        ],
        "disclaimer": [
            "Model limitations | GOLDEN KEF",
            "Why signals and virtual balances do not establish future winnings.",
            "Model limitations",
            "GOLDEN KEF signals are calculated values, not outcomes known in advance. Predictive accuracy has not been independently validated.",
            [
                [
                    "Virtual balance",
                    "Simulated amounts are not real funds, income or evidence of profitability."
                ],
                [
                    "Historical data",
                    "Records may be incomplete or outdated. Past multipliers do not guarantee future outcomes. Materials are not recommendations to wager."
                ]
            ]
        ]
    },
    "pt-br": {
        "regional-restrictions": [
            "Restrições regionais | GOLDEN KEF",
            "O acesso web a partir da Ucrânia é restringido pelo endereço IP.",
            "Restrições regionais",
            "Os domínios web do GOLDEN KEF restringem solicitações classificadas como ucranianas por uma base de geolocalização IP.",
            [
                [
                    "Precisão da geolocalização",
                    "A geolocalização IP pode falhar. Não tente contornar restrições regionais."
                ],
                [
                    "Disponibilidade e legalidade",
                    "A disponibilidade em outro país não comprova que jogos de azar ou serviços relacionados sejam permitidos. A restrição do site não comprova o bloqueio do bot do Telegram."
                ]
            ]
        ],
        "responsible-gaming": [
            "Riscos dos jogos de azar | GOLDEN KEF",
            "Danos financeiros, sinais de perda de controle e busca de ajuda.",
            "Riscos dos jogos de azar",
            "Jogos de azar podem causar danos financeiros e à saúde. Não os trate como fonte de renda.",
            [
                [
                    "Sinais de alerta",
                    "Tentar recuperar perdas, pedir dinheiro emprestado para jogar, ocultar gastos e não conseguir parar são motivos para interromper o jogo."
                ],
                [
                    "Como buscar ajuda",
                    "Se o jogo prejudicar sua vida cotidiana, pare de jogar e procure um especialista em dependência ou serviço local de apoio. Não use dinheiro destinado a despesas essenciais para apostar."
                ]
            ]
        ],
        "disclaimer": [
            "Limitações do modelo | GOLDEN KEF",
            "Por que sinais e saldos virtuais não comprovam ganhos futuros.",
            "Limitações do modelo",
            "Os sinais do GOLDEN KEF são valores calculados, não resultados conhecidos antecipadamente. A precisão preditiva não foi validada de forma independente.",
            [
                [
                    "Saldo virtual",
                    "Valores simulados não são dinheiro real, renda ou evidência de rentabilidade."
                ],
                [
                    "Dados históricos",
                    "Os registros podem estar incompletos ou desatualizados. Multiplicadores anteriores não garantem resultados futuros. O conteúdo não recomenda apostas."
                ]
            ]
        ]
    },
    "es": {
        "regional-restrictions": [
            "Restricciones regionales | GOLDEN KEF",
            "El acceso web desde Ucrania está restringido por dirección IP.",
            "Restricciones regionales",
            "Los dominios web de GOLDEN KEF restringen solicitudes clasificadas como ucranianas por una base de geolocalización IP.",
            [
                [
                    "Precisión de la geolocalización",
                    "La geolocalización IP puede ser errónea. No intentes eludir las restricciones regionales."
                ],
                [
                    "Disponibilidad y legalidad",
                    "La disponibilidad en otro país no demuestra que los juegos de azar o servicios relacionados estén permitidos allí. La restricción del sitio web no demuestra el bloqueo del bot de Telegram."
                ]
            ]
        ],
        "responsible-gaming": [
            "Riesgos de los juegos de azar | GOLDEN KEF",
            "Daños económicos, señales de pérdida de control y búsqueda de ayuda.",
            "Riesgos de los juegos de azar",
            "Los juegos de azar pueden causar daños económicos y a la salud. No los consideres una fuente de ingresos.",
            [
                [
                    "Señales de alerta",
                    "Perseguir pérdidas, pedir dinero prestado para jugar, ocultar gastos y no poder parar son motivos para dejar de jugar."
                ],
                [
                    "Buscar ayuda",
                    "Si el juego afecta tu vida diaria, deja de jugar y consulta a un especialista en adicciones o servicio local de apoyo. No uses dinero destinado a gastos esenciales para apostar."
                ]
            ]
        ],
        "disclaimer": [
            "Límites del modelo | GOLDEN KEF",
            "Por qué las señales y los saldos virtuales no demuestran ganancias futuras.",
            "Límites del modelo",
            "Las señales de GOLDEN KEF son valores calculados, no resultados conocidos de antemano. La precisión predictiva no se ha validado de forma independiente.",
            [
                [
                    "Saldo virtual",
                    "Los importes simulados no son dinero real, ingresos ni evidencia de rentabilidad."
                ],
                [
                    "Datos históricos",
                    "Los registros pueden estar incompletos o desactualizados. Los multiplicadores anteriores no garantizan resultados futuros. El contenido no recomienda apostar."
                ]
            ]
        ]
    }
}
# Additional languages cover safety notices only; no localized commercial entry.
LANGS += ("de", "fr", "it", "pl", "tr")
LABELS.update({"de": "Deutsch", "fr": "Français", "it": "Italiano", "pl": "Polski", "tr": "Türkçe"})
UI.update({
    "de": ("Navigation", "Sprache", "Methodik", "Weitere Informationen", "Informationsangebot. Glücksspiel kann schaden.", "", ""),
    "fr": ("Navigation", "Langue", "Méthodologie", "Autres informations", "Ressource informative. Les jeux d'argent peuvent causer des dommages.", "", ""),
    "it": ("Navigazione", "Lingua", "Metodologia", "Altre informazioni", "Risorsa informativa. Il gioco d'azzardo può causare danni.", "", ""),
    "pl": ("Nawigacja", "Język", "Metodologia", "Inne informacje", "Serwis informacyjny. Hazard może powodować szkody.", "", ""),
    "tr": ("Gezinme", "Dil", "Yöntem", "Diğer bilgiler", "Bilgilendirme kaynağı. Kumar zarara yol açabilir.", "", ""),
})
TRANSLATIONS.update({lang: {} for lang in ("de", "fr", "it", "pl", "tr")})
SAFETY_PAGES.update({
    "de": {
        "regional-restrictions": [
            "Regionale Beschränkungen | GOLDEN KEF",
            "Der Webzugang aus der Ukraine wird anhand der IP-Adresse eingeschränkt.",
            "Regionale Beschränkungen",
            "Die Webdomains von GOLDEN KEF beschränken Anfragen, die eine IP-Geolokalisierungsdatenbank der Ukraine zuordnet.",
            [
                [
                    "Genauigkeit der Standortbestimmung",
                    "Die IP-Geolokalisierung kann fehlerhaft sein. Versuchen Sie nicht, regionale Beschränkungen zu umgehen."
                ],
                [
                    "Verfügbarkeit und Rechtmäßigkeit",
                    "Die Verfügbarkeit in einem anderen Land bedeutet nicht, dass Glücksspiele oder damit verbundene Dienste dort zulässig sind. Die Websperre belegt keine Sperre des Telegram-Bots."
                ]
            ]
        ],
        "responsible-gaming": [
            "Risiken des Glücksspiels | GOLDEN KEF",
            "Finanzielle Risiken, Anzeichen eines Kontrollverlusts und Hilfsangebote.",
            "Risiken des Glücksspiels",
            "Glücksspiel kann finanzielle und gesundheitliche Schäden verursachen. Betrachten Sie Glücksspiel nicht als Einkommensquelle.",
            [
                [
                    "Warnzeichen",
                    "Verlusten hinterherzujagen, Geld zum Spielen zu leihen, Ausgaben zu verheimlichen und nicht aufhören zu können sind Gründe, das Spielen einzustellen."
                ],
                [
                    "Hilfe suchen",
                    "Wenn Glücksspiel den Alltag beeinträchtigt, hören Sie auf und wenden Sie sich an eine Suchtberatungsstelle oder einen örtlichen Hilfsdienst. Verwenden Sie kein Geld für Einsätze, das Sie für notwendige Ausgaben brauchen."
                ]
            ]
        ],
        "disclaimer": [
            "Grenzen des Berechnungsmodells | GOLDEN KEF",
            "Warum Signale und virtuelle Guthaben keine künftigen Gewinne belegen.",
            "Grenzen des Berechnungsmodells",
            "Signale von GOLDEN KEF sind berechnete Werte, keine im Voraus bekannten Ergebnisse. Die Prognosegenauigkeit wurde nicht unabhängig bestätigt.",
            [
                [
                    "Virtuelles Guthaben",
                    "Simulierte Beträge sind weder echtes Geld noch Einkommen oder ein Nachweis der Rentabilität."
                ],
                [
                    "Historische Daten",
                    "Aufzeichnungen können unvollständig oder veraltet sein. Frühere Multiplikatoren garantieren keine künftigen Ergebnisse. Die Inhalte sind keine Empfehlung, Wetten abzugeben."
                ]
            ]
        ]
    },
    "fr": {
        "regional-restrictions": [
            "Restrictions géographiques | GOLDEN KEF",
            "L'accès web depuis l'Ukraine est restreint selon l'adresse IP.",
            "Restrictions géographiques",
            "Les domaines web de GOLDEN KEF restreignent les requêtes attribuées à l'Ukraine par une base de géolocalisation IP.",
            [
                [
                    "Précision de la géolocalisation",
                    "La géolocalisation IP peut être inexacte. N'essayez pas de contourner les restrictions géographiques."
                ],
                [
                    "Disponibilité et légalité",
                    "La disponibilité dans un autre pays ne signifie pas que les jeux d'argent ou les services associés y sont autorisés. La restriction du site ne prouve pas que le bot Telegram est bloqué."
                ]
            ]
        ],
        "responsible-gaming": [
            "Risques liés aux jeux d'argent | GOLDEN KEF",
            "Risques financiers, signes de perte de contrôle et recherche d'aide.",
            "Risques liés aux jeux d'argent",
            "Les jeux d'argent peuvent nuire aux finances et à la santé. Ne les considérez pas comme une source de revenus.",
            [
                [
                    "Signes d'alerte",
                    "Chercher à récupérer ses pertes, emprunter pour jouer, cacher ses dépenses ou ne plus pouvoir s'arrêter sont des raisons de cesser de jouer."
                ],
                [
                    "Chercher de l'aide",
                    "Si le jeu perturbe votre quotidien, arrêtez et consultez un spécialiste des addictions ou un service d'aide local. Ne misez pas l'argent nécessaire aux dépenses essentielles."
                ]
            ]
        ],
        "disclaimer": [
            "Limites du modèle de calcul | GOLDEN KEF",
            "Pourquoi les signaux et les soldes virtuels ne prouvent pas les gains futurs.",
            "Limites du modèle de calcul",
            "Les signaux de GOLDEN KEF sont des valeurs calculées, pas des résultats connus à l'avance. La précision des prévisions n'a pas été validée de manière indépendante.",
            [
                [
                    "Solde virtuel",
                    "Les montants simulés ne sont ni de l'argent réel, ni des revenus, ni une preuve de rentabilité."
                ],
                [
                    "Données historiques",
                    "Les relevés peuvent être incomplets ou obsolètes. Les multiplicateurs passés ne garantissent pas les résultats futurs. Ces contenus ne recommandent pas de parier."
                ]
            ]
        ]
    },
    "it": {
        "regional-restrictions": [
            "Restrizioni geografiche | GOLDEN KEF",
            "L'accesso web dall'Ucraina è limitato in base all'indirizzo IP.",
            "Restrizioni geografiche",
            "I domini web di GOLDEN KEF limitano le richieste attribuite all'Ucraina da una banca dati di geolocalizzazione IP.",
            [
                [
                    "Precisione della geolocalizzazione",
                    "La geolocalizzazione IP può essere inesatta. Non tentare di aggirare le restrizioni geografiche."
                ],
                [
                    "Disponibilità e legalità",
                    "La disponibilità in un altro paese non significa che il gioco d'azzardo o i servizi correlati siano consentiti. La restrizione del sito non dimostra che il bot Telegram sia bloccato."
                ]
            ]
        ],
        "responsible-gaming": [
            "Rischi del gioco d'azzardo | GOLDEN KEF",
            "Rischi finanziari, segnali di perdita di controllo e ricerca di aiuto.",
            "Rischi del gioco d'azzardo",
            "Il gioco d'azzardo può causare danni economici e alla salute. Non considerarlo una fonte di reddito.",
            [
                [
                    "Segnali di allarme",
                    "Tentare di recuperare le perdite, prendere denaro in prestito per giocare, nascondere le spese e non riuscire a smettere sono motivi per interrompere il gioco."
                ],
                [
                    "Cercare aiuto",
                    "Se il gioco interferisce con la vita quotidiana, smetti di giocare e contatta uno specialista delle dipendenze o un servizio di assistenza locale. Non usare per le puntate denaro necessario alle spese essenziali."
                ]
            ]
        ],
        "disclaimer": [
            "Limiti del modello di calcolo | GOLDEN KEF",
            "Perché segnali e saldi virtuali non dimostrano vincite future.",
            "Limiti del modello di calcolo",
            "I segnali di GOLDEN KEF sono valori calcolati, non risultati noti in anticipo. L'accuratezza predittiva non è stata validata in modo indipendente.",
            [
                [
                    "Saldo virtuale",
                    "Gli importi simulati non sono denaro reale, reddito o prova di redditività."
                ],
                [
                    "Dati storici",
                    "Le registrazioni possono essere incomplete o non aggiornate. I moltiplicatori passati non garantiscono risultati futuri. I contenuti non raccomandano di scommettere."
                ]
            ]
        ]
    },
    "pl": {
        "regional-restrictions": [
            "Ograniczenia regionalne | GOLDEN KEF",
            "Dostęp do serwisu z Ukrainy jest ograniczany na podstawie adresu IP.",
            "Ograniczenia regionalne",
            "Domeny internetowe GOLDEN KEF ograniczają żądania przypisane do Ukrainy przez bazę geolokalizacji IP.",
            [
                [
                    "Dokładność geolokalizacji",
                    "Geolokalizacja IP może być niedokładna. Nie próbuj omijać ograniczeń regionalnych."
                ],
                [
                    "Dostępność a legalność",
                    "Dostępność w innym kraju nie oznacza, że hazard lub powiązane usługi są tam dozwolone. Ograniczenie strony nie potwierdza blokady bota Telegram."
                ]
            ]
        ],
        "responsible-gaming": [
            "Ryzyko związane z hazardem | GOLDEN KEF",
            "Ryzyko finansowe, oznaki utraty kontroli i szukanie pomocy.",
            "Ryzyko związane z hazardem",
            "Hazard może powodować szkody finansowe i zdrowotne. Nie traktuj go jako źródła dochodu.",
            [
                [
                    "Sygnały ostrzegawcze",
                    "Próby odrobienia strat, pożyczanie pieniędzy na grę, ukrywanie wydatków i niemożność zaprzestania gry to powody, aby przestać grać."
                ],
                [
                    "Szukanie pomocy",
                    "Jeśli hazard utrudnia codzienne życie, przestań grać i zwróć się do specjalisty terapii uzależnień lub lokalnej placówki pomocy. Nie przeznaczaj na zakłady pieniędzy potrzebnych na niezbędne wydatki."
                ]
            ]
        ],
        "disclaimer": [
            "Ograniczenia modelu obliczeniowego | GOLDEN KEF",
            "Dlaczego sygnały i wirtualne salda nie dowodzą przyszłych wygranych.",
            "Ograniczenia modelu obliczeniowego",
            "Sygnały GOLDEN KEF to wartości obliczone przez model, a nie wyniki znane z wyprzedzeniem. Dokładność prognoz nie została niezależnie potwierdzona.",
            [
                [
                    "Wirtualne saldo",
                    "Kwoty symulowane nie są rzeczywistymi środkami, dochodem ani dowodem rentowności."
                ],
                [
                    "Dane historyczne",
                    "Zapisy mogą być niepełne lub nieaktualne. Wcześniejsze mnożniki nie gwarantują przyszłych wyników. Materiały nie są rekomendacją zawierania zakładów."
                ]
            ]
        ]
    },
    "tr": {
        "regional-restrictions": [
            "Bölgesel kısıtlamalar | GOLDEN KEF",
            "Ukrayna'dan web erişimi IP adresine göre kısıtlanır.",
            "Bölgesel kısıtlamalar",
            "GOLDEN KEF web alan adları, IP coğrafi konum veri tabanı tarafından Ukrayna'ya ait olarak sınıflandırılan istekleri kısıtlar.",
            [
                [
                    "Konum belirleme doğruluğu",
                    "IP coğrafi konum bilgisi hatalı olabilir. Bölgesel kısıtlamaları aşmaya çalışmayın."
                ],
                [
                    "Erişilebilirlik ve yasallık",
                    "Başka bir ülkede erişim sağlanabilmesi, kumarın veya ilgili hizmetlerin orada yasal olduğu anlamına gelmez. Web sitesi kısıtlaması Telegram botunun engellendiğini kanıtlamaz."
                ]
            ]
        ],
        "responsible-gaming": [
            "Kumarın riskleri | GOLDEN KEF",
            "Maddi zararlar, kontrol kaybı belirtileri ve yardım arama.",
            "Kumarın riskleri",
            "Kumar maddi zarara ve sağlık sorunlarına yol açabilir. Kumarı gelir kaynağı olarak görmeyin.",
            [
                [
                    "Uyarı işaretleri",
                    "Kayıpları geri kazanmaya çalışmak, oynamak için borç almak, harcamaları gizlemek ve duramamak kumarı bırakmak için nedenlerdir."
                ],
                [
                    "Yardım alma",
                    "Kumar günlük hayatınızı olumsuz etkiliyorsa oynamayı bırakın ve bağımlılık konusunda uzman bir kişiye veya yerel destek hizmetine başvurun. Temel ihtiyaçlar için gereken parayı bahislerde kullanmayın."
                ]
            ]
        ],
        "disclaimer": [
            "Hesaplama modelinin sınırları | GOLDEN KEF",
            "Sinyallerin ve sanal bakiyelerin gelecekteki kazançları neden kanıtlamadığı.",
            "Hesaplama modelinin sınırları",
            "GOLDEN KEF sinyalleri hesaplanan değerlerdir, önceden bilinen sonuçlar değildir. Tahmin doğruluğu bağımsız olarak doğrulanmamıştır.",
            [
                [
                    "Sanal bakiye",
                    "Simülasyondaki tutarlar gerçek para, gelir veya kârlılık kanıtı değildir."
                ],
                [
                    "Geçmiş veriler",
                    "Kayıtlar eksik veya güncelliğini yitirmiş olabilir. Geçmiş çarpanlar gelecekteki sonuçları garanti etmez. İçerikler bahis önerisi değildir."
                ]
            ]
        ]
    }
})

for _lang, _items in SAFETY_PAGES.items():
    if _lang != 'ru':
        TRANSLATIONS[_lang].update(_items)
    for _slug, _item in _items.items():
        # Each notice includes a short contextual editorial section.
        EDITORIAL.setdefault(_slug, {})[_lang] = tuple(_item[4].pop())
REFERENCES['responsible-gaming'] = REFERENCES['about']
REFERENCES['disclaimer'] = REFERENCES['model-accuracy']


# Informational landing pages. Registration remains disabled pending review.
LOCALIZED_HOME = {
    "uk": [
        "GOLDEN KEF — інформація про сервіс",
        "Історичні дані, ризики азартних ігор та регіональні обмеження.",
        "Реєстрація",
        "Реєстрація в цій мовній версії поки недоступна.",
        "Інформаційні матеріали",
        "Розрахункові сигнали не мають незалежно підтвердженої точності. Віртуальний баланс не є доходом."
    ],
    "en": [
        "GOLDEN KEF — service information",
        "Historical data, gambling risks and regional access restrictions.",
        "Register",
        "Registration is not currently available in this language version.",
        "Information and resources",
        "Calculated signals have no independently validated predictive accuracy. Virtual balances are not income."
    ],
    "pt-br": [
        "GOLDEN KEF — informações sobre o serviço",
        "Dados históricos, riscos dos jogos de azar e restrições regionais.",
        "Cadastrar-se",
        "O cadastro ainda não está disponível nesta versão do idioma.",
        "Informações e materiais",
        "A precisão preditiva dos sinais calculados não foi validada de forma independente. Saldos virtuais não são renda."
    ],
    "es": [
        "GOLDEN KEF — información del servicio",
        "Datos históricos, riesgos de los juegos de azar y restricciones regionales.",
        "Registrarse",
        "El registro aún no está disponible en esta versión del idioma.",
        "Información y recursos",
        "La precisión predictiva de las señales calculadas no se ha validado de forma independiente. Los saldos virtuales no son ingresos."
    ],
    "de": [
        "GOLDEN KEF — Informationen zum Dienst",
        "Historische Daten, Glücksspielrisiken und regionale Zugangsbeschränkungen.",
        "Registrieren",
        "Die Registrierung ist in dieser Sprachversion derzeit nicht verfügbar.",
        "Informationen und Materialien",
        "Die Prognosegenauigkeit berechneter Signale wurde nicht unabhängig bestätigt. Virtuelle Guthaben sind kein Einkommen."
    ],
    "fr": [
        "GOLDEN KEF — informations sur le service",
        "Données historiques, risques des jeux d’argent et restrictions régionales.",
        "S’inscrire",
        "L’inscription n’est pas encore disponible dans cette version linguistique.",
        "Informations et ressources",
        "La précision prédictive des signaux calculés n’a pas été validée de manière indépendante. Les soldes virtuels ne sont pas des revenus."
    ],
    "it": [
        "GOLDEN KEF — informazioni sul servizio",
        "Dati storici, rischi del gioco d’azzardo e restrizioni geografiche.",
        "Registrati",
        "La registrazione non è ancora disponibile in questa versione linguistica.",
        "Informazioni e risorse",
        "L’accuratezza predittiva dei segnali calcolati non è stata validata in modo indipendente. I saldi virtuali non sono reddito."
    ],
    "pl": [
        "GOLDEN KEF — informacje o serwisie",
        "Dane historyczne, ryzyko hazardu i ograniczenia regionalne.",
        "Zarejestruj się",
        "Rejestracja nie jest jeszcze dostępna w tej wersji językowej.",
        "Informacje i materiały",
        "Dokładność prognoz sygnałów obliczeniowych nie została niezależnie potwierdzona. Wirtualne salda nie są dochodem."
    ],
    "tr": [
        "GOLDEN KEF — hizmet hakkında bilgi",
        "Geçmiş veriler, kumar riskleri ve bölgesel erişim kısıtlamaları.",
        "Kayıt ol",
        "Bu dil sürümünde kayıt henüz kullanılamıyor.",
        "Bilgiler ve kaynaklar",
        "Hesaplanan sinyallerin tahmin doğruluğu bağımsız olarak doğrulanmamıştır. Sanal bakiyeler gelir değildir."
    ]
}

# Explicit public-language allowlist; historical translations are retained in source only.
ACTIVE_PUBLIC_LANGUAGES = ("ru", "hi", "pt-br")
RETIRED_PUBLIC_LANGUAGES = ("uk", "en", "es", "de", "fr", "it", "pl", "tr")
TRANSLATIONS["hi"] = {
    "methodology": [
        "ऐतिहासिक आँकड़ों की कार्यपद्धति | GOLDEN KEF",
        "स्रोत, अवलोकन का समय और नमूने की सीमाएँ।",
        "ऐतिहासिक आँकड़ों की कार्यपद्धति",
        "प्रकाशित आँकड़े दर्ज किए गए पिछले परिणामों का वर्णन करते हैं, भविष्य का नहीं।",
        [
            [
                "डेटा का स्रोत",
                "संग्रहकर्ता की luckyjet_real पहचान स्वतंत्र सत्यापन का प्रमाण नहीं है।"
            ],
            [
                "नमूना और समय",
                "वितरण में अधिकतम 100 हालिया अवलोकन शामिल होते हैं। संचयी औसत अलग नमूने पर आधारित है। दर्ज समय UTC में है और खेल के समय से भिन्न हो सकता है।"
            ]
        ]
    ],
    "model-accuracy": [
        "Lucky Jet संकेत: सटीकता और सीमाएँ | GOLDEN KEF",
        "गणना किए गए संकेतों और पिछले परिणामों की सीमाएँ।",
        "Lucky Jet संकेतों की सटीकता",
        "संकेत गणना से प्राप्त मान है, पहले से ज्ञात परिणाम नहीं। स्वतंत्र रूप से इसकी भविष्यवाणी की सटीकता सिद्ध नहीं हुई है।",
        [
            [
                "मॉडल की जाँच",
                "जाँच के नियम पहले तय करने और सफल तथा असफल सभी अनुमानों को दर्ज करने की आवश्यकता है।"
            ],
            [
                "स्वतंत्र नमूना",
                "मॉडल बनाने में उपयोग किए गए डेटा से स्वतंत्र पुष्टि नहीं होती।"
            ]
        ]
    ],
    "faq": [
        "अक्सर पूछे जाने वाले प्रश्न | GOLDEN KEF",
        "सेवा, ऐतिहासिक डेटा, व्यावसायिक संबंध और जोखिम।",
        "अक्सर पूछे जाने वाले प्रश्न",
        "GOLDEN KEF खेल या 1win की आधिकारिक वेबसाइट नहीं है।",
        [
            [
                "क्या संकेत जीत की गारंटी देते हैं?",
                "नहीं। पिछले परिणामों से अगला परिणाम विश्वसनीय रूप से ज्ञात नहीं होता।"
            ],
            [
                "क्या व्यावसायिक संबंध है?",
                "मौजूदा सेवा में 1win से संबद्ध व्यावसायिक व्यवस्था है। यह मॉडल की सटीकता का प्रमाण नहीं है।"
            ]
        ]
    ],
    "about": [
        "GOLDEN KEF के बारे में | GOLDEN KEF",
        "परियोजना के उद्देश्य, व्यावसायिक संदर्भ और सीमाएँ।",
        "परियोजना के बारे में",
        "यह सामग्री पिछले अवलोकनों और उनकी व्याख्या के बारे में है।",
        [
            [
                "आधिकारिक संबंध",
                "GOLDEN KEF खेल या 1win की आधिकारिक सेवा नहीं है। मौजूदा सेवा में 1win से संबद्ध व्यावसायिक व्यवस्था है।"
            ],
            [
                "सीमाएँ",
                "ऐतिहासिक आँकड़े भविष्यवाणी का प्रमाण नहीं हैं।"
            ]
        ]
    ],
    "regional-restrictions": [
        "क्षेत्रीय प्रतिबंध | GOLDEN KEF",
        "यूक्रेन से वेब पहुँच IP पते के आधार पर सीमित है।",
        "क्षेत्रीय प्रतिबंध",
        "GOLDEN KEF के वेब डोमेन उन अनुरोधों को रोकते हैं जिन्हें IP स्थान डेटाबेस यूक्रेन का मानता है।",
        [
            [
                "स्थान की सटीकता",
                "IP से स्थान का अनुमान गलत हो सकता है। प्रतिबंधों को पार करने का प्रयास न करें।"
            ],
            [
                "उपलब्धता और कानून",
                "किसी दूसरे देश में वेबसाइट उपलब्ध होने का अर्थ यह नहीं है कि जुआ या संबंधित सेवाएँ वहाँ वैध हैं।"
            ]
        ]
    ],
    "responsible-gaming": [
        "जुए के जोखिम | GOLDEN KEF",
        "आर्थिक नुकसान, नियंत्रण खोने के संकेत और सहायता।",
        "जुए के जोखिम",
        "जुआ आर्थिक और स्वास्थ्य संबंधी नुकसान पहुँचा सकता है। इसे आय का स्रोत न मानें।",
        [
            [
                "चेतावनी के संकेत",
                "नुकसान की भरपाई के लिए खेलना, कर्ज लेना, खर्च छिपाना और रुक न पाना चिंता के संकेत हैं।"
            ],
            [
                "सहायता लें",
                "यदि जुआ रोजमर्रा के जीवन में बाधा डालता है तो खेलना बंद करें और लत के विशेषज्ञ या स्थानीय सहायता सेवा से संपर्क करें।"
            ]
        ]
    ],
    "disclaimer": [
        "गणना मॉडल की सीमाएँ | GOLDEN KEF",
        "संकेत और आभासी शेष भविष्य की जीत का प्रमाण नहीं हैं।",
        "गणना मॉडल की सीमाएँ",
        "GOLDEN KEF के संकेत गणना किए गए मान हैं। स्वतंत्र भविष्यवाणी सत्यापन उपलब्ध नहीं है।",
        [
            [
                "आभासी शेष",
                "सिमुलेशन की राशि वास्तविक धन, आय या लाभ का प्रमाण नहीं है।"
            ],
            [
                "ऐतिहासिक डेटा",
                "रिकॉर्ड अधूरे या पुराने हो सकते हैं। पिछले गुणक भविष्य के परिणामों की गारंटी नहीं देते।"
            ]
        ]
    ],
    "statistics": [
        "गुणकों के आँकड़े | GOLDEN KEF",
        "औसत, माध्यिका और नमूने का आकार।",
        "गुणकों के आँकड़े",
        "आँकड़े पिछले अवलोकनों का वर्णन करते हैं।",
        [
            [
                "औसत",
                "सभी मानों का योग उनकी संख्या से भाग देने पर औसत मिलता है। अत्यधिक बड़े मान इसे बदल सकते हैं।"
            ],
            [
                "माध्यिका",
                "क्रमबद्ध नमूने का मध्य मान अत्यधिक मानों से कम प्रभावित होता है।"
            ]
        ]
    ],
    "history": [
        "अवलोकनों का इतिहास | GOLDEN KEF",
        "दर्ज समय, अनुपस्थित रिकॉर्ड और इतिहास की सीमाएँ।",
        "राउंड का इतिहास",
        "इतिहास पहले से पूरे हो चुके अवलोकनों का रिकॉर्ड है।",
        [
            [
                "समय",
                "दर्ज समय वास्तविक घटना के समय से अलग हो सकता है।"
            ],
            [
                "रिकॉर्ड की कमी",
                "संग्रह रुकने से कुछ रिकॉर्ड छूट सकते हैं।"
            ]
        ]
    ],
    "records": [
        "नमूने के अधिकतम मान | GOLDEN KEF",
        "पिछले सबसे बड़े गुणकों को समझना।",
        "अधिकतम मान",
        "अधिकतम किसी विशेष नमूने का सबसे बड़ा मान है।",
        [
            [
                "समयावधि",
                "दैनिक अधिकतम और पूरे संग्रह का अधिकतम अलग हैं।"
            ],
            [
                "सीमाएँ",
                "पिछला बड़ा गुणक अगले परिणाम की संभावना तय नहीं करता।"
            ]
        ]
    ],
    "distribution": [
        "गुणकों का वितरण | GOLDEN KEF",
        "आवृत्तियाँ, अंतराल और उनकी व्याख्या।",
        "गुणकों का वितरण",
        "वितरण पिछले नमूने में अलग-अलग अंतरालों की आवृत्ति दिखाता है।",
        [
            [
                "आवृत्ति",
                "100 में से 30 मान एक अंतराल में हों तो आवृत्ति 30% है। यह शिक्षण उदाहरण है, खेल का डेटा नहीं।"
            ],
            [
                "अंतराल",
                "निचली सीमा शामिल होती है, ऊपरी नहीं; अंतिम अंतराल की ऊपरी सीमा नहीं है।"
            ]
        ]
    ],
    "mean-median": [
        "औसत और माध्यिका के उदाहरण | GOLDEN KEF",
        "औसत और माध्यिका की शिक्षण गणनाएँ।",
        "औसत और माध्यिका",
        "ये माप नमूने के अलग-अलग गुणों का वर्णन करते हैं।",
        [
            [
                "औसत",
                "उदाहरण 1, 1, 2, 3, 18 का योग 25 और औसत 5 है।"
            ],
            [
                "माध्यिका",
                "मध्य मान 2 है। 18 को 98 करने पर औसत 21 हो जाता है लेकिन माध्यिका 2 रहती है।"
            ]
        ]
    ],
    "sample-quality": [
        "ऐतिहासिक नमूने की गुणवत्ता | GOLDEN KEF",
        "दोहराव, छूटे रिकॉर्ड और समय की कवरेज।",
        "नमूने की गुणवत्ता",
        "केवल रिकॉर्ड की संख्या से पूर्णता सिद्ध नहीं होती।",
        [
            [
                "दोहराव",
                "एक घटना को दोबारा दर्ज करने से स्वतंत्र अवलोकन नहीं बढ़ता।"
            ],
            [
                "कवरेज",
                "हर घंटे रिकॉर्ड होने से घंटे के भीतर रिकॉर्ड न छूटने का प्रमाण नहीं मिलता।"
            ]
        ]
    ],
    "randomness": [
        "यादृच्छिकता और जुआरी की भ्रांति | GOLDEN KEF",
        "पिछली शृंखला से भविष्यवाणी क्यों सिद्ध नहीं होती।",
        "यादृच्छिकता और जुआरी की भ्रांति",
        "स्वतंत्र घटनाओं की शृंखला में भी पैटर्न दिख सकते हैं।",
        [
            [
                "उदाहरण",
                "स्वतंत्र निष्पक्ष सिक्का उछालने में पाँच बार पट आने के बाद भी चित की संभावना 1/2 है। यह खेल का मॉडल नहीं है।"
            ],
            [
                "भ्रांति",
                "लगातार कम परिणामों से अगला बड़ा परिणाम अनिवार्य नहीं होता।"
            ]
        ]
    ]
}
TRANSLATIONS["pt-br"].update({
    "statistics": [
        "Estatísticas de multiplicadores | GOLDEN KEF",
        "Como interpretar média, mediana e tamanho da amostra.",
        "Estatísticas de multiplicadores",
        "Estatísticas descrevem observações passadas, não resultados futuros.",
        [
            [
                "Média",
                "A soma das observações dividida pela quantidade. Valores extremos podem alterar muito a média."
            ],
            [
                "Mediana",
                "O centro da amostra ordenada, menos sensível a extremos."
            ]
        ]
    ],
    "history": [
        "Histórico de observações | GOLDEN KEF",
        "Horário, lacunas e limites dos registros.",
        "Histórico de rodadas",
        "O histórico descreve observações já concluídas.",
        [
            [
                "Horário",
                "O momento do registro pode diferir do momento do evento."
            ],
            [
                "Lacunas",
                "Interrupções da coleta podem deixar registros ausentes."
            ]
        ]
    ],
    "records": [
        "Máximos da amostra | GOLDEN KEF",
        "Como interpretar os maiores valores observados.",
        "Recordes e máximos",
        "O máximo é o maior valor de uma amostra específica.",
        [
            [
                "Período",
                "O máximo diário não equivale ao máximo acumulado."
            ],
            [
                "Limites",
                "Um valor extremo anterior não determina a probabilidade do próximo resultado."
            ]
        ]
    ],
    "distribution": [
        "Distribuição dos multiplicadores | GOLDEN KEF",
        "Frequências, intervalos e limites de interpretação.",
        "Distribuição de multiplicadores",
        "A distribuição descreve as frequências em uma amostra passada.",
        [
            [
                "Frequências",
                "Se 30 de 100 valores estão num intervalo, a frequência observada é 30%. Exemplo didático, não dados do jogo."
            ],
            [
                "Intervalos",
                "O limite inferior é incluído e o superior excluído; a última faixa não tem limite superior."
            ]
        ]
    ],
    "mean-median": [
        "Média e mediana: exemplos | GOLDEN KEF",
        "Exemplos didáticos de média e mediana.",
        "Média e mediana",
        "As duas medidas descrevem aspectos diferentes de uma amostra.",
        [
            [
                "Média",
                "Na amostra ilustrativa 1, 1, 2, 3, 18, a soma é 25 e a média é 5."
            ],
            [
                "Mediana",
                "O valor central é 2. Trocar 18 por 98 eleva a média a 21, mas a mediana continua 2."
            ]
        ]
    ],
    "sample-quality": [
        "Qualidade da amostra histórica | GOLDEN KEF",
        "Duplicatas, lacunas e cobertura temporal.",
        "Qualidade da amostra",
        "A quantidade de registros não comprova a completude.",
        [
            [
                "Duplicatas",
                "Repetir o mesmo evento não adiciona observações independentes."
            ],
            [
                "Cobertura",
                "Registros em todas as horas não excluem lacunas dentro delas."
            ]
        ]
    ],
    "randomness": [
        "Aleatoriedade e falácia do jogador | GOLDEN KEF",
        "Por que sequências anteriores não comprovam previsibilidade.",
        "Aleatoriedade e falácia do jogador",
        "Uma sequência pode parecer regular sem que seus elementos sejam dependentes.",
        [
            [
                "Exemplo",
                "Em lançamentos independentes de moeda justa, a chance de cara continua 1/2 após cinco coroas. Não é um modelo do jogo."
            ],
            [
                "Falácia",
                "Uma série de resultados baixos não demonstra que o próximo será alto."
            ]
        ]
    ]
})
for _slug, _entry in {
    "methodology": [
        "सत्यापन",
        "अधूरे या पुराने डेटा से भविष्यवाणी की सटीकता साबित नहीं होती। अनुमान को परिणाम से पहले दर्ज करना और सभी परिणामों को शामिल करना आवश्यक है।"
    ],
    "model-accuracy": [
        "सिमुलेशन",
        "आभासी राशि वास्तविक कमाई नहीं है। पिछले गुणक अगले परिणाम की गारंटी नहीं देते।"
    ],
    "faq": [
        "क्या नुकसान हो सकता है?",
        "हाँ। जुए से आर्थिक नुकसान हो सकता है। इस भाषा संस्करण में पंजीकरण उपलब्ध नहीं है।"
    ],
    "about": [
        "उद्देश्य",
        "यह जानकारी दाँव लगाने की सलाह नहीं है। सेवा की उपलब्धता स्थानीय कानूनी अनुमति का प्रमाण नहीं है।"
    ],
    "regional-restrictions": [
        "Telegram",
        "वेबसाइट की रोक से Telegram बॉट की रोक सिद्ध नहीं होती।"
    ],
    "responsible-gaming": [
        "आवश्यक खर्च",
        "जरूरी खर्चों के लिए रखे पैसे से दाँव न लगाएँ।"
    ],
    "disclaimer": [
        "उपयोग",
        "यह सामग्री दाँव लगाने की सलाह नहीं है।"
    ],
    "statistics": [
        "नमूना",
        "अलग समयावधियों की तुलना में रिकॉर्ड की संख्या और पूर्णता देखें।"
    ],
    "history": [
        "अभिलेख",
        "रिपोर्ट न होने से घटनाएँ न होने का प्रमाण नहीं मिलता।"
    ],
    "records": [
        "तुलना",
        "तुलना से पहले अवधि और डेटा की पूर्णता जाँचें।"
    ],
    "distribution": [
        "सीमाएँ",
        "पिछली आवृत्ति अगले परिणाम की गारंटी नहीं है।"
    ],
    "mean-median": [
        "व्याख्या",
        "ये शिक्षण उदाहरण हैं, खेल के रिकॉर्ड या भविष्यवाणी नहीं।"
    ],
    "sample-quality": [
        "सत्यापन",
        "अभिलेख Kyiv की तारीख और गुणवत्ता फिल्टर उपयोग करता है। स्वतंत्र संदर्भ के बिना पूर्णता ज्ञात नहीं है।"
    ],
    "randomness": [
        "प्रमाण",
        "निर्भरता साबित करने के लिए स्वतंत्र प्रमाण चाहिए, केवल दिखाई देने वाला पैटर्न नहीं।"
    ]
}.items():
    EDITORIAL.setdefault(_slug, {})["hi"] = _entry
for _slug, _entry in {
    "statistics": [
        "Amostra",
        "Compare períodos com atenção à quantidade de registros e à cobertura da coleta."
    ],
    "history": [
        "Arquivo",
        "A ausência de relatório não prova ausência de eventos."
    ],
    "records": [
        "Comparação",
        "Verifique o período e a cobertura antes de comparar máximos."
    ],
    "distribution": [
        "Limites",
        "Uma frequência histórica não garante um resultado futuro."
    ],
    "mean-median": [
        "Interpretação",
        "Esses números são exemplos didáticos, não dados do jogo nem previsões."
    ],
    "sample-quality": [
        "Verificação",
        "O arquivo usa datas de Kyiv e filtros de qualidade; sem referência independente não se sabe a proporção de eventos coletados."
    ],
    "randomness": [
        "Evidência",
        "Uma dependência real exige evidências independentes, não apenas padrões visuais."
    ]
}.items():
    EDITORIAL.setdefault(_slug, {})["pt-br"] = _entry
LABELS["hi"] = "हिन्दी"
UI["hi"] = ("नेविगेशन", "भाषा", "कार्यपद्धति", "अन्य सामग्री", "सूचनात्मक सामग्री। जुए से नुकसान हो सकता है।", "मौजूदा आँकड़े और तारीखवार रिपोर्ट रूसी स्रोत में हैं।", "डेटा का स्रोत देखें")
LOCALIZED_HOME["hi"] = ("GOLDEN KEF — सेवा की जानकारी", "Lucky Jet के ऐतिहासिक आँकड़े, मॉडल की सीमाएँ और जुए के जोखिम।", "पंजीकरण", "इस भाषा संस्करण में पंजीकरण अभी उपलब्ध नहीं है।", "सूचना और सामग्री", "संकेतों की सटीकता स्वतंत्र रूप से सिद्ध नहीं हुई है। आभासी शेष वास्तविक आय नहीं है।")
LANGS = ACTIVE_PUBLIC_LANGUAGES
LABELS = {lang: LABELS[lang] for lang in LANGS}
TRANSLATIONS = {lang: TRANSLATIONS[lang] for lang in LANGS if lang != "ru"}
UI = {lang: UI[lang] for lang in TRANSLATIONS}
LOCALIZED_HOME = {lang: LOCALIZED_HOME[lang] for lang in TRANSLATIONS}
