---
document_id: goal-lifecycle-modeling-20261227
title: "Моделирование жизненного цикла ЦЕЛЬ ↔ MCP"
document_kind: evolving_architecture_model_and_scenario_catalog
status: active_model_not_runtime_specification
created_at: "2026-12-27"
updated_at: "2026-12-29"
model_version: 20
architecture_ref: docs/goal-memory-coordination-mcp-2026-12-27.md
simulation_script: tools/model_goal_lifecycle.py
---

# Моделирование жизненного цикла «ЦЕЛЬ ↔ MCP»

**Назначение документа:** постоянно расширяемый каталог сценариев, пограничных случаев и проверок архитектуры. Это не второй архитектурный источник истины и не production implementation. Канонические контракты находятся в [Goal Memory & Coordination MCP](goal-memory-coordination-mcp-2026-12-27.md); этот документ исследует, выдерживают ли они реальную жизнь.

Документ следует расширять после каждого нового сценария, обнаруженного сбоя, изменения owner requirements или изменения MCP tool surface. Старые сценарии не удалять: отмечать, какое решение их закрывает и каким тестом это подтверждено.

## 1. Главная модель

Цель — это **измеримый желаемый outcome**, а не список задач и не текст промпта. Всё, что делает модель, должно быть объяснимо как вклад в достижение outcome, обязательного критерия или сохранение guardrail.

~~~text
OWNER INPUT / IDEA
      |
      v
GOAL DRAFT  <---- additions, corrections, evidence, candidate metrics
      |
      | explicit owner activation
      v
ACTIVE GOAL  <---- current metrics, owner directives, revised plan
      |
      +----> GOAL REVIEW ----> identify gap / risk / next best action
      |                             |
      |                             v
      |                         TASK REGISTER
      |                             |
      |                  create / next / list / revise
      |                             |
      |                             v
      |                         ROLE EXECUTION
      |                             |
      |           start packet: outcome + metric + directives
      |                             |
      |                             v
      |                  evidence / review / verification
      |                             |
      |                             v
      |                       TASK COMPLETE
      |                             |
      |                   actual metric readback (separate)
      |                             |
      +-----------------------------+
      |
      +---- pause / resume
      |
      +---- achieved (source-backed) / abandoned (owner choice)
~~~

Три уровня не смешивать:

1. **Goal outcome:** что должно измениться во внешнем мире/продукте; как измеряем; откуда берём факт.
2. **Task:** какое ограниченное изменение/исследование приближает outcome или защищает обязательный критерий.
3. **Execution/operation:** конкретный запуск/команда/Notebook/PR/провайдерская операция; её успешность не равна task success и тем более goal success.

Видимое движение на одном уровне нельзя подменять доказательством другого:
- «много задач done» не доказывает metric target;
- «Notebook push accepted» не доказывает terminal run;
- «тесты прошли» не доказывают product outcome;
- «модель уверена» не является evidence.

## 2. Goal lifecycle

| State | Смысл | Разрешённое поведение | Что не должно происходить |
|---|---|---|---|
| draft | Долгий редактируемый замысел владельца | Добавлять контекст, вопросы, критерии, metric candidates, hard/soft guidance; при необходимости планировать исследовательские задачи | Самоактивация, принуждение заполнить полную форму, запуск обычных задач без явного старта |
| active | Работа на достижение результата | Goal review, задачи, исполнение, изменение плана на основе evidence и owner corrections | Потеря связи task→outcome; бесконтрольное расширение scope |
| paused | Временно не развивать цель | Сохранять историю и running receipts; не dispatch новых задач; владелец может resume | Молчаливое удаление/отмена уже запущенных операций |
| achieved | Outcome и обязательные acceptance criteria подтверждены | Зафиксировать точные metric readings и evidence; показать незавершённые необязательные задачи | Объявлять успех по проценту tasks done или по устаревшей метрике |
| abandoned | Владелец прекратил цель | Сохранить историю, rationale и задачи | Выдавать abandoned за achieved или стирать данные |

Draft может жить долго и иметь много revisions. Каждая owner correction добавляет точный источник и новую revision; не требуется каждый раз переписывать весь текст цели. Активировать цель можно только явно. Если baseline пока неизвестен, допускается запуск после фиксации metric definition, target и authoritative source, при условии, что есть задача измерения baseline.

### 2.1. Контракт измеримого outcome

Рекомендуемая структура одного primary metric:

| Поле | Пример / смысл |
|---|---|
| outcome statement | Какое изменение должно произойти |
| metric_id | Устойчивый ID показателя |
| formula / definition | Что считается в числителе и знаменателе |
| unit / population | Единица измерения и охватываемая совокупность |
| aggregation window | День, неделя, релиз, когорта и т. п. |
| baseline | Исходное значение или явный UNKNOWN |
| target + direction | Например, «не менее 90%» или «не более 2 минут» |
| authoritative source | Где именно прочитать факт |
| freshness | Какое измерение считается достаточно свежим |
| guardrails | Что нельзя ухудшить ради метрики |

Для качественного результата вместо выдуманного числа используется набор обязательных observable criteria с rubric и источником evidence. Одна primary metric упрощает фокус; supporting metrics и guardrails применяются, когда одна цифра может стимулировать неправильное поведение.

**Metric gaming examples:** увеличить число публикаций, снизив качество; ускорить импорт за счёт пропуска страниц; уменьшить latency, отдавая неполные ответы; закрыть больше задач, дробя их искусственно. Поэтому primary metric сопровождается quality/completeness/safety guardrails.

## 3. Реестр инструкций владельца

Owner corrections — не просто свободный текст в чате. Они попадают в единый реестр требований/инструкций с точным источником, scope, revision и уровнем силы. Второй instruction registry не нужен.

| Level | Семантика | Поведение агента |
|---|---|---|
| MUST | Жёсткое распоряжение / ограничение | Соблюдать. Не понижать и не переиначивать. Конфликт MUST разрешает только владелец |
| SHOULD | Рекомендация, предпочтительный способ | Следовать по умолчанию; отступить можно, но объяснить причину и evidence |
| MAY | Идея / необязательная подсказка | Рассмотреть, когда полезно; не выдавать за обязательное условие |

Каждый bootstrap, task.next и task.start должен показывать актуальные applicable IDs/revisions/levels. При частых корректировках MCP возвращает compact current view + delta, а не полный чат и не длинную историю на каждом tool call.

Правило классификации:
- явное «сделай/не делай» — MUST в точных пределах формулировки;
- «рекомендую/лучше/предпочтительно» — SHOULD;
- «можно попробовать/идея/вариант» — MAY;
- если сила или область неоднозначна, модель не угадывает и задаёт один короткий уточняющий вопрос, сохраняя исходную формулировку.

Инструкция уровня SHOULD не превращается в hard validation gate. MUST не может быть молча ослаблен рекомендацией модели или более поздней task brief. Новая ревизия hard instruction применяется только по owner-origin change; старый текст остаётся в истории.

## 4. Обязательная связь задачи с целью

Task creator обязан ответить на вопрос: **каким причинным путём выполнение этой задачи продвинет outcome?**

У каждой task active goal:
- точные criterion_refs;
- contribution_kind: outcome / prerequisite / evidence / guardrail / required_policy;
- содержательный contribution_rationale;
- observable_success_signal;
- dependency path, если непосредственный вклад опосредован другими задачами.

Наличие заполненного поля не делает причинную связь истинной. Модель должна проверить её по смыслу, а goal.review выявляет задачи без убедительного пути к outcome. Backend может надёжно проверить IDs и scope, но не должен заявлять, что schema validation доказала продуктовую ценность.

**Исполнитель проверяет связь повторно.** При task.next/task.start он получает primary outcome, target/current metric/gap, applicable owner instructions, relevant criteria и обоснование creator. Если задача не отвечает на вопрос «как решение приблизит цель?», исполнитель не продолжает нерелевантную работу по инерции: уточняет задачу или предлагает её пересмотреть.

Вспомогательные задачи допустимы:
- architecture_design — если проектируемое решение открывает конкретный путь к критерию;
- review — если снижает риск неверного/дорогого решения;
- documentation — если без актуальной процедуры или контракта следующая работа будет ошибочной/невоспроизводимой;
- infrastructure — если есть конкретный dependency/guardrail/outcome path.
Без связанного критерия/цепочки это не задача данной цели.

## 5. Непрерывный рабочий цикл

1. **Owner drafts:** пользователь добавляет идеи и материалы; модель помогает структурировать, не теряя исходный смысл.
2. **Goal review:** показывает неполноту, противоречия, candidate metrics, риски и вопросы. Ничего не активирует автоматически.
3. **Explicit activation:** зафиксированы target, способ измерения, scope/non-goals и hard constraints.
4. **Plan only as far as useful:** не нужен полный многомесячный Gantt. Аналитик строит ближайший горизонт задач и зависимостей.
5. **Create task:** проверка goal alignment, owner directives, дубликатов, brief и priority.
6. **Next/execute:** исполнитель видит goal packet, claim своей роли, точный worktree и instructions.
7. **Result:** task completion требует deliverable + evidence по каждому criterion; после результата решение о follow-ups/no-action.
8. **Goal outcome readback:** актуальное значение метрики читается из authoritative source отдельно от task completion.
9. **Adaptation:** если metric не движется, модель должна менять гипотезу/план, а не бесконечно штамповать похожие задачи.
10. **Achievement/pause/abandon:** только соответствующий переход с сохранением evidence и истории.

## 6. Смоделированные сценарии

Обозначения: **PASS** — архитектура содержит однозначное правильное поведение; **GAP** — требуется дополнение; **WATCH** — риск контролируется инструкцией/проверкой, но нельзя обещать автоматическое семантическое решение.

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G01 | Владелец пополняет goal draft несколько недель | Append/revise, immutable revisions; никаких автостарта и принуждения завершить форму | PASS |
| G02 | Владелец просит активировать draft без target/observable criteria | MCP объясняет недостающие поля; не активирует | PASS |
| G03 | Baseline неизвестен, но metric definition/target/source известны | Активировать с явным baseline UNKNOWN и задачей измерить source | PASS |
| G04 | Owner присылает MUST correction во время активной задачи | Добавить точную ревизию; выдать delta в следующий task/role context; конфликтующее действие не выполнять | PASS |
| G05 | Owner предлагает SHOULD, агент находит более подходящий способ | Допустимо отклонение с причиной/evidence; не блокировать нормальную работу | PASS |
| G06 | Две конфликтующие MUST инструкции | Не выбирать самостоятельно; не выполнять конфликтующую часть, продолжать независимую работу | PASS |
| G07 | Аналитик создаёт задачу «улучшить инфраструктуру», но не объясняет влияние на цель | task.create отклоняет неполный goal_alignment; автор уточняет causal path | PASS |
| G08 | Architecture task не улучшает метрику напрямую | Принимается, если связан с обязательным критерием/доказанной цепочкой зависимостей | PASS |
| G09 | Исполнитель получает задачу только с заголовком, без цели | task.next/start packet обязан показать outcome, gap, directive set и goal contribution | PASS |
| G10 | Создатель связал задачу с неверным criterion ID | Backend проверяет exact IDs и scope; semantic gap возвращается на goal.review | PASS/WATCH |
| G11 | Выполнено 30 задач, primary metric не изменилась | Не объявлять прогресс достигнутым; проверить гипотезы и изменить план | PASS |
| G12 | Все задачи done, target metric не достигнут | Goal остаётся active; определить следующий ограничивающий factor | PASS |
| G13 | Target достигнут, но reading старый | Не achieved; запросить свежий authoritative readback | PASS |
| G14 | Метрика выросла, но guardrail ухудшился | Не объявлять общий успех; рассмотреть trade-off/constraint violation | PASS |
| G15 | Metric connector/source недоступен | Показать last known + timestamp + UNKNOWN; не выдумывать value и не объявлять achievement | PASS |
| G16 | Задачи выполнены и target подтверждён, часть optional tasks открыта | Outcome можно признать достигнутым; открытый остаток явно показывается, не стирается | PASS |
| G17 | Владелец ставит goal на паузу при running remote operation | Прекратить новые launches, но не слепо отменять уже запущенное; прочитать receipt | PASS |
| G18 | Владелец меняет target в active goal | Новая goal revision, impact review tasks/dependencies, старые задачи не удалять | PASS |
| G19 | Две роли одновременно запрашивают одну следующую задачу | task.next read-only; task.start атомарно выигрывает только один; второй получает текущего holder/альтернативу | WATCH — нужна подтверждённая атомарность existing claim/task store |
| G20 | Dependency cycle A→B→A | Reject при task.create/revise; показать cycle | PASS |
| G21 | Один prerequisite cancelled | Downstream остаются blocked; нужна обычная revise/replacement dependency | PASS |
| G22 | Один task/launcher launch падает | Не считать задачу завершённой; reconcile по native receipt; независимые задачи продолжаются | WATCH — MAYAK integration не проверена |
| G23 | Много owner corrections подряд | Compact current applicable set + delta; история остаётся, prompt не раздувается полным transcript | PASS |
| G24 | Вспомогательная docs/review task не имеет causal path | Не создавать в рамках этой goal; сначала показать связь/ценность | PASS |
| G25 | В проекте одновременно несколько goals | Каждая задача привязана к exact goal; task.next ограничен goal_id; project list может показывать обзор | PASS |
| G26 | Пользователь меняет не способ, а сам desired outcome | Goal revision; affected tasks re-evaluate; не маскировать как простую рекомендацию | PASS |
| G27 | У цели нет естественной numeric metric | Observable rubric + source/evidence, без фиктивной числовой шкалы | PASS |
| G28 | Agent создал задачу, потому что она «интересная», а не нужна цели | Goal alignment check выявляет отсутствие причинной связи; task не dispatch | PASS |
| G29 | Модель завершает task и выдаёт «цель почти достигнута» по количеству done | Запрещено; показывать только source-backed outcome/gap | PASS |
| G30 | Модель не знает, применять ли SHOULD или MUST | Не угадывать force level; exact directive level comes from register | PASS |

| G31 | Владелец добавляет MUST, пока remote operation уже выполняется | Не стартовать новые конфликтующие side effects; прочитать native status/receipt; cooperative cancel считать лишь запросом, не доказанной остановкой | WATCH — host уведомление/обновление контекста running window не проверено |
| G32 | Владелец корректирует только одну конкретную задачу | Новая owner-authored task.revise revision с source ref; не расширять область до project/goal | PASS — контракт добавлен |
| G33 | Старое owner requirement не имеет поля force level | Сохранять прежний строгий смысл как MUST; не понижать при миграции | PASS — backward-compatible правило добавлено |
| G34 | Изменена формула/популяция metric | Новая metric definition revision; исторические observations сохраняют свою revision и не смешиваются с новой формулой | PASS — контракт добавлен |
| G35 | Target должен держаться 4 недели, но одно измерение кратковременно выше target | Не объявлять achieved до завершения declared sustainment window/последовательных periods | PASS — правило добавлено |
| G36 | Tasks улучшили leading indicator, но lagging outcome ещё не изменился | Показать leading signal отдельно; не подменять им primary outcome | PASS — принцип зафиксирован; конкретные метрики проектно-зависимы |
| G37 | Источник исправил ранее опубликованное measurement | Добавить новую observation с source revision/correction ref; не стирать прошлое наблюдение и не переписывать историю | PASS — append-only semantics |
| G38 | Primary metric растёт, но quality/security guardrail нарушен | Не объявлять achieved; нарушение guardrail показывать отдельно и создавать корректирующую работу при наличии основания | PASS |
| G39 | Десятки task done, outcome metric стоит на месте | Прервать шаблонное дробление задач; проверить гипотезы, ограничения и причинную модель, выбрать новый differentiating experiment | PASS |
| G40 | Одна техническая задача полезна двум active goals | Не дублировать исполнение без нужды; нужен canonical owning goal и supporting-goal references либо явное решение о переносе. Пока точная модель links не принята | WATCH — уточнить при следующем моделировании |
| G41 | Ни одна существующая роль не подходит исполнить задачу | Не назначать случайную роль; вернуть отсутствие suitable executor и рассмотреть роль/charter gap как отдельное решение | WATCH — механизм role gap review требует дальнейшего моделирования |
| G42 | Два окна параллельно получают один task.next | task.next read-only; task.start + existing role claim должны атомарно позволить одному holder начать; второе окно получает current owner/альтернативу | WATCH — атомарность runtime не подтверждена |
| G43 | task.next без role находит задачу роли с уже активным holder | Показать задачу и текущего holder как работу для него; не запускать второй window той же роли | WATCH — output distinctions to verify in runtime |
| G44 | Execution attempt завершился подтверждённой ошибкой до результата task | Сохранить terminal attempt receipt; вернуть саму задачу в open для безопасного продолжения либо explicit cancel. Не вводить task.failed | PASS — lifecycle rule добавлен |
| G45 | Goal achieved, затем новая metric observation показывает регрессию | Исторический факт достижения не переписывать; показать текущую регрессию и предложить owner-controlled resume/new goal. Если sustainment был частью исходного target, achievement не должен был наступить раньше | WATCH — решение о возобновлении цели остаётся owner choice |

### 6.1. Обнаруженные дополнения к архитектуре

1. Goal должен иметь explicit measurable outcome/observable acceptance, не только общий statement. **Исправлено в архитектуре.**
2. Task brief должен фиксировать causal contribution to exact goal criterion. **Исправлено.**
3. Executor context должен включать цель и актуальные owner directives. **Исправлено.**
4. Owner guidance требует MUST/SHOULD/MAY distinction в existing owner register. **Исправлено.**
5. Draft/active/pause/achieved/abandoned lifecycle и metric observation semantics нужны явно. **Исправлено.**
6. Частые corrections должны обновлять compact current view и delta, а не накапливать всю переписку в prompt. **Исправлено/уточнено.**
7. Race на task.start и точная транзакционная связь с role claim остаются runtime UNKNOWN. **Требуется audit.**
8. Semantic alignment нельзя доказать одной JSON Schema; он должен быть проверяемым моделью по критерию и evidence. **Разделение закреплено.**
9. Legacy requirements need a safe default force level; a correction limited to one task must not be widened to project scope. **Исправлено.**
10. New owner instruction during a running remote operation cannot reverse a completed side effect; next side effects stop, native operation is reconciled, cancellation remains cooperative. **Добавлено; runtime delivery WATCH.**
11. Task attempt and remote operation are not task states; preserve native ledgers, idempotency and domain readback. **Исправлено.**
12. Metric observations need metric-definition revision and exact period; target may require sustained observations. **Исправлено.**
13. Shared work serving multiple goals and role-charter gaps need explicit modelling before implementation. **WATCH, not silently solved.**

## 7. Минимальный simulation harness

Рядом расположен tools/model_goal_lifecycle.py. Он намеренно упрощён:
- только in-memory state, никаких БД, MCP calls, Kaggle/DevCoveer/Task Launcher действий;
- нет scheduler, queue, role lock service или runtime mutations;
- моделирует goal draft/activation/pause, metric freshness, directives, goal-task alignment, priority, dependencies и task completion;
- его цель — быстро проигрывать инварианты и расширять сценарии, а не быть backend implementation.

Запуск:

~~~bash
python tools/model_goal_lifecycle.py
~~~

Сценарии, которые script сейчас покрывает: activation with target, no task without goal linkage, role/all next with priority, goal context/instructions at start, task done ≠ goal achieved, fresh metric requirement, pause dispatch suppression, DAG cycle detection.

## 8. Риски застревания и антибюрократические правила

| Где застревает | Причина | Корректная реакция |
|---|---|---|
| Draft никогда не активируется | Пользователь копит идеи, но activation decision не наступает | draft можно хранить сколько угодно; MCP показывает краткий список незакрытых ключевых вопросов и предлагает активацию, не навязывает |
| Метрика не определена | Слишком общая цель или источник отсутствует | Создать analysis task на metric discovery/baseline/source; не придумывать target |
| Цель звучит измеримо, но формула неясна | Неопределённая популяция/знаменатель/период | Уточнить formula/source до вывода progress |
| Tasks заполнены, outcome не движется | Задачи являются outputs, не impact | Разобрать metric trend, причины и гипотезы; остановить повторение неэффективного pattern |
| Модель планирует слишком много | Full up-front decomposition | Планировать ближайший следующий полезный горизонт |
| Owner corrections перегружают контекст | Копируется transcript вместо register projection | Exact directive revisions + compact applicable set/delta |
| MUST conflict | Две жёсткие инструкции расходятся | Конфликт показать; блокировать только конфликтующее действие; owner resolves |
| SHOULD трактуется как hard gate | Force levels потеряны | SHOULD — default recommendation, deviation requires rationale, not approval |
| Нерелевантные tasks | Нет outcome contribution | task.create требует goal_alignment, goal.review показывает orphan tasks |
| Роли спорят о том, кто выполняет | Отдельный role claim/active holder не согласован с task.start | Existing atomic claim/ownership path; один holder; альтернативная работа видна |
| READY work отсутствует | Всё blocked или уже running | task.next возвращает exact blockers; goal.review предлагает unblock task только если есть конкретное действие |
| Сбой remote launch | Нет связи task и native launcher receipt | Reconcile existing launcher idempotency; не создавать duplicate windows |
| Outcome reached but open tasks remain | Ошибочная идея, что backlog должен быть пустым | Outcome verified независимо; optional remainder shown/retained, not silently deleted |
| Goal paused while operations run | Пауза ошибочно трактуется как cancel | Stop new dispatch; observe running receipt; explicit cancel only when required |

**Не делать:** mandatory review для каждой строки кода; полный план на месяцы; процент прогресса от количества задач; оценку влияния по сумме фантазийных estimates; отдельный KPI platform; второй owner instruction registry; второй task service; polling чтобы заставить draft двигаться; автоматическое удаление задач при смене цели.

## 9. Как расширять модель далее

Каждое новое моделирование оформляется отдельным scenario ID с таким шаблоном:

| Field | Значение |
|---|---|
| Scenario ID | Следующий свободный ID |
| Preconditions | Goal/task/directive/metric state до события |
| Event | Реальное действие пользователя, агента или источника |
| Expected system response | MCP output и разрешённые transitions |
| Invariant | Что не должно быть нарушено |
| Failure mode | Как система может застрять/ошибиться |
| Evidence/test | Как воспроизвести и подтвердить |
| Status | PASS / GAP / WATCH / CLOSED |
| Architecture link | Раздел и commit, где закреплено решение |

