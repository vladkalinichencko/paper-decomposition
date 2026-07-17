# Related work: графы вкладов/методов из статей (заметки 2026-07-09)

## 1. Intern-Atlas (arXiv 2604.28158) — граф эволюции методов
- **Что:** типизированный граф методологии из 1.03M AI-статей (1965–2025): узлы-статьи + 8,155 канонических **method-узлов** (9,545 алиасов) + stub-узлы для цитат вне корпуса; 9.4M типизированных рёбер. Каждое каузальное ребро несёт verbatim-evidence: bottleneck / mechanism / trade-off + confidence; bottleneck'и тегируются 14 измерениями (compute, memory, accuracy, generalization, scalability, data efficiency, training stability, inference speed, robustness...).
- **Отношения (paper-level, 7):** extends, improves, replaces, adapts (strong-causal четвёрка) + uses_component, compares, background. **Method-level (5):** variant_of, specializes, component_of, optimizes, inspired_by.
- **Модели:** извлечение — Qwen3.6-35B-A3B, аудит — Claude-Sonnet-4.6; retrieval — BGE-small, MiniLM cross-encoder, BM25. Lineage — SGT-MCTS.
- **Датасеты:** Method-Evolution Benchmark (30 survey-графов, 2,268 узлов / 1,462 рёбер / 133 цепочки), Strata (1,200 статей по 4 ярусам качества), полный граф.
- **Оценка:** node match 91%, edge reachable 89.7%, path correctness 92%; idea-eval Spearman 0.81 vs 0.58 у чистого LLM.
- **Нам:** это почти наш paper-decomposer в масштабе — канонические узлы-методы = наши canonical nodes; их 7 relation types + 14 bottleneck-осей — готовая таксономия для delta-edges; evidence-структура (bottleneck/mechanism/trade-off verbatim) — шаблон для наших дельт; Method-Evolution Benchmark — готовый eval для lineage.

## 2. Scientific Contribution Graph (cognitiveailab) — граф пререквизитов вкладов
- **Что:** 2M+ вкладов (≈9 на статью), 12M **precursor/prerequisite**-рёбер из 230K open-access статей (ядро — ACL Anthology / NLP+AI). Не triple-KG: узлы и рёбра несут длинный текст (описание вклада ~130 токенов, описание пререквизита ~71).
- **Схема:** статьи по Semantic Scholar CorpusID, вклады `12345.c1`; узел: имя, описание, multi-label классы, секция; ребро: описание, класс **core / peripheral**, ссылка на конкретный вклад-источник.
- **Задачи:** backward/forward crawl, impact, предсказание технологических требований (roadmapping).
- **Нам:** contribution-level (не paper-level!) адресация `paperId.cN` — ровно наша идея «частей» статьи; текстовые рёбра с core/peripheral — модель для наших prerequisite-связей в фиде; сам граф — потенциальный источник silver-данных для обучения prerequisite-головы (у нас весов нет, см. MODELS.md п.5).

## 3. GoAI (arXiv 2503.08549) — граф идей из семантики цитирований
- **Что:** статьи = узлы; рёбра = семантическая классификация цитат (категория + позиция цитаты в тексте); LLM-агент ходит по графу и генерирует research ideas; оценка идей — дообученный CoT-reviewer.
- **Отношения (5):** Based-on & Extension; Support & Supplement; Contrast & Alternative; Question & Refutation; Simple Mention / Irrelevant.
- **Данные/модели:** SciPDF Parser; классификация цитат LLM-промптингом (GLM-4-Flash); reviewer — Llama-3.1-8B + LoRA на OpenReview-датасете (35K+ семплов ICLR'22/23, NeurIPS'22); Elo/Idea Arena, Pearson 0.53 с людьми.
- **Нам:** самая дешёвая грануляция — 5 классов citation intent, реализуемо без больших LLM (классификатор над цитирующим предложением, напр. GLiNER2-classification); OpenReview-датасет пригоден для обучения скорера novelty/significance для FNMN-скоров клеймов.

