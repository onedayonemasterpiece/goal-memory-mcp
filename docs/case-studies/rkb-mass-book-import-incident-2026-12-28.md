# RKB mass book-import incident — Goal Memory & Coordination MCP case study

**Case ID:** MC-2026-001

## 60. Сквозной кейс: восстановление массового импорта RKB через Goal Memory & Coordination MCP

Это применение существующей модели к реальному RED incident, а не предложение нового Incident Manager. Используются уже описанные Goal, owner requirements, Incident, Problem, Hypothesis, Task Register, role worktree, memory journal, goal.review, native Task Launcher и provider receipts. Никакая новая очередь, планировщик, retry service или role lock для этого кейса не требуется.

**Статус этого раздела:** source-backed architecture/case study на 28 декабря 2026 года. Это не утверждение, что Goal Memory MCP уже исполняет данный workflow в production. Встроенная Project Memory задана в canonical architecture §§4.2.1, 13, 14 и 17: она переиспользует существующий RKB DevCoveer ASGI `/bge-worker/channel`, Kaggle-owned PostgreSQL, `QUERY/QUERY_RESULT` для reads, `DISPATCH/RESULT/RESULT_ACK` для durable writes, существующую BgeQueue и Dataset recovery. Goal Memory-specific typed handlers/schema и production deployment/tool registration ещё не подтверждены. Узким отдельным runtime gap остаётся host callback в MAYAK Task Launcher.

### 60.1. Outcome, а не PR или активность

Желаемый результат: вернуть корректный и устойчивый массовый импорт книг в RKB. Проверяется не количество закрытых tasks, окон или configured slots, а совокупность наблюдаемых условий:

1. Native source reads различают physical EOF, unavailable page, transient deadline и invalid cursor.
2. TEXT packets покрывают все непустые области оригинала и принимаются без потери содержания.
3. SEM обрабатывается отдельно; исправление rejected SEM не переотправляет уже принятый TEXT.
4. Unknown provider operations разрешаются по той же native operation identity; side effect не повторяется вслепую.
5. Существующие ingestion IDs продвигаются, page-level APPLIED receipts доступны, принятый текст находится в retrieval.
6. Production доказывает 22 продуктивных потока: 11 Маяк и 11 Фрегат. Claims, active slots и единичный capacity test не засчитываются.
7. MCP/BGE остаются работоспособными под нагрузкой без повторяющихся OOM и скрытого restart loop.
8. После production deployment исходный reproducer не повторяется в согласованном verification window.

Если у RKB уже есть активная Goal с этим outcome, incident и задачи привязываются к её существующим criteria/guardrails. Если такой Goal нет, Incident и проектные operational obligations ведут задачи через существующий owner requirement. Нельзя выдумывать goal_id только ради заполнения связи.

### 60.2. Один существующий Incident, несколько Problems

Продолжать существующий import Incident: inc_1f6a2a96d6532556259f36a1 (RED / SEV2). Не создавать дубликат из-за нового PR или CI run. Связанный OOM Incident inc_5f4e10379e99c863e550f9d6 остаётся самостоятельным.

Внутри import Incident различать отдельные Problem/Hypothesis boundaries:

| Problem | Наблюдение | Проверка, которая различает гипотезы |
|---|---|---|
| Durable write / pending operation | Часть write/orphan-operation defects была исправлена release 1c56408; это не доказывает исправление всех intake paths | Проверить exact operation identity и durable APPLIED/REJECTED outcome; не объявлять старый дефект текущим без нового receipt |
| Original page / EOF | Verified Bd.6 original имеет page_count 592 и issued image receipts 0–591; production cursor 592 ошибочно возвращал native_original_page_unavailable | cursor 592 должен дать source_eof=true, empty pages, null next_cursor; cursor 593 должен быть invalid |
| Original-intake ownership | На более раннем CI были пять retained-bytes fixture failures и один premature handler-close failure | Проверить retained-byte ownership и lifecycle на exact new source HEAD; не путать исправление fixture с production acceptance |
| TEXT packet admission | Наблюдались packet invalid/review, missing chunk coverage и chunk 513 tokens при лимите 512 | Прочитать exact rejected payload/region; доказать coverage всех непустых source regions и token boundary |
| SEM enrichment | Были SEM-only rejections/gaps после TEXT APPLIED | Повторно использовать exact accepted TEXT/chunk identities и корректировать только SEM payload |
| Throughput | Снимок 19:22 показывал 7 productive streams, 11 APPLIED TEXT pages и 6 SEM batches за 600 секунд | Раздельно измерить native read claims, ordinary PG reads и реальное продвижение книг в каждом пуле |
| Resource availability | Есть отдельный OOM Incident | Сверить OOM/restart receipts и причинную связь отдельно; не приписывать каждый packet rejection нехватке памяти |