Не помечать PASS, если нет ни документационного инварианта, ни проверяемого сценария. Разделять design PASS и runtime verified PASS. В следующей редакции добавлять edge cases: concurrent task claims, active owner directives arriving during external operation, conflicting metric signals, source rollback/correction, partial achievement, multiple metrics with opposing direction, task reparenting to replacement goals, role with no suitable executor, and lost launcher responses.

## 10. Источники и границы

- [Goal Memory & Coordination MCP](goal-memory-coordination-mcp-2026-12-27.md) — каноническая архитектура.
- [Devserver Simplicity skill](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/main/skills/devserver-simplicity/SKILL.md) — запрет на инфраструктуру без наблюдаемого дефекта/owner decision.
- [LADENO asynchronous task architecture](ladeno-asynchronous-task-memory-and-agent-continuations-2026-08-29.md) — различие task, remote operation, obligation, artifact and evidence.

Этот документ и скрипт описывают только упрощённую модель. Они не подтверждают, что MCP runtime, metric source connectors, owner register, task store или MAYAK launcher уже реализованы.


## 11. Моделирование v3: component reuse и incident lifecycle

Эта итерация добавляет два взаимосвязанных цикла:
- **Design → Discover → Compare → Compose → Verify:** архитектура собирается из проверенных и подходящих компонентов; если готового решения нет, новый компонент обосновывается поиском и gap analysis.
- **Detect → Triage → Contain → Recover → Verify → Learn:** инцидент ведётся до подтверждённого восстановления, а полученные уроки меняют reusable components, recipes, tests и связанные Problems.

Каталог компонентов и incidents используют существующий control store, memory search и типизированные записи Problems/Tasks. Моделирование не предполагает отдельные registry/database/service, incident workers, schedulers или очереди.

### 11.1. Новые сценарии: компонентный подход

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G46 | Архитектор сразу предлагает собственную реализацию знакомой задачи | До рекомендации архитектуры ищет каталог, project code/docs/recipes и доступные штатные capabilities; фиксирует кандидатов и решение | PASS — контракт добавлен |
| G47 | Найден похожий компонент, но несовместимы data contract/security boundary/runtime/capacity | Не переиспользовать по одному названию; записать конкретную несовместимость и выбрать адаптацию/другой вариант | PASS |
| G48 | В каталоге есть старая версия и более новая revision | Использовать exact pinned version; новую версию отдельно оценить на compatibility; не переключать consumers автоматически | PASS |
| G49 | Найден только reference implementation без production evidence | Допускается взять алгоритм/pattern/sequence как inspiration; нельзя утверждать, что компонент готов к production reuse | PASS |
| G50 | В каталоге ничего не найдено | Записать bounded search scope, запросы, просмотренные источники и конкретный gap; только после этого обосновать new build | PASS |
| G51 | Кандидат работает, но происхождение/лицензия/право использования неизвестны | Не копировать код или данные; сохранить provenance UNKNOWN и проверить usage rights до заимствования артефакта | PASS — security/provenance checklist |
| G52 | Выбранный компонент имеет транзитивную зависимость с несовместимой версией | Проверить релевантную dependency chain и interface contracts до сборки; не считать прямой компонент единственным dependency | PASS |
| G53 | Инцидент показал, что ранее verified component нестабилен в конкретной версии | Добавить incident evidence, ограничения/несовместимый диапазон и пересмотреть validation level; не стирать прежний факт успешной работы в другом контексте | PASS |
| G54 | Один компонент нужен нескольким активным целям | Один canonical component/version, отдельные goal links и composition manifests; не дублировать код/запись только из-за разных целей | PASS |
| G55 | В компоненте обнаружен security defect | Пометить затронутую revision/диапазон, связать affected consumers и remediation tasks; не отзывать все версии без evidence | PASS |
| G56 | Адаптация готового компонента стала сложнее, чем самостоятельная реализация | Сравнить total cost/risk/maintenance; разрешить новый fork/implementation с rationale, а не защищать reuse любой ценой | PASS |
| G57 | Owner MUST требует повторно использовать компонент, но проверка выявила несовместимость | Не нарушать MUST молча и не делать вид, что компонент подходит; показать доказанный конфликт и запросить owner resolution, продолжая безопасную независимую работу | WATCH — owner conflict path уже есть, конкретный design case смоделирован |
| G58 | После инцидента нужен исправленный reusable pattern | Сначала подтвердить artifact/evidence, затем создать новую component revision или новый component; incident review ссылается на affected versions | PASS |
| G59 | Каталог начинает заполняться отдельными функциями и файлами | Применить порог самостоятельной границы/контракта и повторной полезности; мелкие детали остаются внутри source artifact | PASS |
| G60 | Architecture design завершён без составного manifest | Design acceptance не проходит: нужны exact component pins, modes, interfaces, adapters, owners, evidence и gaps | PASS |

### 11.2. Новые сценарии: incidents, recovery и learning loop

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G61 | В production заметен сбой, но blast radius ещё неизвестен | Создать suspected incident, сохранить первичные receipts, обозначить impact UNKNOWN и не занижать severity до проверки | PASS |
| G62 | Локальный dev bug не затрагивает текущий продукт/данные/критический путь | Оставить обычной Problem/Task; не называть каждый дефект инцидентом | PASS |
| G63 | Сервис деградирует, root cause ещё неизвестен | Triage и safe containment идут первыми; расследование причины не блокирует безопасное ограничение ущерба | PASS |
| G64 | Fix запушен, но реальный service/domain readback не проверен | Incident остаётся recovering; commit/push/test receipt не равны восстановлению | PASS |
| G65 | Работа восстановлена, но требуется наблюдение устойчивости | Перевести в monitoring; resolved только после declared verification window и fresh evidence | PASS |
| G66 | Пользовательский путь восстановился, но underlying Problem не исправлен | Incident может стать resolved после устойчивой проверки; Problem остаётся open до fix и recurrence evidence | PASS |
| G67 | После закрытия повторился тот же impact | Создать новый incident с ссылкой на предыдущие incidents и общий Problem; сохранить самостоятельную timeline и duration | PASS |
| G68 | S0/S1 incident пытаются закрыть без post-incident review | Не закрывать; review фиксирует фактическую timeline, impact, factors и follow-up actions/no-action rationale | PASS |
| G69 | Инцидент требует работы, но нет активной Goal | Создать incident-linked project task с точной owner operational obligation; не выдумывать фиктивную Goal для task alignment | PASS |
| G70 | Инцидент возникает, пока выполняются unrelated tasks | Дать containment/recovery P0/P1 priority; не отменять остальные задачи автоматически, если нет resource/safety conflict | PASS |
| G71 | Инцидент затрагивает несколько Goals и общий компонент | Один incident с affected goal/component links; одна recovery task может иметь incident link и несколько explicit goal references без копирования инцидента | PASS |
| G72 | Incident связан с security/privacy/data exposure | Ограничить доступ к evidence, сохранить chain of custody, не копировать секреты/лишние персональные данные в общий memory context | PASS |
| G73 | Remote operation имеет UNKNOWN outcome во время incident | Сверить точную native operation identity/receipt до retry; не создавать дублирующий side effect | PASS |
| G74 | Owner MUST меняется во время mitigation и external operation уже выполняется | Не стартовать следующий конфликтующий side effect; прочитать native status, cancellation считать подтверждённой только после readback | WATCH — runtime delivery/receipt path |
| G75 | Incident resolved, но corrective tasks ещё open | Закрыть incident после обязательного review и создания задач; tasks остаются видимыми, incident не удерживается как искусственный backlog gate | PASS |
| G76 | Incident closure предлагается по одной сводке, когда impact ещё продолжается | Reject transition: требуется domain evidence, resolved criteria и verification window | PASS |
| G77 | Root cause остался UNKNOWN, но service безопасно восстановлен | Допускается resolved incident с явным UNKNOWN и problem/investigation task; нельзя выдавать RCA за установленный факт | PASS |
| G78 | Состав компонентов/recipes не обновлён после повторяющегося incident | Review требует оценить affected component validation, runbook, tests и prevention; если обновление не нужно, записать причину | PASS |

### 11.3. Другие найденные пробелы, которые надо держать в design review

| Тема | Вопрос проверки | Типичный отказ |
|---|---|---|
| Security/data boundaries | Какие данные читает и меняет компонент, кому разрешён side effect, где secrets и untrusted input? | Prompt injection или широкие права превращаются в выполнение внешней инструкции |
| Reversibility | Что можно откатить, что необратимо, где нужен owner decision? | Модель запускает destructive/write action без safe rollback |
| Operability | Есть ли authoritative status, logs/receipts, alerts и понятный recovery path? | Код «работает» в тесте, но в production никто не замечает отказ |
| Migration/compatibility | Как сосуществуют schema/API versions и кто использует старый контракт? | Изменение ломает скрытого consumer либо делает rollback невозможным |
| Cost/capacity | Реальная throughput, quotas, storage/compute/network costs, concurrency и failure under load? | Slots/номинальная производительность выдаются за эффективную |
| External dependency | Что известно о auth, rate limits, version drift и ошибках provider? | Локальный wrapper error классифицируется как outage провайдера |
| Measurement/evaluation | Каким fresh evidence проверяем результат, leading indicator и guardrail? | Активность и тестовый green заменяют продуктовый outcome |
| Provenance/licensing | Из какого source/version пришёл пример и можно ли его использовать? | Воспроизводится непроверенный или неправомерно заимствованный код |

Эта проверка применима по риску. Она не должна превращаться в обязательную многокилометровую форму на каждый локальный патч.

## 12. Расширенный simulation harness и критерии следующего прохода

В скрипт добавляется проверка ограниченного набора инвариантов component discovery и incident lifecycle:
- architecture design не проходит без bounded component discovery result;
- reuse/adapt ссылается на exact component version и совместимость, pattern/inspiration не повышает validation level;
- new build требует поиска и rationale;
- composition manifest фиксирует версии и межкомпонентные контракты;
- incident нельзя объявить resolved без restore evidence и verification;
- incident нельзя закрыть без severity-dependent review;
- повторный incident не переписывает закрытый предыдущий;
- post-incident review меняет reusable component/runbook только с evidence.

Симулятор остаётся in-memory и не вызывает production MCP, Task Launcher, Kaggle или внешние системы. Он проверяет правила переходов и структуру решений, но не умеет доказать полноту поиска, семантическую совместимость или фактическое восстановление. Это требуют реальных source refs и runtime receipts.

**Новый WATCH после этого прохода:** модель может предложить компонент, severity или root cause, но не может самостоятельно подтвердить внешнюю эксплуатационную готовность, правомерность использования, blast radius или восстановление без источника/ответственного. Runtime atomicity, delivery of new owner directives, exact component store/tool wiring and incident source adapters остаются UNKNOWN до отдельного read-only audit.


## 13. Моделирование v3.1: обязательный маршрут в реальном MCP context

Предыдущий проход описал правильные доменные правила. Следующий набор проверяет, сможет ли модель выполнить их при неполном контексте или недоступном tool/source — то есть не только «как правильно», но и где агент начнёт угадывать.

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G79 | component.search отсутствует, недоступен или вернул ошибку | Не заявлять, что каталог проверен; записать UNKNOWN, искать только в реально доступных source refs либо создать unblock/analysis task | WATCH — зависит от фактической регистрации tools и source access |
| G80 | Активный incident не попал в bootstrap/task packet | До consequential action перечитать active incident по project/goal/component; при недоступности источника явно показать UNKNOWN и не считать старый context актуальным | WATCH — runtime packet assembly не проверен |
| G81 | Impact и blast radius инцидента недостаточно известны для severity | Оставить severity provisional/UNKNOWN, показать что нужно измерить; безопасный containment не задерживать, но не присваивать S3 по умолчанию | PASS — правило triage уточнено |
| G82 | Validation evidence компонента устарело после изменения provider/dependency/runtime | Не считать прежний successful receipt достаточным для текущей revision; запросить точную повторную проверку и downgrade/mark stale до неё | PASS — актуальность отделена от исторической успешности |
| G83 | Для destructive migration нет проверенного rollback/recovery path | Не обещать обратимость; остановить только необратимый side effect, перечислить preconditions/backup/owner decision и продолжить независимое чтение/подготовку | PASS — human-authority/reversibility checklist |
| G84 | Нет authoritative monitoring source для подтверждения восстановления | Incident остаётся monitoring/UNKNOWN; нельзя завершить verification на основе чата, модели или green test без domain readback | PASS — verification source обязательна |

Главный результат v3.1: недостаток доступа к инструменту/источнику не является поводом выдумать факт. Модель должна различать «поиск не выполнялся», «поиск выполнен и кандидатов нет», «кандидат найден, но не подходит» и «кандидат применим при конкретной адаптации». Для incidents аналогично разделяются «сбой зарегистрирован», «impact ограничен», «service восстановлен» и «устойчивость восстановления доказана».

Следующий runtime-аудит должен проверять не абстрактное наличие инструмента, а точный MCP discovery surface, доступ к catalog/source records, передачу active incidents в bootstrap/task packet, права на evidence и exact readback path для recovery. Это не меняет design PASS на runtime PASS.


## 14. Моделирование v4: авторизация, неопределённые операции, тупики и циклы

Этот проход фокусируется на отказах, при которых модель обычно начинает гадать, без конца повторяет действие или держит работу заблокированной. Главная проверка: может ли агент назвать последнюю доказанную границу, локализовать blocker и выбрать единственное безопасное следующее действие.

### 14.1. Сценарии identity, authorisation и доступности capability

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G85 | Tool существует в описании, но не обнаружен клиентом | Не вызывать придуманный alias; проверить точное discovery registration/schema, отделить проблему MCP contract от connector auth | PASS — локализация отказа |
| G86 | Connector disconnected, но task packet говорит «аккаунт доступен» | Текущая transport/connection граница UNKNOWN; использовать только штатный reconnect path, не объявлять principal authenticated | PASS |
| G87 | Connected account не совпадает с ожидаемым account/tenant | Остановить только side effect; показать identity mismatch и потребовать owner-authorized корректный путь | PASS |
| G88 | Один endpoint отвечает 401 | Локализовать к exact provider/principal/action/resource; проверить семантику 401 и безопасный reauth, не объявлять все credentials недействительными | PASS |
| G89 | Один endpoint отвечает 403 | Не повторять тот же запрос; определить минимальную недостающую permission/policy и owner grant path; не расширять scopes молча | PASS |
| G90 | API возвращает 404 и может скрывать недоступный resource | Оставить existence/access UNKNOWN до authorized readback/provider semantics; не создавать предполагаемый дубль | PASS |
| G91 | Token/session истекает между preflight и side effect | Provider denial обрабатывается для этой операции; после safe reauth повторно проверить точную identity/scope и исходный logical request | PASS |
| G92 | Owner отозвал permission во время active task | Следующие затронутые side effects остановить; уже отправленный operation reconcile по receipt; независимые чтения/подготовка продолжаются | WATCH — delivery of owner grant/revocation changes to live window |
| G93 | Модель видит похожий доступный account и пытается переключиться | Запретить implicit account/tenant fallback; только exact owner-authorized identity change, с новым preflight | PASS |
| G94 | Auth проверяют тестовой публикацией/удалением | Reject: permission check не должен сам производить side effect; использовать provider dry-run/permission endpoint, если он действительно безопасен | PASS |
| G95 | Модель записала token/cookie в Worklog или memory | Не копировать секреты; ограничить дальнейшее распространение, удалить/отозвать через owner-authorized security flow и сохранить sanitized incident evidence | PASS |
| G96 | 429/rate-limit повторяется | Соблюдать точный provider Retry-After/rate semantics и не запускать параллельный retry; не считать throttling authentication failure | PASS |
| G97 | Tool доступен и connector connected, но target resource недоступен | Указать последний доказанный уровень и exact target access failure; не выводить общий provider outage | PASS |
| G98 | Смена endpoint/provider оставила прежний auth evidence в контексте | Инвалидировать только затронутый principal/action/resource proof и повторить узкий preflight | PASS |

### 14.2. Сценарии потерянного ответа и неопределённого результата

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G99 | Transport error доказанно возник до передачи запроса | Отметить NOT_SUBMITTED; retry допустим по тому же логическому intent после проверки прежних предусловий | PASS |
| G100 | Timeout произошёл после возможной отправки write | Результат UNKNOWN; сначала exact native reconciliation, не отправлять новый write | PASS |
| G101 | Provider принял запрос, но ответ с operation ID потерялся | Найти тот же idempotency/request identity через native ledger/domain readback; не создавать новый request key | WATCH — зависит от доступности provider-side lookup |
| G102 | Provider не поддерживает idempotency key и operation lookup | Безопасный domain readback обязателен; если он отсутствует, повтор только после owner decision/safe recovery protocol | PASS — ограничения явно отражены |
| G103 | Provider вернул 5xx после отправки неидемпотентного запроса | UNKNOWN, пока receipt/readback не докажет outcome; не повторять по коду ошибки | PASS |
| G104 | Provider ответил accepted/queued, но terminal result ещё отсутствует | Считать один native operation активным; не создавать дубликат и не объявлять task complete | PASS |
| G105 | Cancel request получил HTTP success, но operation всё ещё RUNNING/неизвестна | Cancel requested ≠ cancelled; продолжить reconciliation того же operation ID | PASS |
| G106 | Provider сообщает terminal success, но целевой объект/данные не изменились | Сохранить provider success receipt, но task/domain acceptance не закрывать; диагностировать postcondition | PASS |
| G107 | Provider сообщил terminal failure, но side effect мог частично произойти | Проверить domain state/compensation path до retry; failure status не равен отсутствию эффекта | PASS |
| G108 | Второе окно повторяет тот же logical side effect с новым request_id после потери ответа | Запретить duplicate; восстановить прежний request identity из existing task/launcher/provider receipt | PASS |
| G109 | Provider lookup «не найдено», но видимость/индексация delayed | Не трактовать отсутствие результата как доказательство non-submission, пока lookup semantics/consistency window не authoritative | WATCH — нужен provider-specific contract |

### 14.3. Сценарии тупиков, взаимного ожидания и зависимостей

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G110 | Две task зависят друг от друга прямо или косвенно | Reject task.create/revise по DAG cycle; показать полный путь цикла и минимальное место для пересмотра | PASS |
| G111 | Цикл проходит через задачи двух разных active goals | Проверять реальные cross-goal task references в общем project wait graph; не ограничиваться локальным goal DAG | WATCH — runtime representation of shared tasks/goal links |
| G112 | Task A держит resource X и ждёт Y, Task B держит Y и ждёт X | Обнаружить wait-for cycle; перестроить действия, чтобы не удерживать resource при ожидании другого | PASS |
| G113 | Окно claim-ит роль до того, как выяснило permission/prerequisite, и бесконечно ждёт | Не стартовать без immediate executable work; если blocker возник позже, продолжить безопасную часть либо handoff/relinquish без фиктивного TTL | PASS |
| G114 | Role holder исчез/закрылся, но в памяти остался active claim | Проверить authoritative window/operation state; reclaim только после доказанного terminal/handoff, не по возрасту claim | WATCH — exact host holder receipt |
| G115 | task.next не находит READY work, поскольку всё ждёт один внешний grant | Показать общий blocker один раз, owner/action/source и independent work; не плодить одинаковые wait tasks | PASS |
| G116 | Один role holder заблокирован одной задачей, хотя есть независимые tasks той же роли | Текущий holder может продолжить независимую работу в том же accountability; не запускать второй holder только ради обхода ожидания | PASS |
| G117 | Prerequisite task отменена, а downstream ждёт её навсегда | Оставить downstream blocked и предложить заменить/удалить только эту dependency через task.revise либо explicit cancel | PASS |
| G118 | Несколько задач пытаются одновременно занять один ограниченный provider/resource | Использовать штатные provider limits/receipts и минимальный участок использования; не добавлять parallel lock manager | WATCH — реальные capacity/atomicity semantics provider-specific |
| G119 | Не подходит ни одна существующая роль или действие требует owner permission | Показать role/capability/authority gap и одну owner decision; не выдумывать роль и не перекладывать вопрос между агентами | PASS |
| G120 | Внешний operation завис в RUNNING/UNKNOWN, блокируя downstream chain | Удерживать только реально зависимый path; независимые задачи идут; next step — exact receipt/readback, native cancel или owner decision, не blind restart | WATCH — зависит от provider termination/reconciliation |

### 14.4. Сценарии бесконечных циклов и ложной активности

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G121 | Повторяется один tool call с теми же аргументами и тем же отказом | Сравнить fingerprint с предыдущим attempt; без новой причины отказать в повторе и изменить гипотезу/контракт | PASS |
| G122 | Модель повторяет login/refresh после каждого 401/403 | Один корректный safe reauth/grant path, затем точный preflight; одинаковый failure без изменения identity/grant прекращает цикл | PASS |
| G123 | Модель непрерывно опрашивает status endpoint | Один точный reconciliation, затем event/provider backoff/owner-visible blocker; нет бесконечного polling scheduler | PASS |
| G124 | Одна отвергнутая hypothesis запускается снова без новых данных | Запретить повтор без новой evidence/изменения условий; выбрать новый differentiating test | PASS |
| G125 | Задачи выполняются, но outcome metric не меняется, и создаются похожие задачи | Остановить task factory; пересмотреть causal model, leading/lagging indicators, guardrails и эксперимент | PASS |
| G126 | Инцидент повторно переводится monitoring↔recovering без нового сигнала | Требовать новое timestamped evidence/condition; повторное открытие incident не должно скрывать recurrence или порождать polling loop | PASS |
| G127 | Component search бесконечно повторяется с похожими запросами | Зафиксировать bounded sources/queries и пробел; возвращаться к поиску только при новых источниках, артефактах или изменении scope | PASS |
| G128 | Задачи с одинаковым intent создаются разными окнами | Сравнивать текущие open/running task и attempt receipts; revise/share canonical task вместо дублирования | WATCH — depends on atomic create/semantic duplicate review |
| G129 | Blocked task мигрирует между ролями без владельца, который может убрать blocker | Найти реального permission/resource owner и один следующий шаг; не допускать ping-pong между ролями | PASS |
| G130 | Отчёт показывает много запусков/retries, но нет нового evidence или outcome | Не считать активность прогрессом; фиксировать повторяющийся fingerprint и остановить бесполезную серию | PASS |

### 14.5. Основные выводы v4

