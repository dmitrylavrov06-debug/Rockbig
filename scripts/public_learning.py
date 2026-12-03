"""Small, offline teaching examples using only synthetic observations."""
from html import escape

PAGES = {"statistics", "mean-median", "distribution"}
LABELS = {
    "ru": ("Учебная лаборатория статистики", "Измените последнее значение условной выборки: 1, 1, 2, 3 и выбранное число. Это вымышленные числа, не результаты игры и не прогноз.", "Последнее значение", "Среднее", "Медиана", "Размер выборки", "Распределение по интервалам", "Число наблюдений", "Доля", "Для интерактивного примера включите JavaScript; ниже показан начальный расчёт.", "Сбросить"),
    "uk": ("Навчальна лабораторія статистики", "Змініть останнє значення умовної вибірки: 1, 1, 2, 3 і вибране число. Це вигадані числа, а не результати гри чи прогноз.", "Останнє значення", "Середнє", "Медіана", "Розмір вибірки", "Розподіл за інтервалами", "Кількість спостережень", "Частка", "Для інтерактивного прикладу ввімкніть JavaScript; нижче наведено початковий розрахунок.", "Скинути"),
    "en": ("Statistics learning lab", "Change the last value in the illustrative sample: 1, 1, 2, 3 and your selected number. These are invented numbers, not game results or a forecast.", "Last value", "Mean", "Median", "Sample size", "Distribution by interval", "Observation count", "Share", "Enable JavaScript for interaction; the initial calculation is shown below.", "Reset"),
}

LABELS.update({
    "hi": ("सांख्यिकी का अभ्यास", "उदाहरण नमूने 1, 1, 2, 3 और चुनी हुई संख्या का अंतिम मान बदलें। ये काल्पनिक संख्याएँ हैं, खेल के परिणाम या भविष्यवाणी नहीं।", "अंतिम मान", "औसत", "माध्यिका", "नमूने का आकार", "अंतरालों के अनुसार वितरण", "अवलोकनों की संख्या", "हिस्सा", "इंटरैक्टिव उदाहरण के लिए JavaScript चालू करें। नीचे प्रारंभिक गणना है।", "रीसेट करें"),
    "pt-br": ("Laboratório de estatística", "Altere o último valor da amostra ilustrativa: 1, 1, 2, 3 e o número escolhido. São números fictícios, não resultados do jogo nem uma previsão.", "Último valor", "Média", "Mediana", "Tamanho da amostra", "Distribuição por intervalo", "Número de observações", "Proporção", "Ative o JavaScript para interagir; o cálculo inicial está abaixo.", "Redefinir"),
})

CSS = """
.learning{margin:24px 0}.learning-controls{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.learning input{accent-color:#eac780;flex:1;min-width:100px;min-height:44px}.learning button{font:inherit;min-height:44px;padding:6px 14px;background:#352454;color:#f1e8ff;border:1px solid #9275c5;border-radius:10px}.learning button:focus-visible,.learning input:focus-visible{outline:3px solid #ffdc91;outline-offset:3px}.learning-metrics{display:flex;gap:16px;flex-wrap:wrap}.learning-metrics div{flex:1;min-width:90px}.learning-metrics dt{font-size:.85rem}.learning-metrics dd{margin:0;font-size:1.6rem;color:#ffe4a0}.learning table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}.learning th,.learning td{padding:8px 4px;text-align:left;border-bottom:1px solid #554576}.learning meter{width:100%;height:1rem;display:block}.learning output{font-weight:bold}
"""

JS = r"""
(() => {
    "use strict";
    function describe(last) {
        if (!Number.isInteger(last) || last < 1 || last > 100) throw new RangeError("sample value");
        const sorted = [1, 1, 2, 3, last].sort((a, b) => a - b);
        const ranges = [[1, 2], [2, 5], [5, 10], [10, 50], [50, Infinity]];
        return {mean: sorted.reduce((a, b) => a + b, 0) / sorted.length,
                median: sorted[2], counts: ranges.map(([lo, hi]) => sorted.filter(v => v >= lo && v < hi).length)};
    }
    if (typeof module !== "undefined" && module.exports) {
        module.exports = describe;
        return;
    }
    const root = document.getElementById("learning-lab");
    if (!root) return;
    const slider = root.querySelector("input");
    const format = new Intl.NumberFormat(document.documentElement.lang, {maximumFractionDigits: 2});
    function render() {
        const last = Number(slider.value);
        const result = describe(last);
        root.querySelector("output").textContent = format.format(last);
        root.querySelector("[data-mean]").textContent = format.format(result.mean);
        root.querySelector("[data-median]").textContent = format.format(result.median);
        root.querySelectorAll("tbody tr").forEach((row, index) => {
            const count = result.counts[index], share = count * 20;
            row.querySelector("[data-count]").textContent = format.format(count);
            row.querySelector("[data-share]").textContent = format.format(share) + "%";
            row.querySelector("meter").value = share;
        });
    }
    slider.addEventListener("input", render);
    root.querySelector("button").addEventListener("click", () => { slider.value = "18"; render(); });
    root.querySelector("[data-controls]").hidden = false;
    render();
})();
"""


def learning_content(slug, lang):
    if slug not in PAGES:
        return ""
    title, intro, value, mean, median, size, distribution, count, share, fallback, reset = map(escape, LABELS[lang])
    rows = "".join(
        f'<tr><th scope="row">{label}</th><td data-count>{n}</td>'
        f'<td><span data-share>{n*20}%</span><meter min="0" max="100" value="{n*20}" aria-label="{share}: {label}"></meter></td></tr>'
        for label, n in zip(("1–&lt;2", "2–&lt;5", "5–&lt;10", "10–&lt;50", "≥50"), (2, 2, 0, 1, 0)))
    return (
        f'<section class="card learning" id="learning-lab"><h2>{title}</h2><p>{intro}</p>'
        f'<noscript><p>{fallback}</p></noscript>'
        f'<div class="learning-controls" data-controls hidden><label for="learning-last">{value}</label>'
        '<input id="learning-last" type="range" min="1" max="100" step="1" value="18">'
        f'<output for="learning-last">18</output><button type="button">{reset}</button></div>'
        f'<dl class="learning-metrics" aria-live="polite"><div><dt>{mean}</dt><dd data-mean>5</dd></div>'
        f'<div><dt>{median}</dt><dd data-median>2</dd></div><div><dt>{size}</dt><dd>5</dd></div></dl>'
        f'<h3>{distribution}</h3><table><thead><tr><th scope="col">[a, b)</th><th scope="col">{count}</th>'
        f'<th scope="col">{share}</th></tr></thead><tbody>{rows}</tbody></table>'
        f'</section><script>{JS}</script>'
    )