Problem описывает наблюдаемое несоответствие; Hypothesis — возможную причину с falsifiable prediction. Один Incident может связывать несколько Problems. Подтверждение одной гипотезы не закрывает остальные.

### 60.3. CI attempt не равен завершённой задаче

Read-only snapshot PR #991:

- PR: https://github.com/onedayonemasterpiece/regional-knowledge-base/pull/991
- Head: b2aa4975caa7e77e6434d6bf4f06e8d3db560b5c.
- PR оставался open и unmerged.
- Предыдущий CI run #3552 на старом head имел шесть failures: пять original_retained_bytes_unavailable в snapshot-I/O fixtures и один premature handler close в NEW_EMPTY runtime setup; Python 3.12 job был cancelled.
- Новый CI run #3553 на head b2aa... уже выполнял pytest для Python 3.12 и 3.13, но на последнем readback оба job ещё были in progress. Результат нового CI поэтому UNKNOWN, а не PASS.
- Workflow #1559 по actual-metadata preflight завершился success на exact head. Это не production import/deployment receipt.
- В PR прямо указано, что production deployment не заявляется.

Следующее окно должно продолжить ту же Task по existing task/worktree/checkpoint path: прикрепить точные head/run/job IDs и failure receipts, обновить Hypothesis, исправить минимальную причину, а затем снова пройти required CI. Пока acceptance criteria не доказаны, task не complete. После существенного результата goal.review пересматривает Problems, Dependencies и READY tasks. Не добавлять специальный task.failed state или CI retry queue.

Проектный контракт предполагает dispatch READY tasks через существующий MAYAK Task Launcher с native request/job identity. Прямой callback от DevCoveer MCP task/goal events к chatgpt_start(device_id=MAYAK, request_id=...) остаётся UNKNOWN и требует проверки существующей host integration. Это узкая wiring gap, не основание создавать второй launcher/dispatcher.

### 60.4. Safety и production readback

После CI, merge и guarded deployment исполнитель отдельно читает exact deployed SHA и runtime/service receipts. Только затем выполняются domain checks:

- Для verified original с page_count 592 запрос cursor=592 возвращает source_eof=true, pages empty и next_cursor null; cursor=593 invalid.
- EOF не запускает stage/finalize и не очищает SEM backlog.
- Перед resume каждый существующий ingestion ID получает свежий book_ingest(status); старый снимок 19:18 UTC считается stale.
- Не создавать новые ingestion IDs как обход; не replay-ить принятый TEXT; не менять payload unknown pending operation; не пропускать недоступные source pages; не восстанавливать оригинальный текст веб-поиском.
- TEXT APPLIED, SEM APPLIED, physical EOF и finalized — разные факты с разными receipts.
- Только затем считать per-pool productive streams в измеряемом окне. 22 concurrent native original reads при резерве 8 ordinary PG reads доказывают capacity конкретного read path, но не 22 productive imports.

### 60.5. Monitoring, resolution и closure

После deploy и domain readback Incident переходит в monitoring. Monitoring должен охватывать productive streams отдельно по Маяк/Фрегат, APPLIED TEXT/SEM outcomes, error classes, OOM/restarts и сохранность existing imports. Один 10-минутный sample — лишь минимальная точка сравнения; требуется также более длинное стабильное окно.

Incident resolved только после production restore receipts, отсутствия исходного reproducer, выполнения применимых acceptance gates и пройденного verification window. Incident closed после пропорционального S2 review и регистрации corrective/preventive tasks либо обоснованного no-action.

Linked Problems разрешаются по собственным root-cause criteria; закрытие Incident не закрывает их автоматически. Отдельный OOM Incident закрывается только по своему restore evidence. Goal становится achieved только по source-backed outcome и обязательным Goal criteria. CI green, merge, deployed SHA и incident closure по отдельности Goal achievement не доказывают.

### 60.6. Выводы и gaps

Уже предусмотрены архитектурой и повторно не проектируются: one Incident/multiple Problems, falsifiable Hypotheses, существующий Task DAG, disposable agent windows, durable checkpoints/receipts, goal.review и native Launcher, monitoring-based incident resolution.

Материальные runtime gaps остаются явными:
1. Не подтверждён direct host callback MCP → MAYAK Task Launcher.
2. Не подтверждены deployed Goal/Incident/Problem/Task store и tool registration на конкретном runtime path.
3. Встроенная Project Memory уже задана архитектурой и использует конкретный RKB WSS/PG/BgeQueue/Dataset substrate; в production/runtime ещё требуется доказать Goal Memory-specific handlers/schema, регистрацию memory.append/memory.search, PG commit/FTS readback, BGE-ready/search и restore receipts. Это integration/deployment work, не поиск отдельного Memory service.
4. Последние Worklog/Restore Context snapshots старее PR/CI evidence; текущая информация должна перечитываться из authoritative sources.
5. PR #991 на момент чтения не был merged/deployed, CI #3553 ещё выполнялся.