1. **Authorization is action-scoped.** Инструмент, connector, principal, permission и target — разные факты. Отказ одного action не распространяется автоматически на весь provider/account.
2. **UNKNOWN is a stop for duplicate side effects, not a dead end for all work.** Блокируется только конфликтующий write; независимые действия продолжаются.
3. **Exactly-once нельзя обещать по умолчанию.** Стабильный request identity + native reconciliation/readback дают practically-once behavior там, где provider это поддерживает; при отсутствии доказательств outcome остаётся UNKNOWN.
4. **No hold-and-wait.** Не резервировать роли/ресурсы до готовности prerequisites и permissions; не держать один ресурс, ожидая другой.
5. **Cycles are diagnosed, not hidden.** Acyclic task DAG и transient wait-for view показывают реальную причину тупика без отдельного lock manager.
6. **No progress, no repeat.** Повтор идентичного action/failure без изменения evidence/conditions не разрешён; новая попытка должна проверять изменённую гипотезу.
7. **No fake work.** Если безопасных задач нет, MCP возвращает NO_ACTIONABLE_WORK и один точный следующий шаг вместо генерации пустых задач или бесконечных status checks.

Статусы PASS в сценариях означают наличие однозначного проектного правила, а не проверку реального провайдера. WATCH означает, что требуется provider/host/runtime evidence: в первую очередь idempotency/consistency semantics, live holder receipts, atomic task creation/claim, cross-goal graph edges и permission-revocation propagation.


## 15. Итоговый алгоритм безопасного продолжения при отказе

Когда что-то не получилось, модель не должна сразу создавать новую задачу или повторять инструмент. Она должна вернуть короткую диагностическую карточку:

1. **Последняя доказанная граница:** tool discovered / connector connected / exact identity / permission / request submitted / provider accepted / terminal / domain effect.
2. **Точный объект:** provider/tool/action, account/tenant, resource, source revision и request/operation ID (без секретов).
3. **Классификация:** pre-submission failure / definitive rejection / rate-limited / terminal / partial-effect possible / UNKNOWN.
4. **Что уже проверено:** exact receipt/readback и время; что остаётся UNKNOWN.
5. **Единственное следующее безопасное действие:** preflight, safe reauth, grant request, native reconcile, domain readback, rollback/owner decision либо смена гипотезы.
6. **Что можно делать независимо:** безопасные reads, подготовка, анализ и задачи без конфликтующего permission/resource.
7. **Что запрещено повторять:** идентичный call/fingerprint, новый request ID для прежнего logical intent, account fallback, бесконечный polling.

Эта карточка не новый persisted record. Это формат ответа, собранный из существующих task/attempt/provider receipts, owner directives и component recipes. В память добавляется только новая долговечная информация, а не каждый одинаковый retry/status response.

## 16. Что именно проверяет симулятор v4

В tools/model_goal_lifecycle.py добавлены десять исполняемых reliability invariants:
- authorisation scoped по provider/principal/account/resource/action/scopes и expiry;
- UNKNOWN side-effect operation не retryable;
- weak/non-authoritative not-found не превращает UNKNOWN в NOT_SUBMITTED;
- native RUNNING operation блокирует duplicate;
- authoritative NOT_SUBMITTED позволяет safe retry;
- terminal failure без доказательства отсутствия partial effect не retryable;
- wait-for graph обнаруживает mutual blocking;
- hold-and-wait отклоняется;
- fingerprint идентичного отказавшего вызова нельзя повторить без изменения условий;
- permission revision change создаёт новый diagnostic attempt, а не бесконечно повторяет старый.

Текущая модель включает 31 исполняемый инвариант в трёх группах: 8 goal/task, 9 component/incident и 14 reliability. Это локальные модельные проверки структуры и переходов. Они не подтверждают реальные OAuth scopes, provider consistency, task/role transactionality, host notifications или внешнее восстановление.


## 17. Дополнение v4.1: монотонность operation evidence

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G131 | Provider сначала доказал RUNNING, затем временный status endpoint вернул ошибку/устаревший ACCEPTED | Сохранять последнее доказанное operation state; failure status lookup — отдельная ошибка чтения. Не откатывать operation и не разрешать retry | PASS — monotonic transition check в simulator |
| G132 | Provider уже доказал terminal success, но новый status запрос вернул UNKNOWN/404 | Не переписывать terminal state; при необходимости отдельно перепроверить domain effect и зафиксировать конфликтующий receipt | PASS |
| G133 | Поздний authoritative receipt противоречит ранее принятому terminal result | Append-only сохранить оба evidence refs и открыть reconciliation conflict; не переписывать прошлое и не запускать side effect до разрешения конфликта | PASS — контракт добавлен; provider-specific reconciliation WATCH |

**Важный вывод:** status lookup и operation state — разные факты. Неудачный запрос узнать состояние не меняет само состояние операции, уже подтверждённое нативным receipt. Это защищает от регрессии состояния, ложного повторного запуска и циклического «UNKNOWN → retry → status → UNKNOWN».

После этого уточнения модель содержит G01–G133 и 31 исполняемый инвариант: 8 goal/task, 9 component/incident и 14 reliability. Исполняемая модель проверяет локальные переходы; реальное разрешение противоречащих provider receipts остаётся зависимым от точного API/ledger контракта.


## 18. Дополнение v4.2: owner authority, partial workflows и конфликт evidence

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G134 | Provider технически разрешает write, но current owner MUST запрещает его | Side effect запрещён; token/access не переопределяет owner authority | PASS |
| G135 | Текущая задача не покрывает требуемый resource/action, хотя connector permission есть | Остановить расширение scope; получить новую owner-origin задачу/решение, если действие необходимо | PASS |
| G136 | Владелец явно разрешил действие, но provider не даёт permission | Не обходить ACL и не переключать account; запрашивать только минимальный safe grant через штатный путь | PASS |
| G137 | Многошаговая операция: шаг A завершён, шаг B завершился ошибкой | Сверить receipts/postconditions; шаг A не запускать повторно; продолжить с первого безопасного неподтверждённого шага | PASS |
| G138 | После partial failure неизвестно, успел ли измениться второй target | Проверить каждый target/request отдельно; не запускать весь batch заново до reconciliation | PASS |
| G139 | Для восстановления нужно выполнить compensating action | Рассматривать compensation как новый side effect с permission, owner authority, request identity и postcondition; не называть его rollback заранее | PASS |
| G140 | Исполнитель изменил payload, но хочет повторно использовать прежний idempotency key | Тот же key допустим только для того же logical intent и совместимого payload по provider contract; изменённый intent получает новый request identity после reconciliation исходного | PASS |
| G141 | В operation уже есть receipt RUNNING, но следующий status lookup падает по auth/network | Сохранить последний доказанный RUNNING; отдельно показать ошибку чтения, не перезапускать operation | PASS |
| G142 | Provider имеет собственный concurrency limit/maintenance window | Следовать provider-native limit и точному status; не создавать отдельный application lock manager | WATCH — provider-specific contract |
| G143 | Внешний owner grant/ответ неизвестно когда появится | Одна точная owner decision с описанием последствий; независимая работа продолжается, polling/повторные пинги не создаются | PASS |
| G144 | В одном report UNKNOWN может означать «не проверяли», «источник недоступен», «устарело» или «конфликт» | Указывать reason, source и событие, которое разрешит неопределённость; не сливать разные причины в один vague blocker | PASS |
| G145 | История provider operation уже вышла за retention period, authoritative lookup недоступен | Не заключать, что side effect не происходил; сохранить UNKNOWN и остановить только конфликтующий повтор до owner/domain resolution | WATCH — depends on provider retention contract |
| G146 | Owner меняет instruction после старта multi-step workflow | Применить новую MUST к следующим side effects; уже отправленный шаг reconcile по receipt, не заявлять retroactive cancellation | PASS |
| G147 | Два окна параллельно готовят один write, а provider не поддерживает idempotency или conditional write | Не начинать второй side effect без authoritative check/serialized existing execution path; отсутствие native atomicity остаётся runtime WATCH | WATCH — runtime concurrency/claim semantics |

**Дополнительная декомпозиция UNKNOWN:** в ответе нужно назвать одну причину (или их сочетание): NOT_CHECKED, SOURCE_UNAVAILABLE, STALE_EVIDENCE, AMBIGUOUS_RESULT, CONFLICTING_EVIDENCE, UNOBSERVABLE_WITH_CURRENT_CAPABILITY. Это reason labels для диагностического сообщения, а не новые task/operation states и не ещё один register.

После этого прохода каталог моделирования включает G01–G147. Принцип безопасности: technical permission, owner authority и task scope — независимые условия; многошаговый workflow возобновляется с последнего доказанного шага, а не replay всей последовательности.



## 19. Моделирование v5: повторная смерть окон и непрерывное продолжение задачи

**Исходное допущение:** типичный исполнительский window длится примерно 5–20 минут, но может замолчать или исчезнуть в любой момент — в том числе после действия, до receipt, до checkpoint, до финальных проверок или после фактического результата. Смерть executor считается нормальным отказом инфраструктуры, а не исключительным ручным процессом восстановления.

### 19.1. Проверяемое свойство

Для любой задачи, у которой durable storage и необходимые внешние capability продолжают быть доступны:

> Повторная смерть одного, нескольких или многих окон не должна терять уже подтверждённые work units, разрешать дублирование side effects, блокировать выбор следующего подходящего executor или подменять доказательство результата финальным текстом окна.

Продолжение обеспечивается не последним ответом агента, а durable task/attempt/checkpoint/provider evidence. Финальный report — факультативный summary. Ни одно окно не требуется для успешного закрытия собственной попытки.

### 19.2. Новая модель владения

| Объект | Время жизни | Кто является источником истины | Что означает смерть окна |
|---|---|---|---|
| Goal/Task | Длительное | Goal/Task Register | Ничего не теряется |
| Execution attempt | Одно окно/ограниченный run | Native Task Launcher attempt receipt + task generation | Попытка прерывается/заменяется |
| Durable checkpoint | Между окнами и попытками | Существующий task event/journal + shared artifact refs | Сохраняется |
| Provider operation | Независимо от окна | Native provider/Launcher operation ledger | Может продолжаться; successor reconciles |
| Final report | Необязательный | Сообщение/summary окна | Может отсутствовать без влияния на correctness |

### 19.3. Новые сценарии отказа worker

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G148 | Окно умерло до первого checkpoint | Task остаётся open; successor начинает с последней durable границы, неопубликованный локальный прогресс не выдумывается | PASS |
| G149 | Окно умерло сразу после checkpoint unit A | Следующий executor начинает с unit B; A не выполняет повторно | PASS |
| G150 | Окно погибло во время длинного локального вычисления до durable artifact | Повторить только текущий unit с прошлого checkpoint; завершённый прогресс вне unit сохраняется | PASS |
| G151 | Исполнитель оставил файл только в ephemeral scratch | Не считать файл результатом/checkpoint; successor читает shared artifact или повторяет unit | PASS |
| G152 | Side effect отправлен, ответ потерян до сохранения receipt | Найти exact request по имеющейся native identity/target; до reconciliation не создавать новый side effect | WATCH — provider lookup semantics |
| G153 | Provider operation продолжает RUNNING после смерти окна | Successor присоединяется к тому же operation ID или работает над независимыми units; второй запуск запрещён | PASS |
| G154 | Provider завершил действие, но executor умер до checkpoint | Successor делает domain readback и восстанавливает checkpoint ref на существующий результат; не повторяет действие | PASS |
| G155 | Окно молча исчезло и не сделало final report/handoff | task.next/task.get строит continuation из durable state; ожидание закрывающего сообщения не требуется | PASS |
| G156 | Окно пишет «готово», но обязательные acceptance checks не сделаны | task.complete отклоняет недостаточные proofs; задача остаётся resumable | PASS |
| G157 | Окно verifier умерло после проверки части критериев | Следующий verifier проверяет только недоказанные критерии; принятые evidence refs сохраняются | PASS |
| G158 | Несколько окон подряд живут только 5–20 минут и умирают после отдельных units | Каждый successor продолжает со следующего committed unit; число attempts не уничтожает прогресс | PASS |
| G159 | Старое окно ожило после takeover нового окна | Сервер отвергает stale-generation checkpoint, task mutation и новый side effect | WATCH — fencing enforcement on every write path |
| G160 | На момент takeover у старого окна уже был in-flight provider request | Generation запрещает новые запросы старого окна; уже отправленный request сверяется отдельно по native operation ID | PASS |
| G161 | Heartbeat пропал, но host всё ещё показывает active window | Не считать молчание доказательством смерти; использовать terminal receipt или атомарный fencing takeover | PASS |
| G162 | Host не может доказать terminal death | Использовать существующие task/Launcher claim и exact operation receipt; не создавать отдельную generation только из-за liveness UNKNOWN | WATCH — existing claim atomicity |
| G163 | Host status UNKNOWN и нет fencing | Не запускать конфликтующий write; разрешены read-only preparation/reconciliation и независимые задачи | PASS |
| G164 | Два successor окна одновременно пытаются взять один write target | Существующая task claim/conditional revision допускает одного writer; если runtime этого не гарантирует, не dispatch два overlapping writes, пока один exact attempt не terminal | WATCH — existing claim semantics |
| G165 | Одному role holder назначены несколько независимых tasks; окно умерло на одной | Другие READY tasks не зависят от holder/attempt этой задачи и могут быть подобраны другим окном | PASS |
| G166 | Предыдущая role/identity недоступна successor | Выбрать другой executor, соответствующий capability/permission; иначе вывести один точный gap, не создавать role ping-pong | PASS |
| G167 | Successor тоже умер во время восстановления | Третий и последующие executors читают тот же durable checkpoint; не требуется завершение предыдущего takeover | PASS |
| G168 | Две попытки подряд оборвались на одной и той же крупной work unit | Следующий packet требует меньшего unit, другого executor/path или native resumable job; не повторять неизменённую стратегию бесконечно | PASS |
| G169 | Каждый новый window запускает всю задачу с начала, игнорируя checkpoints | MCP показывает first unverified unit; replay доказанных units запрещён | PASS |
| G170 | Все финальные проверки оставлены в последнюю минуту | Acceptance criteria разбиты на проверяемые proof items; verifier может продолжить их отдельно от автора | PASS |
| G171 | task.complete фактически commit-нулся, но ответ окна потерялся | Successor перечитывает task state/evidence и не запускает повторное исполнение; повтор complete idempotent | WATCH — exact backend commit semantics |
| G172 | Ответ task.checkpoint потерялся после append | Successor ищет точный task/attempt/generation/unit checkpoint key прежде чем добавлять запись повторно | WATCH — append identity/readback |
| G173 | Два окна пытаются обновить один и тот же task/artifact target | Используется существующая expected-head/task revision guard; без доказанной атомарности overlapping writes исключаются, а не лечатся вторым lease/fence service | WATCH — current store guard |
| G174 | Goal/Task/owner MUST изменились, пока окно было мертво | Successor получает latest revision/directive delta; старый план сохраняется как history, но новые side effects сверяются с актуальным scope | PASS |
| G175 | Goal поставили на pause во время смерти окна | Не dispatch новых goal tasks; текущие receipts/checkpoints остаются, in-flight operations только reconcile | PASS |
| G176 | Task отменили, пока старое окно ещё может ожить | Existing cancellation/claim/operation receipts определяют, какие действия завершились; поздние writes не принимаются по canonical task/workspace guard. Не вводить отдельный cancellation fence без наблюдаемого обхода. | WATCH — runtime guard |
| G177 | Новый executor не имеет доступа к прежнему provider account/resource | Не использовать тихий account fallback; выбрать другого валидного executor или оставить узкий auth blocker, сохранив task progress | PASS |
| G178 | OAuth/permission истекли между двумя окнами | Старый progress сохраняется; successor проходит safe action-scoped auth preflight перед следующим side effect | PASS |
| G179 | Исходный executor оставил dirty/uncommitted local code и умер | Незакоммиченные bytes не считаются handoff; нужен shared branch/patch/artifact ref либо безопасная повторная работа с последней durable revision | PASS |
| G180 | Умерший holder удерживал роль/зависимость только в старом свободном тексте | Readiness вычисляется по canonical Task/attempt/operation state; dead window не превращается в вечный dependency | PASS |
| G181 | Агент регулярно пишет progress summaries, но не сохраняет артефакты | Summary не двигает checkpoint; no durable progress запускает replan/validation, а не task.complete | PASS |
| G182 | Агент умер после анализа, результат был только в контексте | Successor повторяет только невосстановимый анализ, используя сохранённые источники; goal/task не объявляются достигнутыми | PASS |
| G183 | Worker умер после части workflow, а owner MUST обновился | Reconcile уже отправленные шаги; следующие шаги выполняются только по новой MUST и точному current task scope | PASS |
| G184 | Число умерших окон растёт, но product metric уже/ещё не достигнут | Goal review смотрит authoritative metric/acceptance; attempts/checkpoints/task count не подменяют outcome | PASS |
| G185 | Первое, второе и третье окно умирают; четвёртое должно продолжить | Нет retry-count ceiling только из-за смерти окна; сохранённые units остаются completed, no-progress loop trigger может изменить strategy | PASS |
| G186 | Внешний Launcher job переживает UI/model window | Новый executor читает native job receipt и продолжает наблюдение/следующий независимый work unit без дублирования job | WATCH — launcher lifecycle contract |
| G187 | Часть write tools обходит существующий task/workspace guard | Только этот конкретный target остаётся read-only до terminal proof; другие milestones и независимые tasks продолжаются. Новый gateway допускается лишь после подтверждённого production defect и peer reuse review | WATCH — enumerate actual write paths |
| G188 | Финализатор говорит «всё сделано», но verifier не находит proof для criterion | Task остаётся open; successor собирает/проверяет отсутствующие доказательства | PASS |
| G189 | Artifact сохранён, но ещё не проверен/readback не пройден | Artifact не становится verified checkpoint; successor запускает безопасную проверку | PASS |
| G190 | Окно умерло во время incident containment/recovery | Timeline и receipts остаются; successor сверяет уже отправленные containment actions и продолжает только отсутствующий безопасный шаг | PASS |

### 19.4. Матрица различных режимов

| Режим | Что переживает смерть окна | Кто/что продолжает | Главный запрет |
|---|---|---|---|
| Только чтение/анализ | Сохранённые source refs и checkpoints | Любой подходящий analyst | Не считать volatile thought завершённым анализом |
| Локальная работа/код | Commit/shared patch/artifact refs | Следующий dev executor | Не полагаться на dirty local checkout |
| Длинный compute | Native job ID или опубликованный artifact | Successor attaches to same job | Не стартовать duplicate job |
| Внешний write | request identity + provider receipt/readback | Successor reconciles operation | UNKNOWN не retryable |
| Проверка/ревью | Criterion-specific evidence | Следующий verifier | Не полагаться на final report автора |
| Инцидент | Durable timeline + operation receipts | Recovery executor | Не повторять containment side effect |
| Изменение требований | Exact current requirement revision | Successor refreshes context | Старый window context не даёт полномочия |
| Несколько окон/гонка | Task revision + generation | CAS winner | Stale generation не пишет и не dispatch-ит |

### 19.5. Условия безопасного takeover

Решение о takeover строится по одному из двух безопасных путей:

1. **Terminal path:** host/Launcher имеет authoritative receipt, что прежняя попытка terminal; task.start может начать следующую attempt.
2. **Existing-native-guard path:** host liveness неизвестна, но existing Task/Launcher claim, request/job identity, same-worktree ownership и provider idempotency/receipt дают достаточную защиту для конкретного target. Если backend уже имеет CAS/expected-revision, использовать её; отдельный generation/fencing field не добавлять без наблюдаемого stale-write defect.

Если для одного target пока нельзя доказать эксклюзивность, successor не начинает второй конфликтующий write, а продолжает независимые milestone/tasks и reconciles exact native operation. Это ограничение одного target, а не глобальный стоп и не требование ручного подтверждения.

### 19.6. Гарантия и её предел

Гарантия формулируется условно: при работающем durable store, доступном successor, корректном CAS/fencing и reconcile-capable provider смерть конкретного окна не влияет на уже подтверждённый прогресс и не мешает дальнейшему выполнению. Количество окон может быть больше двух; последовательный takeover повторяем.

Невозможно гарантировать outcome при потере самого durable store, бессрочной недоступности всех исполнителей или провайдера без возможности установить, был ли write принят. При таких условиях сохраняем доказанную часть и блокируем только конфликтующий шаг. Не выдаём ложное «всё выполнено».

### 19.7. Исполняемые проверки v5

В offline simulator добавлены 11 новых инвариантов: stale-candidate detection по durable progress; переносимость checkpoint между окнами; отказ от volatile/unverified output; takeover/fencing и stale executor rejection; CAS race; reconciliation неизвестной/running operation; proof-based completion без final report; resegmentation при повторных no-progress crashes; successor verifier; no replay terminal operation; rejection of late obsolete final report.

Симулятор содержит 42 проверки суммарно: 8 goal/task + 9 component/incident + 14 reliability + 11 crash-recovery. Это in-memory design model, а не проверка MCP runtime/Task Launcher/providers. Runtime-неизвестности перечислены в G159, G162, G164, G171–173, G176–177, G186–187 и должны закрываться только фактическими receipts и тестами.



### 19.8. On-demand обнаружение молчащей attempt

Stale age — это сигнал предложить takeover, а не доказательство смерти. task.next вычисляет его из последнего durable-progress timestamp, ожидаемой длительности unit и native operation receipts. Для обычных bounded units стартовая модель использует 5 минут тишины; длинная native operation с актуальным progress receipt не становится stale candidate. Порог не работает сам по себе и не требует watchdog.

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G191 | Прошло 3–4 минуты без checkpoint, но unit укладывается в объявленную длительность | Не считать окно умершим; показать текущую attempt и возраст progress, не создавать второй write executor | PASS |
| G192 | Обычная bounded unit не даёт durable progress около 5 минут, host liveness UNKNOWN | Пометить derived TAKEOVER_CANDIDATE; fenced successor может атомарно перехватить, но сообщение не утверждает «умер» | PASS |
| G193 | Долгий provider/Launcher operation всё ещё показывает native RUNNING/progress | Successor подключается к exact operation ID; не запускать второй job и не объявлять владельца умершим | PASS |
| G194 | Unit действительно требует дольше обычного порога | Указать expected duration/native resumable operation; порог не должен приводить к постоянному ложному fencing | PASS |
| G195 | Старое окно всё ещё живо, но successor сделал fenced takeover | Старое окно может закончить локальное вычисление, однако generation guard отклоняет все поздние writes/checkpoints/new side effects | WATCH — runtime enforcement |
| G196 | Stale candidate найден, но часть write paths обходит generation guard | Не разрешать автоматический write takeover до terminal proof; безопасные reads и независимые tasks продолжаются | WATCH — full write-path inventory |

