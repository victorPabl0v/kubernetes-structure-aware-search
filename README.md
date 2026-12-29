**Поиск по документации Kubernetes**

Сравнение трёх методов поиска по [шести статьям Kubernetes Authors](https://github.com/kubernetes/website/tree/d30121430c3031305838af148e6ee6e975d8d32d/content/en/docs/concepts/workloads) ([CC BY 4.0](KUBERNETES-LICENSE)). В корпусе 173 раздела, при печати — 47 страниц A4.

**Установка и запуск**

Выполните из корня проекта в терминале macOS или Linux. Нужен Python 3.13 и интернет для первой загрузки BGE-M3. На совместимом Mac используется MPS, иначе CPU.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/search.py evaluate --save-results
```

Выдачи top-10 и эталоны сохраняются в `reports/test-results.json`.

**Валидация и тесты**

```bash
python src/search.py evaluate --split validation
python -m unittest discover -s tests
```

**Методы**

Во всех трёх вариантах используются BGE-M3, косинусное сходство и окна по 120 слов с шагом 90.

- Baseline делит статью на окна без учёта границ разделов. Раздел получает максимальную оценку среди пересекающих его окон.
- Structure делит текст внутри разделов. При подъёме по дереву родитель получает максимум из своей оценки и оценок детей, умноженных на 0,9.
- Graph добавляет один переход по ссылке. Оценка перехода складывается из оценки источника (25%) и сходства запроса с описанием ссылки (75%). Целевой раздел сохраняет максимум из своей оценки и оценок входящих переходов.

**Результаты**

В тесте и валидации по 30 вопросов с непересекающимися эталонами. Параметры зафиксированы до теста. В первую пятёрку эталон попал в 23 случаях у Baseline, в 26 у Structure и в 28 у Graph.

| Type | N | Baseline Hit@5 | Baseline MRR@10 | Structure Hit@5 | Structure MRR@10 | Graph Hit@5 | Graph MRR@10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| all | 30 | 0.767 | 0.546 | 0.867 | 0.616 | 0.933 | 0.726 |
| local | 10 | 0.800 | 0.750 | 0.900 | 0.838 | 0.900 | 0.838 |
| hierarchical | 10 | 0.900 | 0.445 | 0.900 | 0.509 | 0.900 | 0.508 |
| cross-reference | 10 | 0.600 | 0.444 | 0.800 | 0.500 | 1.000 | 0.833 |

**Файлы проекта**

- [Корпус](corpus/) и [зависимости](requirements.txt)
- Вопросы и эталоны для [теста](data/questions.json) и [валидации](data/validation.json)
- [Команды запуска](src/search.py) и [параметры](src/k8s_search/config.py)
- [Разбор документов](src/k8s_search/corpus.py), [нарезка](src/k8s_search/chunking.py), [поиск](src/k8s_search/retrieval.py) и [расчёт метрик](src/k8s_search/evaluation.py)
- [Тесты](tests/test_search.py), [результаты тестирования](reports/metrics.md), [валидация](reports/validation.md) и [разбор ошибок](reports/error_analysis.md)