Принцип простоты: не добавлять второй Incident Manager, task dispatcher, registry, queue, scheduler, polling loop, retry state machine, lease или database. Проверить и минимально подключить уже предусмотренные механизмы. В рамках этого case study production code не менялся.


---

## 61. Практическая инстанциация модели по фактическим сообщениям окон импорта

**Назначение:** показать, как уже существующие Goal, Incident, Problem, Hypothesis, Task, role/worktree, attempt, operation receipt и Memory применяются к реальному инциденту. Это не изменение архитектуры и не создание записей в production control store.

Все короткие обозначения ниже (C1, P1, H1, T0 и т. п.) — локальные метки этого walkthrough, а не реальные UUID/ID. Реальные ingestion, document, operation, job и incident IDs сохраняются только там, где они прямо приведены в evidence. Отсутствующий goal_id/task_id не выдумывается.

### 61.1. Исходная картина и граница доказанного

Из owner-provided incident packet:

- Суточный объём принятых страниц: 1 677 (23 декабря), 1 269 (24 декабря), 1 078 (25 декабря), 76 (26 декабря) и 59 за частичный день 27 декабря. Падение 25→26 декабря составляет около 93%.
- После backend release 1c56408a9b492077394f17c280c0bdc6c39a7a59 были подтверждены реальные продвижения страниц. В одном из 600-секундных снимков указаны 8 продуктивных потоков, 11 APPLIED TEXT pages и 6 SEM batches. Это восстановление части write-path, но не достижение целевой производительности.
- Для конкретной orphan-команды source-stage:7c718f03-75c0-4b44-ac29-4918ded1b349:230:48 были зафиксированы journal sequence 74619 при accepted sequence 74618 и состояние NOT_SENT. Эта конкретная причина была включена в backend recovery fix. Она не доказывает, что все более поздние prior_write_pending/processing состояния имеют ту же причину.
- В разных ingestion наблюдались отдельные семейства ошибок: native_original_page_unavailable; invalid_small_source_input / TypeError на поле payload; native_source_packet_input_invalid; native_pending_payload_changed; prior_write_pending и Exact native command pending apply and durable outcome; SEM review/gaps после принятого TEXT.
- Например, для Beiträge zur Kunde Preußens. Bd. 6 (1824) архив отмечен verified, но два чтения cursor 592 вернули native_original_page_unavailable. Физический EOF этим ответом не доказан.
- Часть книг сохраняет состояние processing/wait или staged/needs_review. Такие статусы нельзя приравнивать ни к успешной публикации всех страниц, ни к terminal failure всей книги.

Следствие: это один массовый import Incident, но не одна универсальная ошибка. Выпуск 1c56408 — подтверждённый этап восстановления конкретного write-path, а не доказательство завершения всего incident.

### 61.2. Goal — желаемый продуктовый результат

**Логическая проекция Goal (без выдуманного persistent ID):**

- **Outcome:** массовый импорт книг в production RKB снова корректен, полон и устойчив под целевой нагрузкой.
- **Primary metric:** число продуктивных import streams за rolling 10-minute window. Поток считается продуктивным по фактическому продвижению своего ingestion, а не по открытому окну, claim, активному слоту или отсутствию ошибки. Target — не менее 22 одновременно продуктивных потоков: 11 Маяк и 11 Фрегат.
- **Supporting observations:** APPLIED TEXT page deltas; APPLIED SEM batches; число и возраст unresolved native operations; error classes по этапам; OOM/restart receipts; deployed runtime SHA.
- **Guardrails:** полнота физических страниц, точность исходного текста, отсутствие повторной записи уже принятых TEXT, SEM coverage и сохранность каждого существующего ingestion.

Acceptance criteria:

| Criterion | Проверяемое условие |
|---|---|
| C1 — Source completeness | Native source path различает страницу, физический EOF, временную недоступность и invalid cursor. Недоступную страницу нельзя молча пропускать или объявлять EOF. |
| C2 — TEXT integrity | Каждая непустая область исходной страницы покрыта принятым TEXT/chunk с точными page/chunk IDs и последующим retrieval readback. |
| C3 — SEM completeness | Обязательная SEM-разметка применена; backlog и gaps проверены отдельно от TEXT. SEM correction не переотправляет уже принятый TEXT. |
| C4 — Operation reconciliation | Для каждого consequential native write известен terminal APPLIED/REJECTED outcome либо явно сохранён UNKNOWN с единственным безопасным шагом reconciliation. |
| C5 — Throughput | Не менее 22 фактически продвигающихся потоков с отдельным подтверждением 11/11 по пулам в согласованном стабильном окне. |
| C6 — Production recovery | Exact deployed SHA подтверждён; реальные существующие ingestion продвигаются, содержимое доступно для retrieval, OOM/restart pattern не маскируется. |