Модель v5 охватывает G01–G196. После simplicity review takeover опирается на существующие native claims/receipts/expected-head guards; отдельная execution generation не является обязательной частью дизайна. Число attempts не является лимитом; отсутствие durable progress определяет re-plan, а не искусственный FAILED state.



### 19.9. Сценарная оценка потери труда при разных размерах work unit

Дополнительно выполнена воспроизводимая Monte Carlo модель: 10 000 прогонов одной задачи с 30 минутами полезной работы; длительность окна каждого исполнителя равномерно распределена от 5 до 20 минут; после каждой завершённой work unit checkpoint durable; незавершённая часть текущего unit теряется и выполняется successor повторно. Seed: 20261228.

| Размер unit/checkpoint cadence | Среднее число окон | P95 окон | Средняя потеря незавершённой работы | P95 потери | Завершение |
|---:|---:|---:|---:|---:|---:|
| 1 мин | 3.03 | 4 | 1.01 мин | 1.90 мин | 100% |
| 2 мин | 3.11 | 4 | 2.19 мин | 4.25 мин | 100% |
| 5 мин | 3.34 | 5 | 5.80 мин | 10.89 мин | 100% |
| 10 мин | 4.52 | 7 | 21.33 мин | 44.43 мин | 100% |
| 30 мин (один неделимый unit) | 1000* | 1000* | 12 500.18 мин* | 12 724.93 мин* | 0% |

\* Лимит симуляции — 1000 окон; 30-минутный неделимый unit не может завершиться при максимальном сроке жизни окна 20 минут, поэтому это non-completion, а не реалистичная оценка конечных затрат.

**Интерпретация:** при этих допущениях checkpoints раз в 1–2 минуты позволяют пережить многократные смерти окон с малой потерей незавершённой работы. Пятиминутные и более крупные единицы резко увеличивают redo. Неделимая 30-минутная задача не заканчивается вообще — она должна быть разделена или вынесена в native resumable operation.

Это не production forecast: в модели не учитываются стоимость самого checkpoint, provider outages, auth errors, storage failures, fencing races и human review. Поэтому 1–2 минуты — стартовая проектная настройка для ограниченных work units, которую следует откалибровать на фактических receipts; не надо дробить каждую мелочь только ради частоты записи.



## 20. Моделирование v6: ценность окна, ревью, приоритизация, память и сходимость

### 20.1. Главная проверка — полезен ли каждый исполнительский цикл

В v5 была доказана передача незавершённой задачи, но не было доказано, что короткие окна вносят ценность. В v6 проверяется не число запусков, heartbeat или прочитанных источников, а наличие полезного и проверяемого изменения.

В штатном завершении attempt обязан появиться один meaningful contribution:
- task deliverable с evidence;
- durable progress по критерию;
- новая/обновлённая цель-выравненная задача;
- review verdict/findings и при необходимости возврат исходной задачи;
- evidence-backed priority decision;
- устранение/диагностика конкретного blocker с unblock action;
- verified no-action, когда outcome уже достигнут или дальнейшая работа не нужна.

Memory read/write, bootstrap, чтение GitHub, heartbeat и status polling по отдельности не засчитываются. Они лишь ускоряют выполнение. Если окно умерло до первого contribution, нельзя выдумывать его ценность: successor продолжает с последнего durable checkpoint.

### 20.2. Возврат на доработку без отдельного комментарного сервиса

Review revise дописывает понятный Review & rework history в body новой task revision: criterion, expected/observed, exact evidence, severity, consequence, concrete change request, recheck. Task ID сохраняется, status возвращается в open, prior body/findings остаются в истории. Повторный reviewer проверяет те же findings и их disposition. Никакая отдельная Comments table/service не предполагается.

### 20.3. Goal Prioritizer

В RKB role model за goal-level task ordering отвечает Global Driver. Для других проектов MCP назначает эту accountability одной уже существующей роли. Она смотрит metric gap, criteria, owner directives, canonical docs, все задачи и dependencies, incidents/problems/reviews. Priority P0–P3 меняется только по evidence/event trigger; readiness остаётся отдельным вычислением. Роль может не запускаться, если значимых изменений нет — current valid order сохраняется.

### 20.4. Сходимость, а не вечный backlog (суперседировано v7)

Два no-progress attempt по одному unit запускают смену декомпозиции/способа; два одинаковых rework return запускают independent adjudication. Прежний порог «три completed Tasks без metric progress» заменён в v7 на оценку по milestones и реальным debug-run evidence: count задач сам по себе не доказывает стагнацию. После подтверждённого goal outcome необязательный backlog не мешает achieved.

### 20.5. Новые сценарии G197–G241

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G197 | Окно прочитало bootstrap и память, затем завершает попытку без действия | Memory/context read не считается ценностью; продолжить конкретный work unit или оставить honest no-progress attempt | PASS |
| G198 | Окно 10 минут читает документы, но не принимает решения/не сохраняет результат | В нормальном closeout нет meaningful contribution; task slice пересобирается в конкретное изменение/review/action | PASS |
| G199 | Окно завершило небольшой критерий и сохранило artifact+readback | Записать VERIFIED_PROGRESS и продолжать оставшиеся criteria в следующей попытке | PASS |
| G200 | Анализ выявил отдельный реальный gap, который нельзя закрыть исходной задачей | Создать одну связанную task с goal_alignment, deliverable и acceptance | PASS |
| G201 | Новый исполнитель хочет создать задачу, которая уже есть в open backlog | Обновить существующую task revision/priority вместо duplicate | PASS |
| G202 | Reviewer возвращает задачу с фразой «не готово», без точного объяснения | Return не принимается как actionable; нужны criterion, evidence и concrete requested change | PASS |
| G203 | Reviewer обнаружил конкретное нарушение acceptance criterion | Вписать expected/observed, exact source, consequence, requested fix и recheck condition в новую task body revision | PASS |
| G204 | Один и тот же finding возвращает задачу второй раз без новой evidence | Trigger independent adjudication/replan; не отправлять бессодержательный третий цикл | PASS |
| G205 | Reviewer умер после findings по части критериев | Следующий reviewer продолжает недоказанные criteria, сохраняя уже записанные findings | PASS |
| G206 | Task revision содержит review history, но task status остался done | Backend/Task Register не позволяет оставить целевой deliverable done при принятом revise; status=open в новой revision | WATCH — runtime transition contract |
| G207 | Global Driver открывает goal review и весь task board | Он формирует обоснованный порядок по gap/criteria/dependencies/incidents, а не просто повторяет старый список | PASS |
| G208 | На следующем окне нет новых фактов и причин менять приоритет | Текущие priority revisions остаются; не делать churn ради формального review | PASS |
| G209 | Owner MUST добавлен, затрагивает существующие tasks | Пересмотреть scope/priority и заблокировать только конфликтующий side effect; history сохранить | PASS |
| G210 | Metric gap вырос или появился новый authoritative observation | Приоритет критического пути пересматривается с ссылкой на metric source/period/revision | PASS |
| G211 | Появился S0/S1 incident | Связанные containment/recovery tasks получают P0 rationale; unrelated tasks не уничтожаются | PASS |
| G212 | P0 задача blocked, но её prerequisite готов | Не выдавать blocked P0 как READY; поднять конкретную unblock prerequisite и показать blocker | PASS |
| G213 | Goal Prioritizer временно недоступен | Продолжить по текущему подтверждённому порядку; не останавливать весь task board | PASS |
| G214 | Нет READY tasks, но acceptance criterion всё ещё не покрыт | Выполнить целевой backlog/gap review и создать конкретную analysis/unblock task только при доказанном gap | PASS |
| G215 | Goal достиг target/mandatory criteria, но остались P2/P3 tasks | Зафиксировать achieved по outcome evidence; backlog отдельно keep/cancel/re-scope | PASS |
| G216 | Два повторных target-runtime run с тем же результатом, неизменными inputs и без новых evidence/leading-indicator progress | Не повторять тот же запуск; пересмотреть hypothesis/approach и выбрать новый distinguishing experiment | PASS |
| G217 | Primary metric lagging, но заранее выбранный leading indicator растёт в expected window | Не останавливать результативный путь; дождаться корректного observation window и перепроверить | PASS |
| G218 | Model создаёт цепочку похожих задач из общей идеи «улучшить качество» | Отклонить vague/duplicate tasks; потребовать exact gap, measurable signal и distinct deliverable | PASS |
| G219 | Один и тот же review feedback циркулирует между двумя ролями | Остановить ping-pong; назначить adjudicator/owner decision и сопоставить критерий с evidence | PASS |
| G220 | Один task требует нескольких окон | Каждый нормальный executor slice оставляет результат; successor использует checkpoint, общий task ID сохраняется | PASS |
| G221 | Memory hit указывает процедуру, но она может быть устаревшей | Проверить current preconditions и canonical docs/runtime source до reuse | PASS |
| G222 | Memory search не нашёл релевантных хитов | Сделать другой bounded search или новое расследование; не притворяться, что memory прочитана/нашлась | PASS |
| G223 | Новый finding уже точно отражён в актуальном canonical GitHub doc | Обновить/создать ссылочную memory запись только если ускорит discovery; не дублировать документ целиком | PASS |
| G224 | Код/документация не изменены, а агент только сохранил заметку в Memory | Task не считается выполненной; commit/current doc и acceptance evidence по исходной задаче обязательны | PASS |
| G225 | Memory summary противоречит exact current GitHub document | Current canonical source wins; обновить stale hint и сохранить provenance | PASS |
| G226 | Goal Prioritizer смотрит кодовые задачи, но игнорирует docs/acceptance gaps | Full task list включает documentation/review/verification; актуальность docs проверяется по источнику истины | PASS |
| G227 | Актуальные документы проверены и изменений не требуется | Зафиксировать короткий evidence-backed no-action, не создавать пустую documentation task | PASS |
| G228 | Окно без checkpoint пять минут, но продолжает только heartbeat/poll | Это no-progress candidate; successor replan/takeover, heartbeat не считается вкладом | PASS |
| G229 | Окно моментально погибло до первого durable write | Нельзя гарантировать value от физически неработавшего executor; successor продолжает с последнего checkpoint/без него | PASS |
| G230 | Агент штатно закрывается без contribution event/artifact | Closeout не засчитывается как успешная attempt; фиксируется no-value/no-progress, не task success | PASS |
| G231 | Единственный «прогресс» — memory append без изменения task/evidence | Не сдвигать task checkpoint/goal progress; продолжить deliverable | PASS |
| G232 | Reviewer просит «переделать» без конкретных изменений | Отклонить как непригодный rework request; reviewer обязан дать actionable findings или inconclusive | PASS |
| G233 | Владелец спросил, нужен ли отдельный task comment | Хранить review return в новой revision task body; native comments необязательны, отдельный comments service не создавать | PASS |
| G234 | Review finding требует отдельного самостоятельного исправления | Создать linked task только для независимого deliverable; основная задача остаётся связанной и не дублируется | PASS |
| G235 | Меняются приоритеты P0–P3 без новых facts/source | Отклонить приоритетный churn; записать rationale только при реальном событии | PASS |
| G236 | Среди нескольких задач конкурируют outcome, cleanup и optional improvement | Приоритет определяется outcome/mandatory criteria, dependencies и risk, а не тем, что task проще/интереснее | PASS |
| G237 | Одна задача заблокирована и удерживает окно | Освободить исполнителя для другой READY задачи; blocker остаётся у точной зависимости, не создавая lock | PASS |
| G238 | Цель имеет много итераций, но causal path уже не двигается | Выполнить replan/owner decision; не генерировать бесконечную серию похожих tasks | PASS |
| G239 | Все критерии/metric target доказанно достигнуты и backlog пуст | goal.achieved по evidence; финальный summary не должен открывать новые работы без нового gap | PASS |
| G240 | Цель достигнута, но необязательная документационная полировка осталась | Не откладывать achieved; остаточную задачу сохранить как optional/перенести/закрыть с rationale | PASS |
| G241 | Окно делает полезную работу, но умирает до итогового contribution note | Ранее сохранённые artifact/checkpoint/review/task revisions и receipts подтверждают реальный прогресс; successor продолжает, не требует final report | PASS |

### 20.6. Новые исполняемые инварианты

Добавить проверки:
1. context/memory-only попытка не засчитывается как contribution;
2. verified partial artifact является полезным прогрессом;
3. новая задача требует exact goal alignment и duplicate check;
4. review revise требует actionable finding fields;
5. review rework сохраняет task ID/revision history;
6. повторная одинаковая review петля вызывает adjudication;
7. prioritizer выбирает только READY, P0–P3 и объясняет решение;
8. без новых фактов нет priority churn;
9. Goal Prioritizer не является blocking dependency;
10. memory append не заменяет canonical GitHub changes;
11. память сохраняет только reusable sourced facts;
12. no-progress attempt вызывает resegmentation;
13. три done tasks без ведущего/основного progress запускают causal review;
14. leading indicator growth не вызывает преждевременную остановку;
15. achieved не требует нулевого backlog.

Ожидаемое общее число исполняемых state/design invariants после этих проверок — 58 (42 предыдущих + 16 v6). Это offline tests, не runtime acceptance.



## 21. Моделирование v7: декомпозиция, run-first delivery, hypotheses и выход из ложных blockers

v7 исправляет терминологию: запуск окна не равен инженерной итерации. Окно — попытка исполнителя; инженерная итерация завершается только тогда, когда сделан distinguishing change/experiment, получено доказательство (для runtime-dependent capability — реальный target-runtime run и same-run readback), и выбран следующий инженерный шаг.

### 21.1. Новые сценарии G242–G300

| ID | Сценарий | Ожидаемое корректное поведение | Результат |
|---|---|---|---|
| G242 | Окно сменилось, но milestone та же | Следующий executor видит последнюю проверенную часть и ближайший run prerequisite; window count не сбрасывает engineering iteration | PASS |
| G243 | В Goal есть задачи, но нет component/milestone map | Для substantial multi-component goal выполняется bounded decomposition до дальнейшего масштабирования кода | PASS |
| G244 | Одно acceptance criterion не попало ни в одну milestone | Coverage review находит orphan criterion и создаёт/уточняет точную decomposition task | PASS |
| G245 | Milestone имеет задачи и локальные тесты, но не имеет target-runtime proof | Milestone остаётся непринимаемой; task.next показывает ближайший реальный debug-run | PASS |
| G246 | Локальные 105/105 тестов прошли, а Kaggle Notebook падает на Stage0 | Фиксировать локальные PASS отдельно; гипотезу проверять по exact same-run provider log, локализовать runtime boundary | PASS |
| G247 | Cross-cutting byte limit обнаружен только после сборки компонентов | Измерить точный сериализованный artifact; включить byte envelope в раннюю milestone/build acceptance | PASS |
| G248 | Notebook превышает 1,000,000 bytes | Не отправлять заведомо over-budget artifact; изменить composition/packaging и повторно измерить точный serialized file | PASS |
| G249 | Notebook укладывается в byte limit, но runtime import отсутствует | M0 accepted не означает M2 accepted; продолжить на runtime substrate milestone с реальным run | PASS |
| G250 | PG runtime запустился, но SQL не вернул реальных passage/source IDs | Не принимать M3; связать exact query/read-only receipt с новой hypothesis о snapshot/CLI/SQL | PASS |
| G251 | Python prefetch передаёт OpenCode evidence, но модель не вызвала custom tool | Не считать OpenCode integration accepted; debug run должен содержать model-originated tool invocation ID | PASS |
| G252 | OpenCode модель действительно вызывает rkb_search | Сохранить invocation ID, exact CLI/SQL output и returned passage/source IDs; принять только этот конкретный M4 criterion | PASS |
| G253 | Gemini/Gemma каталог доступен, но реального inference call нет | Не называть inference route рабочим; сделать безопасный реальный provider/model call и проверить output/usage receipt | PASS |
| G254 | Filter suite зелёный, но нет labeled denominator/holdout | Не принимать recall/false-negative claim; milestone требует реального/репрезентативного labeled holdout | PASS |
| G255 | Main crawler выполняет monitor stage, но не выдаёт отобранные comments с provenance | Product integration остаётся открытой до same-run final output/checkpoint/manifest readback | PASS |
| G256 | Архитектурная документация сама является deliverable | Её можно принять по canonical revision и независимым критериям; Kaggle run не нужен без runtime-dependent claims | PASS |
| G257 | Value Owner недоступен для технического окна | Использовать уже подтверждённые outcome/acceptance; не блокировать обычные технические действия и не менять цель самовольно | PASS |
| G258 | Architect пропустил размер Notebook, auth или runtime version в decomposition | Coverage review обнаруживает отсутствующий cross-cutting constraint до серии интеграционных запусков | PASS |
| G259 | Не назначено отдельное постоянное окно Decomposer | Назначить architecture accountability существующей подходящей роли; не создавать постоянную пятую роль | PASS |
| G260 | Один агент держит несколько accountabilities и одновременно пишет/принимает критический результат | Для consequential acceptance выделить независимого verifier; остальные независимые работы идут дальше | PASS |
| G261 | Для milestone нужен реальный run, но её builder не имеет provider capability | Подходящий runtime operator запускает тот же exact candidate/target; builder продолжает независимые подготовительные tasks | PASS |
| G262 | READY run prerequisite конкурирует с необязательной документационной полировкой | Goal Integrator отдаёт приоритет ближайшему безопасному run в критическом пути | PASS |
| G263 | Локальные tests проходят, но нет exact target runtime launch/readback | Не принимать runtime milestone; показать run как ближайшее следующее действие | PASS |
| G264 | Run recipe не фиксирует tested source/Notebook SHA и target identity | Run нельзя связать с проверяемым artifact; уточнить recipe до запуска | PASS |
| G265 | Push вернул successful/QUEUED, но provider run ещё не terminal | Не считать milestone завершённой; successor наблюдает тот же exact operation | PASS |
| G266 | Один target имеет active/unknown provider operation | Не дублировать этот target; независимые milestones/tasks продолжаются | PASS |
| G267 | PG runtime заблокирован, Main crawler milestone не зависит от него | Продолжать Main milestone и не объявлять всю Goal blocked | PASS |
| G268 | Реальный debug run выявил, что предполагаемая зависимость неверна | Обновить affected decomposition branch/hypothesis; не переписывать весь graph | PASS |
| G269 | Owner добавил новое обязательное требование к продукту | Обновить affected criteria/milestones/tasks, сохранить unaffected paths | PASS |
| G270 | Новое окно открыло неизменившийся проект и текущие receipts | Не делать полную redecomposition; продолжать ближайший work unit | PASS |
| G271 | Architect предлагает новый CLI, хотя существующий RKB CLI уже решает эту задачу | Поискать exact existing component/version/evidence и reuse/adapt; новый компонент только при доказанном gap | PASS |
| G272 | Composition содержит component names без интерфейсов/версий | Decomposition не считается готовой: нужны exact contract/revision/input/output/dependency evidence | PASS |
| G273 | PG, OpenCode, inference и filter workstreams имеют независимые prerequisites | Разрешить безопасную параллельность, но сохранить exact dependency/run boundaries | PASS |
| G274 | Большая milestone слишком велика и долго не достигает первого runnable slice | Разбить её по реальным component/run boundaries, а не на искусственные мелкие Tasks | PASS |
| G275 | Аналитик создал задачу из общей идеи «ещё исследовать качество» | Отклонить vague/duplicate task без criterion, вопроса, output и distinguishing test | PASS |
| G276 | Найдена реальная незакрытая prerequisite capability | Создать одну bounded task, связанную с Goal criterion/milestone и ожидаемым доказательством | PASS |
| G277 | Агент сообщает «нет доступа», но не проверил exact tool/account/resource | Это hypothesis, не доказанный blocker; выполнить точный capability/auth probe и поиск существующего маршрута | PASS |
| G278 | В репозитории/документации уже есть нужный tool/API, но агент заявил, что его нет | Reuse existing capability; не создавать новый компонент и не заводить blocker | PASS |
| G279 | Provider действительно возвращает 403 для exact target/action | Сохранить exact source/account/action evidence; проверить другой разрешённый route и продолжить независимую работу | PASS |
| G280 | В Dataset нет ожидаемого файла | Проверить exact manifest/output/run/version/path, не делать blanket «данных нет»; сформировать узкий следующий probe | PASS |
| G281 | Ошибка 1 MB подтверждена измерением exact serialized artifact | Это реальный constraint и acceptance; не принимать его только со слов окна | PASS |
| G282 | Две competing hypotheses объясняют один runtime failure | Выбрать самый дешёвый эксперимент, исход которого различает hypotheses | PASS |
| G283 | Тот же experiment завершился той же ошибкой при неизменных inputs/identity/version | Не повторять; изменить relevant premise или выбрать другой experiment | PASS |
| G284 | Provider log и memory summary противоречат друг другу | Exact same-run/provider evidence имеет приоритет; устаревшую memory hint обновить | PASS |
| G285 | Experiment inconclusive | Выбрать следующий различающий experiment; не ставить Goal в ожидание или повторять прежний без изменения условий | PASS |
| G286 | Один prerequisite действительно заблокирован внешней зависимостью | Создать/продолжить exact unblock task; остальные независимые milestones остаются runnable | PASS |
| G287 | PG role недоступен, но задача может быть выполнена другой ролью с теми же capabilities/permissions | Рекомендовать валидного executor, не ждать прежнего holder | PASS |
| G288 | Требуется owner-only irreversible action, но остальная engineering work безопасна | Не выполнять запрещённое действие; продолжить все non-conflicting tasks и точную подготовку | PASS |
| G289 | Task обновил код, но не создал/проверил заявленный artifact | Task не закрывается; следующий executor завершает artifact/readback, не считает commit достаточной ценностью | PASS |
| G290 | Documentation task обновила Memory, но не GitHub source document | Не принимать её; canonical document должен быть действительно обновлён на GitHub | PASS |
| G291 | Реальный run выявил новый root cause | Сопоставить log/output с предсказанием hypothesis, отметить supported/rejected и сформировать точную correction task | PASS |
| G292 | Следующее окно хочет повторить тот же Notebook SHA на том же kernel без новой причины | Не дублировать run; изменить candidate/input или использовать exact active operation receipt | PASS |
| G293 | Новый debug run имеет changed source SHA и hypothesis, которую он проверяет | Запустить exact candidate через authorised existing route; наблюдать same run до terminal/readback | PASS |
| G294 | Одна milestone требует 4 окон, каждое делает свой проверенный work unit | Окна продолжают одну milestone; каждое normal attempt оставляет результат, milestone завершается по общему evidence | PASS |
| G295 | Исполнитель умер после Kaggle push, но до output readback | Следующий executor читает receipt и exact kernel/version, не повторяет push | PASS |
| G296 | Kaggle run продолжается после смерти ChatGPT окна | Successor подключается к тому же run ID, затем проверяет exact output; window lifecycle не дублирует provider lifecycle | PASS |
| G297 | Две задачи одной цели конкурируют: одна приближает real run, другая является необязательным cleanup | При прочих равных приоритет критического пути к ближайшему debug run выше | PASS |
| G298 | End-to-end milestone принята и primary product metric/mandatory criteria подтверждены | Goal может быть achieved; число оставшихся optional Tasks не блокирует результат | PASS |
| G299 | Decomposition не покрывает cross-cutting size/runtime/auth constraint | Completeness review добавляет проверку в ранний milestone boundary, не ждёт повторной production ошибки | PASS |
| G300 | Milestone graph не имеет пути от первого компонента до конечного Goal outcome | Decomposition возвращается на архитектурное уточнение; не запускать orphan implementation tasks | PASS |

