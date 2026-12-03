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
    "model-accuracy": ("Чи можна передбачити Lucky Jet?", "Чому минулі коефіцієнти не підтверджують точності прогнозу.", "Чи можна передбачити наступний коефіцієнт?", "Опис завершених раундів не підтверджує можливості передбачення.", [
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
    "faq": ("Питання про GOLDEN KEF і Lucky Jet", "Відповіді про дані, незалежність і ризики.", "Поширені питання", "Основні відомості про ресурс.", [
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
    "model-accuracy": ("Can Lucky Jet be predicted?", "Why historical multipliers cannot establish prediction accuracy.", "Can the next multiplier be predicted?", "Describing completed rounds does not establish predictability.", [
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
    "faq": ("GOLDEN KEF and Lucky Jet: FAQ", "Questions about data, independence and risk.", "Frequently asked questions", "Basic information about the resource.", [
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