Реальное наличие и состояние Goal в control store здесь не проверялись. Если соответствующая Goal уже существует, Incident и tasks связываются с её exact criteria/revision. Если нет — сначала создаётся/активируется обычная Goal через имеющийся lifecycle. Этот walkthrough сам по себе не создаёт goal_id.

### 61.3. Owner requirements и границы исполнения

Эти ограничения должны попадать в существующий owner requirements register с точным источником и scope. Их не надо превращать в новые роли или отдельные execution services.

**MUST — в пределах текущей задачи восстановления:**

1. Исправлять прежде всего backend RKB и проверять реальный production path; не считать изменение Task Launcher исправлением backend.
2. Продолжать в существующем рабочем checkout. Не создавать новый worktree только ради чистого дерева; не удалять, не reset/stash чужие или ранее найденные изменения.
3. Продолжать существующие ingestion IDs. Не создавать повторную загрузку как обход.
4. Не переотправлять уже принятые страницы/TEXT, не пропускать cursor/page и не менять неизвестный pending payload вслепую.
5. Не восстанавливать исходный текст физической страницы поиском в интернете. Внешнее библиографическое исследование — отдельная операция и не заменяет native source.
6. Не вызывать finalize, пока не доказаны source EOF, необходимое TEXT/SEM coverage и остальные domain acceptance conditions.

**Архитектурное ограничение:** использовать существующие Task/Incident/Problem/Hypothesis, native Task Launcher и provider ledgers. Не добавлять второй dispatcher, очередь, scheduler, retry service, lock/lease manager, отдельный Incident Manager или новую базу.

Наблюдаемое использование веб-поиска импортными окнами — диагностический сигнал, а не доказанная первопричина. Нужно проверить tool/operation receipts этих окон: был ли native source capability недоступен, был ли неверно выбран маршрут, или внешний поиск выполнялся только для библиографии. В любом случае поисковый результат не может подменить оригинальную страницу.

### 61.4. Incident и раздельные Problems

**Incident:** продолжает использоваться существующий RED / SEV2 import Incident inc_1f6a2a96d6532556259f36a1. Текущий stage его persisted lifecycle здесь не перечитывался; поэтому точный status transition остаётся UNKNOWN. До новых production receipts его нельзя объявлять resolved/closed.

Связанный OOM Incident inc_5f4e10379e99c863e550f9d6 остаётся отдельным incident со своей причиной, impact и recovery evidence.

| Локальная метка | Problem — наблюдаемое несоответствие | Hypothesis / различающий тест | Модельный статус |
|---|---|---|---|
| P1 | Orphaned NOT_SENT write после SQLite contention мог оставить общий журнал впереди accepted prefix и блокировать дальнейшие записи | Для exact operation key сверить command, seal/apply/outcome и pending pointer. Проверять recovery только для той же operation identity | Конкретный случай исправлен release 1c56408; новые pending состояния проверять отдельно |
| P2 | Verified archive и cursor чтения дают native_original_page_unavailable; для Bd. 6 это произошло на cursor 592 | Сверить manifest/page_count и native reader. Для page_count boundary требуется explicit source_eof=true; следующий cursor должен быть invalid | OPEN — physical EOF не доказан |
| P3 | book_ingest/status или stage возвращает invalid_small_source_input, TypeError field_path=payload, native_source_packet_input_invalid | Отдельно проверить status decoder и stage payload contract на exact request/payload; не смешивать ошибку status lookup с отказом страницы | OPEN — точная причина для каждого endpoint/payload UNKNOWN |
| P4 | TEXT может быть принят, но SEM correction отклонён или оставляет gaps/review | Получить точный accepted page/chunk/region identity и exact pending payload; корректировать только SEM и проверить coverage | OPEN — требуются page-level receipts |
| P5 | Реальный throughput существенно ниже target; в одном снимке — 8 продуктивных потоков при target 22 | Измерить page advancement по каждому ingestion и каждому пулу, а также source-read, TEXT apply, SEM apply и resource contention. Только так различить лимит, starvation и downstream bottleneck | OPEN — фиксированный лимит 8 не доказан |
| P6 | Окна импортов используют внешний поиск там, где ожидается native RKB source | Сопоставить вызовы и ошибки одного окна: native source read, capability discovery, external search и последующее действие | WATCH — пока только подозрение/наблюдение |