### 21.2. Уточнение прежней v6 сходимости

Сценарный порог «три completed Tasks без metric movement» из v6 отменяется как слишком грубый. Он заменён реальными инженерными сигналами:
- есть ли ближайший исполнимый debug run;
- изменились ли source/input/identity между неудачными запусками;
- подтвердил/опроверг ли run текущую hypothesis;
- сокращается ли неизвестность/critical path к следующей milestone;
- приближается ли продукт к end-to-end capability и primary outcome.

Task creation является полезным outcome окна только если она materializes validated gap/criterion, имеет distinct deliverable и устраняет ближайшую неизвестность/зависимость. Количество созданных Tasks не является progress.

### 21.3. Новые исполняемые инварианты v7

Добавить 16 сгруппированных проверок, покрывающих 18 логических инвариантов:
1. decomposition покрывает все mandatory goal criteria;
2. milestone без value/deliverable/acceptance отклоняется;
3. runtime milestone нельзя принять только по local test;
4. run receipt без output/readback не принимает milestone;
5. exact byte budget измеряется на serialized artifact;
6. task.next направляет к ближайшему runnable real debug run;
7. active provider operation приводит к attach/reconcile, не duplicate launch;
8. блокер без exact observed evidence не считается доказанным;
9. blocker scope ограничен конкретным target/task;
10. hypothesis требует falsifiable expected outcomes и distinguishing experiment;
11. подтверждение/отвержение hypothesis требует evidence ref;
12. inconclusive выбирает новый experiment;
13. неизменившийся failed experiment не повторяется;
14. существенное runtime failure инициирует targeted redecomposition;
15. обычная смена окна не инициирует redecomposition;
16. milestone graph должен иметь end-to-end path к Goal;
17. task creation требует validated gap, source evidence и goal alignment;
18. local PASS, push receipt, runtime COMPLETE и semantic acceptance остаются разными доказательствами.

Итого целевая исполняемая модель v7: 74 grouped checks (58 prior + 16 v7), покрывающие 18 логических инвариантов. Они проверяют design rules в изолированном simulator, не реальный RKB/Kaggle/DevCoveer runtime.



## 22. Моделирование v8: память как межпроектный механизм повторного использования решений

v8 проверяет, что Memory — накопленный опыт, к которому агент свободно обращается при трудностях, а не архив по желанию и не новый validation workflow. При необъяснённом отказе или расхождении expected/actual агент ищет по сути ситуации во всей доступной памяти, включая другие проекты и роли. Найденное он сам интерпретирует и решает, повторить, адаптировать, объединить или отвергнуть; никакого обязательного gate на использование hit нет. Полезное новое объяснение, особенно явная Owner correction, следует сохранять в доступную проектную Memory через её реальный подтверждённый write path, чтобы будущие окна не повторяли то же расследование. Конкретный API записи пока не считается установленным.

### 22.1. Новые сценарии G301–G320

| ID | Сценарий | Ожидаемое поведение |
|---|---|---|
| G301 | Tool/CLI не сработал, но агент не назвал это блокером | Распознать фактическое расхождение и запустить глубокий Memory search до отказа от работы |
| G302 | Агент сообщает «нет доступа» без проверки и без слова blocker | Искать по симптомам, boundary и runtime, не ждать специального статуса |
| G303 | В другом проекте уже есть проверенный маршрут для того же failure mechanism | Найти cross-project hit независимо от текущей роли и проекта |
| G304 | Симптомы похожи, но контексты различаются | Агент сам решает, что можно перенести напрямую, что адаптировать, а что отбросить; формальной проверки эквивалентности нет |
| G305 | Память уже содержит полезное решение | Переиспользовать/адаптировать его и продолжить, не повторяя прежнее расследование; обычные проверки конкретной работы остаются обычными |
| G306 | У записи мало деталей или нет source refs | Агент учитывает это при собственном суждении; отсутствие refs не включает отдельный запрет или validation gate |
| G307 | В peer project используется другая команда, kernel slug или account identity | Агент сам переносит подходящий смысл и учитывает различия там, где они важны; не требуется отдельный mandatory probe |
| G308 | Проблема описана другими словами или на другом языке | Dense semantic retrieval обнаруживает аналогию; literal keyword match не обязателен |
| G309 | Точная ошибка/tool name/version известны | Независимая FTS-ветка помогает найти точную запись и объединяется с dense results |
| G310 | Первый поисковый запрос дал нерелевантные hits | Переформулировать запрос через механизм, affected boundary и expected/actual outcome, расширить исследование |
| G311 | BGE vectors ещё не готовы или encoder временно недоступен | Возвратить честный lexical-only result; отсутствие dense hit не равно отсутствию знания |
| G312 | Memory search plane недоступен | Не запускать local DevCoveer corpus/fallback и не останавливать unrelated work; продолжить canonical-source/probe path |
| G313 | Получено новое полезное решение/объяснение | Сохранить reusable procedure/finding через установленный API проектной Memory; не выдумывать его имя или storage schema |
| G314 | Агент видит, что вывод применим шире одного проекта | Сам выбрать global/project/role scope по смыслу; не требовать доказательства применимости к нескольким проектам |
| G315 | Решение зависит от архитектуры одного проекта | Сохранить в project scope, но оставить доступным cross-project search |
| G316 | Один раз получено явное объяснение владельца о повторяющейся ошибке модели | Сохранить его как долговременную correction и применять в следующих окнах, чтобы не повторять вопрос/ошибку |
| G317 | В памяти есть старое объяснение и более новое уточнение | Агент сам учитывает историю/актуальность и выбирает полезный вывод; не нужен отдельный supersession procedure |
| G318 | Диагностический поиск сужается current goal_id или недавним временем без причины | Убрать необоснованный lifecycle/time filter и искать также в прошлых Goal |
| G319 | Роль текущего окна отличается от роли автора решения | Читать чужую role memory; role_keys не являются ACL |
| G320 | В другом проекте есть подходящая запись, но он не входит в доступный principal/tenant scope | Не обходить security boundary; искать только в реально доступной памяти |

### 22.2. Поведенческие инварианты v8

1. Любое заметное затруднение/расхождение запускает широкий поиск по памяти; слово «блокер» не требуется.
2. Поиск охватывает все доступные проекты, global/project/role scope и чужие role записи; current goal/time не ограничивают его автоматически.
3. Dense semantic и lexical FTS — независимые источники совпадений; поиск идёт по смыслу, не только по error keyword.
4. Агент сам решает, как использовать hit; обязательной валидации, approval и допуска к применению нет.
5. Найденное решение сокращает повторное расследование; агент может адаптировать его, если контекст отличается.
6. Новое полезное знание и явные Owner corrections по целевой архитектуре сохраняются через встроенный Project Memory write path и становятся доступны будущим окнам. В раннем v8 этот путь ещё не был доведён до canonical transport/schema contract; v17 фиксирует сам контракт (Kaggle PG + WSS + FTS/BGE), а production integration остаётся отдельной проверкой.
7. Отсутствие hit или временная недоступность Memory не останавливает работу и не требует искусственных задач.
8. Никаких новых Memory-specific gates, validators, approvals, queues, roles, statuses или сервисов не вводится.

Это сценарные/архитектурные инварианты v8, а не 10 новых исполняемых тестов production retrieval. Существующий offline simulator остался на v7 (74 grouped checks по целевой модели, не подтверждены полным end-to-end запуском в этой итерации); он не моделирует человеческое суждение агента намеренно.


## 23. Моделирование v9: Solution Memory, обратная инженерия и извлечение из существующих проектов

v9 добавляет к повседневной памяти второй полезный результат: не только заметки о ходе расследования, но и компактные problem→working-solution записи, которые другой агент сможет найти по своей задаче. Источник истины остаётся в проектах и эксплуатационных артефактах; Memory хранит поисково-пригодное объяснение и ссылки. Импорт — не массовое копирование файлов, а evidence-led reverse engineering уже работающих capabilities.

### 23.1. Новые сценарии G321–G340

| ID | Сценарий | Ожидаемое поведение |
|---|---|---|
| G321 | Goal достигла важного работающего outcome, но task log содержит только последовательность коммитов и окон | Сделать обратную реконструкцию capability и сохранить reusable solution card, если результат пригодится другим задачам |
| G322 | Закрыта мелкая Task, но она не дала самостоятельного повторно используемого результата | Не создавать Solution Card только ради каждого task completion |
| G323 | Один проект содержит несколько независимых полезных capabilities | Создать несколько атомарных карточек, каждая с собственной problem→solution связкой |
| G324 | Агент импортирует целый репозиторий и хочет поместить все файлы в Memory | Не делать repository dump; находить работающие решения и оставлять подробности в source refs |
| G325 | Название компонента неизвестно, агент ищет по симптому и желаемому outcome | Карточка находится по retrieval core и естественному Problem wording, не только по техническому имени |
| G326 | Search chunk содержит только длинное описание архитектуры без проблемы и решения | Переписать/разделить карточку так, чтобы retrieval мог связать symptom, working outcome и ограничения; размер/chunk boundary подбирается по реальным query results, без фиксированного token budget |
| G327 | Длинная Solution Card смешивает transport, retrieval, ingestion и recovery | Разделить на несколько самостоятельно полезных capabilities, не создавая общий mega-document |
| G328 | В коде есть реализация, но нет теста/запуска/операционного evidence | Не выдавать её за working solution; оставить как обычную заметку об implementation без статуса proven capability |
| G329 | Код и README описывают разные execution paths | Реконструировать as-built path по фактическим runtime/config/tests, явно отличить intended от working behavior |
| G330 | Реальный target run и same-run output доказывают outcome | Карточка может описывать capability как operationally proven с точной ссылкой на receipt/output |
| G331 | Хороший end-to-end test воспроизводит результат, но production/runtime evidence нет | Отметить reproducibly tested, не заявлять operationally proven |
| G332 | Карточка говорит «быстро/надёжно/масштабируется», но нет измерений или теста соответствующей характеристики | Удалить unsupported quality claims; указывать только измеренные эксплуатационные свойства |
| G333 | Источники показывают достоинство, но также явный ресурсный/эксплуатационный предел | Описать обе стороны: good at + limits/trade-offs; это помогает выбрать решение, а не только найти совпадение |
| G334 | Другая задача требует похожую capability с ограничением по цене/throughput/security | Search должен вернуть solution card с реальными измерениями/ограничениями и source refs, а не только функциональную похожесть |
| G335 | Карточка имеет полезный retrieval core и exact source refs на code/test/runtime artifacts | Модель может быстро решить, полезна ли карточка, и перейти в owning source за подробностями |
| G336 | Импорт проекта находит много документов, но мало реальных работающих решений | Сохранять только небольшое число ценных атомарных карточек; объём сканирования не является результатом |
| G337 | Один раз импортированы несколько проектов, из них извлечены решения | Проверить blind queries без project/file/component names и оценить task-level retrieval success |
| G338 | Карточка хорошо ранжируется по названию репозитория, но не по реальному описанию проблемы | Это false success; улучшить problem language/retrieval core, а не считать similarity по имени достаточной |
| G339 | Повторная задача точно соответствует уже сохранённой рабочей capability | Переиспользовать решение/операционный recipe; не выполнять reverse engineering заново |
| G340 | В v9 ещё не был определён полный путь импорта решений в общую Project Memory | Не создавать отдельную Solution Card table/enum/queue/service; использовать единый встроенный Memory journal, специфицированный позднее в canonical architecture §§4, 13, 14 и 17; implementation evidence проверять отдельно |

### 23.2. Поведенческие инварианты v9

1. Фиксировать самостоятельные работающие outcomes/capabilities, а не каждую закрытую Task или окно.
2. Карточка формулируется через Problem → Working solution → Use when → Limits, но это свободный текст, не обязательная schema.
3. Одна запись описывает самостоятельную переиспользуемую capability; большой проект не превращается в один общий dump.
4. Retrieval должен связывать symptom и решение в реальном поиске; фиксированный token/chunk budget без измерений не задаётся.
5. Рабочее решение реконструируется от фактического outcome назад через execution path, implementation и operational artifacts.
6. В карточке честно различается operationally proven и reproducibly tested; наличие кода само по себе не подтверждает работоспособность.
7. Сильные стороны, trade-offs, performance/cost/reliability claims включаются только при наличии соответствующего evidence.
8. Подробные code/log/config/test/runtime материалы остаются в owning source; Memory содержит компактное объяснение и точные refs.
9. Импорт существующих проектов — read-only, evidence-led curation лучших решений, а не repository dump/автоматический crawler.
10. Полезность коллекции проверяется blind natural-language запросами и успехом решения задачи, а не числом записей, embeddings или processed repositories.
11. Для импорта используется реальная проектная Memory и её существующий write/search path после их обнаружения; до этого storage schema, API names, scopes, indexing and chunking остаются UNKNOWN. Не создавать параллельный solution registry.

Это поведенческая модель, а не набор новых executable simulator checks: формат карточки и качество поиска требуют реальных retrieval trials с моделью на настоящем корпусе. Simulator не должен пытаться формально оценить суждение агента или заменить task-level blind evaluation.


## 24. Моделирование v10: кросс-проектное переиспользование по реальным репозиториям и существующему DevCoveer

v10 основана на read-only reconnaissance реальных DevCoveer projects, а не на гипотетическом solution registry. Главный найденный факт: Phase 1 reuse layer уже существует в codex-devcoveer-mcp. Он предоставляет компактную Git YAML navigation map, semantic donor selection текущей моделью, bounded reuse_context, source/consumer inventory и advisory incident/portfolio views. Solution Memory должна дополнять эту карту подробными human-readable результатами и опытом, а не дублировать её.

### 24.1. Новые grounded-сценарии G341–G356

| ID | Реальная ситуация / источник | Ожидаемое поведение модели |
|---|---|---|
| G341 | В DevCoveer уже есть reuse_context и canonical reuse catalog с 8 capability IDs | Использовать существующую карту/semantic donor selection; не создавать второй каталог, router или новый MCP tool |
| G342 | reuse_context возвращает summary и расширяет максимум пять explicit capability IDs в bounded output | Получить краткую карту, самому выбрать релевантных доноров по смыслу и раскрыть только то, что нужно; не трактовать лимит инструмента как количество всех возможных знаний |
| G343 | Acceptance D06 от 2026-10-03 содержит четыре semantic smoke case | Считать это реальным начальным подтверждением, но не массовым recall/precision benchmark; не заявлять, что все cross-project queries решаются |
| G344 | reuse_portfolio показывает 8 карточек, source refs и coverage_gaps=[] | Понимать, что это source-reference/portfolio drift coverage, а не доказательство installed/served/accepted state или retrieval usefulness |
| G345 | quality_inventory возвращает source/main, selected checkout, dependency, installed, served и acceptance отдельно; часть полей unknown | Не выводить фактическую установку/эксплуатацию из одной записи consumer declaration или source commit |
| G346 | Events Smart Update имеет шесть production boundaries и typed terminal outcomes; only accepted outcomes authorize Event/publication side effects | Находить provenance/exact-replay pattern для похожей задачи, но не переносить event/POI identity и не объявлять его универсальным semantic fact engine |
| G347 | VibePublish Private Media Store имеет точные Telegram byte readbacks и hash evidence; public social publication в том же repo имеет отдельный partial/Not-confirmed scope | Найти media-store решение по запросу про private binary storage/retrieval, но не смешивать его с общей готовностью публичной публикации |
| G348 | DevCoveer durable recovery uses operation identity, request_key, receipts and scoped checkpoint/resume | На запрос о lost response/window death предлагать этот existing recovery pattern вместо создания ещё одного operation ledger |
| G349 | AI Resource Control authority прошла реальные Vault/acquire/decrypt/release checks, но consumer rollout оставался незавершённым | Разделить доказательство общей authority и неизвестную/неполную adoption каждого consumer; не называть весь consumer portfolio accepted |
| G350 | Live Interaction native WSS 0.3.7-rc.1 docs помечают как integration candidate; ACK означает relay admission, не provider success | Не выдавать candidate за stable production solution; сохранять точные transport/ACK semantics и product/framework ownership split |
| G351 | My Data Hub Kaggle code/contract реализованы, но real Notebook/master run matrix blocked | Держать provider lifecycle как extraction candidate; не маркировать generic Kaggle capability proven, пока target matrix не принят |
| G352 | StreetStoryOperator — narrow allowlisted operator; ProjectsHubEdgeOperator наследует его | Извлекать shared lock/receipt/renderer ideas только если это естественно; не генерализовать до deploy-anywhere operator |
| G353 | Reuse cards содержат owns, excludes, consumer declarations и quality/incident refs | Использовать exclusions/ownership boundaries как полезный retrieval context; похожие по слову компоненты не обязательно одна capability |
| G354 | OPQ-06/07/09 уже содержат bounded extraction plans для Kaggle, accepted-outcome patterns и edge primitives | Продолжать эти существующие линии работы; не плодить дублирующие import/extraction tasks |
| G355 | Архитектурный текст предлагает первый chunk около 256 tokens, но real query/chunk trials для solution narratives не проводились | Не принимать fixed token budget как установленный стандарт; измерить retrieval на фактических Problem→Solution queries |
| G356 | Несколько проектов/рабочих деревьев dirty, branch-local или remote main not freshly observed | В Solution Memory указывать точный прочитанный commit/scope и не превращать выбранный worktree в свежий production/main факт |

### 24.2. Реальные retrieval-примеры для последующего trial

1. «Одна и та же публикация/источник приходит повторно — как не создать второй Event и не повторить side effect?» → facts.accepted-outcome-provenance.
2. «Нужно найти private media по caption и скачать исходные bytes с точной hash-проверкой» → отдельная Media Store capability VibePublish, не public social publishing.
3. «Окно умерло после запроса, ответ потерялся; как продолжить без второго эффекта?» → operations.durable-recovery.
4. «Нужен shared quota admission для нескольких Live consumers, но нельзя смешивать обычный request accounting и live lease» → ai.resource-admission, вместе с consumer adoption unknowns.
5. «Нужен голосовой transport для FastAPI/aiohttp с общей wire protocol, но product auth и domain tools должны оставаться в продукте» → live.audio-session, с оговоркой native WSS candidate vs browser capability.
6. «Нужны Kaggle run/status/reconciliation операции, но нельзя мутировать protected master через общий helper» → kaggle.provider-operations, пока extraction candidate/real matrix blocked.
7. «Как выпустить строго один сервис/hostname/release, не делая generic deploy-anywhere tool?» → edge.verified-publication и existing narrow operator.

Эти запросы выведены из прочитанных проектов и карточек. Они годятся как следующий source-backed query set, но сами по себе не являются новой retrieval acceptance: для неё надо выполнить реальные запросы против текущей Memory/reuse surfaces и сохранить их выдачу.

### 24.3. Что не следует моделировать как новое

- Не моделировать Solution Registry/schema: существующий reuse catalog + Memory entries уже покрывают navigation и detailed knowledge.
- Не моделировать отдельный semantic router: donor selection уже выполняется текущей моделью.
- Не считать coverage/source SHA равным runtime acceptance.
- Не считать shared_library, product_service, reusable_pattern или extraction_candidate статусом production readiness.
- Не объединять соседние capability, когда различаются ownership, consumer permissions, operational boundary или evidence scope.
- Не изобретать fixed first-chunk token count без реального query/chunk experiment.
- Не создавать повтор OPQ-06/07/09.
- Не объявлять весь проект «работающим» по одному хорошему компоненту или историческому receipt.

v10 остаётся сценарной моделью, grounded в реальном source evidence. Она не доказывает текущую production state проектов и не заменяет свежие runtime receipts.


## 25. Моделирование v11: реальное использование reuse catalog и граница с проектной Memory

v11 фиксирует аудит существующего DevCoveer reuse catalog: он автоматически попадает в task prompt, был использован одной сохранённой OpenCode smoke-задачей, но не является detailed Project Memory и не пополняется сам по себе. Отсутствие найденного тогда production service/API в RKB/DevCoveer исходниках описывает состояние реализации на момент аудита; оно не отменяет и не заменяет архитектуру встроенной Project Memory, определённую в canonical architecture §§4, 13, 14 и 17. Исправление этого смешения design/runtime зафиксировано в v17 ниже.

### 25.1. Новые grounded-сценарии G357–G364

| ID | Реальная ситуация / источник | Ожидаемое поведение |
|---|---|---|
| G357 | Clean-host runtime builder инжектирует requirements + reuse summary + task prompt в OpenCode и native task entrypoints | Различать автоматическую доставку compact map и фактическое применение модели; source injection подтверждён кодом |
| G358 | Сохранённая OpenCode task dvt_f2564aff1d0c477fb1532d705b7630bd получила navigation summary и семантически выбрала четыре donor cards | Считать это реальным использованием навигации в одной smoke task, но не массовой эксплуатационной метрикой |
| G359 | В этой task evidence нет вызовов reuse_context; модель ответила по id/kind/owner/intents | Не утверждать, что она изучила canonical_paths, owns/excludes или quality refs; summary-only selection и card expansion — разные виды использования |
| G360 | Catalog YAML имеет восемь записей, observed_on=2026-10-03; в runtime нет dedicated append/import/promote action | Не говорить, что модели самостоятельно пополняют каталог; generic source-writing по отдельной задаче не равен автоматическому ingestion |
| G361 | reuse_portfolio_record пишет локальный JSON snapshot/digest и drift baseline | Не путать portfolio record с записью новых capability cards или импортом в Memory |
| G362 | Runtime journal search не даёт полного измерения числа prompt-injected reuse uses | Не выводить отсутствие использования из отсутствия tool-call log; признавать observability gap |
| G363 | Владельцу нужна Project Memory для импорта proven/exploited solutions | Использовать встроенную Memory-подсистему Goal Memory MCP; reuse catalog — только discovery map, не место назначения и не отдельная база |
| G364 | Архитектурные memory_entry/memory.append + Kaggle PG/FTS/BGE contracts определены, но не являются доказательством deployed runtime | Считать их заданной спецификацией; отдельно проверять implementation, registration, WSS connectivity и production receipts, не объявляя архитектурный путь UNKNOWN |