## 4. AI-KG (ISWC 2020, KMI/scholkg) — авто-KG сущностей AI
- **Что:** 820K research-сущностей, 14M RDF-триплетов / 1.2M reified statements из 333K AI-статей (MAG, 1989–2018), CC BY 4.0, SPARQL + dump на scholkg.kmi.open.ac.uk.
- **Схема:** 5 типов сущностей (Method, Task, Material, Metric, OtherEntity); **27 отношений из 9 базовых глаголов**: uses, includes, is (skos:broader), evaluates, provides, supports, improves, requires, predicts × домены (usesMethod, usesTask, usesMaterial, evaluatesMethod, includesMethod, requiresTask...). Statement reification: hasSupport (число статей), wasDerivedFrom, wasGeneratedBy (инструмент+версия), isInverse, isInferredByTransitivity.
- **Пайплайн (без LLM!):** DyGIE++ (SciERC-схема: Used-for/Part-of/Compare/Evaluate-for/Feature-of/Hyponym-of) + Stanford OpenIE + PoS-verb-триплеты + CSO Classifier; verb-кластеризация по word2vec → маппинг в 27 отношений; фильтр-классификатор MLP; линковка owl:sameAs в Wikidata/CSO.
- **Оценка:** голд 818 триплетов, 5 аннотаторов (agreement 0.747); финальный ансамбль P=0.787 / R=0.802 / F1=0.812; DyGIE++ один: P=0.843, R=0.544.
- **Нам:** прямой прототип нашего ML-пайплайна (энкодеры + правила, без LLM) — их рецепт «ансамбль экстракторов + verb-кластеризация + consistency-классификатор + support-счётчик» переносится 1-в-1 на GLiNER2/ITER/GLiREL; provenance-схема (hasSupport/wasDerivedFrom/wasGeneratedBy) — готовый формат провенанса для наших claims; их gold-set и метод оценки — шаблон.

## Связи между четырьмя
- **SciERC-линия:** AI-KG строится на DyGIE++ ← SciERC — та же схема, на которой обучен наш ITER-чекпоинт; т.е. AI-KG — это «наш стек 2020 года». Intern-Atlas и GoAI — LLM-эра той же задачи.
- **Две грануляции:** AI-KG — сущности внутри текста (concept-level); Intern-Atlas и GoAI — рёбра между статьями через семантику цитат (paper-level); Contribution Graph — посередине (contribution-level, части статьи). Наш проект как раз объединяет concept-level (пайплайн 2) и contribution/delta-level (пайплайн 1).
- Прямого наследования схем между Intern-Atlas и GoAI нет, но их таксономии рёбер почти вложены: extends/improves/adapts ⊂ Based-on&Extension; compares ⊂ Contrast&Alternative; background ≈ Simple Mention. Обе восходят к классике citation intent (SciCite/ACL-ARC).
- Contribution Graph уникален отношением prerequisite (не citation intent), Intern-Atlas уникален evidence-структурой на ребре, AI-KG — reification/provenance.

## Кандидатный словарь relation types для наших delta-edges
- **Paper→paper (Intern-Atlas):** extends, improves, replaces, adapts, uses_component, compares, background.
- **Citation intent (GoAI):** based_on/extends, supports/supplements, contrasts/alternative, questions/refutes, mentions.
- **Method→method (Intern-Atlas):** variant_of, specializes, component_of, optimizes, inspired_by.
- **Concept-level (AI-KG, 9 глаголов):** uses, includes, is (broader/hyponym), evaluates, provides, supports, improves, requires, predicts.
- **SciERC (наш ITER):** Used-for, Part-of, Compare, Evaluate-for, Feature-of, Hyponym-of, Conjunction.
- **Contribution Graph:** prerequisite/precursor (core | peripheral).
- **Предлагаемое ядро для дельт:** {extends, improves, replaces, adapts, uses, compares, refutes, prerequisite(core/peripheral), variant_of, background} + оси улучшения из 14 bottleneck-измерений Intern-Atlas как атрибут ребра improves.

## Что тащить первым
- **Таксономию рёбер Intern-Atlas (7 + 14 bottleneck-осей) и его evidence-формат (bottleneck/mechanism/trade-off verbatim + confidence)** — как схему наших delta-edges в tree.json; их Method-Evolution Benchmark — как eval нашей lineage-реконструкции.
- **Рецепт AI-KG целиком для пайплайна 2:** ансамбль (ITER=DyGIE++-наследник + GLiREL + SVO) → verb-кластеризация по эмбеддингам → маппинг в фиксированные ~2 десятка отношений → consistency-классификатор → hasSupport/provenance на каждом statement; плюс их gold-set-методику оценки.
- **Contribution-адресацию `paperId.cN` и core/peripheral prerequisite-рёбра** из Scientific Contribution Graph — как формат «частей» статьи и источник silver-данных для обучения prerequisite-головы (закрывает дыру из MODELS.md п.5).