Важно различать P1 и позднейшие сообщения prior_write_pending или processing/wait. Совпадающая строка ошибки не доказывает общую operation identity или одну первопричину. Аналогично, status=failed у отдельного Launcher job — receipt попытки/окна, а не доказательство того, что backend incident устранён.

### 61.5. Минимальный Task DAG

Это пример ближайшего рабочего горизонта, а не полный план проекта и не уже созданные persistent task IDs.

| Локальная метка | Работа | Contribution | Зависимость / acceptance |
|---|---|---|---|
| T0 | Read-only reconciliation существующих ingestion и exact pending operations | Evidence | Сначала получить свежие status/operation receipts; ничего не stage/replay при UNKNOWN |
| T1 | Исправить и покрыть native source/EOF contract | Prerequisite | Отдельные тесты на обычную страницу, cursor=page_count и cursor=page_count+1; production readback на исходном ingestion |
| T2 | Разобрать status/payload admission failures | Prerequisite | Минимальный endpoint-specific reproducer; точный payload/field path; CI на exact source HEAD |
| T3 | Восстановить SEM-only correction для принятых TEXT | Outcome/guardrail | Те же принятые page/chunk IDs; SEM gaps устранены; TEXT не переотправлен |
| T4 | Измерить фактическую пропускную способность по двум пулам и этапам | Evidence | Productive page deltas, а не active windows/slots; объяснение разницы 8→22 |
| T5 | Guarded production deployment исправлений | Prerequisite | Required CI terminal PASS, exact deployed SHA и runtime receipt |
| T6 | Domain verification и устойчивый throughput window | Outcome | Те же ingestion продвигаются; C1–C6 проверены отдельными receipts |

Зависимости намеренно просты: T0 разблокирует диагностику T1–T4; T1 и T2 идут последовательно, потому что используют один responsible role RKB backend; T3 (ingestion) и T4 (performance) могут идти с ними параллельно при наличии отдельных свободных claim lanes. Не сериализуются работы без причины, но и не запускаются два окна одной роли. T5 предшествует production acceptance T6. Новая задача создаётся только при конкретном недостающем действии, а не на каждое сообщение окна.

### 61.6. Что делает существующая модель на каждом переходе

1. **goal.bootstrap:** выдаёт outcome, criteria, последние authoritative metrics, applicable owner requirements, существующие Problems/Hypotheses/Tasks, открытый Incident, свежие receipts и привязанный worktree.
2. **memory.search:** находит прежнее расследование SQLite NOT_SENT, error taxonomy и подтверждённые recovery recipes. Исторический memory hit не заменяет текущий status/code/runtime readback.
3. **goal.review:** показывает, что throughput улучшился после backend release, но 22-stream criterion не выполнен; разделяет source, payload, SEM и resource blockers.
4. **task.next / task.start:** выдаёт один конкретный task packet с точным criterion, Problem/Hypothesis refs, acceptance, dependencies, owner directives и тем же зарегистрированным checkout.
5. **Execution attempt:** сохраняет отдельный attempt receipt. Native RKB write имеет собственный operation key/status в существующем journal. Потеря ответа приводит к reconciliation этой operation, не к новой записи.
6. **task.complete:** разрешён только с evidence по acceptance criteria задачи. CI PASS не закрывает production verification; Launcher failed не переводит Problem в resolved.
7. **goal.review после результата:** пересматривает гипотезы и оставшиеся критерии. Incident переходит в monitoring/resolved только по restore receipts и стабильному verification window; связанные Problems разрешаются независимо; Goal achieved — только после всех обязательных criteria и свежих metric observations.

Существующие role IDs/charters сохраняются. Здесь не назначаются новые роли: исполнитель определяется по действующим project/goal role register и реальной компетенции. Task Launcher остаётся механизмом запуска окна, а не источником истины о принятии страниц.

### 61.7. Что стоит сохранить в Memory после подтверждения

Это примеры содержательных записей, которые пригодятся следующим окнам; они не утверждают, что записи уже созданы в runtime Memory:

- **Project finding:** exact recovery behavior для orphaned NOT_SENT source-stage operation и границы применимости release 1c56408.
- **Verified procedure:** как отличить native EOF от unavailable page и как проверить page_count boundary.
- **Known failure:** какие endpoint/payload combinations вызывают invalid_small_source_input или native_source_packet_input_invalid.
- **Verified procedure:** SEM-only correction с сохранением принятых TEXT/chunk identities.
- **Guardrail/finding:** внешний поиск не является источником замены для native original page.