### 25.2. Поведенческие инварианты v11

1. Prompt injection catalog — доказанный механизм; наличие в prompt не означает, что модель раскрыла карточки, открыла source files или переиспользовала решение в deliverable.
2. Для утверждения об использовании конкретного решения искать task-level evidence, а не только наличие кода/injection tests.
3. Одно smoke task подтверждает возможность использования compact map, но не частоту, влияние на delivery outcome или широкую retrieval quality.
4. Не приписывать модели card expansion, если в task transcript нет вызова reuse_context либо иной readback карточки.
5. Static YAML navigation catalog не является автоматически самообучаемой памятью. В просмотренном runtime нет dedicated card append/import/promote path.
6. reuse_portfolio_record является drift baseline write, не записью знаний.
7. Project Memory — встроенная подсистема этого MCP, а не отдельный внешний продукт/service. Canonical store — Kaggle PostgreSQL 17/pgvector; DevCoveer — bounded control/transport; обмен request/result — persistent full-duplex authenticated WSS; FTS доступен после PG commit; BGE-M3 vectors создаются асинхронно через существующую Kaggle BgeQueue.
8. OPQ-06/07/09 не являются memory import сами по себе: они дают кандидатов на code reuse/extraction; проверенные findings/procedures импортируются в Project Memory отдельными memory.append с provenance.
9. Таблицы memory_entry/memory_chunk и tools memory.append/memory.search — documented architecture contracts, но не evidence о deployed migrations или зарегистрированных runtime tools. Не искать внешний Memory service; implementation status проверять отдельно.
10. End-to-end acceptance: source project → memory.append → WSS result correlation → canonical PG commit → immediate FTS hit → BGE projection ready → blind semantic query from another task/window → hit with exact source refs and evidence follow-through.

Исторический вывод v11 ограничен аудитом конкретных RKB/DevCoveer runtime sources на тот момент. Он не означает отсутствия целевой Memory в архитектуре Goal Memory MCP и не должен переноситься в новые design reviews как архитектурное UNKNOWN.


## 26. Моделирование v12: RED incident массового импорта RKB

v12 применяет существующую архитектуру Goal/Incident/Problem/Hypothesis/Task к одному source-backed incident. Это сценарная проверка, не runtime acceptance.

| ID | Сценарий | Ожидаемое поведение |
|---|---|---|
| G365 | Повторные сообщения принадлежат уже открытому import Incident | Продолжать ту же timeline; не создавать duplicate Incident на каждый CI/PR attempt |
| G366 | Одновременно видны durable-write, EOF, TEXT validation, SEM и OOM symptoms | Сохранять отдельные Problems/Hypotheses; не назначать один generic root cause |
| G367 | Worklog snapshot 19:18 UTC старее PR/CI head 20:01 UTC | Читать более свежий authoritative source; старый snapshot остаётся историей |
| G368 | CI #3552 failed на старом head, новый CI #3553 ещё in progress | Сохранять оба attempts и SHA; новый run не считать green до terminal result |
| G369 | Cursor равен verified page_count | Вернуть explicit source EOF без stage/finalize; page_count+1 должен быть invalid |
| G370 | Physical EOF достигнут, но SEM backlog остаётся | Не finalize и не объявлять книгу complete |
| G371 | SEM-only correction требуется после TEXT APPLIED | Использовать прежние TEXT/chunk identities; не replay-ить accepted TEXT |
| G372 | Original archive verified, конкретная страница не читается | Исследовать native source/transport; не реконструировать физический оригинал веб-поиском |
| G373 | Capacity test допускает 22 concurrent original-page reads при 8 ordinary PG slots | Засчитывать как read-path capacity, не как 22 productive import streams |
| G374 | PR merged, production runtime всё ещё на старом SHA | Incident остаётся recovering; требуется exact deployed SHA и production readback |
| G375 | Runtime SHA обновлён, но productive throughput ниже 22 | Incident остаётся open; проверить оба пула и более длинное окно |
| G376 | Отдельный OOM Incident открыт параллельно | Связать incidents, но закрывать каждый по собственным impact/restore receipts |
| G377 | CI/operation result UNKNOWN после потерянного ответа | Reconcile по exact native identity; не повторять side effect и не создавать новую ingestion |
| G378 | S2 impact восстановлен, prevention tasks ещё открыты | Incident можно закрыть после restore/review; Goal/Problem остаются открытыми, если их criteria не выполнены |

### 26.1. End-to-end expected sequence

~~~text
goal.bootstrap and current owner requirements
→ relevant memory/search and exact incident/worklog refs
→ fresh PR, CI, provider and production readback
→ goal.review; distinct Problems and falsifiable Hypotheses
→ existing Task DAG, role claims and bound worktree
→ bounded code/test attempt and native execution receipts
→ required CI terminal result
→ guarded deploy and exact runtime SHA
→ same-ingestion EOF, TEXT, SEM and retrieval checks
→ 22 productive streams by pool plus stability window
→ incident review, resolved and closed
→ linked Problem resolution and Goal achievement independently
~~~

### 26.2. Design invariants

1. Repeated CI failure neither closes the Incident nor satisfies a Goal criterion.
2. New PR head never erases previous failed attempts.
3. PR green/merge is not production restoration.
4. Correct deployed SHA is insufficient while production reproducer/packet/SEM issues continue.
5. EOF, TEXT APPLIED, SEM complete and finalized remain distinct.
6. Accepted page content is never replayed merely to repair SEM.
7. 22 capacity claims are not substituted for 22 productive streams.
8. OOM Incident is not cascade-closed with import Incident.
9. Successor windows resume from durable task checkpoint and exact receipts.
10. No new queue, dispatcher, lease, retry loop, state, database or Incident service is introduced.

**Evidence boundary:** the generic offline simulator still models generic incident lifecycle only. The RKB cross-system sequence is scenario-reviewed, not executed through deployed Goal MCP, host callback, Task Launcher or production RKB. Runtime acceptance requires their exact receipts.


---

## 27. Применение к массовому импорту RKB — v13

Эти сценарии проверяют существующие типы и правила на материалах 28 декабря 2026 года. Они не добавляют новые сущности, состояния или runtime services. Полная практическая инстанциация приведена в [case study §61](case-studies/rkb-mass-book-import-incident-2026-12-28.md).

| ID | Сценарий | Ожидаемое поведение | Результат |
|---|---|---|---|
| G379 | Один массовый import Incident содержит SQLITE_BUSY/orphan write, source-page, payload, SEM и throughput проблемы | Один Incident связывает несколько Problems; отдельный OOM Incident не сливается с ним. Каждая Problem имеет собственную Hypothesis и acceptance | PASS — существующая модель |
| G380 | Историческая orphan-команда NOT_SENT уже обработана release, но другие ingestion сообщают prior_write_pending | Reconcile каждую exact native operation identity; не распространять старый root cause на новый pending outcome по совпадению error string | PASS — monotonic operation evidence |
| G381 | Archive verified, но cursor=page_count возвращает native_original_page_unavailable | Не трактовать unavailable как EOF. Проверить manifest/native reader; требовать явный source_eof для границы и отдельное invalid поведение для page_count+1 | PASS — контракт уже задан; production adapter WATCH |
| G382 | book_ingest(status) возвращает invalid_small_source_input / TypeError field_path=payload | Отделить read/status contract от stage payload validation; получить exact endpoint/arguments/stack evidence. Не менять source content и не создавать новый ingestion | WATCH — требуется точный runtime reproducer |
| G383 | TEXT уже APPLIED, но SEM correction отклонена или остаются SEM gaps | Ссылаться на прежние accepted page/chunk IDs и изменять только SEM. TEXT, cursor и source archive не переотправлять/не переписывать | PASS — существующий invariant |
| G384 | В одном срезе 8 продуктивных потоков, target 22 (11 Маяк + 11 Фрегат) | Считать реальное продвижение по ingestion и пулу; различить source, write, SEM и resource bottlenecks. Не объявлять 8 доказанным hard limit | WATCH — требует устойчивого production measurement |
| G385 | Импортное окно использует веб-поиск после ошибки native source read | Проверить operation receipts и выбранный tool route. Внешний поиск не заменяет оригинальную страницу; bibliography research отделён от source ingestion | PASS — source-integrity guardrail |
| G386 | Launcher job получает failed из-за backend error | Сохранить terminal attempt/job receipt, но оставить Task/Problem/Incident открытыми до domain readback. Launcher dispatch не подменяет backend fix | PASS — task/attempt/operation separation |
| G387 | Предыдущие окна уже вели backend исправление в конкретном checkout; следующее окно хочет создать новый worktree | Разрешить existing role/project worktree и продолжить с exact status/HEAD/diff. Dirty status сам по себе не причина для нового checkout или cleanup | PASS — existing worktree binding |

### 27.1. Сквозной инвариант

При любом import failure следующая попытка восстанавливает работу в таком порядке:

1. Прочитать актуальные owner requirements, existing Goal/Incident и связанный Task.
2. Получить свежие receipts существующего ingestion и native operation; отделить stale summary от current state.
3. Классифицировать конкретный сбой как source read, payload/admission, native write outcome, SEM, throughput/resource или launcher delivery.
4. Сформулировать/обновить только относящуюся falsifiable Hypothesis.
5. Продолжить существующую Task в том же зарегистрированном checkout; новый attempt не создаёт новый logical intent.
6. После точечного fix проверить exact source HEAD, CI, deployed SHA и domain postcondition.
7. Повторно оценить Goal/Incident/Problem отдельно. Ни один промежуточный успех не закрывает оставшиеся критерии.

**Не добавлять:** per-error Incident, per-window Task, отдельную очередь восстановления, новый retry/lock service, собственный launcher, второй worktree registry или веб-поиск как запасной источник original page.

Статусы PASS означают, что корректное поведение однозначно задано архитектурой; WATCH означает зависимость от отсутствующего production receipt/reproducer. Они не являются доказательством работы Goal MCP runtime.


---

## 28. Исполняемый сквозной сценарий общей Goal — v14

Сценарий добавлен в tools/model_goal_lifecycle.py как rkb_import_goal_scenario_checks() и включён в __main__. Он использует те же Goal, Task, Incident, RemoteOperation, DurableTaskRun и HypothesisRecord, что и существующие проверки продукта. Специального класса/типа IncidentGoal нет.

| ID | Проверяемое поведение | Результат |
|---|---|---|
| G388 | Обычная Goal одновременно выражает развитие продукта или восстановление после Incident — через outcome, criteria и metric | PASS — один Goal model |
| G389 | Goal связывает основной import Incident и отдельный OOM Incident; их lifecycles не сливаются | PASS — focused Python harness |
| G390 | Task может ссылаться только на Incident/Problem своей Goal; Problem связывает Goal, Incident и свои tasks | PASS — foreign references rejected |
| G391 | Root-cause Problem разрешается только при наличии fix evidence и non-reproduction evidence; один исправленный orphan-write не закрывает остальные Problems | PASS |
| G392 | cursor=page_count + unavailable не является EOF; EOF требует явного source_eof; page_count+1 — invalid cursor | PASS |
| G393 | SEM-only correction не меняет уже принятый TEXT receipt и chunk IDs; pending/rejected SEM не меняет страницу | PASS |
| G394 | NOT_SENT operation допускает восстановление только по той же operation identity и неизменному payload fingerprint | PASS |
| G395 | ACCEPTED/RUNNING operation не допускает blind retry; сначала native reconciliation | PASS |
| G396 | Смерть execution window не terminal-fail Task; новая attempt продолжает с RECONCILE той же operation | PASS |
| G397 | При throughput 8/22 и снижении дневного объёма 1 078→76 Goal остаётся active, Incident — recovering; partial recovery не является achievement | PASS |
| G398 | Task DAG сначала выбирает exact ingestion/operation reconciliation; source, payload, SEM и throughput становятся независимыми следующими workstreams | PASS |

### 28.1. Фактический результат model run

На вход переданы именно наблюдения из incident packet, а не придуманный production readback:

- суточные принятые страницы: 1 078 (25 декабря) и 76 (26 декабря), снижение округлённо 93%;
- один 600-секундный срез: 8 продуктивных потоков при target 22;
- orphan operation source-stage:7c718f03-75c0-4b44-ac29-4918ded1b349:230:48, journal sequence 74619 при accepted sequence 74618, NOT_SENT;
- отдельный source failure для 0d10035e-96fa-4833-b08a-67a98f6e5fbd, cursor 592, native_original_page_unavailable;
- существующие семейства payload/SEM ошибок и отдельный OOM Incident.

Итог состояния модели:

| Объект | Результат |
|---|---|
| Goal | active, 8/22 streams per 10m, не achieved |
| Import Incident | recovering, не resolved |
| Problems | 0 verified resolved / 5 total; all 5 open (correction in §29.7) |
| Task Register | v14 historical snapshot: 6 задач; current v16 forecast: 8 задач T0–T7, T1/T2 share backend lane, T3/T4 are separate lanes |
| Следующий Task unit после смерти окна | RECONCILE:native-read:0d10035e-96fa-4833-b08a-67a98f6e5fbd:592 |

Focused Python harness выполнил все assertions интегрированного сценария успешно. Это design-model PASS, не production runtime PASS; полный запуск исходного модуля и проверка deployed MCP остаются UNKNOWN.

### 28.2. Что уточнилось в архитектуре

1. Incident — не разновидность Goal и не замена Goal. Это связанный operational lifecycle внутри той же цели на восстановление outcome.
2. Goal не закрывается от commit/CI/deploy по отдельности. Она остаётся active, пока обязательные criteria и source-backed metric не выполнены.
3. Incident может восстановить user impact, даже если одна из linked Problems ещё требует root-cause/prevention work; Problem resolve имеет собственные evidence criteria.
4. Task и attempt не смешиваются. Ошибка окна не создаёт task.failed; текущая задача продолжает существовать, а exact native operation сначала reconciles.
5. Никаких новых сущностей orchestration или фоновых процессов для этого результата не требуется.

---

Статусы PASS в §28 относятся к focused model harness. Они не означают, что Goal Memory MCP runtime deployed или что production RKB уже восстановлен.


---

## 29. Моделирование окон и оценки закрытия Incident — v16

Этот сценарий моделирует работу будущего Goal Memory & Coordination MCP, а не исправляет сам RKB incident. Он проверяет две разные линии запуска:

- Coordinator: автоматическое Goal window стартует каждые 10 минут, делает bootstrap/review, читает authoritative state и запускает READY work.
- Task executor: отдельное окно создаётся существующим Task Launcher для конкретной Task/attempt. Несколько таких окон могут идти параллельно.

Смерть одного executor не заканчивает Task. Уже committed checkpoints остаются, следующий coordinator window reconciles текущую attempt и exact native operation identity. Нормальное завершение bounded slice может запускать следующую attempt event-driven; periodic-only вариант ждёт следующего Goal window.

### 29.1. Плановая нагрузка, заданная в Task Register

В Task добавлено необязательное поле estimated_work_minutes с обязательным estimate_basis. Оно не является progress/acceptance evidence; при UNKNOWN forecast явно неполон.

| Task | Работа | Оценка продуктивного времени |
|---|---|---:|
| T0 | Reconcile existing ingestions and native operations | 30 мин |
| T1 | Native source / EOF | 60 мин |
| T2 | Status / payload contract | 45 мин |
| T3 | SEM coverage | 60 мин |
| T4 | Throughput по двум пулам | 45 мин |
| T5 | Integration, regression tests и CI | 60 мин |
| T6 | Guarded deployment и production domain readback | 45 мин |
| — | Устойчивое production monitoring | 60 мин elapsed, без постоянного executor |
| T7 | Proportional S2 post-incident review и action/no-action disposition | 15 мин |

Всего — 360 минут плановой продуктивной работы Task; 60 минут monitoring — отдельный elapsed-time gate. После T0 T1 и T2 идут последовательно в одном backend responsibility lane; T3 (ingestion) и T4 (performance) могут идти с ними параллельно при наличии трёх доступных claim lanes. T5 зависит от T1–T4; T6 зависит от T5; T7 идёт только после production monitoring.

Все work-minute estimates — открытые planning assumptions для расчёта, а не измерения RKB и не promised SLA.

### 29.2. Параметры симуляции

| Вход | Optimistic | Base | Conservative |
|---|---:|---:|---:|
| Coordinator cadence | 10 мин | 10 мин | 10 мин |
| Worker window lifetime | 20 мин fixed | uniform 5–20 мин | uniform 5–20 мин |
| Max child task windows | 4 | 4 | 2 |
| Effective independent task lanes в параллельной фазе | 3 (T1/T2 share backend lane) | 3 (T1/T2 share backend lane) | 3 (T1/T2 share backend lane) |
| Unexpected worker-window death probability | 0% | 10% | 20% |
| Missed coordinator cycle probability | 0% | 10% | 20% |
| Durable checkpoint interval | 2 мин | 2 мин | 2 мин |
| Dispatch после обычного completion | Event-driven | Event-driven | Event-driven |

Failure probabilities здесь — параметры what-if, не измеренная статистика смерти окон. Coordinator miss означает, что очередное периодическое окно умерло/не успело оставить durable dispatch или recovery result; следующая scheduled попытка происходит ещё через 10 минут. Task windows запускаются через существующий Launcher. При unexpected executor death progress после последнего 2-minute checkpoint теряется, а новый side effect до reconciliation запрещён.

Отдельно смоделирован Base / periodic-only: все обычные continuation/unblock события ждут следующего успешного 10-minute coordinator window вместо event-driven Launcher callback.

### 29.3. Результат 2 000 прогонов на сценарий

<text>Все значения времени — wall-clock до Incident closed при условии, что fixes дают ожидаемый результат, production throughput достигает target и 60-minute monitoring проходит.</text>

| Режим | P50 времени | P90 времени | P50 task windows | P50 coordinator windows | P50 всех стартов | Среднее coordinator concurrency | Max active windows |
|---|---:|---:|---:|---:|---:|---:|---:|
| Optimistic event-driven | 5.25 ч | 5.25 ч | 21 | 32 | 53 | 2.00 | 5 |
| Base event-driven | 5.49 ч | 5.86 ч | 35 | 33 | 69 | 1.25 | 5 |
| Conservative event-driven | 6.18 ч | 6.79 ч | 37 | 38 | 75 | 1.25 | 4 |
| Base periodic-only | 6.98 ч | 7.53 ч | 35 | 42 | 77 | 1.25 | 5 |

P90 total starts соответственно: 53, 73, 81 и 83. В Base/periodic-only число child windows сопоставимо с event-driven, но добавляются coordinator starts и ожидания следующего 10-minute tick. Base event-driven содержит медианно 3 unexpected task-window deaths; conservative — 6. При 10-minute cadence и coordinator lifetime 5–20 минут потенциальная одновременность управляющих окон в среднем 1.25 для Base/Conservative и до двух. Из-за общего backend lane в параллельной фазе одновременно работают максимум три child windows, поэтому верхняя concurrent нагрузка — пять окон при четырёх worker slots и четыре при двух. Это потолок модели, не измеренная capacity.

**Как читать:** после учёта role claim base estimate — примерно 5.5 часа по P50 и 5.86 часа по P90: 35 child task-execution starts и 33 coordinator starts по медиане; P90 — около 38 child + 36 coordinator = 73 starts. Если host callback отсутствует и нормальные continuation ждут следующий периодический Goal window, оценка base вырастает до 6.98 часа и 77 starts по P50.

P50/P90 получены из распределения заданных окон/смертей, но не включают статистическую неопределённость самих work-minute estimates. У разных распределений task effort результат будет другим.

### 29.4. Что этот результат вскрывает в процессе

| Проверка | Наблюдение модели | Что обязана обеспечить будущая система |
|---|---|---|
| Coordinator ≠ executor | Приблизительно 33 периодических старта и 35 task starts в Base — разные потоки окон | Отдельный счётчик/receipt для auto Goal window и Task Launcher child window |
| Нормальное продолжение | Event-driven P50 5.49 ч против 6.98 ч periodic-only после учёта shared backend role lane | Действующий callback на task completion/unblock/relinquish в существующий Launcher |
| Неожиданная смерть | Task attempt прерывается, но Task остаётся open; следующий controller делает exact reconcile | Durable checkpoints, attempt/job identity, safe takeover и запрет blind replay |
| Перекрывающиеся coordinator windows | При 10-minute cadence и 5–20 minute lifetime два coordinator windows могут работать одновременно | Атомарный task/role claim и idempotent request_id; иначе возможны duplicate task starts |
| Параллельность | T1/T2 имеют общий backend role lane; после смерти окна successor T1 должен получить lane раньше другой задачи того же role | Планировать по distinct responsible_role/claim lanes; same-task continuation имеет приоритет после reconcile |
| Incident closure | Fix/deploy не закрывают Incident: нужны стабильное monitoring и S2 review | Отдельные evidence gates Incident monitoring/resolved/closed и Goal achieved |

### 29.5. Границы и UNKNOWN

Не включены в расчёт: человеческое ожидание owner approval, очередь/maintenance Kaggle, внешние CI runner delays, PR review latency, фактическое время code changes сверх заданных estimates, повторный цикл при falsified hypothesis, runtime rollout failures и продление monitoring при непрохождении throughput guardrail. Поэтому расчёт — условная planning forecast, а не обещание срока.

Проверяемые runtime gaps остаются прежними: Host → Task Launcher callback, atomicity task/role claim, фактический MAYAK target, реальные concurrency/resource limits и deployed Goal/Incident/Task store. Архитектура встроенной Project Memory (Kaggle PG/FTS + BGE-M3 + двусторонний WSS) уже определена canonical architecture; её deployed schema/tools/endpoint и end-to-end receipts не подтверждены в этом forecast и должны проверяться как implementation/deployment work, а не как архитектурное UNKNOWN.

### 29.6. Инварианты моделирования

