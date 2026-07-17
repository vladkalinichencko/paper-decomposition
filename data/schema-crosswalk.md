# Кросс-таблица схем: четыре графа научного знания + наш словарь

## Главное различие — НЕ в классах, а в том, ЧТО соединяется

| | AI-KG (2020) | Contribution Graph | GoAI (2025) | Intern-Atlas (2026) | **наш проект** |
|---|---|---|---|---|---|
| Узел | концепт внутри текста (Method/Task/Material/Metric/Other — 5 типов) | «вклад» = часть статьи (`paperId.cN`, ~9 на статью) | статья целиком | статья + канонический метод (8k методов с алиасами) | инстанс-решение с ops-подписью (наши оси) + статья-карточка |
| Ребро | глагольное отношение концепт→концепт | пререквизит вклад→вклад | намерение цитаты статья→статья | эволюция метода статья/метод→статья/метод | дельта решение→решение + пререквизит |
| Число классов рёбер | 27 (= 9 глаголов × типы концов) | 2 (core / peripheral) | 5 | 7 paper-level + 5 method-level | ядро 10 (см. ниже) |
| На ребре | provenance: сколько статей подтверждают, кто извлёк | текст-описание связи | позиция цитаты в тексте | **verbatim-доказательство**: что было узким местом (14 осей), каков механизм, какой trade-off | цитата + params + why (наша карточка) |
| Чем извлекается | БЕЗ LLM: DyGIE++/OpenIE/PoS + кластеризация глаголов | LLM | LLM-промпт (реализуемо классификатором) | Qwen-35B + аудит Claude | GLiNER2/ITER/GLiREL + haiku-агенты |

«Больше/меньше классов» обманчиво: у AI-KG 27 отношений, но это 9 смыслов, размноженные по типам концов (usesMethod/usesTask/usesMaterial — один глагол «uses»). У Contribution Graph всего 2 класса, но самые дефицитные — пререквизиты, которых нет больше ни у кого. Самая богатая семантика ребра — у Intern-Atlas: не класс, а класс + доказательство + ось улучшения.

## Сведение словарей в одно ядро (пересечения)

| Наше ядро | Intern-Atlas | GoAI | AI-KG | SciERC (наш ITER) |
|---|---|---|---|---|
| extends | extends | Based-on & Extension | — | — |
| improves(ось из 14) | improves | Based-on & Extension | improves | — |
| replaces | replaces | Contrast & Alternative | — | — |
| adapts | adapts | Based-on & Extension | — | — |
| uses | uses_component | — | uses, requires | Used-for, Part-of |
| compares | compares | Contrast & Alternative | evaluates | Compare, Evaluate-for |
| refutes | — (нет!) | Question & Refutation | — | — |
| prerequisite(core/periph) | — (нет!) | — | requires (слабо) | — |
| variant_of / is_a | variant_of, specializes | — | is (broader) | Hyponym-of, Feature-of |
| background | background | Simple Mention | — | Conjunction |

Два дефицита видны сразу: **refutes** есть только у GoAI (и это то, что тебе нужно для «критика alignment/uniformity»), **prerequisite** — только у Contribution Graph (и это то, что нужно FNMN). Ни одна из четырёх работ не имеет обоих. Наше ядро = объединение, с атрибутом «ось улучшения» на improves.

## Что уже взято в проект
1. Оси-«что улучшено» (14 bottleneck-измерений Intern-Atlas) → атрибут дельта-рёбер.
2. Формат доказательства на ребре (bottleneck/mechanism/trade-off verbatim) → поля why/quote в карточках.
3. Рецепт AI-KG (ансамбль экстракторов → кластеризация глаголов → фиксированный словарь → фильтр → счётчик поддержки) → план пайплайна 2 (ITER+GLiREL+SVO уже стоят).
4. Method-Evolution Benchmark (30 survey-графов) → будущий eval нашего lineage.
5. Адресация `paperId.cN` и core/peripheral → формат частей статьи и silver-данные для обучения pre-requisite-головы.