В целевом MCP короткие findings и source refs сохраняются через memory.append в существующие global/project/role scopes встроенной Memory; owner MUST остаются в отдельном owner requirements register. Этот case study показывает, какие записи должны быть созданы, но сам не утверждает, что перечисленные записи уже отправлены в production runtime.

### 61.8. Проверка архитектуры на этом кейсе

Существующих типов достаточно. Реальная проблема не требует нового класса сущностей или нового orchestration layer:

- один Goal описывает долгосрочный production outcome;
- один import Incident объединяет impact и recovery timeline;
- несколько Problems отделяют разные технические дефекты;
- falsifiable Hypotheses не позволяют объявить общую причину по совпадающему error string;
- существующий Task DAG описывает ограниченную работу и критерии;
- attempt и native operation receipts остаются отдельными;
- Memory сохраняет только reusable findings/procedures, а не заменяет authoritative system of record.

**Итог моделирования:** архитектура выдерживает кейс без принципиальных изменений. Нужны более точные связи evidence → Problem/Hypothesis → Task → acceptance, а не новые сущности/сервисы. Остающиеся риски — качество current production evidence и пока не подтверждённые runtime integrations, а не отсутствие ещё одного coordinator.


### 61.9. Результат исполняемой модели

Предыдущий walkthrough был перенесён в тот же Python lifecycle simulator, а не оставлен только в документации. Сценарий rkb_import_goal_scenario_checks() вызывается из __main__ и использует общие классы, которыми уже проверяется продуктовая Goal.

В результате focused Python run прошли проверки:

1. Одна обычная Goal связывает development/remediation outcome с несколькими Incidents и Problems; специальный IncidentGoal не нужен.
2. OOM и import Incidents остаются разными объектами.
3. Для orphaned NOT_SENT write известен кандидат backend fix commit 1c56408, но exact production non-reproduction receipt в исходных данных не представлен. Поэтому Problem остаётся open; все пять Problems остаются неразрешёнными в модели.
4. native_original_page_unavailable на cursor 592 не принимается за EOF. Явный EOF и invalid cursor — другие результаты.
5. SEM correction сохраняет исходный TEXT receipt и пять chunk IDs; pending SEM не меняет TEXT.
6. Повтор NOT_SENT возможен только для исходного request identity и fingerprint; RUNNING operation не повторяется вслепую.
7. Смерть окна оставляет Task открытой; successor продолжает с RECONCILE той же native operation.
8. Текущий срез 8/22 не позволяет Goal стать achieved или Incident перейти в resolved.
9. DAG выбирает reconciliation первой задачей и оставляет source/payload/SEM/throughput отдельными направлениями работы.

Состояние прогона: goal=active; throughput=8/22 streams/10m; import Incident recovering; Problems 0/5 verified resolved; next Task T1; next unit — RECONCILE:native-read:0d10035e-96fa-4833-b08a-67a98f6e5fbd:592.

Кодовая история симулятора:
- первоначальное добавление интегрированного сценария — commit 9dcd5c94ee77483837623c3d8c0eb2b7ea7066b8;
- валидация связей Goal/Incident/Problem/Task — commit 65464758a8ee331baaaba7536ed15409021fd903;
- негативные проверки чужих ссылок и Problem resolution — commit e273547e92687ded61ac25b42ee45541ef28921a.
- финальные двусторонние ссылки Incident↔Goal и Task↔Problem/Hypothesis checks — commit 282d36137675a0ffe7513aa58fbe52383da3e0aa.

Граница доказательства: assertions интегрированного сценария были исполнены в focused Python harness на тех же model types/transition rules. Вызов полного 2 000+ line entrypoint из project checkout не заявляется как выполненный в этой сессии. Это моделирование поведения архитектуры, не smoke test deployed Goal MCP или production RKB.


### 61.10. Сколько окон и времени потребует мультиагентное устранение

**Это прогноз процесса Goal Memory MCP, а не работа по восстановлению RKB.** В этом моделировании не меняются production backend, реальные ingestion IDs, Kaggle или Task Launcher. Мы проигрываем, как будущая система должна распределить и возобновлять работу, когда соответствующие runtime mechanisms будут подключены.

#### Устройство процесса

1. Один автоматический coordinator window стартует каждые 10 минут. Оно читает свежую Goal/Incident/Task state, сверяет evidence и dispatch-ит готовую работу.
2. Для каждой Task существующий Launcher создаёт отдельное child window. Несколько дочерних окон могут работать одновременно в разных role/claim lanes.
3. Окно живёт 5–20 минут. Task не равна окну: одна задача может пережить несколько executor windows.
4. Executor сохраняет checkpoint примерно каждые 2 минуты и до/после consequential side effect. Нормальное завершение attempt передаёт Task следующему окну; смерть без отчёта оставляет durable attempt/operation state для reconcile.
5. Если executor умер неожиданно, следующий coordinator window проверяет native Launcher/provider identity и только затем запускает successor.
6. После deploy и domain readback проходит 60-минутное monitoring window. Затем отдельная короткая S2 review Task завершает closure; это не заменяет Problem root-cause criteria и Goal acceptance.