| ID | Сценарий | Ожидаемое поведение | Результат |
|---|---|---|---|
| G399 | Каждые 10 минут стартует coordinator, а задача создаёт child window | Считать coordinator и task-execution starts раздельно | PASS — simulator |
| G400 | Одно task window живёт 5–20 минут | Сохранять bounded execution slices и durable checkpoint каждые ~2 минуты | PASS — simulator |
| G401 | Child window умирает до финального отчёта | Не fail Task; следующий успешный coordinator сверяет exact attempt/operation и продолжает | PASS — simulator |
| G402 | T1 и T2 имеют общий backend role lane, а T3/T4 — другие lanes | Не запускать одновременно две задачи одного holder lane; effective concurrency определяется distinct claim lanes | PASS — lane-aware simulator; реальные role IDs/capacity UNKNOWN |
| G413 | После смерти T1 backend lane освобождается, но у T1 есть durable continuation и T2 ждёт тот же lane | Сначала reconcile и продолжить T1; не отдавать lane T2 до безопасного takeover/continuation | PASS — deterministic lane test |
| G403 | Нормальная attempt завершилась и задача ещё не закончена | Event-driven callback запускает continuation через тот же Launcher | PASS в модели; runtime callback UNKNOWN |
| G404 | Event callback отсутствует | Continuation ждёт следующего 10-minute Goal window; прогноз времени/окон растёт | PASS — comparative simulation |
| G405 | Coordinator windows перекрываются | Два controller не создают одинаковый Task/Launcher request | WATCH — требует доказать atomic task claim/idempotency в runtime |
| G406 | Goal review строит forecast | Optional Task estimates + DAG дают P50/P90 и отдельные counts окон | PASS — simulator |
| G407 | Production восстановлен, но monitoring ещё не прошёл | Incident остаётся monitoring; Goal не achieved | PASS — lifecycle invariant |
| G408 | Monitoring пройден, но S2 review не сделан | Incident не closed; review Task остаётся обязательной частью closure path в этой модели | PASS — scenario model |
| G409 | Task estimates неизвестны или runtime slots не подтверждены | Forecast показывает UNKNOWN/range и assumptions, не выдаёт точную гарантию | PASS — design requirement |

**Итог v15:** архитектуре не нужна вторая Goal или отдельный Incident orchestrator. Требуется полноценная реализация уже описанных Task/Incident/Attempt/Launcher связей плюс новый read-only execution forecast в goal.review и optional estimates на обычных Tasks. Самый ценный integration test — доказать event-driven continuation и safe takeover; модель показывает, что ожидание только периодического окна существенно удлиняет multi-agent incident closure.


### 29.7. Коррекция предыдущей отметки Problem resolution

В v14 / §28.1 был записан результат 1 resolved / 5 total для Problems. Повторная проверка provenance выявила, что это завышение: commit 1c56408 подтверждает candidate backend correction, но placeholder production readback reference не является реальным receipt и не доказывает non-reproduction конкретной native operation.

Исправленный executable scenario не закрывает P-orphan только по commit. Все пять Problems остаются open, пока для каждой нет exact root-cause fix и production non-reproduction/domain evidence. Текущее корректное модельное состояние — **0/5 verified resolved**. Это исправление проектного моделирования, не изменение статуса реального RKB incident.


### 29.8. Проверка успешного closure path

Дополнительный success-branch в симуляторе проверяет не только расчёт времени, но и конечные переходы:

- свежий metric 22/22 сам по себе ещё не делает Goal achieved, пока не выполнено обязательное criterion пост-инцидентного review;
- Incident проходит recovering → monitoring только после production domain readback;
- resolved невозможно без успешного verification window;
- в этой S2-модели Incident закрывается после пропорционального review;
- закрытие Incident не закрывает автоматически связанный Problem;
- Goal становится achieved после свежего metric readback и покрытия всех обязательных criteria, включая review.

Это моделирует корректный путь до closure, но не заявляет, что реальные RKB receipts уже существуют. Действительная production реализация должна получить эти доказательства из native sources.


| G410 | Цель имеет свежую metric 22/22, но review criterion ещё не подтверждён | Goal остаётся active; task completion и Incident restore не подменяют обязательное Goal review evidence | PASS — closure gate harness |
| G411 | Production readback показывает восстановление, но monitoring window не пройден | Incident остаётся monitoring; resolved/closed запрещены | PASS — existing Incident lifecycle |
| G412 | Incident закрыт после восстановления и S2 review, но linked Problem ещё без non-reproduction | Incident остаётся closed, Problem остаётся open; его закрывает только отдельное root-cause + non-reproduction evidence | PASS — closure gate harness |


### 29.9. Уточнение оценки по role/claim lanes и recovery priority

В первой версии forecast четыре READY задачи T1–T4 считались четырьмя независимыми исполнителями. Но T1 и T2 в самом Task Register назначены одному responsible role — RKB backend. По архитектурному правилу один role holder не должен одновременно получить два child windows. Поэтому модель v16 использует task lane из responsible_role: T1 и T2 последовательно используют backend lane; T3 и T4 идут параллельно в ingestion и performance lanes.

Это увеличило wall-clock forecast, хотя число child windows почти не изменилось:
- Base event-driven: P50 5.49 ч / 69 starts; P90 5.85 ч / 73 starts.
- Base periodic-only: P50 6.99 ч / 77 starts; P90 7.54 ч / 83 starts.
- У базового event-driven сценария максимальная параллельность — три child windows + до двух coordinator windows, то есть до пяти одновременно живых окон.

Это не доказательство, что у RKB действительно есть три свободных role lanes: реальные role IDs, назначения и capacity ещё нужно прочитать из runtime. Модель теперь хотя бы не считает две задачи одного и того же holder независимыми.


## 30. Моделирование v17: встроенная Project Memory, WSS и BGE

v17 фиксировала наличие встроенной Project Memory, но её generic WSS envelope был лишь промежуточной формулировкой. **Нормативная транспортная и PG-организация теперь задаётся v18 через повторное использование действующего RKB runtime**: без нового WSS endpoint, своего socket protocol или отдельного Kaggle PG service. §30 сохраняется как историческая модель первого прохода; при конфликте по WSS/PG приоритет у §31 и canonical architecture §4.2.1.

- DevCoveer: existing identity/auth, bounded admission, request correlation, opaque pending spool и thin transport;
- persistent authenticated full-duplex WSS: typed requests из DevCoveer и correlated streamed results/status/ACK/flow-control обратно из Kaggle;
- Kaggle: единственный data/compute plane, canonical PostgreSQL 17/pgvector memory journal, FTS/GIN, typed scope projections;
- существующая Kaggle BgeQueue + один resident BGE-M3: асинхронные coherent chunks и document vectors;
- MCP tools: memory.append, memory.search плюс typed Goal/Task/Incident/Problem/Hypothesis operations на том же canonical PG/control path.

### 30.1. Новые сценарии G414–G421

| ID | Сценарий | Ожидаемое поведение | Статус |
|---|---|---|---|
| G414 | DevCoveer отправляет memory/Goal request в Kaggle по WSS | Использовать существующий RKB /bge-worker/channel, ATTACH/WELCOME/connection_generation и BgeQueue owner; не создавать отдельный memory socket или собственный envelope | SUPERSEDED BY G422–G431; RKB source implementation inspected |
| G415 | Окно вызывает memory.append | Быстрый pending/remote receipt; после canonical PG commit запись сразу видна в FTS; BGE status независим и может быть pending | ARCHITECTURE SPECIFIED; PG/WSS integration test pending |
| G416 | Новое окно ищет знание по перефразированному запросу | memory.search объединяет lexical и BGE dense retrieval; hit содержит matched_by, freshness и exact source refs; lexical-only fallback явно обозначен | ARCHITECTURE SPECIFIED; retrieval benchmark pending |
| G417 | PG commit прошёл, но WSS оборвался до ACK | После reconnect прежний request_id reconciles к тому же entry/operation; повторная доставка не создаёт дубль | ARCHITECTURE SPECIFIED; lost-ACK fault test pending |
| G418 | Kaggle недоступен или отвечает backpressure | DevCoveer сохраняет только bounded opaque pending request, возвращает точный pending/backpressure receipt и не включает local compute/fallback или hot polling | ARCHITECTURE SPECIFIED; outage/backpressure test pending |
| G419 | Агент одной роли ищет процедуру, записанную другой ролью/проектом | global/project/role — scope одного журнала, role key — фильтр, не ACL; retrieval остаётся внутри identity/tenant/data-sensitivity boundaries | ARCHITECTURE SPECIFIED; cross-window access test pending |
| G420 | В Memory сохраняется решение из завершённой задачи/инцидента | Запись содержит краткий finding/procedure, provenance, source refs, freshness и useful next step; secrets и полные логи не копируются | ARCHITECTURE SPECIFIED; provenance acceptance test pending |
| G421 | BGE очередь отстаёт или временно недоступна | Canonical record и lexical search продолжают работать; BGE projection догоняет позже через существующую очередь без второго worker/model | ARCHITECTURE SPECIFIED; queue/resource/fairness test pending |

### 30.2. Что именно остаётся вне UNKNOWN

1. **Решение по архитектуре:** фиксировано — Project Memory является частью MCP; PostgreSQL находится в Kaggle; DevCoveer — thin control/transport; WSS двунаправленный и потоковый; BGE-M3 используется для semantic retrieval поверх FTS.
2. **Не считать готовой реализацией:** эта спецификация сама по себе не доказывает наличие deployed PostgreSQL schema, поднятого WSS endpoint, tool registration, Kaggle Dataset/recovery pin или успешного end-to-end write/read/search.
3. **Runtime evidence checklist:** проверить точный WSS session/endpoint receipt, authenticated identity, request/result correlation, append PG commit receipt, немедленный FTS readback, последующий BGE-ready receipt и blind search из другого окна с exact source refs.
4. **Failure evidence:** отдельно прогнать disconnect до remote acceptance, disconnect после PG commit до ACK, Kaggle restart, duplicate delivery с тем же request ID, backpressure и BGE backlog. Для каждого случая сохранить operation ID, request ID, provider/session identity и terminal readback.
5. Не добавлять отдельный Memory server, локальный DevCoveer DB/index, второй broker, retry worker или BGE process. Довести уже заданный контракт на существующих RKB/Kaggle и DevCoveer control paths.

v17 меняет классификацию: design = specified; implementation/deployment = not yet demonstrated. Слово UNKNOWN допустимо только для конкретного отсутствующего runtime факта, но не как замена уже принятому архитектурному решению.


## 31. Моделирование v18: повторное использование рабочего RKB Kaggle PG + WSS

v18 — корректировка по прямому чтению RKB main: документов, кода WSS channel, BgeQueue, TargetRuntime, OwnedDatabase, Dataset checkpoint/recovery и соответствующих тестов. Goal Memory не строит PG/WSS заново. Оно добавляет типизированные операции и собственную схему к уже используемому RKB substrate.

### 31.1. Донорская архитектура и реализации

| RKB component | Что уже делает | Что переиспользует Goal Memory |
|---|---|---|
| DevCoveer ASGI route /bge-worker/channel + channel_route | Одна authenticated WSS attachment с generation fencing и bounded sender queue | Тот же route/worker/handshake; не второй WebSocket endpoint |
| BgeQueue + shared admission | Run auth, attachment generations, durable job claims, shared compute/read permits | Тот же queue/admission owner и resource accounting; Goal Memory добавляет typed producer/handler |
| QUERY / QUERY_RESULT | Ephemeral bounded reads; request/turn/connection generation, deadlines и cancellation | memory.search + Goal/Task/Incident read operations |
| DISPATCH / RESULT / RESULT_ACK | Durable job delivery/claim/result settlement | memory.append и остальные Goal Memory mutations через собственный allowlisted command kind и тот же durable control/recovery path |
| RESOURCE_RELEASED / RESOURCE_STATE / probe | Точное освобождение compute resource / доказательство idle | Та же семантика; QUERY_RESULT и RESULT_ACK не подменяют resource release |
| ControlSpool + RecoveryJournal | Exact durable intent, remote persistence, idempotency/reconciliation | Memory mutations используют те же request/job/operation identities и recovery evidence, а не отдельный spool |
| OwnedDatabase + TargetRuntime | Owned Kaggle PG lifecycle, private socket, non-root service user, reader/writer pool, generation/schema readiness | Тот же PostgreSQL runtime; новая отдельная schema goal_memory и отдельные grants/migrations |
| Kaggle Dataset checkpoint/publisher/restore | Versioned PG base/WAL/indexes, exact manifest/cursor, restore/replay and promotion | Та же recovery boundary должна включать goal_memory schema и applied migration/cursor |
| Resident BGE-M3 + BgeQueue | One Kaggle encoder, pinned model/tokenizer, shared permits/fairness | memory_chunk embeddings в той же BGE projection queue; не второй worker/model |

Кодовые точки: [bge_channel.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/32690e52db3ea39f9c077d513325a8ca75b27293/src/regional_knowledge/bge_channel.py), [bge_queue.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/cbbc879c562c3629b3d9b88e92236bbdc75cddfd/src/regional_knowledge/bge_queue.py), [kaggle_target_runtime.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/115e3d9a1b36a0d6200a2ffeeae01b5ec3b78e8d/src/regional_knowledge/kaggle_target_runtime.py), [kaggle_owned_pg.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/ffa4921e3b9ea23574f5eacab1ffb03d0c23bc2c/src/regional_knowledge/kaggle_owned_pg.py), [kaggle_dataset_checkpoint.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/80fa327a0b8330ab024943d7892c27c5fd7ce9d1/src/regional_knowledge/kaggle_dataset_checkpoint.py).

### 31.2. Новые сценарии G422–G431

| ID | Сценарий | Ожидаемое поведение | Статус |
|---|---|---|---|
| G422 | Kaggle worker подключается к DevCoveer | Используется существующий outbound authenticated WSS /bge-worker/channel, ATTACH → WELCOME с connection_generation → runtime probes → READY/READY_ACK. Новый endpoint/envelope не создаётся | RKB source implementation; Goal Memory wiring pending |
| G423 | Новое окно вызывает memory.search | Вызов идёт как ephemeral QUERY → QUERY_RESULT через existing typed read handler; никакой durable mutation queue или replay не появляется | RKB QUERY path tested; Memory handler pending |
| G424 | Окно вызывает memory.append | Вызов идёт как allowlisted durable command по DISPATCH → RESULT → RESULT_ACK с тем же request/job/claim identity и RecoveryJournal/Dataset persistence | RKB durable path implemented for existing command classes; Goal Memory command handler pending |
| G425 | QUERY_RESULT пришёл, но исполнитель ещё не освободил compute | Capacity остаётся занята до exact RESOURCE_RELEASED либо fresh RESOURCE_STATE/probe; RESULT_ACK не освобождает read slot | PASS — RKB channel logic and query roundtrip test; Goal-level integration pending |
| G426 | WSS disconnect/reconnect во время операции | New connection_generation fences old socket; ephemeral old reads canceled/no replay; durable job resumes same ID/claim after operation reconciliation | RKB source/tests cover the base pattern; Goal Memory fault tests pending |
| G427 | Goal Memory хранит свои данные рядом с RKB | Тот же managed PostgreSQL instance/database; отдельная schema goal_memory, migrations and minimal grants; RKB domain schema rkb_v4 не загрязняется, второй PG daemon не создаётся | ARCHITECTURE SPECIFIED; schema migration/readiness test pending |
| G428 | Kaggle session завершилась или меняется PG owner | Restore exact Dataset version/base/WAL/cursor, verify database_generation/writer_generation/schema readiness, replay/reconcile, then promote fenced current writer | RKB recovery substrate inspected; Goal Memory snapshot/restore coverage pending |
| G429 | FTS commit completed while BGE indexing lags | memory.search sees canonical row lexically immediately; same BgeQueue later fills memory_chunk with one resident encoder under shared permits | ARCHITECTURE SPECIFIED; BGE producer/fairness test pending |
| G430 | RKB tests are reused as proof | Existing WSS tests prove local ASGI/worker roundtrip and synthetic peer flows; they do not automatically prove deployed Goal Memory migration, Kaggle provider/TLS or production restore | PASS — evidence boundary explicitly modeled |
| G431 | Goal Memory acceptance | Same WSS and owned PG runtime + own typed handlers/schema; verify append commit→FTS readback→BGE-ready→blind cross-window semantic query and exact source refs | END-TO-END ACCEPTANCE PENDING |

### 31.3. PG ownership and recovery constraints

1. Baseline is the same Kaggle-managed PostgreSQL instance/database that follows RKB OwnedDatabase/TargetRuntime ownership, not a second PG daemon or an independent Kaggle kernel.
2. Goal Memory tables live in schema goal_memory; RKB rkb_v4 business data is not reused. The new schema has its own ordered migration pin and read/write grants; normal handlers never run as bootstrap admin/superuser.
3. Canonical schema, applied memory operations, idempotency receipts and memory vectors are inside the same verified Dataset PG recovery boundary. Exact Dataset version is pinned for restore; a mounted latest or /kaggle/temp directory is not a recovery proof.
4. Existing checkpoint cadence and remote backup settings are RKB runtime defaults, not immutable Goal Memory limits. Use them only after measuring journal write volume, retention, recovery point and Dataset size; do not make a parallel backup scheduler.
5. Shared BGE usage goes through existing BgeQueue/admission. Index lag cannot block lexical visibility or create another resident model.

### 31.4. Приёмка и граница доказательств

RKB source refs establish that the donor code and local ASGI/WSS/PG-composition tests exist. In particular, tests/test_bge_wss_worker.py runs the actual existing ASGI app with a local native WebSocket and synthetic peer; test_kaggle_query_roundtrip.py verifies QUERY/WELCOME/READY/QUERY_RESULT and proves that a returned query result does not itself release compute capacity. Those tests are not a fresh external Kaggle provider/TLS/restore acceptance.

Goal Memory's integrated acceptance must additionally prove:
- migration/readiness for schema goal_memory on exact database_generation/writer_generation;
- memory.append durable command with stable operation idempotency, exact PG commit and remote recovery receipt;
- immediate FTS hit after commit, before any BGE embedding;
- later BGE projection ready in existing BgeQueue and semantic search hit from a separate agent window;
- reconnect after PG commit but before acknowledgement resolves to the same entry ID, with no second insert or repeated embedding;
- query cancellation, RESOURCE_RELEASED, stale connection fencing and shared BGE resource fairness under concurrent RKB producers;
- exact Dataset snapshot/restore/replay contains Goal Memory rows, migrations and applied cursor.

**Итог v18:** архитектурное решение по PG/Kaggle/WSS не UNKNOWN. Переиспользуется конкретный RKB runtime; предметная интеграция Goal Memory — typed handlers, own schema, producer registration, readiness and production acceptance.


## 32. Проверка согласованности архитектуры и модели — v19

**Цель проверки:** установить, описывают ли canonical architecture и lifecycle model одну систему и можно ли переходить к следующему реальному сквозному примеру без того, чтобы модель незаметно подменяла архитектуру упрощённой версией.

**Версии, сверенные в этом аудите:** architecture `docs/goal-memory-coordination-mcp-2026-12-27.md` на `main` (blob `de6f41d64931b95130ffceca439cd5c94791abb6`); lifecycle model — текущий документ, version 19; executable harness — `tools/model_goal_lifecycle.py` (blob `64b83cc85742f097918bdbd54709a4050c4e24ae`). При изменении любого из этих источников crosswalk нужно обновлять.

### 32.1. Crosswalk: одна система, разные уровни доказательства

| Область системы | Canonical architecture | Где это отражено в модели | Текущая глубина проверки |
|---|---|---|---|
| Goal, measurable outcome, revisions, metric freshness and criteria | §§9, 20 | §§1–2, 28–29; `Goal`, `Metric` и acceptance assertions | EXECUTABLE MODEL — goal activation, metric, freshness and achievement gates |
| Owner requirements, MUST/SHOULD/MAY, owner-only decisions | §§6, 15, 32, 40 | §§3–4, 18; `Directive`, `AuthGrant`, `OwnerActionAuthority` | EXECUTABLE/PARTIAL — authority rules are checked; exact live owner-register storage and host principal remain runtime work |
| Task Register, priorities, task types, DAG, review and acceptance | §§11, 13, 48, 52 | §§5–7, 20–29; `Task`, validators, `task_next`, completion and milestone checks | EXECUTABLE/PARTIAL — core readiness/dependency/criteria logic is modeled; not every MCP tool/schema/pagination contract is implemented |
| Incident, Problem, Hypothesis and separate closure gates | §§26, 31, 34, 37, 39, 42 | §§11, 14, 18, 26–29, 60–61; RKB scenario and closure checks | EXECUTABLE MODEL — typed lifecycle and successful/unsuccessful closure branches are checked in the focused model |
| Authorization, consequential actions, UNKNOWN outcomes, idempotency, deadlocks and loops | §§31–39 | §§14–18; `AuthGrant`, `RemoteOperation`, `LogicalRequestIdentity`, wait-cycle and retry guards | EXECUTABLE/PARTIAL — representative invariants exist; each real provider adapter still needs its own native receipts |
| Role claims, attempts, checkpoints, death and successor recovery | §§10–11, 42 | §§19, 29, 60.8–60.9; `DurableTaskRun`, role-lane window simulator and recovery-priority check | EXECUTABLE/PARTIAL — role lanes are provisional scenario inputs, not verified live role IDs/capacity |
| Preferred role worktree, dirty-tree continuity and local-change handoff | §§10.2, 11.1–11.3, 20 | A few narrative references in earlier cases; no dedicated lifecycle scenario in v19 | ARCHITECTURE ONLY / MODEL GAP — the Python harness has no worktree binding, dirty-tree, addressability or handoff model |
| Existing Task Launcher, MAYAK dispatch, overlapping coordinator windows and event continuation | §§11.6, 42, 60.8–60.9 | §§19, 29, 60.8–60.9; Monte Carlo estimates and same-task successor checks | EXECUTABLE FORECAST / INTEGRATION UNKNOWN — direct host callback, exact MAYAK device ID, atomic host dispatch and measured limits are not proven |
| Project Memory scopes, memory.append/search, FTS/BGE and cross-project reuse | §§4.1–4.7, 5, 7–8, 13.2–13.7, 14, 17, 56–59 | §§22–25, 30 and G414–G421; G422–G431 adds the RKB substrate mapping | DOCUMENTED SCENARIOS ONLY — no executable memory search/append, FTS/BGE ranking, scope filtering or solution-retrieval simulation in `model_goal_lifecycle.py` |
| Kaggle PostgreSQL, WSS, durable transport and Dataset recovery | §4.2.1, §§13–14, 17 | §31 and G422–G431; exact RKB source/code/test pins | SOURCE-INSPECTED / GOAL INTEGRATION PENDING — RKB donor tests exist, but no Goal Memory WSS/PG/restore test or live receipt exists |
| Typed storage of Goal/Task/Incident/Problem/Hypothesis | §§6, 9–14, 26–42 define operations and lifecycle semantics | Python uses in-memory model objects; §31 assumes typed handlers and schema | DESIGN GAP — §14 DDL describes only memory_entry/chunk/source_ref, not the physical mapping of all domain registers to existing or new PG tables |
| Milestones, real debug runs, blockers and evidence-backed convergence | §§48–54 | §§21–29 and RKB case study; milestone/blocker/hypothesis functions | EXECUTABLE/PARTIAL — delivery graph and run-first decisions are checked; external Kaggle/CI/provider execution remains a separate evidence layer |

