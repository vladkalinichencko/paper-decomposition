# Research Tree

Статьи → стандартизованная декомпозиция по осям → одна конструкция поля (атлас, линии решений, деревья цитирований). Всё локально.

## Запуск

Сервер стоит на автозапуске (launchd, `com.research-tree.serve`, перезапускается сам):
**http://localhost:8787/** — оглавление: атлас, линия решений, дерево цитирований, история разобранных статей.

Если вдруг не поднят: `python3 serve.py 8787` из корня.

## Как разобрать новую статью

Из корня проекта в Claude Code:
```
/paper-explainer <arxiv id | путь к PDF>
```
Скилл (`.claude/skills/paper-explainer/`) делает: декомпозицию по осям с «было/стало» и ops
(правила — `rt/decompose.py`, проверка — `rt/validate_card.py`) → глубокий разбор по шаблону
`templates/deep-explainer-template.html` (70% текст слева, справа визуализация активного пункта;
стиль — narrative-style.md, образы — viz-catalog.md) → дерево цитирований (`rt/snowball.py`) →
обновление манифеста (`rt/build_index.py`). После нескольких статей темы: `rt/match_instances.py`
(MERGE / SIBLING-семейства / NEAR).

Токен-бюджет: экстракция одной статьи на haiku ≈ $0.1.

## Структура

```
rt/          пайплайн: decompose, validate_card, match_instances, snowball, extract, build_index
data/        библиотека: cards/, decomp-*.json, facets.json, lenses.json, citegraph*.json,
             paper-text-*.txt, *.deep.html, papers-index.json (история)
viewer/      index (оглавление+история), atlas, facets, citetree
templates/   deep-explainer-template.html — двухпанельный шаблон разбора
.claude/skills/paper-explainer/   SKILL.md + narrative-style.md + viz-catalog.md
```

Модель данных: инстанс = вклад-решение с ops-подписью (код без синтаксиса, имена по ролям);
статья = карточка выборов по осям с delta было/стало; теоретические работы = линзы
(`data/lenses.json` — правила переописания чужих механизмов + допущения); гиперпараметр —
узел только если аблирован. Язык определений — первопринципный, обозначения статьи только в aliases.

## Справки

- **Сравнение чужих графов знаний** (Intern-Atlas, Scientific Contribution Graph, GoAI, AI-KG),
  что взято и что отвергнуто, словарь дельта-рёбер: `data/schema-crosswalk.md`,
  подробные заметки: `data/related-work-notes.md`.
- Словарь дельта-рёбер (ядро): extends, improves(+14 осей «что улучшено»), replaces, adapts,
  uses, compares, refutes, prerequisite(core/peripheral), variant_of, background.
- Snowballing: OpenAlex (arXiv DOI `10.48550/arXiv.<id>`); свежие статьи — библиография из PDF +
  поиск по названию. Вьювер показывает обратное замыкание от сида + цитирующих сид; хронология
  по цитированию (слой = длиннейший путь), не по годам.
- FNMN («твиттер для обучения», ML-пайплайн без больших LLM) — отдельный проект: `../FNMN`.