Coordinator и child windows считаются отдельно. Периодические окна могут перекрываться: при cadence 10 минут и времени жизни до 20 минут одновременно могут существовать два coordinator windows. Значит, задача не должна запускаться двумя родительскими окнами одновременно: требуются атомарный task/role claim и idempotent Launcher request ID.

#### Плановые трудозатраты

Эти оценки заданы только для вычислительного эксперимента; они не измерены на RKB и не получены из реальной истории Task attempts.

| Task | Плановая работа | Продуктивные минуты |
|---|---|---:|
| T0 | Fresh reconciliation existing ingestion/operations | 30 |
| T1 | Native source/EOF fix + tests | 60 |
| T2 | Status/payload contract fix + tests | 45 |
| T3 | SEM-only correction and coverage readback | 60 |
| T4 | Per-pool productive throughput measurement | 45 |
| T5 | Integration, regression tests and CI | 60 |
| T6 | Guarded production deployment + domain readback | 45 |
| Monitoring | Stable production verification interval | 60 elapsed |
| T7 | Proportional S2 post-incident review and actions/no-action | 15 |

После T0 T1/T2 последовательно занимают backend role lane, а T3/T4 выполняются параллельно в отдельных ingestion/performance lanes; T5 ожидает все четыре результата; T6 следует после CI; T7 — после успешного monitoring. Суммарная оценка продуктивной Task work — 360 минут. Параллельность ограничена distinct responsible_role/claim lanes, поэтому wall-clock меньше суммы трудозатрат, но больше ошибочной оценки с четырьмя полностью независимыми исполнителями.

#### Результаты симуляции

Параметры: 2 000 прогонов на сценарий, window lifetime 5–20 минут, checkpoint каждые 2 минуты, cadence 10 минут. Процент внезапной смерти executor/coordinator — what-if input, не наблюдённая статистика. T1 и T2 имеют одну ответственную роль RKB backend и потому моделируются последовательно в одном lane; T3 и T4 используют отдельные ingestion/performance lanes. После смерти окна successor сначала reconciles и продолжает ту же Task; другая Task того же role lane не обходит recovery. Среднее число одновременно живых coordinator windows — 1.25 при равномерном lifetime 5–20 минут; максимум два. В этой фазе одновременно работают максимум три child windows; верхняя суммарная нагрузка — до пяти окон с четырьмя worker slots и до четырёх с двумя. Это theoretical cap, не измеренная Launcher capacity.

| Сценарий | P50 до Incident closed | P90 | P50 child Task windows | P50 periodic Goal windows | P50 всех стартов | Overlap coordinator | Верхняя одновременная нагрузка |
|---|---:|---:|---:|---:|---:|---:|---:|
| Optimistic: 4 worker slots, 20-minute windows, no deaths | 5.25 ч | 5.25 ч | 21 | 32 | 53 | 2 | до 5 |
| Base: 4 worker slots, 10% unexpected death/missed cycle, event-driven | 5.49 ч | 5.86 ч | 35 | 33 | 69 | 1.25 avg; max 2 | до 5 |
| Conservative: 2 worker slots, 20% unexpected death/missed cycle, event-driven | 6.18 ч | 6.79 ч | 37 | 38 | 75 | 1.25 avg; max 2 | до 4 |
| Base, but every continuation waits for the next 10-minute coordinator | 6.98 ч | 7.53 ч | 35 | 42 | 77 | 1.25 avg; max 2 | до 5 |

P90 total starts: 53, 73, 81 and 83 соответственно. В Base-модели медианно теряются три task windows из-за неожиданной смерти; в conservative — шесть. Сами death probabilities — сценарные параметры. Реальный risk rate необходимо будет вычислять по истории окон.

**Практический ориентир модели после role-lane и recovery-priority ограничений:** при четырёх worker slots и рабочем event-driven Launcher — около 5.5 часа по P50 и 5.86 часа по P90, порядка 69–73 суммарных запусков окон до closure. При отсутствии callback и ожидании периодического запуска — около 6.98–7.53 часа и 77–83 запуска. С двумя worker slots и большей частотой смертей — около 6.18–6.79 часа и 75–81 запуска.

Это условный forecast при выполнении каждой оцениваемой задачи в пределах указанного effort и успешном прохождении 60-минутного monitoring. Он не включает ожидание owner approval, PR review, CI runner queue, Kaggle capacity/maintenance, реального deployment rollout или дополнительные циклы после опровергнутой hypothesis. P50/P90 не включают статистическую вариацию самой продолжительности исправления — это отдельные planning assumptions.