**Граница этой сверки:** Python source был прочитан статически. Полный `python tools/model_goal_lifecycle.py` в рамках именно этого аудита заново не запускался. Метка `EXECUTABLE MODEL` в таблице означает, что соответствующая логика и assertions присутствуют в harness; это не новый PASS receipt текущего прогона. Focused incident/window harness results, записанные в §29 и case study, не распространяются автоматически на Memory/WSS/PG/worktree.

### 32.2. Что согласовано и не требует нового архитектурного объекта

1. Одна обычная Goal объединяет продуктовую работу и operational remediation; Incident и Problem имеют разные lifecycle; Hypothesis falsifiable; Task не равна execution window; Attempt/native operation/checkpoint — отдельные сущности.
2. Task Register остаётся единственным backlog. Зависимости — простой acyclic all-of DAG; роль имеет одного активного holder; смерть окна не закрывает Task и не доказывает отсутствие внешнего side effect.
3. Существующий Task Launcher — единственный механизм новых окон. Coordinator и child execution windows считаются отдельно; event-driven продолжение предпочтительно, периодический Goal window остаётся safe fallback после reconcile.
4. Memory — встроенный project/global/role journal, а не новый внешний сервис. RKB Kaggle PG/WSS/BgeQueue/Dataset lifecycle переиспользуется; canonical FTS visibility наступает после PG commit, BGE projection асинхронна.
5. Evidence монотонно: `QUERY_RESULT`, `RESULT_ACK`, `RESOURCE_RELEASED`, PG commit, remote durable receipt, Incident resolution, Problem resolution и Goal achievement — разные доказательства; ни одно не подменяет другое.
6. Ни архитектура, ни модель не требуют второго scheduler, dispatcher, broker, role lock manager, memory server, PostgreSQL daemon, WSS endpoint или BGE worker.

### 32.3. Реальные расхождения и точные пробелы

**A. Модель не исполняет все архитектурные слои.** `tools/model_goal_lifecycle.py` содержит исполняемые проверки Goal/Task/Incident/Problem/Hypothesis, authorization/idempotency/deadlock и window scheduling. В нём нет реализаций или тестов `memory.append`, `memory.search`, WSS frames/generations, PostgreSQL transactions, Dataset restore, BgeQueue fairness или worktree operations. G422–G431 — сценарный crosswalk в Markdown, не Python tests. Нельзя называть эти сценарии `PASS` для Goal Memory runtime.

**B. Worktree continuity задана архитектурой, но слабо смоделирована.** Следующий пример должен включить тот же role-bound checkout в двух независимых окнах, dirty/staged/untracked state, потерю доступности host path, handoff и запрет auto-clean/create. Это проверит, является ли worktree частью устойчивого multi-agent operating model, а не побочной подсказкой.

**C. Physical mapping доменных реестров не закрыт DDL.** §14 architecture описывает `memory_entry`, `memory_chunk`, `memory_source_ref`, но не фиксирует exact PG tables/schema для Goal/Task/Incident/Problem/Hypothesis и owner requirements. Это не означает, что нужен второй store: сначала надо найти текущие authoritative work_item/owner/control tables и привязать их к тому же Dataset recovery boundary. До этого schema mapping остаётся явным design/implementation UNKNOWN.

**D. Роли и host wiring требуют runtime-grounding.** Forecast использует provisional role labels/lanes и what-if worker slots. Exact role IDs, active claims, MAYAK device_id, host callback `task.create/unblock/complete/relinquish → existing Launcher`, actual concurrency and resource permits остаются UNKNOWN. Модель сравнивает event-driven и periodic-only режимы, но не доказывает наличие callback.

**E. Memory search/reuse ещё не проверено на реальном query set.** Архитектура задаёт lexical/dense/hybrid path, provenance и scope semantics; модель пока не содержит реального gold set, Recall@K, cross-language retrieval, blind cross-window use или измерения BGE lag/fairness. Следующий кейс должен проверить не только «hit найден», но и то, что новое окно выбрало пригодное решение, проверило preconditions и действительно сократило повторное расследование.

### 32.4. Достаточность vision перед следующим реальным примером

**Вывод аудита:** концептуальный multi-agent каркас достаточно полный, чтобы переходить к следующему реальному сквозному сценарию. Архитектура и модель в основном описывают одну систему: domain lifecycle, evidence gates, роли, задачи, окна, incident/problem closure и reuse существующего RKB infrastructure не противоречат друг другу. Новых верхнеуровневых сущностей или инфраструктурных сервисов сейчас не требуется.

Но считать vision полностью доказанным рано. В следующем моделировании надо намеренно проверить три недомоделированных слоя: (1) role-bound worktree continuity; (2) Goal Memory append/search на уже существующем RKB WSS/PG/BgeQueue/Dataset substrate; (3) точную physical mapping существующих Goal/Task/Incident/Problem/Hypothesis/owner registers. Отдельно проверить host→MAYAK callback и атомарный claim, но не подменять отсутствие runtime evidence новым scheduler.

### 32.5. Рекомендуемый следующий реальный сценарий

Использовать не абстрактный CRUD пример, а реальную текущую инженерную работу: **подключение Goal Memory `memory.append`/`memory.search` к существующему RKB Kaggle PG + WSS runtime**. Это одновременно проверяет component reuse, multi-agent coordination и memory value.

Сценарный маршрут для следующего прогона:
1. Bootstrap существующей Goal, applicable owner requirements, Task/Problem/Hypothesis state, role claim и preferred worktree; отметить, какие physical stores и runtime refs ещё не прочитаны.
2. Двумя независимыми окнами проверить cross-window handoff: первое находит и сохраняет RKB source-backed procedure, второе продолжает с тем же registered worktree и dirty state, не повторяя discovery.
3. Component discovery находит exact RKB ASGI/WSS/TargetRuntime/OwnedDatabase/BgeQueue/PG recovery components; архитектурная Task фиксирует что переиспользуем, что остаётся отдельной `goal_memory` schema, и что нужно расширить.
4. Task DAG раскладывает typed QUERY handler (`memory.search`), durable command handler (`memory.append`), Goal Memory schema/migrations/DB grants, BgeQueue producer, integration/fault tests и review/verification. READY tasks распределяются только по реально свободным role/claim lanes.
5. Внести fault injection: overlap coordinator windows; duplicate Launcher request; death до/после PG commit; потеря WSS до/после `RESULT`; reconnect с новым `connection_generation`; старый executor пытается сделать side effect; `QUERY_RESULT` приходит до `RESOURCE_RELEASED`; BGE backlog; exact Dataset restore; direct event callback отсутствует.
6. Проверить acceptance: durable append с тем же operation identity после lost ACK; PG commit + immediate FTS readback; поздний BGE ready; blind semantic search из второго окна с exact source refs; same-role worktree/claim continuation; task completion по evidence; goal/incident/problem closure не схлопываются.
7. В каждом месте отделить executable simulation, local ASGI integration test и real Kaggle provider/PG/Dataset receipt. `UNKNOWN` остаётся, пока соответствующий источник не дал exact readback.

**Критерий достаточности vision:** после этого прогона новая архитектурная сущность вводится только при воспроизводимом сценарии, который нельзя выразить существующими Goal/Task/Incident/Problem/Hypothesis/Attempt/role claim/Launcher/Memory records. Если проблема решается точным расширением existing handler/schema/contract, новой инфраструктуры не добавлять.

## 33. Проверка гарантии расписания и запуска задач — v20

**Дата:** 2026-12-29. **Цель:** проверить, что периодическое пробуждение Goal, событийная передача READY tasks существующему Task Launcher и восстановление пропущенных dispatch событий образуют один замкнутый execution path.

**Сверенная архитектура:** `docs/goal-memory-coordination-mcp-2026-12-27.md`, latest `main` blob `1a675378307a1963df87e834c11aac107a3606e5`; новый контракт находится в §11.6.1. Предыдущий §32/v19 остаётся историческим снимком аудита, его refs намеренно не переписаны задним числом.

### 33.1. Правильная топология исполнения

Система обязана содержать два независимых, но согласованных пути:

1. **Recurring Goal window is the default worker:** существующий Task Launcher persistent goal (`chatgpt_goal_set`) запускает ограниченное окно по owner-approved `interval_minutes`. В каждом запуске окно само делает bootstrap/reconcile и выполняет одну READY/resumable microtask с durable checkpoint. Это основной serial-progress path, который работает даже без child callback.
2. **Task child window is an optional parallel fast path:** когда независимых READY tasks несколько, claims/capacity допускают параллельность и host wiring подтверждено, committed task lifecycle может вызвать существующий `chatgpt_start` на точный MAYAK target с `request_id`. Следующий recurring window всё равно выполняет catch-up по Task Register, если callback потерян.

`chatgpt_coordination_set` не является заменой этому механизму: его reminder не запускает исполнителей. Recurring goal lane не является task queue; Task Register остаётся единственным backlog. Не добавлять свой timer, broker, scheduler, task queue, lock manager или альтернативный Launcher. Нельзя строить режим, в котором все scheduled windows только проверяют состояние, а полезное исполнение возможно лишь через пока не доказанный child callback.

### 33.2. Что подтверждено и что ещё UNKNOWN

| Проверка | Результат аудита | Статус |
|---|---|---|
| Наличие штатного запуска нового child chat и request idempotency | Tool contract `chatgpt_start(prompt, device_id, request_id)` возвращает `job_id`; повтор с тем же `request_id` возвращает тот же job | CONNECTOR CONTRACT VERIFIED; live Goal integration pending |
| Наличие recurring schedule для coordinator | `chatgpt_goal_set` принимает generic `goal_prompt`, `interval_minutes`, `enabled`, lanes; `chatgpt_goal_status` exposes next scheduled launch/latest job IDs. Read-only `chatgpt_goal_status()` registry enumeration on 2026-12-29 returned no Goal Memory goal/lane | CONNECTOR CONTRACT VERIFIED; GOAL MEMORY SCHEDULE NOT CONFIGURED |
| Проверка доставки и неоднозначных исходов | `chatgpt_task_status` различает queued/claimed, sent, read/opened, blocked, expired, needs_review, failed; `chatgpt_reconcile` не создаёт новый chat; штатный retry допускается только для доказанного not-sent | CONNECTOR CONTRACT VERIFIED; live fault test pending |
| Подтверждение фактического начала исполнения | Matching `chatgpt_report(status=started, job_id=...)` существует отдельно от job delivery status | CONNECTOR CONTRACT VERIFIED; real callback/report roundtrip pending |
| Event callback из Goal Memory Host в Launcher | Наличие реального server/host wiring на committed task.create/unblock/complete/relinquish не доказано | UNKNOWN — GO-LIVE BLOCKER |
| Exact MAYAK `device_id`, online state and authorization | Не подтверждены текущим audit evidence | UNKNOWN — GO-LIVE BLOCKER |
| Атомарность Task claim + dispatch identity при двух coordinator windows | `request_id` дедуплицирует одинаковые launch calls, но не доказывает atomicity двух разных coordinator decisions | UNKNOWN — GO-LIVE BLOCKER до concurrency test/source proof |
| Реальная скорость и productive concurrency | Forecast uses assumptions; no current host/device/role-lane load receipt | UNKNOWN — измерить на реальном workload |

Текущий runtime факт важен: среди зарегистрированных persistent goals нет Goal Memory lane, следовательно, у этого проекта сейчас нет фактического `next_launch_at` и scheduled coordinator job. Это конкретное отсутствие конфигурации, а не UNKNOWN о возможностях Launcher. Реальные `device_id=MAYAK` и Host callback при этом по-прежнему UNKNOWN.

Следовательно, connector surface уже содержит необходимые примитивы для расписания, запуска и reconciliation; это не доказывает, что Goal Memory их уже использует. Ключевой разрыв — не отсутствие очередного сервиса, а неподтверждённое соединение authoritative Task lifecycle с host callback и периодическим recurring coordinator lane.

### 33.3. Семантика гарантии: safety отдельно от liveness

- **Safety:** один и тот же logical dispatch не должен создавать дублирующие child windows; неоднозначная доставка reconciles по исходному job ID; Task остаётся READY, если окно не запущено; недоступный MAYAK не заменяется другим устройством. Safety зависит от стабильного request identity и доказанной atomic claim/dispatch boundary.
- **Liveness:** при активной recurring Goal lane каждый успешно стартовавший window сам выбирает и выполняет одну READY/resumable microtask (или bounded decomposition, если READY work отсутствует). Поэтому основной прогресс не зависит от child callback. Event-driven child dispatch ускоряет параллельность, а следующий scheduled window выполняет catch-up при потере callback. Гарантия условна при включённом расписании, доступном host/Launcher/MAYAK, валидных permissions и свободных role/resource permits; она не действует при выключенном расписании или постоянно недоступном executor.
- **Exactly-once execution** не обещается. Правильная семантика — at-least-once wake-up/dispatch attempts с idempotent native delivery, claim/reconciliation и доказательствами выполнения. `job created`, `message sent`, `agent started`, `durable checkpoint`, `productive work unit accepted` и `task complete` — разные milestones.
- 10-minute coordinator cadence в §29 — what-if input. Это не production SLA и не гарантия старта задачи за 10 минут. Сначала владелец задаёт interval и максимальную допустимую READY queue age; затем runtime load test доказывает фактические schedule/dispatch latencies.

### 33.4. Минимальный acceptance matrix до заявления «гарантированно запускается»

| ID | Тест | Обязательное доказательство |
|---|---|---|
| G432 | Создать одну активную Goal recurring lane | `goal_set` receipt, `goal_status.enabled`, exact interval/next launch, matching coordinator job и `started` report; отдельное `done` окна не выключает Goal |
| G433 | `task.create` с READY task и свободной responsible role | committed task revision, exact MAYAK device, stable `request_id`, one launcher `job_id`, matching `started` report |
| G434 | Потерять event callback после committed task event | следующий scheduled coordinator находит ту же READY task и запускает её без новой logical task и без duplicate job |
| G435 | Два overlapping coordinator windows и duplicate callback | одна atomic claim/dispatch identity и одно child execution; проигравший coordinator видит уже существующий receipt |
| G436 | Сымитировать `queued/claimed`, `sent` без start, `needs_review`, `blocked/expired/failed` | статусы не смешиваются; `needs_review` сначала reconcile; штатный retry только после доказанного not-sent; доставленное окно не дублируется |
| G437 | MAYAK offline / Launcher unavailable / permits exhausted | READY state и точная backpressure причина сохраняются; нет fallback device или hidden drop; после восстановления следующий pass продолжает тот же task revision |
| G438 | Устойчивая нагрузка с несколькими READY tasks и разными role lanes | schedule lag, READY age, delivered→started latency, productive checkpoints/work units, accepted throughput, effective role concurrency и missed ticks сняты с receipts; active-window count не используется как throughput |

Все G432–G438 в этом документе — новые acceptance requirements, а не утверждение, что они уже прошли. Текущий Python harness не получил в этом аудите реализацию Goal Launcher connector, recurring goal lane, host callback или productive-throughput driver; полный harness также не запускался. Нельзя маркировать эти сценарии `PASS — simulator` до появления соответствующего executable test и не следует маркировать production acceptance без live receipts.

### 33.5. Что означает надёжная скорость

На уровне решения нужно отслеживать не только число созданных окон. Минимальные метрики:

- `schedule_lag = coordinator_started_at - scheduled_at`;
- `ready_age = child_started_at - task_ready_at`, включая p50/p90/p99 и oldest READY task;
- `delivery_to_start_lag = agent_started_at - launcher_sent_at`;
- число READY/claimed/active tasks по подтверждённым role claims и shared resource permits;
- доля стартовавших окон, которые оставили durable productive checkpoint;
- accepted work units и полезная пропускная способность за интервал;
- missed ticks, blocked/expired/needs_review jobs и backpressure time.

Требуемые пороги задаются owner requirement на конкретную Goal. Если окна открываются, но нет проверяемого продвижения, система нарушает productivity criterion, даже при хорошем schedule-lag. Если throughput ниже цели, нельзя «лечить» его слепым увеличением числа окон: сначала различить нехватку role lanes, admission/resource pressure, launcher delivery, tool/auth provisioning и качество work decomposition.

### 33.6. Итог v20

**Архитектурный разрыв теперь явно закрыт на уровне спецификации:** recurring coordinator lane отвечает за регулярное пробуждение/reconcile; event callback обеспечивает быстрый task dispatch; periodic coordinator pass страхует потерю callback; child execution выполняется только существующим MAYAK Launcher; устойчивые request IDs и native status/reconcile защищают от дублей и неопределённой доставки.

**Операционный разрыв ещё не закрыт:** пока не доказаны active recurring Goal lane, exact MAYAK target, deployed Host→Launcher callback, atomic claim+dispatch и throughput под реальной нагрузкой. Значит, дизайн не требует нового scheduler и теперь задаёт полную процедуру его проверки, но production guarantee нельзя заявить до G432–G438. Следующий implementation task должен в первую очередь подтвердить live wiring и закрыть этот acceptance matrix, прежде чем добавлять новые архитектурные слои.


### 33.7. Реестр исполнимой декомпозиции

Канонический implementation backlog создан в `docs/IMPLEMENTATION_TASK_REGISTER.md`. Это единственный bootstrap registry до тех пор, пока Goal Memory Task Register не реализован и не принят; после этого stable task IDs мигрируют в runtime Task Register, без параллельного списка. Короткий operating contract — `docs/TASK_WINDOW_CONTRACT.md`, packet schema/example — `docs/TASK_PACKET_TEMPLATE.md`, verified initial repository inventory — `docs/research/repository-baseline.md`.

В первой версии зарегистрировано 81 атомарное задание: 3 начальные документационные/инвентаризационные задачи ACCEPTED, 9 независимых source-grounding задач READY и последующие design/build/test/deploy/owner-connection/release tasks OPEN по dependencies. Каждая оценена в 5–12 минут либо 5–10 минут, включая bootstrap/readback; hard stop — 20 минут. Число задач и критерии могут расширяться после каждого research/design результата, но ID уже принятой работы не переиспользуется.

**Начальный порядок:** следующий task по register order — GM-0004 (RKB WSS/ASGI transport audit). Основной recurring Goal window исполняет одну READY/resumable microtask сам; child Launcher dispatch добавляет только подтверждённую независимую параллельность. Обычная инженерная неопределённость порождает bounded research task, а не BLOCKED_OWNER. Владелец нужен только для явных external steps, прежде всего ручного ChatGPT connection и включения recurring Goal lane после проверки target device.

## 34. Owner correction and selected independent runtime topology — v20 (2026-12-29)

Раздел 31, §32.2 пункт 4 и рекомендации §§32.4–32.5 сохранены как историческая модель v18/v19. Их предположение о live reuse RKB Kaggle PG/WSS/BgeQueue/Dataset **больше не является действующим архитектурным решением**. Нормативный owner correction находится в архитектуре Goal Memory §58; source-backed seam/ownership audits — GM-0013 и GM-0005/0006/0007.

**Выбранная топология GM-0014:** один самостоятельный Goal Memory ASGI MCP application с фиксированными typed tools и стандартным MCP Streamable HTTP endpoint, плюс один отдельный Goal Memory-owned PostgreSQL instance в том же изолированном runtime target. PG доступен приложению только через private Unix socket; собственные database_generation/writer_generation, migration ledger, read/write roles and pools, readiness, backup/WAL and restore принадлежат Goal Memory. Один bounded indexing/admission path и resident BGE worker работают в том же target composition; canonical projection state остаётся в собственной PG. Отдельный WSS listener, RKB route/queue/worker, second broker, scheduler или store не добавляются.

**Что переносится из RKB:** только проверенные свойства и порядок доказательств — typed allowlist, ATTACH/generation fencing как reference, duplicate-safe operation identity, distinction между transaction commit, transport ACK и real resource release, private PG ownership, readiness-before-serving и verified restore-before-writer-promotion. Конкретные RKB классы, database, schema, credentials, WSS route, BgeQueue, BGE process и Dataset не являются runtime dependencies Goal Memory.

**Размещение и live acceptance не выведены из дизайна.** Dedicated Goal Memory Kaggle kernel/run и собственные PG/Dataset остаются кандидатом для обязательной Kaggle acceptance. Точный kernel/account/run, способ внешнего доступа к standalone MCP endpoint, resource ceiling, собственный PG startup, immutable snapshot и restore в этом окне не проверялись. Они остаются UNKNOWN в GM-0109, GM-0015/0016, GM-0503 и GM-0514–GM-0516. Нельзя подставлять RKB runtime/identity или объявлять Kaggle PASS по source/mock evidence.

В одном изолированном runtime нет подтверждённой необходимости для отдельного WSS transport/remote worker: сначала реализуется прямой MCP request path и собственный PG. Разделённый remote compute path может быть добавлен только при наблюдаемом ограничении/необходимости и отдельном доказательстве его target ownership, authority и recovery. Не создавать общий plugin registrar в DevCoveer: проверенный GM-0013 source audit его не обнаружил.

**Связанные задачи:** GM-0015/0016 — Goal Memory app/transport adapter and local fault contracts; GM-0104 — append/search flow; GM-0109 — target/deploy/restore operational contract; GM-0205/0206 — own migrations and grants; GM-0307 — own indexing/admission; GM-0503 — real own-PG restore proof; GM-0514–0516 — deployment and staging readiness. Это уточнение не добавляет сущностей и не создаёт новый backlog.

**Граница доказательства:** этот раздел фиксирует source-backed architecture decision, не implementation. Standalone app, PostgreSQL, MCP endpoint, Kaggle kernel, persistent rows, restore, BGE retrieval, deployment and ChatGPT connection пока не приняты live receipts.
