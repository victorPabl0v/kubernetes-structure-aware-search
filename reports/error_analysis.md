# Разбор выдач BGE-M3

В ячейках указаны место эталона и первый результат. Прочерк означает промах в top-10. [Исходные вопросы](../data/questions.json).

| Вопрос и эталон | Baseline | Structure | Graph |
|---|---|---|---|
| T05 Как отказ readiness probe влияет на трафик к Pod? `pod-lifecycle#readiness-probe` | — (`pod-lifecycle#pod-readiness-gate`) | 8 (`pod-lifecycle#pod-readiness-gate`) | 8 (`pod-lifecycle#pod-readiness-gate`) |
| T20 Как управлять историей StatefulSet, просматривать ревизии и откатываться? `statefulset#managing-revision-history` | 3 (`statefulset#how-statefulsets-track-changes-using-controllerrevisions`) | 7 (`statefulset#revision-history`) | 8 (`statefulset#revision-history`) |
| T29 Куда ведёт ссылка на число реплик в формуле порядковых номеров StatefulSet? `statefulset#replicas` | — (`statefulset#ordinal-index`) | — (`statefulset#ordinal-index`) | 1 (`statefulset#replicas`) |

- **T05.** Все методы предпочли похожую тему readiness gates. Для уточнения можно отдельно оценивать фразы о трафике и последствиях сбоя.
- **T20.** Дерево вернуло более общий обзор истории. После перехода по ссылкам ещё один раздел обошёл эталон. Можно учитывать совпадения сразу с несколькими дочерними темами.
- **T29.** Плоский поиск и дерево нашли источник ссылки. Ребро от Ordinal Index к Replicas подняло цель на первое место. Для ссылок с неясной подписью можно добавить в описание окружающее предложение.