Параллельность ограничена не только числом дочерних окон. Task T1 и T2 имеют одного ответственного — RKB backend — и не должны выполняться двумя окнами одного holder одновременно. После смерти T1 backend lane сначала выделяется на reconciliation и продолжение T1; T2 не может стартовать раньше безопасного восстановления claim. Это добавляет примерно 45 минут к оптимистичному критическому пути относительно ошибочного расчёта «четыре задачи = четыре независимых исполнителя». Реальная capacity всё равно зависит от подтверждённых role IDs и Launcher/resource permits.

#### Что моделирование выявило в системе

**Уже предусмотрено проектом:** единая Goal; отдельные Incident/Problem/Hypothesis; Task DAG и приоритеты; Attempt отдельно от Task; durable checkpoints и native receipts; incident monitoring/closure; один существующий Task Launcher.

**Нужно довести до работающего продукта:**

1. Host callback между Task state changes и существующим Launcher: create/unblock/complete/relinquish должны запускать ready Task без ожидания следующего 10-minute Goal window. Прямой вызов в текущем дизайне помечен UNKNOWN.
2. Атомарный task.start/role claim + idempotent request_id, потому что coordinator windows могут перекрываться и два окна не должны запустить одного исполнителя дважды.
3. Надёжный successor flow: после смерти окна следующий executor находит тот же Task, branch/worktree, checkpoint и native operation; неизвестный side effect сначала reconciles.
4. Optional effort estimate на обычной Task и derived forecast в goal.review: P50/P90 wall-clock, task windows, coordinator windows, worker concurrency и явные assumptions.
5. Реальная оценка worker capacity: четыре независимых workstreams возможны только если четыре подходящие role/claim lanes и Launcher/resources действительно позволяют их исполнять. Само число 4 в симуляции не доказывает эту capacity.
6. Production gates: deployed SHA, same-ingestion TEXT/SEM/source readback, 22 productive streams, monitoring window и post-incident review. Commit/CI/merge не закрывают Incident.

Ни для этого не нужен второй scheduler, очередь, Worker Registry, Incident Manager или retry service. Периодическое Goal window остаётся уже заданной точкой восстановления; event-driven dispatch использует тот же Task Launcher.

**Статус проверки:** прогноз был рассчитан в focused Python harness и его исполняемый сценарий/Monte Carlo estimator добавлены в tools/model_goal_lifecycle.py. Полный запуск всего 2 500-line project script из project checkout в этой сессии отдельно не подтверждался; production integrations и реальная статистика окон остаются UNKNOWN.


### 61.11. Коррекция статуса Problem в моделировании

Предыдущий вариант §61.9 засчитал orphaned NOT_SENT Problem как resolved, опираясь на commit 1c56408 и placeholder readback reference. Это было недоказанно: source commit подтверждает наличие backend correction, но сам по себе не доказывает production non-reproduction для конкретной native operation. Placeholder reference не является реальным receipt.

Исправленная модель оставляет все пять Problems open, пока у каждого нет точного fix evidence и non-reproduction/domain evidence. Commit 1c56408 остаётся candidate-fix reference для P-orphan; T0 должен перепроверить exact current ingestion/operation state. Таким образом, текущее корректное модельное состояние — 0/5 verified resolved, а не 1/5. Это correction к предыдущему тексту, а не изменение реального RKB incident.


Добавлена отдельная проверка успешного closure branch: Goal не достигается по metric 22/22, пока не закрыт обязательный review criterion; Incident не переходит в resolved без полного monitoring window; S2 closure включает review. Linked Problem остаётся open до собственного non-reproduction evidence. Это проверяет независимость трёх lifecycle и не приписывает реальному RKB отсутствующие receipts.


### 61.12. Что подтверждает success-branch модели

В симулятор добавлен отдельный условный success-branch. Он не меняет исходный текущий state 8/22, а проверяет, какие доказательства потребуются, чтобы будущая система корректно завершила работу:

- даже при свежем throughput 22/22 Goal остаётся active, пока обязательный review criterion не подтверждён;
- Incident не может перейти в resolved без production restore readback и успешного monitoring window;
- в этом смоделированном S2 пути proportional review предшествует Incident closed;
- закрытие Incident не закрывает автоматически связанный Problem;
- Problem закрывается отдельно только после evidence исправления причины и non-reproduction.

Это важно для multi-agent orchestration: один агент может довести production restore, другой — выполнить review, а связанная Problem может оставаться открытой и получить отдельную prevention task. Состояния не схлопываются в один общий статус «всё готово».
