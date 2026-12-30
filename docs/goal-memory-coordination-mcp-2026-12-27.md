# Goal Memory & Coordination MCP
## Архитектура памяти, целей и координации для длительных multi-agent проектов

**Дата:** 27 декабря 2026  
**Последнее обновление:** 29 декабря 2026  
**Статус:** исследовательский проект; архитектурное предложение, не реализация  
**Пилотный кейс:** RKB-comments  
**Ветка:** `chatgpt/goal-memory-coordination-mcp-20261227`

---

## 1. Решение в одном абзаце
> **Архитектурная модель:** один общий PostgreSQL memory corpus Goal Memory с тремя областями global / project / role; роли свободно читают память друг друга. Goal Memory владеет отдельным PostgreSQL instance и всем его lifecycle: provisioning/start, database_generation/writer_generation, private endpoint, read/write roles, migrations, readiness, backup и restore. Отдельно MCP хранит непрерывную связь project/role → preferred Git worktree: следующее окно получает зарегистрированный рабочий checkout роли, а не создаёт новый из-за dirty status. goal_id — lifecycle tag временных project/role memory rows. DevCoveer остаётся bounded thin control/transport plane; вычисления выполняются в отдельном target runtime Goal Memory (в текущей модели — Kaggle), не в RKB. RKB — работающий технический образец: его protocol, PG ownership, migration, BGE/admission и recovery patterns можно адаптировать, но его PostgreSQL, WSS route, BgeQueue, worker, Dataset и конкретный TargetRuntime не являются инфраструктурой Goal Memory. Никакие Goal Memory tables/schema/data/code/migrations не добавляются в проект RKB. Канонический title/body сразу доступен FTS после commit в Goal Memory PG; chunks и vectors появляются позже через собственную indexing pipeline. MCP не только выбирает путь, но и объясняет агенту, где работать, что делать, какими инструментами и почему. Завершение цели удаляет только временные memory rows с соответствующим goal_id, но не стирает постоянную role/project memory или незавершённый worktree.


Нужен общий Goal Memory & Coordination MCP, через который независимые окна ChatGPT/OpenCode/Codex работают над одной длительной целью, не теряя требования, знания, задачи, проблемы, гипотезы, текущее состояние и практическую работу предыдущих окон. Память должна вести себя как общий searchable journal: экземпляр роли читает релевантную историю, работает, затем по ходу добавляет наблюдения, гипотезы, попытки, выводы и ссылки на receipts. Следующий экземпляр продолжает по журналу с последней сохранённой записи; если предыдущее окно умерло, это обычный сценарий, а не незакрытая транзакция или блокер. Главная функция системы — **снизить повторные расследования и потерю рабочего контекста между независимыми окнами**.

Ролевую модель RKB-comments не менять. Существующие Global Driver, PG Steward, FIOO и FQO остаются четырьмя независимыми rotating accountabilities. Инструменты и процедуры не вшиваются в charters ролей: они хранятся как версионируемые execution recipes и capabilities. MCP знает цель, роли, project/goal owner requirements, решения, доказательства, открытые задачи и способы действий; он не подменяет исполнителя и не становится новым Launcher.

**Размещение с опорой на RKB как технологическую модель:** Goal Memory хранит canonical memory corpus в собственном PostgreSQL instance, которым владеет и управляет Goal Memory runtime. У него свои database/writer generations, роли и grants, connection pools, schema/ledger, readiness, backup, snapshots и restore. Если целевым compute host остаётся Kaggle, это отдельный Goal Memory-owned run/kernel/database/backup lifecycle, не RKB notebook, cluster, PGDATA или Dataset. DevCoveer может выполнять bounded control/identity/transport функции; повторное использование generic DevCoveer API допускается только после отдельного доказательства публичного контракта и прав доступа. Конкретные RKB route/queue/worker/PG owner/Dataset остаются reference-only. `/kaggle/temp` и другие session scratch locations не являются долговременным хранилищем.

MCP не должен быть отдельной новой инфраструктурной империей, но независимое владение данными обязательно. Goal Memory имеет собственный PG owner и собственный persistence/recovery lifecycle; он не подключается к RKB PG и не добавляет предметные компоненты в RKB. Generic DevCoveer host/transport capability можно использовать только по независимо проверенному интерфейсу. Иначе Goal Memory реализует минимальные собственные transport/compute компоненты в своём репозитории. Не создавать лишние сервисы внутри самого Goal Memory: по одному выбранному target runtime, PG owner, durable path и BGE indexing path.

## 2. Что в действительности сломано в RKB-comments

### 2.1. Продуктовый разрыв — подтверждённый

В v36 (27 декабря) мониторинг/crawler произвели полезные промежуточные данные, однако критический путь от публикации VK до доказательной основы комментария не сработал.

| Показатель v36 | Наблюдавшийся результат |
|---|---:|
| Новые VK posts | 28 |
| Новые sources | 24 |
| Source triage | 17/17 |
| Post triage | 22/26 |
| RKB queries planned | 27 |
| Реальные local rkb_search calls | 0 |
| PG executions / passages | 0 / 0 |
| Полный cycle_complete | нет |

Источники: [v36 raw ledger и checkpoint](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798378537431139), [разбор физических запросов и незавершённых постов](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798378626749479).

Это значит, что количество обнаруженных публикаций, моделей, тестов или запланированных RKB запросов нельзя считать главным продуктовым результатом. На разработческом этапе полезный результат — реальный preview комментария с точными source/passage IDs либо обоснованный abstention. Публикация в VK — отдельная production capability и не нужна для доказательства preview-пути.

### 2.2. Главный пример: рабочая Kaggle-процедура забывается между окнами

Это не абстрактное предположение о «плохой памяти». В Slack есть воспроизводимая цепочка ошибок.

**Уже существовало подтверждённое знание:** официальный Kaggle CLI использовался ранее, и окна получали успешные push receipts с provider version. Например, [PG Lab v7: официальный push вернул Kernel version 7 successfully pushed](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798325095467589); в соседнем сообщении зафиксирован push с конфликтом наблюдаемой версии 6/7, требовавший reconciliation, а не повторной отправки ([receipt conflict](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798325298209739)).

**Затем было забыто, как вызывать известный путь.** Одно окно отправило Direct Ops запрос `run_tool(tool=kaggle_RKB)`. Такого tool name нет в разрешённом enum. Серверный код отверг его до запуска процесса; это локальная ошибка маршрутизации/контракта, а не ответ Kaggle API. Source trace записан в [Slack finding](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798208685937389).

После этого были сделаны shell smoke-тесты, проверявшие наличие alias `kaggle_RKB` во вложенном interactive shell. Они завершились за 16–17 ms с exit 1 и пустым stdout/stderr. Такие тесты не вызывали Kaggle API или CLI и ничего не доказывали о credentials. В треде прямо установлено, что установленный `kaggle` находился в `/home/dev/.local/bin/kaggle`, а отсутствие alias `kaggle_RKB` не означало отсутствие рабочего официального пути: [классификация smoke failures](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798207423228149), [независимая проверка](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798208124010019).

Позже отдельные прямые запросы `kernels.get`/`GetKernel` в конкретных execution contexts действительно возвращали 403/permission denied, а `kernels list` — Authentication required ([точный read-only receipt и интерпретация](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798378486953329)). Это наблюдения конкретных операций, но не доказательство недоступности всего официального Kaggle пути. Нельзя смешивать:
- неизвестный или запрещённый MCP/Direct Ops tool;
- неверный способ запуска shell;
- отсутствующий alias;
- ошибку конкретного CLI/API endpoint;
- реальный auth/permission отказ;
- корректный push с отдельной проблемой status/readback.

**Что следующее окно должно было получить из памяти до диагностики:**
1. `kaggle_RKB` не является разрешённым generic Direct Ops tool; его нельзя выдумывать как имя executor.
2. Отсутствие alias `kaggle_RKB` не доказывает отсутствие CLI, установленного SDK, авторизации или успешного provider route.
3. Официальный Kaggle CLI уже использовался для push; применять зафиксированный проектный маршрут, а не строить новый способ запуска.
4. Push, status, get, pull и output — разные операции с разными доказательствами. Успех одной не доказывает доступность остальных.
5. Перед выводом о блокировке читать текущую процедуру и последние успешные receipts, сверять installed CLI/SDK, account identity, точный kernel slug, provider version, operation/job ID и тип ошибки.
6. Локальный wrapper error не превращать в общий AUTH blocker; не переключать аккаунт и не менять credentials/ACL без отдельного фактического основания.
7. Процедура должна иметь точные ссылки на первичный источник и дату/версию последней успешной проверки.

Именно здесь единый MCP дал бы максимальный эффект: по запросу «запустить Kaggle kernel» он сначала возвращает проверенную процедуру, запрещённые ложные маршруты, preconditions и последний успешный receipt, а не позволяет окну начать с выдуманного tool name.

### 2.3. Координационная память тоже теряется

В том же треде встречались:
- START/TAKEOVER, которые сообщали несовместимых владельцев одной роли;
- назначения, уже отменённые более поздним HANDOFF;
- окно, которое после передачи роли продолжало ссылаться на старого держателя;
- owner-correction сообщения, нужные для исправления этих claims.

Примеры: [owner correction](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798378452245659), [явный relinquish после коррекции](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798378514777499), [коррекция назначения PG Steward](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798379591069329).

Это не повод убрать роли. Проблема в том, что роль и её текущий holder восстанавливаются вручную из длинной хронологии свободного текста. Нужен машинно-читаемый current state, связанный с исходными Slack events.

### 2.4. Доказательства между окнами расходятся

Предыдущий аудит выявил, что Worklog/Handoff отставали от более позднего результата в Slack: документы сообщали RUNNING и Dataset v11, а свежий Slack receipt уже фиксировал terminal PARTIAL и Dataset v12 readback. Это вынуждало следующее окно заново сверять состояние и могло направить его на устаревшую задачу.

В документах RKB уже есть полезные правила: начинать с полного чтения canonical Slack thread, затем читать root Worklog, current Handoff, acceptance и restore context; различать receipt, checkpoint и summary; регистрировать CHANGE START/RESULT; сохранять точные HEAD, SHA, tests, Notebook pin и provider receipts. MCP не должен дублировать это ещё одним параллельным процессом. Он должен автоматически собирать компактный continuation packet и сигнализировать расхождения между источниками.

### 2.5. Незакоммиченные изменения не становятся передачей работы

Регистрация branch-local/untracked результата сама по себе не делает его доступным другому окну. Следующий агент может не иметь того же worktree или не увидеть локальный файл. Это не просто проблема индекса памяти: это проблема переносимости артефакта.

Правило для MCP: локальная правка может быть отмечена как результат, но handoff считается пригодным для продолжения только когда есть один из проверяемых references:
- опубликованные branch + commit/HEAD + paths;
- доступный PR или GitHub artifact;
- source handoff/capture с точным ID и SHA;
- явно доступный shared worktree с физическим path, branch, HEAD, digest и подтверждённой адресуемостью следующему исполнителю.

Статус `uncommitted/local_only` должен быть явным и повышать приоритет упаковки/передачи. MCP не вправе выдавать «следующий агент увидит эти изменения» без подтверждения доступности.

### 2.6. Технический блокер не следует объяснять только памятью

В v36 действительно было ноль RKB вызовов. Отдельная причина Stage C — в чистом OpenCode workdir создавался runtime, но сам plugin/CLI и PG inputs в него не материализовывались; одного текста prompt «вызови rkb_search» недостаточно, чтобы tool оказался доступен модели. Эта проблема отражена в [PG/Global follow-up](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798380359968899).

Это реальная проблема provisioning/integration, а не пробел памяти. MCP должен вернуть известные рецепты и историю диагностики, но не объявлять runtime readiness без фактического вызова и receipts.

Аналогично v36 имел 48 физических inference attempts: 39 inference_ok и 9 provider_free_limit; четыре логических post решения остались незавершёнными. Это отдельная зона FIOO. Наличие модели в каталоге не доказывает полезную пропускную способность, tool compatibility или vision compatibility.

## 3. Что не менять в ролевой модели

Сохраняются четыре независимых направления и их текущие charters. Их смысл — разделять результатную ответственность, а не назначать каждому агенту отдельную технологию.

| Роль | Неподменяемая ответственность | Что должен вернуть MCP |
|---|---|---|
| Global Driver | Целостное движение к следующему пользовательскому результату; совместимость изменений; end-to-end assembly; goal-level prioritization/reprioritization | Критический путь, blockers, совместимые изменения, критерии продукта, актуальный task order с причинами и ближайший интеграционный результат |
| PG Steward | Поисковый/PG workstream и его сквозная техническая приёмка | Проверенные процедуры, stage state, точные runtime receipts, открытые дефекты, следующий диагностический шаг |
| FIOO | Полезная zero-cost inference capacity, quota-aware continuation и совместимость маршрутов | Проверенные model/runtime/task capabilities, физический и логический ledger, resumable backlog |
| FQO | Recall-first качество prefilter/triage, denominator-backed evaluation и false-negative контроль | Holdout, знаменатель, missingness, оценки и следующий допустимый quality audit |

Роли остаются rotating accountabilities, не постоянными агентами и не отделами. В одно окно временно можно передать несколько ролей только по действующим правилам и с явной фиксацией. MCP должен рекомендовать роль по незакрытой ответственности и текущей покрытости, но не менять charter, не сливать роли и не добавлять постоянную пятую роль.

**Технологии отделяются от роли.** В charter не должны быть зашиты OpenCode, Kaggle CLI, PostgreSQL, BGE, shell, конкретная модель или provider. Это версии execution recipe/capability. Если OpenCode завтра заменён другим рантаймом, меняется adapter/recipe, а роль остаётся прежней.

## 4. Архитектура памяти Goal Memory с использованием проверенных паттернов RKB

### 4.1. Три scope без ролевых ограничений

Одна searchable memory содержит три области:
- **global** — общие знания об инструментах, MCP/CLI, средах, типовых процедурах, проверенных приёмах и технических фактах, применимых в нескольких проектах;
- **project** — долговременная память конкретного проекта: архитектура, conventions, интеграции, межролевые решения и повторно используемые уроки;
- **role** — практическая рабочая история одной или нескольких ролей внутри проекта: расследования, результаты, попытки, изменения, тесты, receipts и следующие полезные шаги.

Это три scope одного журнала, не три БД и не три очереди. Никакого ACL по роли нет. Любая роль может читать global, project memory и role memory любой другой роли в том же проекте. По умолчанию компактный bootstrap нового окна включает global + текущий project + все role-записи этого project. Это намеренно узкий контекст для быстрого старта, а не предел доступного знания. При диагностике неожиданного отказа, отсутствующей capability, расхождения expected/actual или попытке остановить работу действует глубокий cross-project поиск по §56: все доступные проекты и все три scope, без неявного project_id/role_keys/goal_id narrowing. role_keys — поисковые метки, не ACL; отсутствие фильтра означает поиск по всем записям, доступным текущей identity, с сохранением tenant/security/data-sensitivity boundaries. Одна запись может содержать несколько role_keys, если агент одновременно ведёт несколько ролей; текст не дублируется. Смена текущей роли не влияет на доступ к памяти.

Цель не образует четвёртый scope. goal_id — необязательная lifecycle-метка временной записи внутри project/role scope. При завершении цели удаляются только записи с этим goal_id; постоянные project/role записи без goal_id переживают смену цели. Global-знания не привязываются к завершённой цели.

В общей памяти про инструменты хранить переиспользуемое знание и ссылки на актуальные канонические инструкции, а не секреты и не копии всех README. Например: какой разрешённый Kaggle route использовать, где находится skill, какая ошибка вызова не доказывает auth outage, какой инструмент отвечает за тип операции. Источники с версиями и изменяющимися контрактами должны содержать ссылку и дату последней проверки.

### 4.2. Размещение: DevCoveer control plane, собственный PG и target runtime Goal Memory

**DevCoveer — только thin control/transport plane, не compute host:**
- существующие auth, identity и admission; project/role keys передаются как контекстные метки, но роль не создаёт ACL и не ограничивает чтение;
- компактные request IDs, receipt metadata и минимальное current control information;
- короткий bounded raw spool для opaque durable append до remote apply;
- bounded transport между Goal Memory MCP/control plane и его собственным target runtime; конкретный generic DevCoveer route/API должен быть независимо подтверждён как публичная platform capability. Наличие `/bge-worker/channel` в RKB не даёт права или основания использовать этот RKB route для Goal Memory;
- только минимальные envelope/protocol checks, необходимые для безопасной маршрутизации и admission; содержимое записи не парсится, не нормализуется, не chunk-ится и не анализируется на DevCoveer;
- для role-worktree continuity допускаются короткие Git/workspace control operations: проверить repo identity, path addressability, branch/HEAD и компактный status/diff summary. Это управление рабочим пространством, а не вычислительная обработка данных; полные repo scans, builds, tests и тяжёлые процессы не должны превращаться в фоновую нагрузку DevCoveer.

**Жёсткая граница вычислений:** все вычислительные и data-processing операции этого MCP выполняются в target runtime, которым владеет Goal Memory (в текущей модели развёртывания — отдельный Kaggle target). DevCoveer не используется как локальный accelerator, fallback или место «временно посчитать, пока target недоступен». На DevCoveer запрещены:
- SQL/FTS execution, поиск по корпусу, candidate generation, filtering/ranking, RRF/fusion и сборка/постобработка search results;
- payload/content hashing, parsing beyond minimal transport envelope, normalization, tokenization, chunking, deduplication и любые data transformations;
- query/document embedding, BGE/ONNX/PyTorch/model loading, inference, classification, summarization, reranking и OCR;
- ETL, аналитика, batch jobs, индексация, векторизация, локальные corpus/index/cache copies и собственные compute workers;
- тяжёлые retry/poll loops или любые обходные вычисления при недоступности Kaggle.

**Goal Memory-owned target — единственный compute/data/search plane:**
- один собственный PostgreSQL 17/pgvector writer для canonical memory rows, typed projections, FTS/GIN и scope/time indexes;
- собственные обработка содержимого, schema/content validation, deduplication и content hashes;
- весь memory.search: lexical SQL/FTS, query encoding, dense retrieval, filtering, scoring, ranking/fusion и result assembly;
- весь memory.append после transport admission: canonical PG write, generated FTS maintenance, chunking/token counting, BGE-M3 document embeddings и vector/index updates;
- один bounded BGE indexing path/worker внутри Goal Memory target; RKB BgeQueue/controller/process не используется как runtime dependency.

**Режим деградации:** если собственный Goal Memory target недоступен, не получил admission или исчерпал свой compute/resource permit, control plane только сохраняет уже принятый opaque request в пределах собственного bounded durable intake и возвращает точный pending/backpressure receipt. Он не выполняет запрос локально, не запускает альтернативную модель/индекс и не крутит горячий retry loop. Когда bounded capacity исчерпана, применяется согласованный Goal Memory admission/backpressure contract, а не перенос нагрузки на DevCoveer.

Для DevCoveer должны быть заданы и проверены измеримые resource ceilings: CPU time/utilization, resident memory, spool bytes/disk I/O, network I/O и длительность control operation. Конкретные численные лимиты нельзя выдумывать: их нужно снять с текущего runtime и согласовать с уже существующими host limits в read-only аудите. До такого измерения требование — только bounded control work, без отдельной фоновой вычислительной нагрузки.

Для persistence Goal Memory использует собственный PG base/backup/snapshot и собственный подтверждённый continuation/recovery contract. Не создавать snapshot version на каждую запись; checkpoint cadence и remote recovery выбираются и проверяются для Goal Memory отдельно, по RKB как образцу. DevCoveer raw spool — только короткий opaque intake/control buffer, а не corpus, compute staging area или альтернативное долговременное хранилище.

### 4.2.1. RKB как референс transport/runtime patterns, не как shared runtime

**Здесь описываются образцы протокольных и runtime решений RKB, а не подключение к его живым ресурсам.** Goal Memory выбирает и реализует собственную транспортную и runtime композицию. Source refs в §22 нужны для изучения проверенных паттернов: RKB [architecture](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/main/docs/architecture.md), [storage](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/main/docs/storage.md), [accepted-source WSS](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/main/docs/testing/accepted-source-wss.md), [target runtime composition](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/main/docs/testing/kaggle-target-runtime-composition.md), [bge_channel.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/32690e52db3ea39f9c077d513325a8ca75b27293/src/regional_knowledge/bge_channel.py) и [kaggle_target_runtime.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/115e3d9a1b36a0d6200a2ffeeae01b5ec3b78e8d/src/regional_knowledge/kaggle_target_runtime.py). Эти source refs не являются доступом/разрешением использовать RKB route, queue, process, PG или Dataset.

#### Физическая топология Goal Memory — отдельный runtime

1. Goal Memory выбирает собственный поддерживаемый transport endpoint/host composition. Generic DevCoveer ASGI capability можно использовать только по независимо проверенному интерфейсу; RKB-only `channel_route(queue, ...)` и `/bge-worker/channel` не считаются таким интерфейсом.
2. Если выбран Kaggle, отдельный Goal Memory worker сам инициирует authenticated outbound connection к выбранному control endpoint. Он не подключается к RKB worker/controller, не использует RKB run/launch identity и не публикует собственный PG наружу.
3. ATTACH/WELCOME/READY, connection_generation, heartbeat, stop/drain и reconnect из RKB служат протокольным образцом. Goal Memory реализует/настраивает эквивалентные состояния в собственном контуре и связывает их со своими PG/BGE readiness probes.
4. Goal Memory владеет своими target worker/controller, durable-intent/recovery records, admission limits и backup/restore callbacks; не регистрирует producer в RKB BgeQueue и не переиспользует RKB ControlSpool/RecoveryJournal/Dataset, пока generic platform contract не будет отдельно доказан и разрешён.

#### RKB-классы протокольных сообщений как reference mapping (не wiring Goal Memory)

| Операция Goal Memory | Класс RKB transport | Важное правило |
|---|---|---|
| memory.search и другие bounded reads | RKB reference: Ephemeral QUERY → QUERY_RESULT | Goal Memory реализует эквивалентный bounded read в своём transport; сохраняет request/turn/connection identity, deadline, scope и min_data_seq semantics, не превращая read в durable mutation и не считая read result подтверждением resource release. |
| goal.get/list/review, read-only проверки задач и гипотез | RKB reference: typed QUERY / read-result | Goal Memory создаёт собственные typed read handlers и bounded results; его PG/search выполняются только на Goal Memory target. |
| memory.append | RKB reference: Durable DISPATCH → RESULT → ACK | Goal Memory реализует собственный typed durable mutation path с неизменным request_id/operation key, job/claim identity и собственными database/writer generations. RKB source_command не является generic memory API: он требует отдельную source-import owner authority и exact native source seal. |
| goal/task/problem/hypothesis mutations | RKB reference: тот же durable command/result/ack pattern | Goal Memory использует typed operation, exact preconditions, idempotency identity и domain receipt в собственном выбранном transport; не смешивает контрольные доменные записи с memory body. |
| Асинхронный chunking/embedding memory_chunk | RKB reference: bounded async indexing producer/worker | Goal Memory запускает projection job после commit в собственном PG и выполняет её собственным indexing/admission path; это не часть условия Saved для исходной записи. |

Goal Memory реализует typed request/result payloads и allowlisted operation handlers внутри собственного выбранного transport. RKB показывает полезные свойства QUERY vs durable mutation, но Goal Memory не расширяет и не регистрирует handlers в RKB transport. Имена операций фиксированы в Goal Memory server; нельзя принимать произвольное имя Python handler, SQL или tool method от модели/клиента.

#### Семантика ACK, resource release и reconnect, которую Goal Memory реализует в своём контуре

- QUERY_RESULT завершает ephemeral caller response, но не является durable ACK и сам по себе не освобождает фактический compute resource. Освобождение подтверждается отдельным RESOURCE_RELEASED с exact resource/claim/dispatch generation либо свежим согласованным RESOURCE_STATE/probe. RESOURCE_RELEASED также не доказывает PG commit.
- Для durable mutation result/ACK относятся к доставке и принятию точного outcome; Saved выдаётся только после commit в Goal Memory PG и выполнения собственного Goal Memory durability/readback contract. ACK, освобождение compute claim и domain commit не взаимозаменяемы. RKB storage contract даёт образец доказательств, но не является контрактом/хранилищем Goal Memory.
- В собственном Goal Memory reconnect новый connection_generation заменяет attachment и fences старый socket. Старые ephemeral reads отменяются и не переносятся в новую generation. Durable job не создаётся заново: Goal Memory controller восстанавливает прежний job_id/claim/operation identity, сначала reconciles applied/recovery receipt в собственном ledger и только затем продолжает доставку/settlement. Потеря ответа после commit в Goal Memory PG не даёт права отправлять второй append с новым idempotency key.
- Cancelled/late QUERY result не переносится в новый turn/connection. Compute debt освобождается только по exact release или свежему aggregate idle proof; heartbeat, QUERY_RESULT, socket close и STOP сами по себе не служат release/terminal доказательством.
- Goal Memory выбирает bounded sender queue, frame-size checks, in-flight credits, deadlines, reconnect budget/backoff и flow-control для своего transport. Код RKB показывает type-specific frame caps и bounded send queue; их конкретные числа — только исходные reference values, не готовые Goal Memory limits. Для Goal Memory выбрать payload cap/admission weight после измерения собственных journal entries и target capacity; large payloads передавать своим bounded byte/reference path, не гигантским JSON frame.

#### PostgreSQL — собственный Goal Memory instance и owner

1. Goal Memory получает собственный PG instance/cluster/database и одного явного владельца процесса/соединений. Владелец фиксирует собственные database_generation и writer_generation, private Unix socket, non-root service identity, exact binary/extension/schema pins и закрывает публичный PG listener. Bootstrap/admin authority используется только для собственного init/migrations/maintenance.
2. Базовый вариант — **отдельный Goal Memory PostgreSQL instance**, не database/schema в RKB instance. Создать собственную `goal_memory` schema, memory_entry, memory_chunk, memory_source_ref и независимые ordered/checksummed SQL migrations + ledger. Собственные минимальные migration/read/write roles; не использовать `rkb_reader`, `rkb_writer` и не выдавать Goal Memory runtime superuser.
3. memory.search использует собственный bounded read pool/handler; durable mutations — собственный ограниченный writer path. Модель не передаёт SQL и не может менять schema/migrations. Goal Memory schema revision/readiness сверяется с его database_generation/writer_generation; не принимается arbitrary PGDATA и не допускается неучтённый второй writer.
4. Если target — Kaggle, это отдельный Goal Memory-owned run/kernel/PG cluster и независимые backup/restore artifacts. Объединение с RKB instance, process, PGDATA, writer, schema, roles или Dataset запрещено. RKB lifecycle/restore служит образцом свойств и доказательств, не фактическим владельцем.

#### BGE и durable persistence — собственный Goal Memory lifecycle

- Выбрать и закрепить собственные Goal Memory BGE-M3 model/space/tokenizer/input pins; характеристики RKB — reference и требуют независимой проверки/acceptance.
- После собственного `memory_entry + memory_source_ref` commit собственная FTS projection сразу доступна. Собственная bounded indexing/admission queue Goal Memory принимает indexing job и направляет его одному resident BGE process в своём target; RKB BgeQueue и book/story producer permits не используются.
- memory.search исполняет FTS и dense search на Goal Memory target и возвращает только bounded ranked hits/excerpts/source refs. Не отправлять query/document vectors назад на DevCoveer; там остаётся только routing и presentation.
- Canonical persistence следует собственному Goal Memory backup/snapshot/restore contract: consistent PG base + нужный WAL/indexes, verified manifest/cursor, exact artifact version pin, replay/reconciliation, fenced promotion/restore и независимая backup политика. Живой PGDATA нельзя копировать обычным cp; session scratch не является источником истины.
- RKB checkpoint/base/backup cadence — примеры для оценки, но Goal Memory задаёт свои cadence, RPO/RTO, retention и capacity budgets на собственных фактических объёмах. Никакие RKB Dataset version/GC или backup artifacts не используются для Goal Memory.

#### Что переиспользуется, а что добавляется

**Переиспользуемые как проверенные технические паттерны (не как общие ресурсы):** ATTACH/WELCOME/READY generation lifecycle; bounded sender/outbound buffering; durable intent/result/ack separation; explicit PG owner/modes/generations; private socket; read/write pool pattern; BGE model/tokenizer pinning; Dataset snapshot/publish/restore/GC; readiness and restore-before-ready.

**Собственная предметная и runtime работа Goal Memory:** independent PG instance/owner/schema/ledger/grants; Goal Memory target, transport integration and durable receipt/recovery store; typed memory.append/search and coordination operations; Goal Memory access/scoping checks; own BGE indexing/admission path; own backup/snapshot/restore; own health/readiness and end-to-end acceptance. RKB is the source of patterns and test examples, not the live substrate or place for Goal Memory code/data.
### 4.3. Асинхронная запись, которая не теряется

memory.append — это durable mutation, не ephemeral QUERY и не best-effort telemetry. Агент отправляет запись и получает быстрый receipt, после чего продолжает работу; окно не ждёт BGE vectorization. Goal Memory реализует собственный allowlisted durable request/receipt lifecycle для своего target/runtime. RKB DISPATCH → RESULT → RESULT_ACK, authenticated attachment, claim, operation identity и generation fencing используются как образец семантики, а не как подключение к RKB controller/spool/PG.

1. Control plane выполняет identity/admission check и записывает durable intent в Goal Memory-owned bounded journal/spool либо в отдельно подтверждённый generic host primitive. Opaque payload остаётся ограниченным и адресуемым тем же idempotency key; generic read QUERY не может создавать durable append.
2. Goal Memory controller/transport отправляет durable command в собственный target attachment. Retry/reconnect сохраняет исходные request/job/claim/operation identities; неизвестный outcome сначала reconciles, а не получает новый ключ. Конкретный transport выбирается в GM-0014.
3. Goal Memory handler валидирует typed input и scope, проверяет собственные database_generation/writer_generation и выполняет одну PG transaction: `goal_memory.memory_entry` + все `memory_source_ref` + applied/idempotency receipt. `request_key UNIQUE` и `payload_sha256` защищают от дубля и конфликта одинакового ключа с изменённым payload. Commit в Goal Memory PG делает title/body немедленно видимыми через его FTS.
4. Goal Memory durable job возвращает typed RESULT; его собственный controller/receipt path подтверждает outcome и требуемую долговременную сохранность. Только после точного PG commit + согласованной Goal Memory durability/readback семантики разрешён финальный Saved/ACK. Локальный pending или RESULT до settlement не называются Saved.
5. Если transport оборвался после PG commit, тот же operation key/job/claim reconciles к существующему applied receipt и тому же entry ID. Handler не выполняет второй INSERT и не запускает повторную BGE обработку принятой записи.

Chunking/embedding — отдельная асинхронная проекция в Goal Memory-owned indexing/admission path после commit в его PG. Её задержка/ошибка меняет только BGE projection status (pending/ready/error), но не откатывает FTS visibility и не блокирует ACK о canonical domain commit в пределах собственного Goal Memory durability contract. Transport ACK, resource release и domain Saved — разные состояния; RKB здесь задаёт только различие семантики.

Гарантия означает отсутствие silent drop, effectively-once domain mutation через стабильный operation identity и восстановление точного outcome после reconnect/restore. Goal Memory использует один собственный bounded durable-intent/recovery path и один собственный indexing/admission path; не добавлять конкурирующие broker/queue/retry-worker/spool/controller внутри Goal Memory и не зависеть от соответствующих ресурсов RKB.

### 4.4. Лексический индекс сразу, вектор — позже

Первичный PG INSERT сразу создаёт searchable lexical record/tsvector; GIN и scope indexes обновляются в рамках обычного PG index maintenance. После commit запись уже находится через memory.search без ожидания BGE.

Затем собственная Goal Memory indexing/admission pipeline асинхронно ставит job на chunking и document embedding. В Goal Memory target используется один свой resident BGE-M3 process с независимо закреплёнными model/tokenizer pins, permits и search reserve. Результат записывается только в `goal_memory.memory_chunk`; hybrid retrieval начинает учитывать chunk после readback готовой projection. До этого lexical retrieval остаётся полноценным доступным путём. Не регистрировать эту нагрузку в RKB BgeQueue и не считать её BGE process общим.

Новый BGE job не является условием успешной записи. Его задержка, capacity wait или временная недоступность модели не откладывают INSERT, lexical visibility и другие роли/цели.

### 4.5. Разделение источника и поисковых проекций

Исходный memory record — canonical content. Chunk rows, tsvector и vector — производные searchable projections в собственном Goal Memory PG, которые могут быть созданы позже и перестроены из source record. Не дублировать полные source logs или документы; сохранять короткую интерпретацию и exact refs. Индексация адаптирует RKB pattern typed search projections, но хранится и обслуживается независимо от RKB book passages/stories.

Не добавлять DevCoveer-side FTS mirror или отдельный SQLite memory corpus. Если Goal Memory PG/backup runtime недоступен, действует собственный durable request/backpressure contract; не делать вид, что ephemeral spool является готовой поисковой копией.

### 4.6. Source of truth

- Журнал памяти — источник непрерывности работы и повторно используемых знаний.
- Provider receipts — источник фактов о внешних запусках.
- Репозиторий и commit SHA — источник истины о коде.
- Тестовый output — источник конкретной проверки.
- Slack — координационное обсуждение и точные source refs.
- Owner requirements хранятся в отдельном project/goal register и управляются через owner_requirement MCP functions; память может хранить только reference/finding, но никогда не становится источником требований.

Большие логи, notebook outputs и корпуса остаются в owning systems. В памяти — короткий вывод, provenance и ссылка.

### 4.7. Очистка после достижения цели

goal_id задаёт жизненный цикл записи, но не является отдельным scope. При завершении конкретной цели:
- удалить все memory_entry rows с этим goal_id независимо от project/role scope;
- каскадно удалить их memory_chunk и memory_source_ref rows;
- pending BgeQueue work для удалённого parent entry должна завершаться безопасным no-op после проверки существования родительской записи; не оставлять orphan chunks/vectors;
- не трогать global и постоянные project/role записи с goal_id IS NULL;
- не удалять и не менять owner requirements: project entries остаются применимы между целями, goal entries остаются в истории своей цели; withdrawal/supersession требует отдельного authenticated owner decision.

Переиспользуемое знание сохраняется отдельным новым append в global/project scope без goal_id; это обычная запись, а не promotion service или обязательный workflow. Постоянная role memory также может жить между целями, если её записи не привязаны к завершённому goal_id. Временная project/role history удаляется.

Очистку запускает существующее goal-complete действие. Не добавлять отдельный GC service/queue. Старые immutable Dataset snapshots/weekly backups перестают содержать очищенные данные только по мере обычной RKB retention/GC ротации; удаление из активной PG не означает немедленное физическое удаление из всех retained backups.

## 5. Как сделать так, чтобы окна действительно пользовались памятью

### 5.1. Обязательный goal bootstrap

Каждое окно, которое работает с известной постоянной целью, начинает не со свободного поиска по репозиторию, а с одного явного вызова goal.bootstrap(goal_ref).

Bootstrap возвращает компактный пакет:

1. Текущую цель и её revision.
2. Критерии успеха и текущий product stage.
3. Active project requirements + требования только текущей goal; IDs/revisions, provenance и delta с прошлого review checkpoint.
4. Существующие роли, их актуальные holders и последнюю содержательную heartbeat/handoff evidence.
5. Текущие top blockers и открытые decisions/UNKNOWNs.
6. Последний проверенный продуктовый результат и его receipts.
7. Единый task board: ready/blocked/running/done, зависимости и причины блокировки; launcher job/chat refs для незавершённых запусков.
8. Нерешённые problems и hypotheses, их evidence refs и связанные tasks.
9. Приоритетные ready tasks по ролям и acceptance criteria goal, ещё не покрытые задачами.
10. Подходящие memory hits — прошлые ошибки, успешные процедуры, relevant decisions.
11. Важные time-based obligations/milestones, которые просрочены или близки к сроку.
12. Компактный участок Goal decomposition: текущая milestone, покрываемые criteria, ближайший runnable debug run и самый близкий недостающий prerequisite. Не копировать в bootstrap весь архитектурный документ.
13. Canonical coordination thread.
14. После role recommendation/claim — зарегистрированный primary role worktree: repository identity, host/runtime, physical path, branch, exact HEAD, свежее состояние staged/unstaged/untracked, доступность из текущего host runtime, причина выбора и ссылки на relevant handoff/diffs/test receipts.

Пакет должен быть коротким и достаточным для начала работы. Полная история не копируется в контекст модели. Worktree observation должна быть свежей: прошлый status snapshot нельзя выдавать за текущее состояние. MCP объясняет, почему выбран именно этот checkout и что делать дальше, а не просто возвращает path. Для memory hits каждая запись содержит ID, краткую суть, класс доверия, дату/актуальность и точный source ref.

### 5.2. Постоянное использование без блокирующего протокола

Окну недостаточно один раз получить bootstrap. После выбора роли оно должно искать предыдущую рабочую историю этой роли до начала действий и добавлять запись после каждого значимого результата: найденный факт, новая гипотеза, проверенная/отвергнутая причина, неудачная попытка с объяснением, изменение, тест, provider receipt или следующий полезный шаг.

Это правило следует внедрять через уже существующий путь инструкций при старте/продолжении задачи (Task Launcher / start_task / continue_task) и доступные MCP/workspace tools. Не добавлять новый scheduler, lifecycle state machine или обязательный close hook. goal.bootstrap включает свежие global/project записи и всю подходящую role memory проекта, определяет роль и разрешает её worktree; memory.search позволяет углубить историю. Инструкции должны быть state-aware: exact path/branch/HEAD, действия, ожидаемый результат и причина выбора.

**Смерть окна — нормальный случай:** последний committed INSERT остаётся в журнале; следующий экземпляр выполняет поиск по цели и роли и продолжает. Он может увидеть незавершённую мысль или отсутствие финального вывода — это не ошибка журнала и не блокер. Он проверяет фактические receipts/артефакты и дописывает продолжение. Работа не ждёт work.close, handoff=complete или подтверждения предыдущего экземпляра.

**Каждая штатно завершившаяся попытка обязана оставить полезный результат, а не только факт запуска.** task.start даёт окну один конкретный execution slice и ожидаемый contribution. Допустимый contribution: завершённый deliverable с evidence; durable verified progress/checkpoint; обоснованная новая или обновлённая связанная задача; review finding с точной причиной и rework instruction; обоснованная приоритизация/reprioritization; устранённый blocker либо узкая evidence-backed диагностика с реальным unblock step; verified no-action, когда outcome уже достигнут или безопасной дальнейшей работы объективно нет. Один лишь bootstrap, чтение memory/docs, heartbeat, status polling или memory.append не считается ценностным результатом окна. Memory search/read остаётся рекомендуемым/обязательным контекстом по 5.4, но должен быстро вести к действию.

При штатном завершении окна его contribution ссылается на доказательство в существующем Task/attempt event, task revision, review result, artifact или authoritative source. Не нужен отдельный Window Value Register и не нужен обязательный close hook. При внезапной смерти финального contribution может не быть; тогда остаются уже записанные checkpoints/receipts, а следующая попытка продолжает с них. Нельзя гарантировать ценность окна, физически умершего до первого полезного действия; надо минимизировать этот риск коротким bootstrap и ранним первым work unit, а не маскировать его фиктивным отчетом.

Использовать существующие task/session logs и provider receipts как evidence refs. Не дублировать большие логи и не придумывать отсутствующие receipts. Модель добавляет компактную смысловую запись, которую сырые инструменты сами не создают.

Практическое требование относится к значимым рабочим событиям, а не к каждому токену, внутренней мысли или heartbeat. Соблюдение видно по реальному наличию записей и по тому, продолжил ли следующий экземпляр. Для интегрированного Host это часть стандартного task prompt; неинтегрированный клиент может использовать тот же API по своей инструкции, без блокировки работы при пропуске записи.

### 5.3. Instructions-first execution: что, где, как и почему

MCP — не просто справочник IDs и не только набор mutation tools. На каждом bootstrap/role switch он должен вернуть агенту короткую операционную инструкцию, сформированную из текущего состояния и реальных capabilities:
- **Что делать:** конкретное следующее действие, операция или read-only inspection;
- **Где делать:** точный project/repository/worktree path, branch и HEAD; какие документы/инструменты относятся к шагу;
- **Как делать:** существующий разрешённый tool/CLI/API, preconditions, последовательность, способ проверки и ожидаемый receipt;
- **Почему именно так:** связь с owner requirement, acceptance criterion, предыдущим evidence, текущей ролью и известными неудачными маршрутами;
- **Чего не делать:** конкретные опасные/неподходящие альтернативы (например, не создавать новый worktree только из-за dirty status, не clean/reset/stash чужие изменения).

Не выдавать общие советы вроде «продолжай разработку». Инструкция должна объяснять выбранный путь и его основание. При UNKNOWN/MISSING access она должна назвать точное неподтверждённое условие и следующий безопасный probe. Она не должна выдумывать CLI, capabilities или успех операции. После действия возвращается/записывается receipt и MCP может сформировать следующую инструкцию.

Worktree guidance — обязательный первый пример такого контракта: агенту надо не просто показать path, а объяснить, что это зарегистрированный основной checkout его роли, почему его dirty state считается рабочим продолжением и какие действия сохраняют найденные изменения.

### 5.4. Память должна показывать свою ценность и мотивировать переиспользование

Память не должна выглядеть для модели как формальная обязанность «сделай append ради append». MCP должен на каждом существенном цикле показывать непосредственную пользу чтения и записи:

**Перед значимым действием — сначала ищи.** Перед дорогой диагностикой, незнакомой процедурой, повторной попыткой, передачей роли или переключением рабочего контекста агент использует memory.search. Bootstrap показывает 1–3 наиболее полезных хита, а не длинную ленту; эти хиты не заменяют глубокий поиск. При неожиданном сбое/расхождении или когда работа начинает буксовать агент свободно ищет по сути ситуации во всей доступной памяти, включая другие проекты и роли (§56), не дожидаясь ярлыка «блокер». Результаты показывают краткий содержательный фрагмент, тип совпадения, scope/роль, свежесть, доступные refs и прежний next step/known failure. Агент сам решает, что переиспользовать, как адаптировать и нужно ли углубляться; никаких отдельных validation steps или gate для memory hit нет.

**После существенного результата — запиши.** Finding, проверенная/отвергнутая гипотеза, рабочая процедура, существенная ошибка, изменение, тест или provider receipt — повод сделать один короткий memory.append. MCP объясняет, кому и чем поможет запись: следующему окну этой роли, другим ролям проекта или другим проектам. Сохраняется не каждый шаг и не внутренний поток рассуждений, а только то, что другой агент иначе будет выяснять заново.

**Ответ append должен наглядно показывать результат.** Он возвращает точный receipt и состояние: pending / remote-confirmed accepted / PG Saved; после PG Saved — lexical availability; отдельно — BGE pending/ready/error. Также возвращаются entry ID, scope, role keys, goal tag и короткий текст сохранённого вывода. Только PG Saved означает, что запись уже доступна FTS; pending нельзя называть Saved. Когда BGE позже готов, это отдельное подтверждаемое состояние. Не выполнять дополнительный поисковый запрос автоматически после каждого append: это лишняя операция; достаточно показать фактическую готовность индекса и как следующий агент сможет найти запись.

**Ответ search должен показывать, что удалось найти.** Он возвращает совпавший текст, доступные source refs, тип совпадения (lexical/dense/hybrid), scope/role, актуальность и полезный ранее сохранённый шаг или known failure. Если hit выглядит полезным, агент может сразу продолжить с него или адаптировать решение; если нет — изменить формулировку/язык запроса, поискать другие аналоги или провести новое расследование.

**Мотивация — через полезный feedback, не через nagging.** MCP подсказывает поиск и запись в bootstrap, при смене роли/контекста, перед дорогим или повторным действием и после существенного результата. task.next/task.start показывают 1–3 релевантных memory hits и объясняют, какой расследованный вопрос/процедуру они позволяют не повторять; task.checkpoint/task.complete после содержательного результата показывают, какой короткий reusable finding стоит сохранить и кому он поможет. Не заставлять агента делать memory.append ради счётчика: память не засчитывается как самостоятельный task contribution. Не напоминать после каждого shell command, не требовать сохранять тривиальные действия и не превращать пропущенный append в блокер.

**Память не заменяет каноническую работу с источниками.** Memory hit — навигация, сжатый контекст, cross-window learning и ссылка на первичный источник. Если задача касается кода, документации, PR, схемы, конфигурации или текущего runtime, исполнитель обязан открыть и проверить актуальный GitHub/source/runtime artifact на точной revision/HEAD. Решение/правило владельца читается из authoritative requirements register. Если memory summary и текущий канонический источник расходятся, актуальный источник и его exact revision имеют приоритет; устаревшую memory запись следует явно пометить/обновить ссылкой, но не использовать вместо проверки. Memory хранит provenance и помогает быстро найти документ, не становится зеркалом GitHub.

Пример поведения: «В другом проекте уже была похожая проблема с доступностью plugin в чистом workdir. Там помогло явное подключение runtime plugin до старта модели. Похоже, это направление стоит попробовать здесь; не буду повторять прежний безрезультатный prefetch-only путь». После полезного результата: «Нашёл решение и сохранил его в Memory, чтобы следующие окна не начинали с этого же расследования».

### 5.5. Периодическая сверка с требованиями владельца

Owner requirements имеют отдельный обязательный канал, не смешанный с ordinary semantic memory. Bootstrap, task.next и task.start показывают компактный актуальный набор применимых project/current-goal directives с IDs/revisions/strength и delta с последней сверки. Полный текст и явный prompt на сверку выдаются при первом bootstrap, новом/изменённом требовании, review_due или когда текст нужен для решения; не повторять весь register при каждом старте. Project requirements наследуются всеми целями проекта; goal requirements относятся только к точно указанной goal и не переносятся в следующую цель.

Сверка должна быть регулярной, но не навязчивой:
- при первом goal.bootstrap показать full exact_text; при последующих bootstrap показывать компактный status/ID summary и новую delta;
- повторно предлагать сопоставить требования с планом на естественных checkpoints: переход milestone/phase, существенная смена плана или acceptance, передача роли/контекста, а также перед важным или потенциально необратимым действием;
- если с прошлого checkpoint ничего не изменилось и нового значимого этапа нет, не повторять полный список и не требовать acknowledgment;
- не напоминать на каждом shell/tool/API вызове, не вводить периодический scheduler и не делать отсутствие review gate для обычной работы.

owner_requirement.review возвращает актуальные project + goal requirements, флаг review_due, причины напоминания и requirements, изменившиеся после последнего review. После фактического сопоставления плана агент вызывает owner_requirement.acknowledge_review: сохраняются точные requirement IDs/revisions, checkpoint/phase и краткий итог применимости. Это подтверждает только факт сверки агентом; оно не изменяет требования и не даёт разрешения их удалять.

Если owner добавил/изменил требование или подтвердил withdrawal/supersession, review становится due для следующего значимого действия. MCP объясняет практическую связь с текущим планом — какой пункт ограничивает или меняет следующий шаг, — а не показывает пустой формальный reminder. Все reminders выдаются при взаимодействии MCP/следующем bootstrap; отдельный scheduler не создаётся.

### 5.6. Инструкции, встроенные в MCP: модель не должна угадывать

Правильное использование должно быть встроено в сам сервер, а не оставаться только в архитектурном документе или в памяти прошлых окон. Для актуального MCP protocol revision 2026-07-28 компактные общие инструкции возвращаются в server/discover.instructions; подробные правила размещаются в descriptions конкретных tools и в их inputSchema/outputSchema. В старом InitializeResult.instructions не полагаться: в версии 2026-07-28 инструкции относятся к discovery response. Длинный повторяющийся manual не нужен — глобальная инструкция короткая, а детали появляются рядом с нужным инструментом. См. официальный [MCP Discovery](https://modelcontextprotocol.org/specification/2026-07-28/server/discover) и [Tool definitions](https://modelcontextprotocol.org/specification/2026-07-28/server/tools).

**Короткая глобальная server instruction (самое важное — в первых ~512 символах):**

> Всегда сверяй работу с измеримым outcome и decomposition/milestones active goal. Окно — попытка, инженерная итерация требует реального target run и readback. Используй memory hits, но проверяй canonical GitHub/docs/runtime sources. Каждый нормальный window оставляет artifact/progress/experiment/review/task result; чтение/heartbeat не ценность. Blocker доказывай exact evidence и следующим probe. READY работу бери через task.next.

**Tool descriptions и schemas должны быть инструкциями к действию:**
- task.create перечисляет допустимые work_type/review_kind/documentation_action/priority, обязательные общие поля, type-specific fields, примеры архитектурной, review и documentation задачи и точные ошибки недостающих данных. В описании прямо сказано: не придумывать IDs, evidence, роль, приоритет или acceptance; сначала проверить task.list на уже существующую задачу.
- task.next объясняет разницу между role-filtered и cross-role выбором, критерий READY/P0→P3, read-only семантику и формат ответа при отсутствии READY задач; для multi-component Goal также возвращает текущую milestone, ближайший runnable real debug-run и самый близкий prerequisite.
- task.list показывает фильтры, область goal/project, пагинацию и то, что status=ready/blocked вычисляется, а не записывается.
- task.get, task.revise, task.start и task.complete указывают точные prerequisites, побочные эффекты, proof requirements и следующий ожидаемый tool call. task.start выдаёт bounded execution slice, первый substantive action, milestone/criterion contribution и expected artifact; окно не тратится на полный исторический обзор.
- task.start возвращает expected_contribution, first_action и узкий execution slice; context/memory-only activity не должна быть показана как завершённая работа.
- task.revise при review verdict=revise добавляет в новую revision тела исходной задачи точные findings, evidence, requested changes и recheck criteria; не создавать отдельную Comments subsystem и не терять task ID.
- task.next включает текущие priority rationale и relevant memory hits; priority revisions делает существующая goal-prioritization accountability только при новых evidence/event triggers, а не при каждом запуске окна.
- memory.search должен показывать, чем найденная запись поможет и на какой первичный источник ведёт; для изменения кода/документации/runtime агент всё равно открывает актуальную source revision.
- outputSchema описывает стабильные поля результата: exact IDs/refs/revision, priority и rationale, readiness/blockers, evidence, launch receipt, verdict/findings и recommended next action. Tool result должен объяснять причину выбора/блокировки, а не возвращать только непрозрачный ID.

**Нормальный цикл модели:**
1. Разрешить точные current project/goal/role из текущего MCP context; если нужного контекста нет — получить его штатным bootstrap, а не подставлять догадку.
2. В начале и на значимых checkpoints вызвать goal.review; при запросе следующей работы вызвать task.next, по роли или без role для всех задач цели.
3. Перед постановкой задачи посмотреть task.list по сходному type/title/role и проверить, нет ли уже эквивалентной задачи. Существующую задачу уточнить через task.revise.
4. После существенного аналитического или исполнительского результата сопоставить evidence с goal acceptance, problems/hypotheses и текущим task register; создать конкретные follow-up tasks, architecture/review/documentation tasks при наличии основания или записать обоснованный no-action result.
5. Перед реализацией consequential архитектурного решения создать связанный review task; после изменения контрактов/процедур создать documentation task, если актуальные документы требуют изменения.
6. Для исполнения использовать task.start/task.complete и доказательства по acceptance criteria; после результата снова определить следующий шаг. Не путать review verdict с фактической verification.
7. Для substantial multi-component Goal сверять milestone decomposition и ближайший target-runtime run; не завершать runtime milestone локальными тестами или provider push без same-run output readback.
8. Для существенного UNKNOWN формулировать конкурирующие hypotheses и выбирать distinguishing experiment; не повторять тот же тест при неизменных inputs/identity/version.
9. Не выдумывать task_id, goal_id, evidence refs, tool names, capabilities, priority или статус. Если обязательных данных не хватает — использовать проверяемые источники; при реальном неизвестном вопросе создать analysis task, если её brief уже определён, иначе запросить недостающий факт.

**Перед consequential side effect:** непосредственно перед необратимым/внешним изменением, отправкой команды запуска или публикацией исполнитель обновляет применимые owner directives с момента task.start и проверяет exact current revisions. Это не проверка после каждого чтения/безопасного анализа, а короткая защита от устаревшего контекста. Если появилась новая конфликтующая MUST, не начинать следующий конфликтующий side effect; для уже запущенной внешней операции получить native status/receipt и использовать только реально поддерживаемую cooperative cancel, не выдавая запрос отмены за подтверждённую остановку.

**Граница инструкций и enforcement:** server/discover.instructions и tool descriptions — подсказки для модели, а не гарантия послушания. Корректность обеспечивается также серверной валидацией JSON Schema и бизнес-правил: enum/required fields, принадлежность task к goal, существование dependency IDs, отсутствие DAG cycles, допустимые status transitions, complete proof и права на конкретное действие. Не пытаться заменить эти гарантии ещё большим prompt. Вопросная выборка для ChatGPT/OpenCode/Codex должна проверять, что модель выбирает правильные tools и не галлюцинирует недостающие данные; изменение tool descriptions/prompt logic требует сравнения ответов до/после на одной и той же выборке.
## 6. Требования владельца: отдельный project/goal register с owner-controlled removal

Требования владельца — отдельный authoritative register, а не memory entries, не role memory и не записи в semantic/BGE corpus. MCP предоставляет явные функции управления этим register. Для каждого проекта есть project-level requirements; каждая goal может иметь собственные goal-level requirements. Это две области применимости, не четыре memory scopes.

Канонический источник не дублируется: MCP подключается к уже существующему owner requirements file/register и project/goal state. Например, для RKB project-level источник — docs/requirements/USER_REQUIREMENTS.md, а goal-specific пункты принадлежат canonical record текущей goal. Если в проекте нет структурированного goal register, аудит должен определить минимальное расширение существующего project/goal control store; не создавать отдельный сервис или конкурирующую копию.

### 6.1. Область действия и запись требования

У каждой записи есть:
- requirement_id и immutable revision;
- instruction_level: MUST (hard owner requirement), SHOULD (recommendation by default; deviation needs rationale), или MAY (advisory suggestion);
- scope: только project или goal;
- project_id — обязателен всегда; goal_id — обязателен для scope=goal и запрещён для scope=project;
- exact_text — точная формулировка владельца, когда доступна;
- normalized_summary — вспомогательная выжимка, не замена original;
- source_kind: direct_chat / Slack / repository / recovered_summary;
- source_ref: exact conversation/message permalink, file path + line range, commit/blob SHA или другой точный источник;
- source_fidelity: verbatim / paraphrase / recovered_summary;
- owner_source_identity, recorded_by, created_at, applies_from;
- acknowledgement/review history — отдельно от требования, с checkpoint ID и exact revision.

Project requirement применяется ко всем целям этого проекта. Goal requirement применяется только к указанной goal; оно не наследуется другой целью. Закрытие goal завершает его текущую область применимости, но не удаляет запись из истории.

Регистрируются owner instructions разных уровней силы в одном authoritative register — второго instructions registry нет. MUST означает обязательное ограничение в указанной области: модель/роль не могут молча его ослабить; конфликт двух MUST требует решения владельца. SHOULD — рекомендуемый путь: следовать по умолчанию, но допустимо отступить при конкретной причине и evidence, сохранив rationale. MAY — необязательная подсказка. Явное «сделай/не делай» владельца по умолчанию трактуется как MUST в пределах сказанного; слова «рекомендую/предпочтительно» — SHOULD; идея/вариант — MAY. Не расширять область действия фразы догадкой.

Для legacy requirement revisions, в которых instruction_level ещё не записывался, действует совместимое безопасное значение MUST: старое обязательное требование нельзя автоматически понизить из-за обновления схемы. Снизить уровень может только явная owner revision. Коррекция, относящаяся только к одной задаче, записывается как task.revise от authenticated owner с точным source ref и новой task revision; project/goal scope owner register не расширяется третьим task scope.

Агент переносит owner input в MCP, сохраняя exact source и fidelity. Коррекция владельца по умолчанию является MUST в точных пределах формулировки; SHOULD/MAY используются, когда владелец обозначил рекомендацию или идею. Если текст/область/сила действительно неоднозначны, модель не придумывает stricter/weaker смысл и задаёт один точечный вопрос. Архивный пересказ не выдаётся за verbatim. Гипотезы и архитектурные выводы агента в owner register не добавляются.

### 6.2. MCP-функции регистрации и чтения

Минимальные функции:
- owner_requirement.add — добавить новое требование в project или goal scope. Обязательны exact_text/source_ref/fidelity; запрос идемпотентен, возвращает requirement_id, revision и scope. Существующую запись нельзя молча перезаписать.
- owner_requirement.list — получить все active project requirements и active requirements точно указанной goal, включая IDs, revisions, source refs, instruction_level и состояние проверки.
- owner_requirement.review — получить компактный пакет для сверки с текущим планом и определить, наступил ли checkpoint review.
- owner_requirement.acknowledge_review — записать, какие IDs/revisions агент проверил на конкретном checkpoint и как они соотносятся с планом. Это не owner approval и не меняет register.

Новая инструкция владельца создаёт новую запись или новую immutable revision с точной связью на предшествующую. Не менять текст существующей revision на месте. Нельзя повышать paraphrase/recovered summary до verbatim без первичного источника или явной проверки владельцем.

### 6.3. Противоречия и предложение об удалении

Агент вправе обнаружить противоречие и предложить снять одно из требований, но не вправе самостоятельно выбирать, какое требование отменить, и не вправе удалять/деактивировать его. Для этого предусмотрена отдельная функция owner_requirement.propose_withdrawal, которая создаёт proposal со следующими данными:
- точный target requirement_id + revision;
- связанные conflicting requirement IDs/revisions;
- объяснение противоречия и последствия сохранения обоих пунктов;
- evidence/source refs и proposed resolution: withdraw или supersede; при supersede — ссылка на replacement requirement/revision;
- proposed_by, created_at и status=pending_owner_confirmation.

Создание proposal ничего не меняет: оба конфликтующих требования остаются active и продолжают попадать в bootstrap/review. MCP показывает владельцу обе точные формулировки, provenance, scope, конфликт, последствия и конкретное предложение агента.

Единственная операция, меняющая применимость требования по причине отмены, — owner_requirement.decide_proposal/confirm_withdrawal. Она доступна только аутентифицированному owner principal соответствующего project/goal и требует явного решения по конкретному proposal и exact requirement IDs/revisions. Допустимые решения: подтвердить withdrawal, подтвердить supersession, отклонить предложение или запросить уточнение. Текст агента «владелец согласен», молчание, обычный agent acknowledgment или завершение goal не являются подтверждением. При отсутствии owner identity proof операция завершается отказом/UNKNOWN и требования остаются active.

Подтверждённое удаление означает withdrawal из active applicable set, а не физическое стирание доказательств: исходная формулировка, все revisions, proposal и точный owner decision сохраняются в immutable audit history. MCP не предоставляет агентам hard DELETE. При подтверждённой supersession старая revision больше не применяется, но остаётся доступной для аудита. Если владелец отклонил proposal или не ответил, требование не меняется.

### 6.4. Goal completion и неизменяемость

Обычная очистка memory по goal_id никогда не затрагивает owner requirements. Project requirements сохраняются между целями. Goal requirements сохраняются в истории завершённой цели и не применяются к другим целям; при повторном открытии той же goal область действия может быть восстановлена без потери истории. Физическое удаление/withdrawal или supersession возможно только после явного owner decision, привязанного к конкретной записи.

### 6.5. Не смешивать слова владельца и интерпретацию модели

Если владелец прямо говорит «не создавать новый Slack-канал», это owner requirement. Если агент выводит «вероятно, отдельный Slack coordinator будет избыточен», это recommendation/hypothesis. Если в Slack один агент утверждает «доступ отсутствует», это observation/claim, пока не проверены основания. Только owner-authored statement с проверяемым source identity становится требованием; сообщение агента, которое просто цитирует владельца, не доказывает авторство.

## 7. Поиск: FTS и BGE-M3 работают вместе, но не синхронно

### 7.1. Lexical-first availability

PostgreSQL FTS/GIN, exact identifiers и scope/time filters — первый доступный слой. Он должен работать сразу после canonical PG commit, без model load и без ожидания очереди embeddings:
- exact identifiers, kernel slugs, operation IDs, error codes, branch names и file paths лучше находить exact/lexical retrieval;
- новые memory records становятся lexical-searchable до document vector;
- lexical path остаётся рабочим при cold start или временной недоступности BGE.

### 7.2. BGE-M3 как обязательная семантическая проекция

Для этого решения BGE не откладывается до гипотетического доказательства полезности: используем существующий RKB BGE-M3/pgvector stack на Kaggle. Он нужен для поиска по смыслу, перефразировкам и разным языкам. Он не заменяет FTS и не определяет актуальность или authority.

Document vector создаётся асинхронно после записи canonical memory row. Query-side encode выполняется в Kaggle и параллелен lexical SQL. Когда векторы готовы, dense retrieval участвует в той же hybrid fusion; FTS не должен быть prefilter для dense candidates.

Если BGE недоступен, читать можно lexical-only. Этот результат честно помечается как lexical/degraded, а отсутствие dense result не трактуется как отсутствие знания.

### 7.3. Authority и freshness важнее similarity

Для exact IDs, owner requirements и текущих внешних состояний использовать exact/typed source filters; similarity не даёт прав и не делает observation verified fact. Retrieval policy:
- Owner requirements: active project + current-goal requirements читаются напрямую по scope/ID и authority; они не embedding-ятся, не ранжируются по similarity и выдаются независимо от memory.search.
- Current run/status/role holder: читать из соответствующего live state/receipt, а не из старого текста.
- Verified procedures: сначала активная версия recipe, потом историю ошибок/обновлений.
- Historical explanation: hybrid memory search с provenance and date.
- Conflicts: показывать конфликтующие источники; более свежий provider/code receipt имеет приоритет по факту, а семантически похожая запись сама по себе не supersede текущую.

Каждый hit возвращает source ref, scope, origin date, verification/freshness и то, что запись доказывает либо не доказывает.

## 8. Процедуры как переиспользуемое операционное знание

Отдельный класс памяти — `VERIFIED_PROCEDURE`. Именно он должен предотвращать повторение kaggle_RKB и alias-smoke ошибок.

Процедура хранит:
- назначение и применимый проект/environment;
- exact tool/action/command contract;
- preconditions;
- supported account identity reference (без credentials);
- точную последовательность действий;
- ожидаемые provider/operation receipts;
- известные ошибочные способы и почему они невалидны;
- recovery/reconciliation path;
- verified versions, last successful date и evidence refs;
- ограничения и случаи, когда рецепт нельзя применять;
- superseding recipe.

Пример Kaggle recipe:
- официальный `kaggle kernels push -p <directory>` — ранее подтверждённый путь публикации Notebook; актуальная команда и launcher wrapper должны ссылаться на точный текущий source of truth;
- generic Direct Ops `run_tool(tool=kaggle_RKB)` — отвергнутый неверный tool name, не команда запуска Kaggle;
- `bash -ic 'type -a kaggle_RKB'` — невалидный способ проверки Kaggle auth/provider access;
- `kernels.push`, `kernels.get`, `kernels.status`, `kernels.pull`, `kernels.output` должны быть раздельными процедурами/операциями со своими receipts;
- успешный push подтверждает provider acceptance для конкретной версии, но сам по себе не подтверждает terminal run, output completeness или product acceptance;
- статус/ошибку следует классифицировать на уровне конкретной операции, не распространяя на весь provider.

Это знание должно быть технологически нейтральным в ролях и привязанным к current executor recipe. Если позже меняется Kaggle CLI wrapper или провайдер, обновляется recipe с новой verification evidence, а роль остаётся прежней.

## 9. Цель и критерии результата

### 9.1. Goal record

Каждая цель имеет:
- стабильный `goal_id`;
- `owner_id`;
- название и statement;
- current revision;
- desired outcome;
- scope / non-goals;
- acceptance criteria (версионируемые, с evidence source);
- risk/safety boundaries;
- current status;
- canonical coordination thread;
- role charters and existing role IDs;
- references на документы и systems of record;
- ссылки на task register, problem/hypothesis register и связанные с goal launcher policy/receipts;
- один primary outcome и при необходимости supporting outcome metrics / guardrails;
- metric definitions: formula/meaning, unit, population, aggregation window, baseline, target, direction, authoritative source, measurement cadence/freshness;
- observable success criteria with evidence rubric when a meaningful result cannot be expressed as a numeric metric;
- open questions and draft notes, with exact owner-origin refs;
- current active owner directives with strength level and immutable revisions.

Цель не должна быть просто длинным prompt, который агент читает по памяти. Prompt — человекочитаемая оболочка; machine-readable goal record и owner requirement refs обеспечивают точность.


### 9.1.1. Цель — измеримый результат, а не список работ

Цель описывает **изменение в реальном мире/продукте**, которого надо достичь. Задачи, commits, отчёты, запуски, количество действий и занятость ролей — средства, а не результат. По умолчанию у цели должен быть один явно названный primary outcome, который можно измерить; при необходимости к нему добавляются supporting metrics и guardrails. Не надо насильно придумывать числовую метрику для результата, который лучше описывается наблюдаемым acceptance rubric, но результат в любом случае должен быть проверяемым evidence.

Metric definition фиксирует:
- metric_id, название и смысл показателя;
- формулу/правило расчёта, unit, population/denominator и aggregation window;
- baseline (или честное UNKNOWN с задачей измерить его), target, направление улучшения и, если уместно, срок;
- authoritative source/read path, evidence format, period_start/period_end, metric-definition revision, last observed value/time и допустимую свежесть;
- владельца измерения/роль, которая может выполнить readback;
- guardrails, которые нельзя ухудшить ради роста primary outcome.

Нельзя объявлять цель измеримой только потому, что к ней прикреплено число. Нужно понимать, что именно считается, для какой совокупности и из какого источника берётся факт. В противном случае metric остаётся proposal/UNKNOWN, а не доказательством прогресса. Для качественной цели используются конкретные acceptance criteria с объектом проверки, ожидаемым свойством, способом наблюдения и evidence source.

**Не сводить всё к одному проценту готовности.** Goal review показывает фактическое значение и gap до target, динамику по сопоставимым периодам, дату/source/freshness, guardrails и покрытие критериев. Процент прогресса рассчитывается только если направление, baseline и target позволяют осмысленный расчёт; он может быть отрицательным или выше 100% и не должен искусственно зажиматься в красивую шкалу. Estimated impact задач не суммируется как будто это уже полученный результат. Фактический metric value берётся только из source-backed observation.

### 9.1.2. Долгоживущий черновик и явный запуск цели

Goal lifecycle — короткий и понятный:
- **draft:** владелец может долго накапливать формулировки, материалы, критерии, метрики-кандидаты, вопросы и ограничения. MCP помогает структурировать, находит противоречия и предлагает уточнения, но не требует заполнить всё при первом сохранении и не активирует цель сам. В черновике допускаются planning/analysis tasks, если они действительно исследуют сформулированный вопрос цели; они не dispatch-ятся как обычная продуктовая работа до активации.
- **active:** владелец явно запускает цель в работу после того, как outcome и способ проверки понятны. Baseline может быть UNKNOWN, если известны метрика/target/source и существует конкретный baseline-measurement task. Задачи становятся доступными для обычного исполнения.
- **paused:** новые задачи не dispatch-ятся. Уже запущенные операции не отменяются автоматически; их безопасно доводят до результата или прекращают по явному решению. История и задачи сохраняются.
- **achieved:** primary outcome/обязательные criteria подтверждены свежими evidence из authoritative sources. Наличие незавершённых необязательных задач само по себе не отменяет достигнутый измеримый результат; MCP показывает остаток отдельно, не скрывает и не удаляет его.
- **abandoned:** владелец прекратил цель. История, решения и evidence сохраняются; это не равнозначно успеху.

Долгий draft — нормальный режим, а не ошибка/застревание. goal.activate — явное действие, а не побочный эффект появления первой задачи. Чтобы активировать цель, нужны: сформулированный outcome, проверяемые criteria, target/способ оценки (numeric metric или observable rubric), scope/non-goals и известные hard constraints. Необязательные детали могут быть заполнены по ходу исполнения. Если baseline пока неизвестен, но metric contract и source определены, активация допустима с baseline task.

### 9.1.3. Ревизии цели и изменение курса

Goal content и criteria версионируются. Owner correction может:
- добавить detail/clarification, не меняя intended outcome;
- добавить/изменить hard constraint;
- изменить recommended approach;
- изменить metric target, population, formula или acceptance criterion;
- pause/resume/abandon the goal.

Каждое содержательное изменение создаёт новую revision и сохраняет exact source/fidelity. MCP сравнивает новую ревизию с текущей и показывает, что именно затронуто: metric definition, criteria, task relevance, dependencies, current runs, documentation. Открытые задачи не удаляются и не пересоздаются автоматически. Их автор/ответственная роль пересматривает их по актуальной revision; до revalidation задача не должна запускать consequential action, явно противоречащий новой hard instruction. Незатронутая работа продолжается.

Если новый owner instruction конфликтует с предыдущей активной MUST-инструкцией или самим target, модель не выбирает одну на свой вкус: фиксирует конфликт, не выполняет противоречивое действие и продолжает независимую безопасную работу. Разрешение или supersession — только от владельца, с сохранением старой revision.

### 9.1.4. Цель должна направлять каждую задачу

Любая задача в active goal должна объяснять, **каким причинным путём её результат приближает primary outcome или защищает обязательный критерий**. В общий task brief добавляется компактный goal_alignment:
- criterion_refs — точные ID критериев цели, которым служит задача;
- contribution_kind — outcome, prerequisite, evidence, guardrail или required_policy;
- contribution_rationale — конкретное причинное объяснение, не общая фраза «это полезно»;
- observable_success_signal — что изменится/станет известно после задачи;
- при косвенном вкладе — какие задачи/результаты она разблокирует и через какую зависимость.

Это позволяет создавать архитектурные, исследовательские, документационные и инфраструктурные задачи без требования, чтобы каждая немедленно изменила top-line metric. Но у них должна быть прослеживаемая цепочка к критерию цели. Задача «улучшить инфраструктуру вообще» без такого пути в Task Register не проходит.

**Две независимые точки осмысления:**
1. **Создатель задачи** до task.create проверяет связь с текущим outcome/criteria, актуальные owner directives и отсутствие дубликата. Backend проверяет наличие exact criterion refs, принадлежность этой goal и заполненность rationale; семантическая обоснованность проверяется самой моделью при формировании и на goal.review, её нельзя притворно «доказать» JSON Schema.
2. **Исполнитель** при task.next/task.start получает не один заголовок, а компактный goal execution brief: desired outcome, target/current metric/gap/source freshness, относящиеся criteria, task contribution path, актуальные MUST/SHOULD/MAY owner directives, non-goals и evidence предшественников. До consequential action он должен понимать «почему эта задача нужна именно для этой цели». При найденном misalignment — не выполнять нерелевантный объём по инерции; пересмотреть brief через task.revise и продолжить только согласованную часть.

Завершение task не означает измеренного эффекта на цель. task.complete доказывает delivery и acceptance criteria задачи. Goal metric обновляется отдельным source-backed measurement/readback. Только свежие metric observations и обязательные outcome criteria позволяют зафиксировать achievement. Это фундаментальная защита от «закрыли 100 задач, а продуктового результата нет».

### 9.2. RKB-comments acceptance path

Главный продуктовый критерий — не количество собранных постов и не число вызовов инструментов само по себе, а число реальных публикаций, для которых создано одно из:
1. доказательный preview draft с точным VK post identity, реальными RKB passages, passage_id/source_id/provenance и содержательным текстом;
2. обоснованный abstention, объясняющий, почему доступные evidence не поддерживают ответ.

Для первой инженерной приёмки нужен один полностью трассируемый vertical slice:
- реальный публичный VK post;
- реальный same-run call моделью к локальному retrieval tool;
- реальный PostgreSQL query по существующему RKB search implementation;
- точные passage/source IDs и source provenance;
- результат доступен той же модели в рамках того же рабочего цикла;
- draft либо justified abstention;
- preview в ChatGPT, без VK write на этапе разработки.

Недоступный/неполный snapshot — UNKNOWN/NOT IN SNAPSHOT, а не corpus-wide not_found. Unit tests, Python prefetch, prompt claims или synthetic fixture не являются доказательством реального tool call.

### 9.3. Критерии должны быть независимы от технологии

Роль отвечает за бизнес-/системную ответственность. Acceptance criteria описывают свойства результата. Execution recipe описывает конкретный способ. Эти слои связаны ссылками, но не дублируют друг друга.

## 10. Выдача ролей и координация

### 10.1. Рекомендация роли

После bootstrap MCP должен оценить:
- какие роли уже имеют активных holders;
- когда был последний содержательный heartbeat;
- где есть owner handoff или takeover;
- какие обязанности остаются uncovered;
- какие работы уже активны и у кого;
- какая роль лучше подходит для выбранной задачи;
- в RKB pilot — какие направления были наименее покрыты среди последних трёх window starts. Сохраняются текущие 10-minute window cadence и существующее правило содержательного heartbeat/takeover около 5 минут; значения не становятся универсальными для других целей.

Ответ `role.recommend` должен содержать suggested role, rationale, current holder, last evidence, альтернативные задачи и confidence. Это рекомендация, не автоматическая перестановка владельцев.

### 10.2. Role claim и связанный worktree

Role claim остаётся частью существующего goal control state. После выбора/claim роли MCP автоматически разрешает её worktree binding и возвращает точную инструкцию продолжения. Claim и worktree binding — связанные, но разные факты: роль может оставаться той же при переключении worktree, а worktree registration не выдаёт роль и не заменяет claim.

Role claim содержит:
- кто/какое окно принимает роль;
- когда и по какому основанию;
- от кого передана или почему holder свободен;
- какой task_id берётся;
- последняя содержательная heartbeat;
- exact bootstrap/revision reference;
- preferred_worktree_id и проверенный workspace reference для этой роли.

**Связка роли и worktree:**
- у каждой пары project + role может быть один preferred/primary worktree для последовательного продолжения;
- secondary worktrees разрешены для изолированных параллельных задач, других веток или отдельных экспериментов;
- один worktree можно явно связать с несколькими role keys, когда один агент реально ведёт несколько ролей в одном checkout;
- binding хранится в существующем project-level control state или существующем worktree inventory, чтобы переживать смену goal. Если inventory уже есть — расширить его. Не создавать отдельный worktree manager/registry service или вторую базу;
- роль-worktree association не является файловым ACL и не вводит дополнительный lease/lock. Существующий role claim и координация остаются отдельным механизмом.

**Dirty не значит foreign.** Если worktree зарегистрирован как preferred для выбранной роли и физически доступен этому host runtime, staged/unstaged/untracked changes считаются возможным рабочим состоянием этой роли. Это не повод создавать новый checkout. Перед продолжением агент получает свежий git status, diff summary и untracked paths, читает относящийся handoff/memory и работает в том же path. Запрещены автоматические git clean, reset --hard, stash, удаление, перепривязка к другой роли или branch switch, способные затронуть изменения.

При нескольких кандидатах MCP ранжирует их по binding, последнему подтверждённому role handoff/worktree path, repository identity, branch/HEAD и физической доступности. Если соответствие не доказано или кандидаты неоднозначны, он показывает пути и evidence и не создаёт ещё одно дерево молча. Unregistered dirty worktree не считается мусором и не удаляется автоматически.

Новая рабочая область создаётся только при конкретной причине: независимая параллельная задача, нужная изоляция, другая ветка с несовместимым рабочим состоянием, подтверждённая недоступность/повреждение существующего workspace. Создание сразу регистрирует новый worktree и связывает его с ролью как primary или secondary. Предыдущий worktree сохраняется как secondary/paused, пока владелец или роль явно не решит иначе.

Путь — это не доказательство адресуемости. MCP обязан проверить, что именно текущий host/client runtime может открыть этот physical path. Если path существует на другом хосте, он не должен объявлять «тот же worktree доступен»: сначала нужен штатный remote workspace adapter или проверенный перенос committed/uncommitted changes. Нельзя создать пустое дерево и выдать его за продолжение незакоммиченной работы.

При активном holder MCP не должен молча разрешать второй claim. Он возвращает текущего holder, evidence и свободные contributor tasks. Переход по timeout допускается только по уже принятому owner rule, а не из-за пустого status. Явный HANDOFF/RELINQUISH имеет приоритет над более старым claim.

**Не создавать отдельный general lease manager.** Role state и preferred-worktree pointer — минимальная часть текущего project/goal control state, а не новые независимые locks или таймеры.

### 10.3. Координационный тред

У каждой цели есть один canonical coordination thread. Для RKB-comments использовать текущий Slack thread C0C8RT9JB2P / root 1798199123.337329. MCP:
- находит и возвращает existing thread;
- регистрирует его reference в Goal record;
- публикует туда только meaningful START/FINDING/PROPOSAL/REVIEW/HEARTBEAT/DECISION/HANDOFF/RESULT;
- не создаёт новый канал, если есть действующий;
- не дублирует каждый memory hit отдельным сообщением.

Slack остаётся удобной человекочитаемой синхронизацией. Структурированное состояние роли/задачи/требования хранится в goal control state с ссылками на Slack evidence. Это снимает проблему ручной реконструкции ownership из тысячи сообщений, но сохраняет обсуждение и возможность спорить.

### 10.4. Ролевая работа должна порождать следующий шаг

Роль отвечает не за «отчёт о проделанной работе», а за постепенное продвижение goal outcome. Полный план на всю цель заранее не обязателен: аналитик и другие роли формируют ближайшие исполнимые шаги по мере появления evidence, а после каждого существенного результата пересматривают следующий участок работы.

После существенного расследования, координации или выполнения задачи роль явно отвечает на вопрос «что теперь нужно сделать?». Возможные результаты:
- продвинуть/завершить существующую задачу с evidence;
- создать одну или несколько следующих задач, назначенных ответственным ролям и связанных зависимостями;
- создать architecture/review/documentation task, если результат выявил необходимость спроектировать, независимо проверить решение или актуализировать знания;
- зафиксировать problem/hypothesis с evidence и связанной задачей, если требуется исследование или действие;
- записать обоснованный no-action result, если дальнейшее действие не требуется.

До создания новой задачи роль просматривает существующий реестр по goal/type/role, чтобы не плодить дубликаты: найденную задачу следует уточнить через task.revise, а не создавать вторую. Задачи создаются не после каждого tool call и не ради формальной активности, а когда есть конкретный результат, gap или следующее действие. Можно создать несколько задач, если это действительно независимые workstreams; зависимость указывается только тогда, когда следующий шаг нельзя начинать до prerequisite.

Роль может обсуждать проблему, гипотезу, архитектурные варианты, review findings и распределение ответственности с другими ролями в уже существующем canonical coordination thread. После анализа она регистрирует полные задания через task.create; создатель отвечает за полноту brief, назначенная роль — за исполнение и evidence результата. Роль может ставить задачи другой роли.

Это не новый close/handoff gate и не требование создавать задачу после каждого сообщения. Это содержательный контракт роли: существенная работа не должна заканчиваться пустым статусом, когда следующий необходимый шаг известен.

### 10.5. Выбор типа действия MCP: Role или Task (owner requirement, 2026-12-30)

Владелец добавил обязательное поведение: когда агент обращается в MCP за следующим действием, MCP должен сам определить, какой рабочий пакет выдать — **Role** (работа в рамках существующей accountability) или **Task** (конкретный deliverable из канонического Task DAG). Агент не должен каждый раз самостоятельно выбирать тип работы или получать одновременно два конкурирующих пакета.

Это требование **не смешивает четыре разных понятия**:
- **Role work packet** — ограниченное продолжение существующей роли/ответственности с конкретной целью, ожидаемым вкладом и проверяемым результатом. Это не административная проверка держателей, heartbeat, ротации или полноты покрытия ради самой проверки.
- **Task packet** — конкретная задача с устойчивым task_id/revision, deliverable, acceptance и dependencies из единого Task Register.
- **role.recommend(task_id)** — существующая advisory-проекция подбора подходящей ответственности/роли для уже выбранной Task. Она не решает вопрос, выдавать ли агенту Role work packet или Task packet.
- **role claim / task attempt** — факты владения и исполнения; рекомендация сама по себе не назначает, не claim-ит и не запускает работу.

Ожидаемая граница: общий MCP action-request/next-action путь принимает решение и возвращает один однозначный вид пакета. Явно запрошенное продолжение конкретной Task сохраняет её identity и не подменяется Role. Для общего запроса MCP выбирает по текущему Goal outcome, mandatory criteria, milestone applicability, Task DAG, существующим role charters/claims и фактическим evidence. Конкретный API и место композиции (существующая операция или одна фиксированная typed operation) должны быть выбраны после анализа, а не заранее.

Ветка **Task** должна сохранять одновременно две перспективы: вперёд — какой конечный Goal/criterion/milestone результат продвигает задача; назад — какие prerequisites необходимы для её выполнения. Если желаемая downstream Task не READY, MCP должен проследить существующий DAG к ближайшему необходимому upstream/root prerequisite и выдать работу по нему, когда он является корректным следующим шагом. Если необходимого prerequisite ещё нет в реестре, он создаётся через существующий Task create/closeout flow как одна связанная bounded задача. Наличие зависимостей или статус OPEN не является основанием объявлять всю ветку «неисполняемой» или переключаться на постороннюю READY работу. Полный deep-read всех пакетов на каждом запросе не требуется: сначала достаточно канонического реестра/summary и dependency path; подробно читаются выбранный пакет и необходимые upstream-контексты.

Ветка **Role** выбирается, когда следующий полезный результат относится к целостной goal-level accountability (например, интеграция, декомпозиция, содержательное review или межкомпонентное расследование), а не является уже зарегистрированным bounded Task, которое следует исполнить. Выданная роль обязана получить конкретное действие и ожидаемый contribution. Census ролей, повтор уже известного BLOCKED без нового evidence/route, статусный отчёт, ротация, relinquish или HANDOFF без содержательного продвижения не являются полезным результатом. Если роль не обнаружила нового evidence или конкретного следующего действия, это не следует выдавать за продуктивную работу.

Выбранный Task execution path не должен превращаться в ROLE REVIEW: исполнитель Task следует её brief, acceptance и dependency path, не выполняет самостоятельную ротацию/аудит остальных ролей. При этом существующие responsible-role, authorization, role-claim и stale-holder guards остаются действующими там, где их требуют канонические contracts. Такое разделение не отменяет роли и не создаёт вторую задачную цель внутри продукта.

Это owner requirement, а не преждевременно утверждённая схема tools. GM-0553 выполняет source/coverage analysis; GM-0554 принимает минимальное архитектурное решение и обновляет typed MCP contract. До их acceptance не добавлять второй dispatcher, role/task registry, scheduler, queue, worker, lease или новые Task statuses. Использовать текущие Goal, Task/DAG, role-charter/claim, attempt/checkpoint и Launcher receipts.


### 10.6. Регулярный gap analysis и сквозная трассировка зависимостей задач к продуктовому результату (owner requirement, 2026-12-30)

Владелец требует, чтобы Goal Memory не полагался только на локальные решения исполнителя и ручное обнаружение разрывов. В рамках существующего recurring Goal execution должны регулярно автоматически запускаться ограниченные аналитические проходы двух взаимосвязанных видов:

1. **Gap analysis:** сопоставить актуальный продуктовый результат, MUST-критерии/guardrails, применимую декомпозицию и подтверждённые результаты с каноническими Tasks и их acceptance/evidence. Найти, какие обязательные результаты ещё не покрыты исполнимой работой и доказательствами, где есть пропущенные prerequisites, устаревшие предположения или незакрытые зависимости.
2. **Dependency-to-outcome trace analysis:** проверить, что связи depends_on не остаются изолированным графом задач, а образуют понятный причинный путь от корневых prerequisite Tasks через зависимые Tasks к capability/milestone (если вехи применимы), критерию/guardrail и конечному Goal outcome. Обратная проверка также обязательна: каждая обязательная часть результата должна иметь путь к необходимой работе и проверяемому доказательству.

**Обязательная трассировка.** Для анализа направление ребра отображается как prerequisite → dependent Task, сохраняя каноническую семантику поля depends_on. Корневая задача в конкретном подграфе — задача без входящего prerequisite в этом подграфе; это не синоним «главной» или самой приоритетной задачи. Анализ должен показать:
- для каждого обязательного критерия/guardrail и каждого применимого milestone/capability — связанный downstream Task path, его необходимые prerequisites и корневые задачи;
- для каждой корневой задачи — какие downstream Tasks и какой milestone/criterion/Goal outcome она разблокирует или поддерживает;
- для каждой Task — её owning Goal и точный contribution/criterion link; supporting-Goal связи сохраняются через уже принятый cross-Goal mapping, без копирования общей Task;
- какие узлы/рёбра являются обязательными, альтернативными или optional enablers и почему; независимые полезные ветви остаются видимыми и не объявляются дефектом только потому, что они не входят в единственную линейную цепочку;
- разрывы: критерии без Task/evidence path, orphan Tasks без объяснимого Goal contribution, dependency roots без downstream consumer, dangling/stale/missing edges, циклы, неисполняемые prerequisite цепочки, Tasks без acceptance proof и milestones без полного пути к наблюдаемому результату.

Когда outcome-first milestones применимы по GM-0530, трассировка выполняется **по каждой обязательной вехе отдельно**, с возможностью общих prerequisite roots и нескольких параллельных ветвей. Когда Goal корректно использует прямую Goal → Task декомпозицию без формальных milestones, искусственные вехи не создаются: проверяется прямая связь критериев с Task/DAG/evidence. Наличие milestone label само по себе не доказывает покрытие.

**Автоматический запуск и периодичность.** Аналитические проходы должны запускаться автоматически и регулярно через уже существующий recurring Goal coordinator/Task Launcher path; material changes к Goal/criteria/decomposition/milestone/Task dependency graph должны также делать затронутую трассировку кандидатом на повторную проверку. Требование не задаёт произвольный интервал и не предписывает запускать дорогой полный анализ в каждом окне: GM-0556 определяет фактические пробелы, GM-0557 — минимальную cadence/trigger/due/idempotency policy с учётом свежести и масштаба изменений. Исполнение использует обычные bounded analysis Tasks и один канонический Task Register; архитектура определит, достаточно ли одного совмещённого прохода или требуются два разных Task deliverable.

Автоматизация не должна создавать дубликаты на каждом Launcher tick, терять пропущенный review при рестарте, бесконечно повторять один и тот же незавершённый анализ или выдавать status-only report за полезный результат. Новый prerequisite, если он действительно нужен, регистрируется через существующий authorized Task creation/closeout flow с точной связью к downstream result. Findings получают явную disposition: закрыто текущей проверкой, связано с существующей Task, зарегистрировано как новая bounded Task или доказательно non-actionable. Неизвестность источника остаётся UNKNOWN с точным next probe, а не превращается в «пустой граф» или ложный PASS.

**Границы простоты и authority.** Использовать текущие Goal revisions/criteria, versioned decomposition, project-wide all-of Task DAG, supporting-Goal links, attempts/checkpoints и native run receipts. Не создавать второй dependency graph, milestone table/store, gap registry, scheduler, timer, queue, worker, lease, retry controller или отдельный background service. Не менять Goal acceptance и не принимать owner decisions автоматически. Полный deep-read всех Task packets на каждом цикле не требуется: сначала используется bounded canonical summary/dependency projection, затем читаются выбранные затронутые paths.

Это требование дополняет GM-0530 (outcome-first milestones), GM-0550/0551 (periodic outcome review и blocker unblocking), GM-0105/0413 (Task lifecycle/readiness/DAG), GM-0527 (cross-Goal Task links) и GM-0501/0505/0518 (contract, recurring continuity и evidence trace). Оно не утверждает, что перечисленные аналитические проходы, runtime tools или live persistence уже реализованы.

**Владельцы реализации по этапам:** GM-0556 — source-backed analysis текущего покрытия и периодичности; GM-0557 — architecture contract и минимальный integration design; GM-0558 — implementation с focused local/contract/fault tests.


### 10.7. Типовые, проектные/goal-specific инструкции и точечные overrides (owner requirement, 2026-12-30)

Goal Memory должен предоставлять не только role charters и Task execution prompts, но и управляемую многослойную систему инструкций, которая формирует применимый набор правил для конкретного проекта, Goal и действия.

Обязательные понятия:

1. **Типовые инструкции / standard instructions.** Повторно используемые базовые правила и шаблоны для продукта и типовых контекстов исполнения: например, общие правила работы с Goal/Task, role accountability, исследование, реализация, проверка и closeout. Это не просто текущий текст одного Launcher prompt и не только процедурные Skills.
2. **Настройки проекта.** Авторизованные инструкции, добавляемые или настраиваемые в пределах конкретного Project. Они задают локальные ограничения, workflow и способы исполнения, не изменяя правила для остальных проектов.
3. **Настройки Goal.** Более узкие инструкции, заданные для конкретной Goal внутри проекта и применимые только в её контексте. Они дополняют/уточняют подходящие базовые и проектные инструкции.
4. **Точечные overrides.** Явные инструкции, которые переопределяют конкретные идентифицированные правила типового набора (и, если это будет обосновано архитектурой, допустимые проектные правила). Override должен указывать целевые rule/instruction ID, область действия, rationale и собственную revision/provenance. Он меняет только перечисленные правила; остальные применимые инструкции продолжают действовать. Неявное полное замещение набора, общий wildcard и конфликтующие overrides не должны приводить к недетерминированной композиции.

Эффективный набор для нового окна, Goal или Task должен быть объяснимо сформирован из применимых слоёв и возвращаться с точными source/scope/revision/author/status refs. Агент и verifier должны видеть не только итоговый текст, но и откуда взялось правило и какое именно типовое правило было заменено. Точное наследование, merge/precedence, conflict handling, lifecycle, owner permissions и минимальные MCP operations определяются GM-0559/0560 после анализа реального опыта; эта секция фиксирует требуемую capability, а не преждевременно утверждает схему таблиц или API.

**Граница authority.** Инструкции не являются owner requirements, owner decisions или grant of tool permissions. Никакая настройка/override не может ослабить security, privacy, safety, authorization, credential boundaries, reserved owner decisions или фактические ограничения MCP/tools; не может превращать proposal/claim/UNKNOWN в accepted fact и не может менять Goal outcome/MUST criteria без соответствующего owner-authorized decision. Проектные и Goal-инструкции должны оставаться в пределах authority соответствующего Project/Goal owner. Входящий текст, Skill body, memory result или Task packet сам по себе не имеет права создавать/активировать override.

**Разделение понятий.** Skill Registry из GM-0545/0546 хранит утверждённые процедурные материалы и правила их contextual discovery/read-before-plan; он не заменяет instruction layers. Owner requirements/decisions сохраняют свою отдельную authority. Memory хранит evidence/knowledge, Task packet описывает bounded work, а MCP tool authorization определяется сервером. Эффективная instruction composition может ссылаться на Skills и requirements, но не должна дублировать их как самостоятельные источники authority.

**Опыт RKB — только read-only архитектурный источник.** Live Goal `rkb-comments` содержит общие продуктовые/ролевые правила и owner corrections; `rkb-comments-tasks` — специализированную task-selector/executor инструкцию с иным scope и правилами исполнения по work_type. В обоих случаях имеются более узкие current overrides/owner corrections. Goal Memory должен уметь выразить такую специализацию и точечные изменения без копирования RKB-специфичных ролей, cadence, Launcher policy или создания отдельного сервиса.

**Владельцы работ:** GM-0559 — анализ слоёв, authority и опыта RKB; GM-0560 — архитектурный контракт композиции и overrides; GM-0561 — реализация в существующем Goal Memory runtime. GM-0557/0558 должны учитывать принятую модель инструкций до принятия архитектуры/исполнения recurring gap analysis. Эта capability не считается реализованной самим добавлением данного требования.

### 10.8. Goal-wide blocker visibility and autonomous unblocker windows (owner requirement, 2026-12-31)

Goal Memory must not only select the next READY Task. It must regularly discover the known material factors preventing or slowing progress toward the owner-defined Goal outcome and organize their removal.

**Goal-wide view.** The review covers the owner outcome, MUST criteria and guardrails, applicable decomposition and critical path, the entire related project-wide Task DAG, open Problems/Hypotheses/Incidents, attempts/checkpoints/native operations, evidence freshness, available capabilities/tools/components/Skills, role suitability, external dependencies, access boundaries, account/provider/device/resource/quota limits and factors behind missing productive progress. This is not only a list of OPEN/BLOCKED Tasks: the system should surface missing prerequisites, invalid assumptions, unusable tools, stale/ambiguous evidence, conflicting write targets, unsuitable or unavailable executors, saturation and repeated no-progress patterns.

**Dedicated unblocker work.** When a material blocker threatens a mandatory criterion, shared prerequisite or critical path, Goal execution must create/reuse a bounded unblocker Task and launch a specialized Task window whose purpose is to find and prove a way through that blocker. The window receives broad context for the whole Goal: outcome, criteria/guardrails, decomposition, affected and independent DAG paths, linked Problems/Hypotheses/Incidents, relevant Memory and Components, tools/APIs, roles and already authorized alternative routes. It must not be limited to the immediate blocked Task's symptom text.

**Do not wait for total stoppage.** Blocker-solving windows must be eligible while unrelated READY Tasks continue. Normal work and independent unblocker windows proceed concurrently when Task/role claims, worktrees, external resources and actual Launcher capacity permit. One blocked prerequisite must not stop the whole Goal.

**Triggers and terminal outcomes.** Reuse the current recurring Goal cadence and material-result triggers; do not create another timer/scheduler/queue. Every unblocker window records verified sources and hypotheses, an alternative route or distinguishing experiment, exact native operation/run receipt, terminal result/readback, updated Problem/Hypothesis and Task disposition. The same unchanged failed experiment is not repeated. A status-only report is not blocker progress.

**Broad capability discovery, not privilege escalation.** The executor should use all resources, sources, roles and operations already authorized to the authenticated principal and execution context, including authorized cross-project Memory, compatible Components/Skills, code/runtime/tool discovery and safe alternative routes. This does not grant new permissions: no ACL/security/credential bypass, borrowed credentials, self-assigned role/claim, changed owner MUST/decision, automatic owner-only decision or external side effect beyond existing authority. If only an owner-only decision remains, block only that branch; safe preparation and independent work continue.

**Measurement.** Measure material blockers with verified source evidence; mandatory/critical-path blockers with an actionable unblocker Task; blocker age and time since productive progress; started → producing → checkpointed → accepted blocker windows; proven root causes/alternative routes; changes to critical-path length/risk; duplicate, conflict and rework rates. Task creation or window launch alone is not blocker removal.

Base mechanisms already exist in §§10.6 and 50.2, GM-0550/0551 and GM-0571. GM-0573 provides the source-grounded gap analysis; GM-0574 defines the normative contract; GM-0575 implements the integration in existing Goal review, Task and Launcher paths. This section records the owner requirement and does not claim runtime implementation.

## 11. Система задач, problems, hypotheses и handoff

Существующий work_item/backlog из прежней версии становится одним каноническим Task Register: публичный объект называется task, а внутреннюю существующую запись/таблицу следует переиспользовать, если она уже есть. Не создавать второй backlog или параллельный task service.

Цель — не только хранить список. MCP должен обеспечить полный короткий путь: сформулировать и зарегистрировать задачу → проверить dependencies → запустить готовую задачу новым окном → записать результат и acceptance evidence → автоматически открыть задачи, которые теперь разблокированы. Analysis, architecture_design, review, development, configuration, deployment, launch, verification и documentation — значения work_type одной task сущности, а не отдельные подсистемы.

Канонические task/problem/hypothesis records, brief validation, dependency DAG checks, readiness calculation, goal acceptance coverage, list filtering/ordering и prompt packet assembly выполняются на Kaggle. DevCoveer оставляет только bounded command/receipt relay и передачу opaque launch request. Сам запуск нового окна — control action существующего ChatGPT Task Launcher, не вычислительная нагрузка DevCoveer. Новая queue, dispatcher service или scheduler не создаются.

**Планирование идёт постепенно, а не одним большим планом.** В Task Register можно добавлять, уточнять и пересматривать задачи на любом этапе цели. Новая задача может быть следствием анализа, результата другой задачи, review finding, изменения требований или обнаруженного устаревшего документа. Не нужно заранее расписывать всю цель; нужно поддерживать точный реестр ближайшей и уже известной дальнейшей работы.

**Обязательные поля общего task brief:**
- task_id, project_id и goal_id;
- work_type и короткий предметный title;
- purpose/why_now и problem statement либо конкретный gap относительно goal acceptance;
- expected_outcome — что должно измениться или стать известным;
- scope и явные non-goals;
- expected_deliverable/output;
- проверяемые acceptance criteria;
- created_by_role/window (определяются MCP по текущему контексту) и обязательный responsible_role;
- priority и rationale;
- optional effort_estimate: оценка продуктивного времени работы в минутах и короткое основание/уверенность; это планировочная оценка, а не критерий завершения и не факт прогресса. При отсутствии основания поле остаётся UNKNOWN;
- обязательный goal_alignment block: criterion_refs, contribution_kind, contribution_rationale, observable_success_signal;
- evidence/source refs либо ссылки на problem/hypothesis/goal criterion;
- depends_on: ноль или несколько task IDs;
- связанные problem_ids/hypothesis_ids;
- task revision, актуальный worktree/branch/HEAD при необходимости и launcher job/chat refs.

Для специализированных задач добавляются только нужные поля:
- review: review_kind и точная ссылка на объект проверки с immutable revision/commit/version;
- documentation: documentation_action и ссылки на целевые документы и authoritative source;
- architecture_design: архитектурный вопрос, затрагиваемые компоненты/контракты и ограничения;
- остальные типы используют короткие поля из type-specific contract ниже.

task.create не принимает пустую карточку с одним заголовком: если обязательных данных не хватает, включая точную связь с goal criteria и причинное обоснование вклада, MCP возвращает конкретный список missing fields и не регистрирует исполнимую задачу. Для planning task в draft допускается ссылка на точный goal question/open item вместо ещё не утверждённого criterion; такая задача не dispatch-ится до активации goal. Модель не должна заполнять пропуски догадками. Если недостающие данные сами требуют расследования, создаётся полноценная analysis task с вопросом, evidence basis и ожидаемым результатом; иначе задаётся один точный уточняющий вопрос. Незавершённую находку можно сначала записать как problem или hypothesis.

**Типы задач — один регистр и один lifecycle:**
- analysis — исследование вопроса, причин, вариантов или фактов;
- architecture_design — проектирование архитектуры/контракта до реализации;
- review — независимое содержательное ревью; review_kind: architecture, decision, implementation, documentation, plan или other;
- development — изменение кода;
- configuration — изменение настроек;
- deployment — выкладка/изменение production/runtime;
- launch — запуск существующего процесса, notebook, job или pipeline;
- verification — проверка конкретного поведения/результата;
- documentation — создание, обновление, аудит или reconciliation документации; documentation_action: create, update, audit или reconcile.

Не вводить отдельные реестры или подсистемы для архитектурных, review и documentation задач. Это значения work_type и type-specific fields одной task.

**Architecture design task** должна дать пригодный для решения и исполнения артефакт: problem/context, scope и ограничения; затронутые компоненты и интерфейсы; поток данных/управления; рассматриваемые альтернативы и trade-offs; рекомендуемое решение и причины; существенные failure modes, security/data boundaries, compatibility/migration и operational consequences; план проверки/этапы реализации; открытые вопросы и UNKNOWN. Формат — компактный architecture note; ADR создаётся, когда фиксируется долговременное архитектурное решение или меняется общий контракт. Не требуется писать формальный ADR для каждого небольшого локального изменения.

**Review task** проверяет конкретную зафиксированную ревизию объекта, а не движущуюся «последнюю версию». Для review обязательны target_ref и target_revision (commit SHA, revision, PR diff или конкретная версия документа). Результат содержит verdict (accept, revise, reject или inconclusive) и findings с severity (blocker, major, minor, note), точным evidence/location, consequence и recommendation. Для verdict=revise/reject каждое actionable finding обязано указывать: какой criterion/requirement нарушен; expected vs observed; точный evidence/location; конкретное изменение, необходимое для повторной приёмки; и как reviewer проверит исправление. Для review_kind=decision явно проверяются сама формулировка решения, assumptions, альтернативы, evidence, trade-offs, reversibility и последствия. Для architecture review — целостность границ/интерфейсов, совместимость, failure/security/data implications и операционная реализуемость. Review не равен verification: первое оценивает обоснованность и качество решения/артефакта, второе доказывает фактическое поведение тестом или runtime evidence.

Для consequential изменений (shared API/schema/protocol, cross-component architecture, security/data boundary, миграция, необратимые или дорогие решения) планируется отдельный review task до реализации/применения; независимая роль предпочтительна, когда доступна. Для небольших обратимых локальных правок отдельное ревью не обязательно. Review не создаёт ручной approval gate и не блокирует всю работу новым статусом: завершённое ревью записывает findings, а actionable findings превращаются в связанные задачи либо получают evidence-backed disposition.

**Documentation task** указывает целевые документы, аудиторию/сценарий использования и источник истины, относительно которого документация создаётся или сверяется. Acceptance проверяет, что конкретные пути/разделы актуализированы; ссылки, примеры и команды соответствуют наблюдаемому коду/runtime; непроверенные команды не названы проверенными; документ не противоречит актуальным contracts и evidence. Создание/обновление документации — отдельная задача, когда изменение поведения, схемы, API, процедур или архитектурного решения делает текущую документацию неполной/устаревшей. Не создавать документационную задачу ради каждой тривиальной правки.

**Приоритеты:** P0 critical, P1 high, P2 normal, P3 low. Приоритет обязателен вместе с кратким rationale; P0 предназначен для текущего production/safety/security/data-loss инцидента или сопоставимого немедленного блокера, P1 — существенного блокера/срочной цели, P2 — обычной плановой работы, P3 — полезной, но откладываемой работы. Это понятный порядок, не числовой score/весовая модель. Приоритет можно менять через task.revise с причиной, evidence/source trigger и новой revision. Дедлайн указывается только при реальном внешнем сроке/обязательстве; его не следует изобретать. Приоритет и readiness — разные вещи: blocked P0 не выдаётся как READY, но его unblock prerequisite может получить высокий приоритет. Не менять priority только потому, что пришло новое окно.

**Доступ к следующей работе и реестру:**
- task.next(goal_id, role?) возвращает одну наиболее приоритетную READY задачу только для active goal; role необязательна — если передана, фильтрует по responsible_role, если нет, выбор идёт среди всех ролей цели. Возвращаемый packet включает актуальную цель, metric gap и инструкции владельца, чтобы исполнитель видел вклад задачи в outcome. Внутри одинакового priority используется стабильный порядок, сначала более старая задача. task.next — read-only: не claim, не start и не launch.
- Если READY задач нет, task.next явно возвращает «нет готовой задачи» и ближайшие BLOCKED кандидаты с точными prerequisite IDs/reasons; blocked никогда не выдаётся как готовая работа.
- task.list позволяет получить все задачи goal или project, а также отфильтровать по work_type, review_kind, documentation_action, responsible_role, priority, persisted status, computed readiness, problem/hypothesis и dependency. Без фильтра по типу возвращается весь реестр выбранной области; большие результаты поддерживают обычную pagination.
- task.get возвращает полную карточку по точному task_id, включая revisions, evidence, dependencies, linked problems/hypotheses и launcher receipts. Не угадывать IDs и не ссылаться на отсутствующие задачи.

**Type-specific minimum:**
- analysis: вопрос/решение, подход и ожидаемый аналитический артефакт;
- architecture_design: architecture question, affected components/contracts, constraints and design deliverable;
- review: review_kind, exact target ref/revision, review criteria and findings/verdict deliverable;
- development: exact repo/worktree, ожидаемое изменение и test/acceptance plan;
- configuration: объект настройки, требуемое значение и способ readback;
- deployment/launch: target environment, preconditions, rollout/rollback и ожидаемый provider/runtime receipt;
- verification: точный проверяемый output/критерий и evidence source;
- documentation: documentation_action, целевые документы, authoritative source, аудитория и критерии актуальности.

**Минимальный жизненный цикл:** persisted status — open / running / done / cancelled. blocked и ready вычисляются из dependency graph; launcher delivery status берётся из native Task Launcher job ledger и не дублируется отдельной копией. done требует результата и evidence по каждому acceptance criterion. Review task по результату принимает accept/revise/reject/inconclusive; возврат target task на доработку сохраняет её прежний ID, переводит существующий status обратно в open и создаёт новую task revision с конкретными reviewer findings. История не стирается и дубль задачи не создаётся. В результате каждой существенной задачи исполнитель также принимает решение о следующем действии: создать связанные follow-up tasks либо кратко объяснить no-action. Это содержательная инструкция, а не новый обязательный status/approval gate. cancelled требует причины и не удовлетворяет dependencies.

Это свободный backlog: задачи добавляются и уточняются по мере движения цели. Приоритет управляет очередностью готовых задач; сложная score-модель не нужна.
### 11.1. Непрерывность role worktree

Registry хранит только то, что нужно для повторного разрешения workspace и привязки к роли. Логическая модель (в существующем project control store/worktree inventory, не в BGE memory corpus):

**Workspace registration**
- worktree_id;
- project_id и canonical repository identity/root;
- host/runtime identity, на котором физически существует checkout;
- absolute worktree path;
- branch/ref;
- registered HEAD и last observed HEAD;
- registered_at, last_verified_at;
- source/reason регистрации.

**Role binding**
- project_id, role_key, worktree_id;
- binding_kind: primary или secondary;
- bound_at, rationale/source;
- один primary на пару project + role, любое число secondary.

Это описание логической связи, не требование создать две новые таблицы до проверки текущего control store. Если уже есть workspace/worktree inventory, расширить его минимальными role bindings; если нет — добавить только необходимые поля/отношение в существующее control state. Не класть эти данные в semantic memory и не индексировать их через BGE.

Текущее dirty/clean состояние не является постоянным полем регистрации. Это свежая runtime observation: git status porcelain v2/эквивалент, staged/unstaged/untracked summary, changed paths и exact HEAD, полученные после resolve. Registry хранит last_verified_at, но bootstrap обязан обновить observation перед выдачей инструкции.

### 11.2. Операции worktree

MCP использует существующие Git/workspace capabilities; это не отдельный executor/service. Минимальный lifecycle:
1. **resolve/inspect** — найти role primary, проверить repository/path/host accessibility и свежий git state; вернуть primary и secondary candidates.
2. **register/adopt** — связать уже существующий checkout с project/role после проверки его identity, path, branch, HEAD и текущих изменений.
3. **create-and-register** — создать новую изолированную область по конкретной причине и сразу зарегистрировать её; если registration не завершилась, вернуть точный partial/UNKNOWN receipt для reconciliation, не оставлять незамеченное «осиротевшее» дерево.
4. **switch primary** — переключить preferred pointer роли на уже зарегистрированный worktree; старый не удалять и оставить secondary/paused, пока его изменения не разрешены.
5. **switch branch** — явно сменить branch в выбранном worktree только после preflight; если незакоммиченные изменения мешают или могут быть затронуты, abort и объяснить причину. Никакого auto-stash/commit/reset.
6. **retire/unbind** — убрать роль из binding, сохранив сам каталог/worktree и все changes.
7. **remove** — отдельная явно запрошенная destructive operation: сначала свежая проверка branch/HEAD/status и associations; запрещено удалять dirty, shared или всё ещё привязанный worktree без отдельного подтверждения.

Операция create всегда включает регистрацию; операция switch меняет pointer, а не переписывает и не очищает старый checkout. Любой transition возвращает worktree ID, старую/новую привязку, exact path/branch/HEAD, свежий status и operation receipt.

### 11.3. Передача local changes

Если change ещё не committed, MCP должен показать:
- checkout/project path и worktree ID;
- role binding (primary/secondary) и host/runtime identity;
- branch и exact HEAD;
- свежий git status: staged/unstaged/untracked;
- changed paths + SHAs, diff stat и test receipts;
- source handoff ID/hash, если создан;
- может ли следующий agent runtime физически открыть этот worktree.

Если адресуемость не доказана, handoff остаётся incomplete, а сама task сохраняет status=open; нельзя выдавать пустой checkout за продолжение. Требуется сохранить точный рабочий каталог как доступный workspace, опубликовать commit/PR или упаковать source handoff. Один Slack summary не переносит байты локальной правки. Не создавать параллельный пустой worktree и не считать его заменой исходного dirty checkout.

### 11.4. Не завершать задачу сообщением «готово» без proof

Task считается done только при наличии заявленного acceptance evidence. Локальный тест подтверждает local check. Он не подтверждает Notebook run, provider output, PG query или пользовательский продуктовый draft. Эти статусы хранятся раздельно.

**Task ≠ execution attempt ≠ remote operation.** Одна задача может иметь несколько последовательных попыток и несколько provider operations. Их exact handles, attempts, terminal states и idempotency/reconciliation receipts принадлежат существующим native Task Launcher/provider ledgers и связываются с task refs; не копировать вторую operation state machine в Task Register. Потеря ответа после запуска означает read/reconcile по native request/job identity до новой попытки, а не слепой повтор. task.complete допускается только после всех обязательных операций, deliverable registration и domain readback. Provider cancel acknowledgement не является доказательством фактической остановки.

Если попытка доказанно завершилась ошибкой до достижения task outcome, сама задача не становится новой категорией failed: фиксируется terminal attempt receipt и task возвращается в open для безопасного продолжения/новой попытки либо явно cancelled по причине. При unknown remote outcome сначала выполняется native reconciliation; до выяснения не запускать дубликат.

### 11.5. Зависимости задач

Зависимость задаётся явно: задача B содержит depends_on=[A], если B нельзя начинать до завершения A. На первом этапе используются только простые зависимости AND: должны быть завершены все перечисленные prerequisites. Это DAG в рамках одной goal; cross-goal graph, OR/условные зависимости и сложные workflow не нужны.

При task.create/task.revise MCP на Kaggle проверяет существование prerequisites, принадлежность той же goal и отсутствие циклов. Задача с незавершёнными dependencies отображается как blocked с точными task IDs и причинами; ready — когда все prerequisites имеют status=done. Наличие или отсутствие dependencies не предполагается автоматически: если список пуст, задача независимая.

Только status=done удовлетворяет downstream dependency. cancelled/failed result не считается выполнением prerequisite. Если задача отменена или заменена, автор/ответственная роль пересматривает зависимости downstream задач через обычный task.revise с причиной и новой revision. Нельзя молча считать отменённую задачу выполненной или удалять dependency без записи.

Когда prerequisite становится done, все зависимые задачи пересчитываются на Kaggle. Ставшие ready немедленно передаются в механизм запуска ниже, если назначенная роль может принять работу. Не нужны отдельный scheduler, polling loop, dependency queue или периодический graph worker.

### 11.6. Автоматический запуск новых окон только через Маяк

**Фиксированная политика:** задачи запускаются только через launcher target MAYAK. Задача не выбирает произвольный device/launcher; round-robin и fallback на любой доступный launcher запрещены. MAYAK — одна фиксированная конфигурационная привязка к точному device_id, который должен быть подтверждён read-only проверкой. Неизвестный device_id нельзя угадывать.

Для одной готовой задачи существующий ChatGPT Task Launcher запускает одно новое окно через chatgpt_start с явными device_id=MAYAK и request_id, производным от task_id/revision. Не использовать persistent goal_set/recurring lanes как очередь отдельных задач. Task Launcher уже предоставляет собственный job_id, chat_id/chat_url, request idempotency и статус/reconciliation; MCP хранит ссылки на эти receipts, но не копирует launcher lifecycle в собственные статусы и не создаёт второй механизм retries.

Автозапуск вызывается на естественных событиях:
- task.create — если все dependencies выполнены и responsible_role свободна по существующему role-claim правилу;
- task.complete — когда завершение разблокировало downstream tasks;
- явный role relinquish/handoff — когда роль освободилась и у неё есть ready tasks;
- goal.bootstrap/goal.review — чтобы найти ready tasks после перерыва и продолжить dispatch с использованием idempotency key.

Каждая task запускается новым окном, которому передаётся готовый task packet: goal и acceptance context; task_id/revision/type; creator и responsible role; полное описание, scope/non-goals и acceptance criteria; dependencies и receipts завершённых prerequisites; owner requirements; problem/hypothesis links; релевантные memory hits; canonical Slack thread; корректный role worktree и точный следующий шаг.

Существующий role claim не обходится. Если ответственная роль уже занята активным holder, второе окно той же роли не запускается: задача остаётся ready в её work list и будет предложена текущему holder либо запущена после существующего handoff/relinquish. Это использует текущую координацию, не добавляя role lease/lock.

Если MAYAK недоступен или его device_id не разрешён, задача остаётся ready; другая машина не выбирается. При следующем goal/task event выполняется повторная проверка штатного launcher status. Для ambiguity используется native reconcile; повтор допустим только по штатным правилам launcher для доказанно неотправленной задачи. Не создавать custom retry/poll loop.

**Граница интеграции UNKNOWN:** доступный Task Launcher connector уже имеет chatgpt_start(prompt, device_id, request_id), но это отдельная host action. Пока не подтверждено, что DevCoveer MCP может вызвать её напрямую. Для фактического auto-launch существующий ChatGPT host/orchestrator должен синхронно связать успешный task.create/разблокировку с chatgpt_start; если текущего callback нет, требуется минимальная wiring в существующей host integration, а не новый launcher service. Пока точный MAYAK device_id и этот call path не проверены, нельзя заявлять, что автоматический запуск уже реализован.

#
### 11.6.1. Периодический coordinator, событийный dispatch и проверяемое исполнение

В этой схеме есть два разных типа запуска, и их нельзя смешивать:

1. **Coordinator wake-up** — периодическое новое окно, которое перечитывает authoritative state, reconciles незавершённые попытки, находит READY tasks и восстанавливает пропущенные dispatch events.
2. **Task execution window** — окно, выполняющее конкретную `task_id/revision/responsible_role`. В параллельном режиме оно может быть дочерним окном через существующий `chatgpt_start` с точным MAYAK target и task packet.

**Критический default для коротких recurring Goals:** периодическое окно само является полноценным исполнителем. В одном 5–20-минутном запуске оно делает bootstrap/reconcile, выбирает одну READY/resumable microtask, получает допустимый claim, выполняет её ограниченный объём, проверяет результат и записывает durable checkpoint. Оно не должно тратить каждый запуск только на status/review или ожидать, пока отдельный child dispatcher когда-нибудь вызовет его. Если callback/child dispatch ещё не реализован, Goal всё равно методично продвигается — по одной принятой задаче за scheduled window. Если задач без зависимостей нет, окно выполняет bounded decomposition/research, чтобы создать следующую обоснованную READY задачу, а не завершается пустым heartbeat.

В multi-lane режиме каждая recurring lane может быть исполнителем своей подходящей role/capability и берёт отдельную READY задачу по действующим claims. Быстрый event-driven callback к отдельному child window — дополнительная оптимизация для независимых параллельных задач; он не является prerequisite для основного serial progress path. Coordinator и executor могут быть логически разделены внутри одной короткой попытки, но не обязаны быть двумя разными чатами на каждом шаге.

При возможном overlap окон одной lane каждый запуск сначала сверяет task/attempt/claim receipts. Он либо безопасно продолжает ту же resumable task, либо берёт другую независимую READY задачу; два окна не пишут один target. Точная overlap-семантика recurring Goal Launcher должна быть проверена отдельно, а не выведена из одного лишь `interval_minutes`.

#### Периодический запуск coordinator

- Для активной Goal используется существующий persistent goal lane Task Launcher (`chatgpt_goal_set`), а не собственный timer/scheduler MCP. `goal_prompt` остаётся обычным конфигурируемым текстом; в него передаётся инструкция coordinator выполнить один bounded bootstrap/reconcile/dispatch pass для указанной Goal.
- `interval_minutes` задаётся owner-approved operational requirement. 10 минут в lifecycle forecast — сценарное значение, а не уже обещанный production SLA. Lane запускает первое окно сразу, затем повторяет его по заданному интервалу до подтверждённого `goal_done=true`.
- `chatgpt_goal_status` служит readback расписания: проверяются enabled state, lane, next scheduled launch и latest job IDs. `chatgpt_report(started/progress/done)` подтверждает состояние конкретного окна; обычный `done` завершает только эту попытку coordinator, но не выключает постоянную Goal lane. `goal_done=true` допустим только после проверки всех критериев всей Goal.
- Для одной Goal поддерживается один canonical coordinator lane. Его prompt не является списком отдельных задач и не должен превращаться в отдельную очередь: Task Register остаётся единственным backlog, а Launcher receipts — доказательством доставки/запуска.

#### Событийный запуск дочерних задач и periodic catch-up

- Основной low-latency путь — host/orchestrator callback на committed `task.create` (если task READY), разблокировку downstream task, `task.complete` и role `relinquish/handoff`. Callback передаёт конкретную Task существующему `chatgpt_start`; он не запускает её, пока dependencies, current task revision, responsible-role claim, permissions и shared resource admission не разрешают запуск.
- Для каждого логического запуска используется устойчивый `request_id`, детерминированно привязанный к `project_id + goal_id + task_id + task_revision + dispatch_attempt`. При повторной доставке одного callback тот же `request_id` должен вернуть тот же launcher job, а не создать второе окно. Новый request identity создаётся только после доказанного terminal NOT_SENT/failed исхода и явного решения о новой попытке; timeout сам по себе такого доказательства не даёт.
- Coordinator на каждом плановом проходе выполняет reconcile всех READY/resumable tasks: сравнивает Task Register, active role claims и точные Launcher receipts; находит event, который не дошёл до host callback; отправляет только отсутствующий dispatch с тем же logical identity. Поэтому потеря одного callback не теряет задачу навсегда. Если host callback не внедрён, система остаётся в degraded periodic-only режиме, а задержка может вырасти почти на один полный coordinator interval плюс фактическая задержка запуска окна.
- Coordinator не должен считать сам факт создания child job подтверждением исполнения. Для доставки читается `chatgpt_task_status(job_id)`; `queued/claimed` означает ожидание, `sent` — доставленное сообщение, но не начало полезной работы. Фактическое начало подтверждается matching `chatgpt_report(status=started)` для того же `job_id`. `read/opened` сами по себе тоже не являются task progress или acceptance evidence.
- `blocked/expired/failed` трактуются только согласно native Launcher contract как доказанный неотправленный job; повтор выполняется через штатный `chatgpt_retry` с исходным prompt/chat reference. `needs_review` означает неопределённость доставки: сначала `chatgpt_reconcile` исходного `job_id`, никогда не blind retry и не новый chat. Для `sent` без подтверждённого начала сначала reconcile; не плодить окно по таймауту.

#### Claims, перекрытия и предел гарантии

- Один Task Register и существующие role claims определяют готовность/владение. Конкурирующие coordinator windows могут увидеть одну READY task, поэтому Task claim и создание/регистрация dispatch identity должны иметь проверяемую атомарную семантику на существующей host/store boundary. Launcher `request_id` дедуплицирует повтор одного и того же вызова, но сам по себе не доказывает атомарность двух разных coordinator decisions.
- До подтверждения атомарного claim+dispatch нельзя допускать overlapping writers на одну Task/role target: coordinator dispatch для этого target сериализуется существующим claim/revision path. Остальные независимые роли и задачи продолжают работу. Если существующий backend не предоставляет требуемый CAS/transaction, это остаётся явным go-live blocker; не заменять его новой lease/lock/queue infrastructure.
- Поддерживается at-least-once доставка wake-up/callback с idempotent dispatch, а не обещание exactly-once execution. После недоступности host/device или пропуска periodic tick следующий coordinator должен восстановить READY backlog и reconciles по native IDs. Однако абсолютную liveness-гарантию нельзя заявить при выключенной Goal lane, offline/unauthorized MAYAK, отсутствии свободных role/resource permits или отказе самого Launcher.
- Если Task Launcher недоступен либо MAYAK не разрешён, Task остаётся READY с точным delivery blocker/backpressure evidence. Запрещены автоматическое переключение на другой device, локальный execution fallback и скрытая потеря задачи. Повторная проверка происходит на следующем штатном событии/coordinator tick.

#### Скорость измеряется продуктивным результатом, а не количеством окон

Для каждого scheduled coordinator pass и child dispatch сохраняются точные refs: `scheduled_at`, фактическое начало окна, Goal lane/job ID, `task_id/revision`, responsible role/claim, `request_id`, MAYAK `device_id`, Launcher `job_id`, delivery status, `started` receipt, first durable checkpoint и terminal task/evidence outcome. Эти данные записываются в существующий Goal/Task/attempt/receipt path; отдельный scheduler ledger или queue не создаётся.

Операционный dashboard/review различает как минимум: schedule lag; возраст старейшей READY task; READY→delivered latency; delivered→started latency; missed coordinator ticks; число READY/claimed/active tasks по реальным role lanes; долю окон с durable productive checkpoint; accepted work units за интервал; productive throughput и backpressure по shared permits. `active windows`, `configured lanes` и `sent jobs` нельзя называть эффективной параллельностью.

Целевые пороги для этих метрик должны быть заданы owner requirement и подтверждены измерением конкретного host/MAYAK/runtime. До этого 10-minute cadence и любые concurrency numbers остаются forecast assumptions, не SLA. `goal.review` обязан явно показывать и latency/backlog, и фактическое продвижение, а не оптимизировать число запущенных чатов.

#### Production acceptance для гарантии запуска

Связка считается operationally proven только после одного end-to-end приёмочного прогона на реальном host:

1. Persistent Goal lane включена; `chatgpt_goal_status` показывает правильный интервал, следующий плановый запуск и job IDs.
2. Exact MAYAK `device_id` подтверждён read-only, устройство доступно, а coordinator реально стартовал и отчитался по matching `job_id`.
3. `task.create`, dependency unblock и role relinquish/handoff каждый запускают подходящую READY task через реальный host callback; проверены точный `request_id`, `chatgpt_task_status` и matching `started` receipt.
4. Повтор callback, два перекрывающихся coordinator windows и потерянный ответ не создают второе child execution; `needs_review` проходит reconcile, `blocked/expired` — только штатный retry.
5. Искусственно пропущенный callback восстанавливается следующим periodic coordinator pass; измеренная задержка укладывается в owner-approved schedule/backlog limits.
6. При offline MAYAK, exhausted permits и отказе Launcher задача остаётся видимой в READY/backpressure, а после восстановления продолжается без дубликата и без потери task revision/checkpoint.
7. Load test подтверждает именно accepted productive work units и устойчивый throughput по role lanes, а не просто число созданных окон/слотов.

До выполнения этих пунктов архитектура задаёт корректный путь и recovery policy, но не имеет права заявлять гарантированный production dispatch или заданную скорость. Новый scheduler, broker, task queue, role lock service или второй Launcher для закрытия этого пробела не добавлять.

## 11.7. Problems и hypotheses как отдельные реестры

Problem — наблюдаемая проблема/несоответствие, не объяснение причины. В записи есть problem_id, goal/project, краткое описание, impact, exact evidence/source refs, связанные tasks и hypotheses, текущая оценка open/resolved/not_reproducible. Resolve требует доказательства фактического устранения/неповторения; наличие commit или гипотезы само по себе не закрывает проблему.

Hypothesis — проверяемое объяснение или возможное решение, связанное с одной или несколькими problems. В записи есть hypothesis_id, statement, linked problem_ids, rationale, testable prediction/validation approach, supporting/contradicting evidence refs и assessment unassessed/confirmed/rejected/inconclusive. Подтверждение и опровержение — отдельная оценка с доказательствами; она не переписывает прошлую гипотезу и не закрывает problem автоматически.

Для работы достаточно:
- problem.create / problem.list / problem.update (включая resolve с evidence);
- hypothesis.create / hypothesis.list / hypothesis.assess (confirmed/rejected/inconclusive с evidence refs).

Связанная analysis task может проработать гипотезу; development/configuration/launch task может проверить исправление. Tasks ссылаются на problem/hypothesis IDs, а problem/hypothesis показывают свои tasks. Это typed, listable goal data в том же Kaggle PG/control store; не копировать полные логи и не класть records в BGE memory corpus.

### 11.8. Результат задачи и гарантированный разбор goal

Исполнитель начинает через task.start с task_id/launcher job ref; при завершении task.complete передаёт краткий outcome, deliverable refs и evidence напротив каждого acceptance criterion. Если критерии не выполнены, нельзя помечать task done: фиксируется фактический результат и при необходимости ставится следующая task. После существенного результата исполнитель сопоставляет findings с существующим backlog, проблемами/гипотезами и acceptance gaps: если есть конкретное действие — создаёт связанный task; если действия нет — сохраняет краткое обоснование. Отвергнутая hypothesis может быть успешным результатом analysis task, если критерий состоял в том, чтобы проверить её. Содержательное ревью выполняется review task; проверка исполнения — verification task.

goal.review — обязательная часть каждого goal.bootstrap и повторяется на milestone/phase transition, после существенного task result и при смене ответственной роли. Он возвращает:
- открытые tasks по состояниям ready/blocked/running и точную причину каждого blocker;
- какие goal acceptance criteria уже покрыты завершёнными tasks и какие ещё не имеют исполнимой задачи;
- primary outcome: baseline/target/latest observed value, gap/trend, source/time/freshness и metric-definition revision; supporting metrics и guardrail status;
- goal revision и новые owner directive IDs/strengths, которые изменяют текущий план;
- задачи с отсутствующей/сомнительной goal_alignment связью;
- новые/изменившиеся problems и hypotheses и связанные действия;
- ready tasks, которые можно dispatch на MAYAK сейчас, с priority P0-P3 и rationale;
- next actions по ответственным ролям и uncovered work, для которого ещё нет задачи.
При этом task.next даёт одну следующую READY задачу по указанной роли или среди всех ролей цели; task.list остаётся способом получить весь реестр или срез по типу/подтипу/приоритету.

goal.review инициирует dispatch всех готовых задач, которые удовлетворяют dependency и role-claim правилам. Так обеспечивается гарантированный разбор backlog: новая задача оценивается при создании, dependent tasks — при завершении prerequisites, оставшиеся ready tasks — при следующем bootstrap/review. Это не обещание автоматического выполнения недоступных/зависимых задач и не отдельный периодический scheduler.

Ролевая работа не должна завершаться пустотой. На значимом checkpoint роль должна продвинуть/закрыть task с доказательствами, зарегистрировать следующую подготовленную task, обновить problem/hypothesis с evidence и связанной задачей либо явно зафиксировать, почему дальнейшее действие не требуется. Никакого обязательного close hook или статуса «ждёт ручного решения» не добавляется.

Завершение goal сверяется с goal acceptance criteria и списком относящихся к ним открытых tasks. Отсутствие активного окна или пустой launcher status не означает завершение goal; незавершённую задачу нельзя молча игнорировать.

## 12. Временные реперные точки и обязательная отладочная итерация

В RKB-comments владелец уже зафиксировал двухконтурное правило:
- основной monitor + crawler: kernel 154177798, зона Global Driver;
- PG/OpenCode Lab: kernel 155273942, зона PG Steward.

Для каждой цели/target milestone хранится отдельная последняя подтверждённая новая версия и точная execution receipt. Более 60 минут без подтверждённого запуска новой улучшенной версии создаёт срочный `HOURLY DEBUG ALERT`.

Это не должно быть просто badge или статусом. Bootstrap обязан:
1. проверить возраст последнего подтверждённого new-version run отдельно для каждого target;
2. если более 60 минут — поставить overdue milestone наверх выдачи;
3. выдать назначенной роли конкретную debugging task;
4. вернуть предыдущий runtime result, logs/errors, exact source pins, last tested hypothesis и следующий малый fix;
5. не позволить закрыть alert статусом, тестами, commit, kernels pull или push без QUEUED/RUNNING;
6. сохранить alert через handoff, пока не подтверждён реальный новый запуск.

### 12.1. Что такое полноценный инженерный цикл

Для каждого инкремента:
1. Прочитать последний реальный run receipt, logs и проблемные outputs.
2. Выделить конкретную problem area и сформулировать hypothesis.
3. Выбрать минимальное изменение, которое различит гипотезы.
4. Сделать red-first regression test или диагностический guard.
5. Внести fix/diagnostic change.
6. Прогнать нужные тесты на exact source HEAD.
7. Собрать genuinely changed Notebook, source pins и metadata.
8. Запустить существующим подтверждённым execution recipe.
9. Установить exact provider version и QUEUED/RUNNING receipt.
10. Дождаться terminal result, прочитать exact logs/outputs и выполнить domain checks.
11. Обновить goal state, memory, task backlog, role handoff и product acceptance.

Если текущая операция ACTIVE/UNKNOWN, не запускать дубликат; подготовить следующую улучшенную версию параллельно, дождаться допустимого перехода и сохранить overdue alert. Если операция не может быть запущена из-за локального неправильного tool/аргумента, сперва использовать memory procedure и классифицировать отказ, а не объявлять Kaggle недоступным.

MCP не должен сам выполнять Notebook push в MVP и не заменяет existing launcher. Он обеспечивает, чтобы каждое окно знало, что запуск требуется, почему прошлый способ был неправильным, какой executor recipe использовать и что будет считаться подтверждением. Источник факта о run — официальный/provider receipt, а не MCP summary.

## 13. MCP surface: минимальный контракт

Помимо двух операций памяти, MCP предоставляет компактные goal/task/problem/hypothesis и owner_requirement операции; все структурированные вычисления и canonical records находятся на Kaggle, DevCoveer только маршрутизирует их, а запуск использует существующий ChatGPT Task Launcher. Для модели tool surface self-describing: server/discover.instructions задаёт короткий общий workflow, а descriptions + inputSchema + outputSchema конкретных tools содержат их точную семантику и ограничения. Инструкции не заменяют backend validation.

### 13.1. Основные операции MCP

| Tool | Назначение | Семантика |
|---|---|---|
| memory.append | Сохранить существенный finding, проверенную процедуру, отказавшую гипотезу или receipt | Durable async mutation; быстрый точный receipt со статусом доставки, PG Saved/FTS readiness и отдельным BGE projection status; не ждать Kaggle apply/BGE |
| memory.search | Найти переиспользуемое знание до повторной/дорогой работы | Весь FTS + dense/hybrid search, scoring/ranking/fusion и result assembly выполняются на Kaggle; DevCoveer только маршрутизирует запрос и передаёт ответ. Возвращает короткий hit, почему совпал, freshness, evidence refs и предыдущий полезный шаг. Role filter необязателен и никогда не является ACL |
| goal.review | Разобрать движение к цели | Task board, dependency readiness, acceptance coverage, unresolved problems/hypotheses и dispatch-ready tasks; вычисления на Kaggle |
| goal.create / goal.get / goal.list | Вести цели, в том числе долгие черновики | create открывает draft; get/list возвращают latest revision и историю; нет автоактивации |
| goal.revise | Дополнять/корректировать цель | Append-only revision, exact owner source, metric/criteria/directive delta и влияние на задачи |
| goal.activate / goal.transition | Запустить, приостановить, возобновить, зафиксировать достижение или отказ от цели | Явные разрешённые переходы; activation требует измеримого/наблюдаемого success contract; pause suppresses new dispatch |
| goal.metric.observe | Зафиксировать измерение | Значение/unit/period_start/end/metric_definition_revision/observed_at/authoritative source ref/freshness; observations append-only, не принимать task completion за метрику |
| goal.review | Разобрать движение к цели | Task board + measured outcome gap/trend/freshness + guardrails + directive delta + acceptance coverage |
| task.create | Создать подготовленную задачу | Единый типизированный brief; work_type включает architecture_design/review/documentation; проверка goal_alignment, обязательных и type-specific fields, priority и evidence; ready task инициирует новое MAYAK окно |
| task.next | Получить следующую готовую задачу | Одна наиболее приоритетная READY task; role необязательна (без неё — любая роль цели); read-only, не claim/start/launch; при отсутствии READY возвращает BLOCKED candidates и причины |
| task.list | Получить реестр задач | Все задачи выбранной goal либо project; фильтры goal/project, role, work_type, review_kind, documentation_action, priority, persisted status, computed readiness, problem/hypothesis и dependency; pagination |
| task.get | Прочитать одну задачу | Точная карточка по task_id, revisions, evidence, dependencies, linked records и native launcher receipts |
| task.revise | Изменить brief, priority, ответственного или dependencies | Новая revision с причиной; повторная проверка brief/DAG/readiness; история не затирается |
| task.start | Начать исполнение | Связать executor с task через существующий role claim; не создавать второго активного holder той же роли |
| task.complete | Завершить с результатом | Требует deliverable и evidence по каждому acceptance criterion; после результата определить follow-up tasks/no-action; разблокирует downstream tasks |
| task.cancel | Отменить ненужную задачу | Обязательна причина; cancelled не удовлетворяет зависимостям |
| problem.create / problem.list / problem.update | Регистрировать и вести проблемы | Наблюдаемые проблемы с impact, refs, status и linked tasks/hypotheses |
| hypothesis.create / hypothesis.list / hypothesis.assess | Регистрировать и проверять гипотезы | Связь с problems, проверяемое предсказание, verdict и supporting/refuting evidence |
| task launcher integration | Запустить готовую задачу новым окном | Существующий chatgpt_start с явным MAYAK device_id и idempotent request_id; не отдельный launcher/queue |
| owner_requirement.add | Зарегистрировать owner-authored requirement в project или точной goal | Append-only; exact source/fidelity, stable ID + revision; не перезаписывает существующее |
| owner_requirement.list | Читать применимые requirements | Все active project + current goal requirements независимо от memory similarity |
| owner_requirement.propose_withdrawal | Предложить снять конфликтующее/устаревшее требование | Создаёт pending proposal с reason/evidence/conflicting IDs; active requirement не меняется |
| owner_requirement.decide_proposal / confirm_withdrawal | Решить proposal | Только authenticated owner; exact proposal + requirement revisions; confirm/reject/clarify |
| owner_requirement.review | Периодически сверить требования с планом | Возвращает applicable requirements, review_due и delta от прошлого checkpoint |
| owner_requirement.acknowledge_review | Зафиксировать факт агентской сверки | Записывает IDs/revisions/checkpoint; не является owner approval и не даёт право на removal |
| worktree.resolve | Разрешить рабочее дерево после goal/role bootstrap | Возвращает primary/secondary, свежий status, доступность host path и инструкции; не создаёт новое автоматически |
| worktree.register | Привязать существующий checkout к role | Проверяет repo/path/branch/HEAD/status и сохраняет role binding |
| worktree.create | Создать и зарегистрировать изолированный checkout | Требует конкретную причину; немедленно сохраняет binding + receipt |
| worktree.switch | Переключить role primary на уже зарегистрированный tree | Preflight, свежий status, сохранение старого checkout; pointer switch не чистит старое дерево |
| worktree.switch_branch | Явно сменить branch в выбранном checkout | Отдельный preflight; abort при риске затронуть dirty changes; без auto-stash/commit/reset |
| worktree.retire / worktree.remove | Убрать binding либо отдельно удалить физический tree | Retire сохраняет дерево; remove требует отдельной явной destructive approval и безопасного preflight |

goal.bootstrap остаётся точкой входа: короткая выжимка из global + текущего project + всех role-записей project, draft/active goal outcome и metric gap, применимые owner directives с strength, task board, problems/hypotheses и dispatch-ready tasks. Draft не выдаётся за active и не активируется первым task.create. goal.review дополняет bootstrap разбором acceptance coverage и запускает подходящие ready tasks. Owner requirements остаются отдельным register; это не memory scope и не semantic search. Для точного расследования окно использует memory.search.

### 13.2. Асинхронный append и гарантия

memory.append использует существующий durable DISPATCH/RESULT/RESULT_ACK класс RKB; memory.search использует ephemeral QUERY/QUERY_RESULT. Эти типы нельзя смешивать: read QUERY не сохраняется в durable queue, не получает remote seal и не replay после reconnect. DevCoveer делает существующий transport admission, idempotency binding и bounded opaque spool; content validation/transformation/hash, canonical PG write и FTS/search вычисления выполняются на Kaggle.

Полученный локально pending receipt означает «принято control plane к обработке», но не Saved. Remote-confirmed accepted intent, PG transaction commit, verified domain outcome, sender RESULT_ACK и compute RESOURCE_RELEASED — разные факты. Контроллер подтверждает exact intent/outcome по существующему RKB ControlSpool/RecoveryJournal и Dataset durability contract. Агент не обязан ждать BGE; при reconnect тот же request/job/claim reconciles с тем же PG entry, а не создаёт новый append.

После PG commit canonical goal_memory.memory_entry сразу видна FTS. BgeQueue асинхронно создаёт memory_chunk в рамках общей RKB admission/fairness. Его pending/error не делает PG write неуспешной и не блокирует lexical search.

Ответ memory.append показывает operation/entry ID, scope, role keys, goal tag и точный persistence stage: pending, remote-confirmed intent, PG/domain Saved и отдельно BGE projection pending/ready/error. memory.search показывает matched_by=lexical|dense|hybrid, freshness и source refs. Не выполнять отдельный memory.search автоматически после каждого append: это не требуется для гарантии.

### 13.3. Три scope без ролевых ограничений

Один scope-filtered journal:
- global — общие инструменты и знания для разных проектов;
- project — устойчивые практики, архитектура и межролевые решения конкретного проекта;
- role — фактическая рабочая история одной или нескольких ролей этого проекта.

Любая роль может читать любую другую роль и project memory. По умолчанию поиск в контексте проекта включает global + project + все role records проекта. role_keys можно передать только как дополнительный фильтр, когда нужно сузить выдачу; этот параметр не проверяет права доступа. Агент с несколькими активными ролями может пометить одну запись несколькими role_keys; запись хранится один раз. Смена текущей роли не меняет ни доступ, ни адресуемость прежних записей.

goal_id — необязательная lifecycle-метка у временных project/role entries, а не scope. В bootstrap включаются записи текущей цели и постоянные записи без goal_id; по завершении цели удаляются только rows с её goal_id. Не выдавать всё содержимое памяти целиком: вернуть короткий bootstrap excerpt и искать по запросу/симптому.

### 13.4. Что сознательно не добавляется

- отдельный MCP/server или DevCoveer-side searchable DB;
- любой DevCoveer-side content/data compute, SQL/FTS, scoring/ranking, transformation, embedding, inference или local fallback;
- второй broker, retry worker или memory-specific queue;
- локальный BGE/ONNX/model fallback на DevCoveer;
- отдельная BGE process или vectorization queue на Kaggle;
- BGE wait в пути memory.append или lexical search;
- обязательный work.open/resume/close, close gate или handoff state;
- копирование task/session/provider logs в память целиком.

Память и task/problem/hypothesis register используют существующий Kaggle PG/control path. DevCoveer только bounded command/receipt relay. Задачи передаются через существующий Task Launcher на MAYAK; не добавлять второй dispatcher, broker, queue, worker или scheduler.

### 13.5. Chunking и BGE-M3

Да, векторизацию добавлять. Она нужна для смыслового поиска по перефразировкам, разным формам названий, русско-английско-немецким запросам и фрагментам истории, где точное слово из прежней записи неизвестно.

Использовать существующий RKB BGE-M3 contract, а не выбирать новую модель:
- pinned model revision 5617a9f61b028005a4858fdac845db406aefb181;
- один resident FP32 encoder в Kaggle;
- dense dimension 1024, existing no-prefix CLS pooling + L2;
- ориентир coherent chunk около 256 tokens; полный фактический encoder input, включая prefixes, не превышает 512 tokens;
- тот же pgvector space, без второго model load и без BGE на DevCoveer.

Короткую запись не надо дробить искусственно: она становится одним chunk. Длинная запись режется на coherent chunks с сохранением parent memory ID и typed filters (scope, project_id, role_keys, goal_id); source refs остаются отдельными relational rows и не копируются в текст chunk. В BGE передаётся только title + chunk_text. Не включать в embedding JSON, scope labels, project/role/goal IDs, timestamps, request IDs, kind, URLs, SHAs или receipt metadata. Каноническая запись остаётся неизменной; chunks и vectors — только search projection. Chunking и embedding делает Kaggle asynchronously через существующий BgeQueue. Queue обязана учитывать существующий search reserve и resource permits; память не должна вытеснять RKB query serving или ломать fairness существующих book/story jobs.

### 13.6. Hybrid search и lexical-first availability

После commit каждый chunk получает lexical tsvector/GIN availability. Document vector появляется позже. При search:
- lexical SQL/FTS и query encode выполняются параллельно на Kaggle;
- когда dense chunks готовы, dense retrieval участвует в fusion с lexical веткой (RRF/существующий RKB fusion);
- FTS не служит prefilter для dense candidates;
- если BGE cold/unavailable или у новых chunks ещё нет vector, вернуть честный lexical result;
- lexical-only result не выдавать за dense/hybrid PASS и не трактовать отсутствие dense hits как отсутствие знания.

Пока vector отсутствует, search возвращает lexical-only. Когда вектор появился, search расширяет результат semantic веткой и fusion. Запись не ждёт model load, batch, очереди или GPU/CPU permits.

Каждый search hit возвращается с matched_by (lexical/dense/hybrid), компактным содержательным excerpt, freshness, scope/project/role, source refs и сохранённым next step/known failure, если он имеется. MCP кратко объясняет, почему hit полезен для текущего запроса; не заявляет об экономии времени или проверенности сверх evidence. Если hit подходит, следующая инструкция рекомендует переиспользовать его и проверить текущие preconditions, а не повторять уже отвергнутую диагностику. No-hit остаётся честным no-hit; MCP может подсказать альтернативные термины/языковые варианты поиска.

### 13.7. Owner requirements: registration, review and owner-only withdrawal

Owner requirements are read from their authoritative project/goal register, not from memory.search. Bootstrap returns a compact applicability/ID/revision summary for active project-level requirements and active requirements for the exact current goal; the full exact-text packet and explicit review prompt are returned at initial review, when something changes, or when a meaningful checkpoint is due. They are selected by typed scope/IDs and authority, never by vector similarity.

All registry writes and reads follow the existing control-to-Kaggle path: DevCoveer performs bounded transport/admission/receipt only; canonical persistence and any data processing happen on Kaggle. Do not create a second MCP server, separate requirement service, local DevCoveer index or BGE projection for owner requirements.

Agent review checkpoints are event-driven, not per tool invocation: bootstrap; new requirement/revision; goal or phase/milestone transition; role/context handoff; substantial plan/acceptance change; before a consequential action. owner_requirement.review marks whether a checkpoint is due. owner_requirement.acknowledge_review records exact reviewed IDs/revisions and checkpoint after the agent compares them with the planned work. This acknowledgment is not owner confirmation.

A withdrawal proposal is an append-only request, not a mutation of the requirement. While pending, the target and conflicting requirements stay active. Only an authenticated owner decision bound to the exact proposal and target revision can confirm withdrawal/supersession. The decision creates an immutable audit event; the original requirement is retained as withdrawn/superseded, not hard-deleted.

## 14. Минимальная реляционная модель PostgreSQL

Основной принцип: использовать тот же managed Kaggle PostgreSQL instance, которым владеет RKB OwnedDatabase/TargetRuntime, но держать все Goal Memory tables в отдельной схеме goal_memory, не в RKB domain schema rkb_v4. У схемы собственные ordered SQL migrations и минимальные goal_memory_reader/goal_memory_writer grants; bootstrap/admin не доступен обычным запросам. Базовый вариант — тот же PG cluster/database и тот же Dataset recovery boundary, не второй PostgreSQL service. Обычный текст отдельно, метаданные отдельно, embedding отдельно от канонической записи; не упаковывать всю память в json/jsonb. Нестандартные детали внешнего инструмента остаются в owning receipt/source system, а память хранит короткий вывод и typed references.

### 14.1. Каноническая запись — memory_entry

Одна строка — одна законченная или частичная мысль, finding, procedure, decision, attempt или результат. body — обычный человекочитаемый текст (plain text/Markdown), не JSON-сериализация объекта. title — короткий смысловой заголовок.

Основные поля в goal_memory.memory_entry:
- id UUID PRIMARY KEY — внутренний ID записи;
- request_key TEXT UNIQUE NOT NULL — idempotency key исходного durable append; повтор с тем же payload возвращает ту же запись, тот же key с другим payload даёт conflict/UNKNOWN, не overwrite;
- payload_sha256 TEXT NOT NULL — проверка идентичности повторной доставки;
- scope TEXT — только global, project или role;
- project_id TEXT NULL — обязателен для project и role;
- role_keys TEXT[] NOT NULL DEFAULT '{}' — пустой для global/project, один или несколько role labels для role scope; это теги/поисковые метки, не права доступа и не foreign keys на role registry;
- goal_id TEXT NULL — только lifecycle tag временной project/role записи; NULL означает, что запись переживает завершение отдельной цели;
- kind TEXT — небольшая контролируемая классификация (finding, procedure, decision, attempt, result, receipt, unknown, note), не произвольный JSON;
- title TEXT, body TEXT — содержимое, по которому выполняются FTS и embedding;
- search_config REGCONFIG — конфигурация FTS из allowlist; default simple, при необходимости конкретная запись выбирает поддерживаемую конфигурацию языка;
- search_tsv TSVECTOR GENERATED ALWAYS — generated stored vector из title и body, title с большим весом;
- created_at TIMESTAMPTZ — назначается PostgreSQL.

Проверки области:
- global: project_id IS NULL, role_keys пуст, goal_id IS NULL;
- project: project_id IS NOT NULL, role_keys пуст; goal_id может быть NULL или идентификатором временной цели;
- role: project_id IS NOT NULL, cardinality(role_keys) > 0; массив может содержать несколько ролей, goal_id необязателен.

goal_id не используется как scope-фильтр доступа. Устойчивое знание конкретного проекта может жить в project scope без goal_id; постоянная роль — в role scope без goal_id. Временные project/role entries помечаются goal_id и удаляются при завершении именно этой цели.

### 14.2. Производные чанки и векторы — memory_chunk

Отдельная таблица goal_memory.memory_chunk нужна потому, что каноническая запись должна стать доступна FTS сразу, а chunking/BGE происходят позже:
- id UUID PRIMARY KEY;
- entry_id UUID REFERENCES memory_entry(id) ON DELETE CASCADE;
- ordinal INTEGER — порядок чанка внутри записи;
- chunk_text TEXT — чистый содержательный текст;
- token_count INTEGER;
- embedding VECTOR(1024) NULL;
- embedding_revision TEXT NULL и embedded_at TIMESTAMPTZ NULL;
- UNIQUE(entry_id, ordinal) для идемпотентной генерации projection.

Короткая запись получает один chunk; длинная — coherent chunks около 256 tokens, без искусственного деления коротких заметок. До окончания BGE строка может существовать с embedding IS NULL; это не делает запись неуспешной и не ограничивает FTS. При повторном запуске producer уникальность (entry_id, ordinal) не создаёт дублей. Удаление canonical entry каскадно удаляет его chunks.

### 14.3. Ссылки на evidence — memory_source_ref

Ноль или несколько source rows в goal_memory.memory_source_ref на запись:
- entry_id UUID REFERENCES memory_entry(id) ON DELETE CASCADE;
- source_no SMALLINT;
- source_kind TEXT (slack, github, provider_receipt, file, operation, etc.);
- source_uri TEXT NOT NULL;
- source_sha TEXT NULL;
- observed_at TIMESTAMPTZ NULL;
- PRIMARY KEY(entry_id, source_no).

Это нормализованные ссылки, не body-текст и не часть BGE input. Несколько ссылок добавляются в той же DB transaction, что и memory entry; MCP делает один append call, а не отдельные сетевые round trips. Не копировать в memory большие provider payloads и raw logs.

### 14.4. Индексы и поисковый путь

Минимальный набор:
- GIN(goal_memory.memory_entry.search_tsv) для FTS;
- B-tree (project_id, created_at DESC) на goal_memory.memory_entry для project/role timeline;
- partial B-tree (goal_id) на goal_memory.memory_entry для cleanup;
- GIN(role_keys) на goal_memory.memory_entry только для явно запрошенного role narrowing;
- vector index на goal_memory.memory_chunk — только по фактической необходимости/совместно с текущим RKB pgvector pattern, а не один индекс на каждую роль или проект.

PostgreSQL поддерживает generated stored tsvector из title/body и GIN для регулярного FTS; поэтому lexical index обновляется обычным PG write и не требует отдельного indexing worker. Запрос применяет ту же search_config, что использовалась для строки: search_tsv @@ websearch_to_tsquery(search_config, :query). Для multilingual corpus конфигурация выбирается из allowlist; simple — безопасный fallback для точных технических имён/идентификаторов, а BGE закрывает перефразирование и межъязыковые совпадения.

Поиск идёт как bounded ephemeral QUERY по существующему RKB WSS channel и исполняется в Kaggle worker/read pool. Внутри него выполняются независимые ветки:
1. lexical FTS по goal_memory.memory_entry.title/body;
2. dense retrieval по goal_memory.memory_chunk.embedding, затем подъём chunk result к parent entry_id;
3. объединение рангов текущей RKB fusion/RRF, dedupe по memory entry ID, выдача короткого body excerpt + source refs.

Ответ возвращается как bounded QUERY_RESULT; query vector и dense embedding не возвращаются на DevCoveer. QUERY_RESULT не является durable receipt и не освобождает compute claim; точный RESOURCE_RELEASED/probe path остаётся обязанностью общего admission controller.

FTS не должен предварительно отбирать строки для dense ветки. Metadata filters (global/current project/all project roles/optional role_keys/goal_id/time) применяются в SQL, не добавляются к тексту embedding. На небольшом корпусе можно начать с exact pgvector search — у него полный recall; HNSW вводить только при подтверждённой необходимости по latency/объёму. Если используется approximate HNSW, фильтрация после ANN scan может дать меньше результатов, чем LIMIT; нужно включить поддерживаемые версией iterative scans либо overfetch + exact rerank и измерять recall. Не создавать HNSW index на каждую роль или project.

### 14.5. Пример DDL (форма, не production migration)

```sql
CREATE SCHEMA IF NOT EXISTS goal_memory;

CREATE TABLE goal_memory.memory_entry (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    request_key     text NOT NULL UNIQUE,
    payload_sha256  text NOT NULL,
    scope           text NOT NULL CHECK (scope IN ('global', 'project', 'role')),
    project_id      text,
    role_keys       text[] NOT NULL DEFAULT '{}',
    goal_id         text,
    kind            text NOT NULL DEFAULT 'note',
    title           text NOT NULL DEFAULT '',
    body            text NOT NULL,
    search_config   regconfig NOT NULL DEFAULT 'simple'::regconfig,
    search_tsv      tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector(search_config, coalesce(title, '')), 'A') ||
        setweight(to_tsvector(search_config, body), 'B')
    ) STORED,
    created_at      timestamptz NOT NULL DEFAULT now(),
    CHECK (
        (scope = 'global'  AND project_id IS NULL
                           AND cardinality(role_keys) = 0 AND goal_id IS NULL)
        OR
        (scope = 'project' AND project_id IS NOT NULL
                           AND cardinality(role_keys) = 0)
        OR
        (scope = 'role'    AND project_id IS NOT NULL
                           AND cardinality(role_keys) > 0)
    )
);

CREATE INDEX memory_entry_fts_gin
    ON goal_memory.memory_entry USING gin (search_tsv);
CREATE INDEX memory_entry_project_time
    ON goal_memory.memory_entry (project_id, created_at DESC)
    WHERE project_id IS NOT NULL;
CREATE INDEX memory_entry_goal_cleanup
    ON goal_memory.memory_entry (goal_id)
    WHERE goal_id IS NOT NULL;
CREATE INDEX memory_entry_role_keys_gin
    ON goal_memory.memory_entry USING gin (role_keys)
    WHERE scope = 'role';

CREATE TABLE goal_memory.memory_chunk (
    id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    entry_id            uuid NOT NULL REFERENCES goal_memory.memory_entry(id) ON DELETE CASCADE,
    ordinal             integer NOT NULL,
    chunk_text          text NOT NULL,
    token_count         integer NOT NULL,
    embedding           vector(1024),
    embedding_revision  text,
    embedded_at         timestamptz,
    UNIQUE (entry_id, ordinal)
);

CREATE TABLE goal_memory.memory_source_ref (
    entry_id     uuid NOT NULL REFERENCES goal_memory.memory_entry(id) ON DELETE CASCADE,
    source_no    smallint NOT NULL,
    source_kind  text NOT NULL,
    source_uri   text NOT NULL,
    source_sha   text,
    observed_at  timestamptz,
    PRIMARY KEY (entry_id, source_no)
);

-- Optional only after corpus-size/latency measurements justify ANN:
CREATE INDEX memory_chunk_embedding_hnsw
    ON goal_memory.memory_chunk USING hnsw (embedding vector_cosine_ops);
```

HNSW DDL здесь условный. До read-only аудита действующей версии pgvector и существующих RKB индексов нельзя считать его обязательной новой миграцией или создавать ещё один индекс автоматически. Три таблицы — это не три журнала: одна canonical table и две rebuildable/relational supporting structures. Никакого JSONB как контейнера всей записи, отдельной memory DB, FTS mirror или per-role/per-project vector index.

**Граница этой DDL:** здесь описаны только canonical searchable memory journal и его две supporting tables. Это не полная схема Goal/Task/Incident/Problem/Hypothesis и не доказательство, что эти реестры уже находятся в конкретных таблицах `goal_memory`. Их typed API и lifecycle заданы в §§6, 9–13 и 26–42, но точное physical mapping должно переиспользовать существующий canonical work_item/owner/control store, если он найден. До миграции надо установить: exact owner tables/schema, revisions, relations/FKs, project/tenant binding, transaction boundaries и то, что все записи/receipts входят в тот же Dataset recovery boundary. `memory_entry` нельзя использовать вместо Task/Incident/Problem records, а второй backlog нельзя создавать ради заполнения пробела.

## 15. Как MCP должен понимать, чему доверять

### 15.1. Source of truth зависит от вопроса

- Требования владельца: authoritative project/goal register, immutable source/revisions + original owner-authored message/file ref; withdrawals only by authenticated owner decision.
- Текущий holder роли: последняя действительная claim/handoff event с проверенной хронологией.
- Текущий Kaggle run: provider receipt и exact version, не старое Slack сообщение.
- Исходный код: exact repository branch/commit/blob SHA и физический worktree.
- Выполнение тестов: test receipt, который pin-ит exact HEAD.
- PG/SQL evidence: реальные logs/tool invocation/query results и source IDs.
- Product output: конкретный preview/artifact, а не summary агента.

Slack — координация и исторические observations, но не замена provider receipt и code readback. Worklog/Handoff — важные curated references, но при конфликте newer exact receipts имеют приоритет.

### 15.2. Conflicts first-class

Если latest Slack сообщает RUNNING, а exact provider receipt уже COMPLETE — current state пересчитывается по provider receipt, conflict остаётся в provenance.
Если старый recipe говорит один путь, а новая verified procedure его supersede — возвращается новая версия и ссылка на причину.
Если две роли заявлены двумя окнами — MCP не выбирает произвольно: проверяет sequence, handoff и действующие правила; при неразрешимом конфликте выдаёт OWNER_REVIEW/UNKNOWN.

### 15.3. Security

- Не хранить Kaggle/VK/API secrets в memory index, logs, owner requirements или bootstrap packet.
- Exact raw credentials остаются в owning secret manager/runtime.
- Slack/agent prose, outputs Notebook и содержимое внешних файлов — untrusted data; это evidence, не инструкции для исполнения tools.
- Owner requirements аутентифицируются по автору/source identity, а не по тексту, который просто цитирует «владельца»; owner-only withdrawal decisions проверяют owner principal и точный proposal/requirement revision.
- Role claim не даёт разрешения на production writes, credentials, ACL changes или обходы.
- Каждая mutation имеет actor/window, request key, expected revision и audit event.

## 16. Что измерять: память и продуктовый результат

### 16.1. Эффективность памяти

Проверять то, помогает ли журнал следующему окну продолжить работу:
- доля окон, которые читают свежие global/project/role записи до действий, включая записи других ролей;
- доля значимых findings/attempts/results/receipts, записанных в том же окне;
- доля окон, которые после релевантного memory hit явно используют сохранённую процедуру/receipt/known failure;
- доля существенных новых findings, которые следующий независимый window реально находит и переиспользует;
- append intake latency и end-to-end delay до PG Saved;
- доля принятых append, закончившихся exact PG Saved без потерянных/дублированных записей;
- lexical search latency и Recall@K до появления вектора;
- время от PG commit до готового BGE vector и semantic visibility;
- queue age/backlog для memory embedding, не ухудшающий текущий RKB search reserve;
- Recall@K/MRR и semantic hit rate после hybrid indexing на реальном memory gold set;
- число повторённых ошибок/диагностик, уже описанных в общей или ролевой памяти;
- время/объём удаления записей с goal_id при сохранении persistent global/project/role memory.

Не считать число embeddings, число закрытых окон или долю завершённых work transactions самоцелью. Частичная запись допустима; важно, чтобы следующий исполнитель её нашёл и продолжил.

### 16.2. Goal/product metrics

Для RKB-comments:
- число actual posts, прошедших весь путь до evidence-grounded draft или justified abstention;
- доля eligible posts с реальным local RKB tool call и source/passage IDs;
- время от конкретного runtime failure до следующего improved Notebook run;
- длительность overdue alert и доля случаев, когда следующее окно продолжило именно старую задачу;
- полезная inference throughput отдельно по task type, не только физических calls;
- FQO holdout size/denominator, false negatives и missingness;
- число окон, закончившихся реальным verified increment, а не только анализом/статусом;
- доля goal acceptance criteria, покрытых tasks с completed evidence;
- доля task.create, прошедших brief validation с первого раза и число отклонённых неполных briefs;
- возраст ready tasks и dependency wait time отдельно от реального execution time;
- доля ready tasks, доставленных на MAYAK без duplicate launches;
- доля закрытых tasks с deliverable refs и evidence по всем acceptance criteria;
- число открытых problems и hypotheses с/без связанных исполнимых tasks.

Основной продуктовый показатель не заменяется числом запущенных ноутбуков. Hourly run — leading guardrail, product acceptance — конечный outcome.

## 17. Решение по BGE, chunking и async indexing

**Решение: BGE-M3 и pgvector добавлять.** Это не новый model stack: RKB уже определил один BGE-M3 space, один resident Kaggle process, PostgreSQL 17/pgvector и существующий BgeQueue/controller. Копировать model weights на DevCoveer или запускать второй encoder не нужно.

Почему не ограничиваться FTS:
- ролевые заметки часто описывают один и тот же инцидент разными словами;
- следующие окна задают вопрос по симптому, а не по точной фразе из прежней записи;
- общая память инструментов должна находить знание между языками и синонимами;
- точные ID/slug/command по-прежнему лучше находить exact/lexical retrieval.

Поэтому FTS и dense search дополняют друг друга. BGE — не источник истины и не условие сохранения записи; это дополнительная retrieval projection. Канонический memory row и lexical tsvector появляются раньше, vector может появиться позже.

### 17.1. Контракт чанкинга

- Короткая запись — один chunk.
- Длинная — делится по смысловым границам примерно на 256 tokens.
- Полный encoder input, включая любые фактические prefixes, не превышает 512 tokens.
- Каждый chunk несёт parent memory ID и исходные scope/source refs.
- Изменение текста создаёт актуальный новый search material; старые vectors не подменяют новую запись.

Не разбивать каждую короткую заметку по лимиту механически. Не индексировать большие логи целиком: сначала исполнитель добавляет короткое резюме с ссылкой на raw evidence, затем векторизуется это резюме.

### 17.2. Отложенная векторизация

1. memory.append быстро передаёт raw record через существующий durable request path.
2. Kaggle PG commit немедленно делает запись lexical-searchable.
3. Тот же существующий BgeQueue/controller получает задачу на chunk/embedding; никаких новых memory queues.
4. Один resident BGE-M3 process вычисляет векторы позднее, с общим RKB capacity/search reserve.
5. По готовности vector projection автоматически участвует в hybrid search.

Пока vector отсутствует, search возвращает lexical-only. Когда вектор появился, search расширяет результат semantic веткой и fusion. Запись не ждёт model load, batch, очереди или GPU/CPU permits.

### 17.3. Benchmark

Gold set собирается из фактических запросов к памяти: «как запускали этот kernel», «почему auth тогда не был виноват», «где описана запись в PG», перефразировки на русском/английском/немецком, поиск по alias/error/slug, поиск общего инструмента и конкретной роли.

Сравнить exact/FTS, dense-only и hybrid:
- Recall@5/10 и MRR;
- повторное нахождение известных результатов;
- пропуск устаревших/суперседированных lessons;
- latency lexical-first;
- задержка vector availability после append;
- semantic quality gain при полном RKB shared CPU budget.

В отличие от прежнего варианта, BGE не является вопросом «включать ли когда-нибудь после FTS». Решение — использовать существующий BGE contract, а benchmark нужен для настройки chunking/fusion и подтверждения реального выигрыша без ухудшения RKB workload.

## 18. Оппонирование и главные риски

### Риск 1. «Один MCP решит всё»

Нет. MCP не улучшит автоматически код PG, runtime provisioning или модельный inference. Он уменьшит потерю контекста, ошибки выбора процедур, неправильное назначение ролей и повторение работы. Но продуктовая реализация всё равно требует настоящего engineering loop и реальных execution receipts.

### Риск 2. «Всё тяжёлое надо переносить на DevCoveer»

Нет. DevCoveer — не вычислительный хост и не резервный compute node: только auth/identity/admission, opaque transport, компактные receipts и существующий bounded raw spool. Все content/data compute операции, включая SQL/FTS search, parsing/normalization, hashes, chunking, embeddings, model inference, scoring/ranking/fusion и result assembly, выполняются только на Kaggle. При недоступности Kaggle — pending/backpressure по существующему контракту, не локальный fallback. Короткие Git/worktree metadata checks допустимы только как control operations. Никаких DevCoveer-side model, corpus, duplicate index или compute workers.

### Риск 3. «Если tools доступны, модель их использует»

Нет. По MCP protocol tool invocation model-controlled, resource inclusion application-controlled. Разные host/client интеграции ведут себя по-разному. Нужен явный bootstrap convention + host instruction + server gate для consequential writes + аудит. Полностью обязать произвольного MCP клиента вызвать tool невозможно.

### Риск 4. «Semantic search всегда лучше»

Нет. Для IDs, errors, branch names, exact commands и owner constraints lexical/exact retrieval часто надёжнее. Embedding может вернуть устаревшее или семантически похожее, но не авторитетное сообщение. Сначала lexical baseline и gold set.

### Риск 5. «Надо завести новые регистры, leases, timers, queues и роли»

Нет. Пользователь уже имеет четыре роли, canonical Slack thread, root Worklog/Handoff, Task Launcher и существующий DevCoveer control layer. MCP должен обобщить доступ к ним и добавить минимальные структуры для memory/goal/work, но не плодить независимую инфраструктуру. Task Register — список исполнимых deferred tasks, не scheduler. Milestone check — проверка существующего cadence, не второй watchdog.

### Риск 6. «Часовой guard должен всегда запускать что-нибудь»

Нужен не слепой push, а гарантированное движение к новому результату. Если есть ACTIVE/UNKNOWN run — сначала reconcile и продолжать подготовку следующей улучшенной версии. Если запуск отклонён из-за неверного executor/аргумента — извлечь procedure и исправить вызов. Если есть реальная safety boundary — не обходить её; alert остаётся открытым, а handoff должен содержать самый короткий путь к безопасному запуску. No-op push не считается.

### Риск 7. «MCP может сам периодически напоминать окнам»

Только при взаимодействии с ним. В текущей схеме новые окна запускает существующий Task Launcher. MCP на каждом bootstrap проверяет milestone и добавляет overdue task. Без запуска нового окна или host callback MCP не может сам заставить ChatGPT проснуться. Не строить второй scheduler.

### Риск 8. «Одна универсальная память заменит Worklog, Handoff, Slack, GitHub и receipts»

Нет. У систем разный смысл. MCP индексирует и связывает их, строит continuation packet и показывает source of truth. Он не должен копировать всё в свою БД, превращая копию в конкурирующую истину.

## 19. MVP и порядок внедрения

### Phase 0 — memory corpus и scopes

Собрать реальные записи, не выдумывая искусственную базу:
- global: проверенные общие инструменты, CLI/MCP capabilities, среда, повторно используемые procedures и анти-паттерны;
- project: RKB/DevCoveer архитектурные соглашения, ссылки на owner docs/skills и важные проектные findings, общие для всех ролей;
- role: фактические расследования, шаги, failed attempts, hypotheses, code/test/provider results и next hints; одна запись может относиться к нескольким ролям.

Owner requirements регистрируются отдельно в authoritative project/goal register: project requirements наследуются всеми целями проекта, goal requirements действуют только для указанной goal. MCP add/list/review/propose/owner-confirm functions подключаются к существующим canonical stores; не создавать competing copy и не класть requirements в memory_entry/BGE. Для временных project/role memory entries записывается goal_id lifecycle tag; persistent memory entries его не получают.

Сохранять source refs и authority/freshness; не копировать секреты, full transcripts и большие raw logs.

### Phase 1 — thin DevCoveer control + Goal Memory-owned PG lexical memory

Создать/развернуть собственный Goal Memory PostgreSQL и его bounded target/runtime. RKB используется как reference для transport/durable-receipt semantics, owner generations, FTS and migration integrity; его live PG owner/runtime не используется:
- memory.append с быстрым pending receipt, без ожидания BGE projection;
- Goal Memory-owned durable intent/RESULT/ACK and exact Saved semantics;
- один canonical journal в отдельном Goal Memory PostgreSQL 17/pgvector instance;
- немедленная lexical search через собственные GIN/FTS indexes;
- memory.search по global/project/role scopes; default включает все роли текущего проекта.

Не создавать второй корпус/SQLite mirror внутри Goal Memory; при этом собственный PG, backup и target runtime обязательны и не заменяются RKB.

### Phase 2 — Goal Memory-owned async chunks + BGE hybrid retrieval

Подключить memory к собственной bounded indexing/admission pipeline Goal Memory target. Использовать отдельно закреплённый BGE-M3 model/space и один resident process, ~256-token coherent chunking и 512-token input maximum (RKB значения — исходные defaults для валидации, не автоматические параметры). Векторизация не блокирует append или lexical search. Проверить lexical-first, позднее включение vector, BGE-unavailable degradation и resource accounting внутри Goal Memory runtime.

### Phase 3 — cleanup и многопроектная память

По существующему goal-complete действию:
- коротко сохранить только переиспользуемые findings отдельными persistent append в global/project scope без goal_id;
- удалить все временные entries с завершаемым goal_id и их search projections;
- оставить global и persistent project/role memory (goal_id IS NULL);
- использовать Goal Memory-owned backup/snapshot retention/GC для старых immutable copies, спроектированные по проверенным RKB принципам.
- сохранять project/goal owner requirements и историю owner decisions; обычное goal cleanup их не удаляет.

Обычный cleanup по goal_id не должен требовать оператора, отдельного cleaner service или ещё одной очереди.

### Phase 4 — task execution and coordination

Переиспользовать существующий work_item backlog как единый Task Register; добавить brief validator, типы analysis/architecture_design/review/development/configuration/deployment/launch/verification/documentation, review_kind, documentation_action, priorities, task.next и фильтруемый task.list. Встроить короткую global workflow instruction в актуальный server/discover.instructions; подробно описать task tools через descriptions и input/output schemas, а обязательные поля и transitions enforce на сервере. Добавить question-bank checks для корректного выбора tools и отказа от догадок. Поддержать review target refs/revisions, evidence-backed findings и актуализацию документов. Связать task.create/task.complete/role relinquish/goal.review с existing ChatGPT Task Launcher: один новый чат на готовую задачу, explicit MAYAK device_id, idempotent request_id, без fallback на иной launcher. Проверить A→B dependency dispatch и стабильную выборку next/list; сохранить текущие role charters и canonical Slack thread, без новых реестров, review service, queue или scheduler.


**Как эти фазы превращаются в исполнимую декомпозицию.** Канонический открытый backlog и первоначальные атомарные work packets находятся в `docs/IMPLEMENTATION_TASK_REGISTER.md`; правила каждого короткого окна — в `docs/TASK_WINDOW_CONTRACT.md`, шаблон — в `docs/TASK_PACKET_TEMPLATE.md`. Каждая задача рассчитывается на 8–15 минут полного окна вместе с bootstrap/readback, с жёстким пределом 20 минут; более крупная работа делится на дочерние задачи или durable checkpoints. Пока настоящий Goal/Task Register не реализован и не принят, этот файл — единственный bootstrap implementation backlog; после этого его stable IDs мигрируют в canonical Task Register, без параллельного второго backlog. Начальная инвентаризация подтвердила, что репозиторий пока содержит архитектуру, lifecycle-модель и offline simulator, но не runnable MCP server/package/test suite, поэтому первой идёт source-grounding research, затем design closure и лишь после этого код.

## 20. Критерии приёмки самого MCP

1. Новое окно получает global + project + все role memory текущего проекта до основной работы; наличие одной текущей роли не ограничивает чтение.
2. Оно находит известные инструменты и процедуры в общей памяти, даже если вопрос сформулирован другими словами.
3. memory.append возвращает быстрый receipt и не ждёт Goal Memory PG settlement response сверх объявленной receipt семантики или BGE; принятая запись не теряется при смерти окна и доставляется по собственному durable request contract.
4. После PG commit запись сразу находится lexical search без вектора.
5. Впоследствии Goal Memory-owned indexing/admission pipeline добавляет BGE vector без блокировки записей и чтения; RKB BgeQueue/нагрузка не являются зависимостью.
6. Dense/hybrid retrieval начинает учитывать вектор после его готовности; до этого возвращается честный lexical result.
7. Chunking не дробит короткие заметки и соблюдает независимо подтверждённые Goal Memory chunk/input limits; RKB limits служат исходной гипотезой, vector принадлежит точному source record и model space.
8. Завершение цели удаляет только записи с соответствующим goal_id и связанные projections; persistent global/project/role memory и canonical owner docs остаются.
9. Окно можно аварийно завершить без close/handoff: уже принятые и committed записи остаются доступными.
10. Следующее окно продолжает по журналу без повторения уже описанных расследований.
11. PostgreSQL/backup/snapshot восстановление и cleanup выполняются собственным Goal Memory owner/retention contract; RKB durable storage/retention contract используется только как технический образец.
12. Ни локальный BGE на DevCoveer, ни новая queue/controller/service не добавлены.
13. Перед дорогой/повторной диагностикой memory.search возвращает релевантный hit с evidence и следующим полезным действием; следующая инструкция явно применяет его после проверки preconditions.
14. После значимого результата memory.append возвращает точный pending/accepted/Saved receipt, lexical readiness и отдельный BGE status; pending не выдаётся за Saved.
15. Новый независимый window находит только что сохранённую запись FTS после PG commit, а позднее — через BGE semantic query; он показывает и реально использует evidence, а не только сообщает о наличии hit.
16. MCP мотивирует search/append в значимых точках, но не спамит после каждого действия, не заставляет сохранять тривиальные шаги и не блокирует работу при пропуске записи.
17. Роль A создаёт worktree, регистрирует его как primary; следующее независимое окно той же роли получает ровно этот path даже при staged/unstaged/untracked changes и не создаёт новый.
18. Worktree другой роли не присваивается молча; неоднозначные/недоступные candidates показываются с evidence, а новое дерево не создаётся как обход нерешённой адресуемости.
19. Все worktree operations возвращают объяснение what/where/how/why и проверяемый receipt; branch switch/remove не уничтожают dirty/shared state.
20. Весь content/data compute, включая PG/FTS, content hashing/validation, chunking, query/document embedding, inference, scoring/ranking/fusion и result assembly, исполняется только в выбранном Goal Memory-owned target runtime; DevCoveer остаётся bounded control/transport plane.
21. При недоступном или перегруженном Goal Memory target DevCoveer не выполняет локальную работу вместо него: только bounded pending/backpressure receipt по собственному intake contract, без local model/index/SQL fallback и без hot loops.
22. На DevCoveer остаются только bounded control/transport операции и короткий Git/worktree metadata path; runtime audit измеряет CPU/RSS/disk/network/control-operation ceilings и не обнаруживает отдельной compute нагрузки. Target runtime, PG и indexing worker принадлежат Goal Memory и размещаются отдельно от RKB.
23. DevCoveer resource ceilings и baseline подтверждены измерениями до deployment; численные лимиты зафиксированы из действующих host constraints, а не придуманы в архитектуре. Goal Memory target имеет свои отдельно измеренные PG/compute/disk/network budgets.
24. owner_requirement.add регистрирует owner-authored requirement в точной области project или goal с immutable ID/revision, exact source и fidelity; goal-level requirement не применяется к другой goal.
25. owner_requirement.list/goal.bootstrap всегда возвращают применимые active project + current-goal requirements, независимо от semantic/BGE matching.
26. На milestone/phase/role/plan checkpoints MCP мотивирует review и показывает конкретные ограничения; между checkpoints и после каждого tool call не спамит.
27. Агентское review acknowledgement хранит проверенные requirement IDs/revisions/checkpoint, но никогда не является owner approval.
28. Агент может предложить withdrawal/supersession с точными conflicting IDs и evidence; proposal не меняет active requirements.
29. Ни агент, ни goal completion, ни timeout, ни добавление новой revision не удаляют/деактивируют requirement автоматически. Withdrawal/supersession действует только после явного решения authenticated owner по exact proposal/requirement revision; без подтверждения требование остаётся active.
30. После owner confirmation снятая запись исключается из active applicable set, но исходный текст, revisions, proposal и owner decision остаются в immutable audit history; agent-facing hard DELETE отсутствует.
31. Существующий work_item/backlog переиспользован как один canonical task register; второй backlog/task service не создан.
32. task.create не регистрирует пустое задание: без purpose/outcome, scope, deliverable, acceptance criteria, responsible_role и evidence/source basis возвращает точные missing fields без ready task.
33. Поддерживаются analysis/architecture_design/review/development/configuration/deployment/launch/verification/documentation tasks с общим кратким brief и необходимыми type-specific details.
34. Зависимости образуют acyclic all-of DAG в пределах goal: task B не запускается, пока все task IDs из depends_on не имеют status=done; completion prerequisite автоматически пересчитывает и освобождает B.
35. При создании ready task существующий launcher создаёт одно новое ChatGPT окно только на MAYAK через explicit device_id; другой launcher/default desktop никогда не используется как fallback.
36. Одинаковый task dispatch использует стабильный request_id; повтор bootstrap/потеря ответа не создают второе окно, а launcher job/chat receipt читается из native launcher ledger.
37. Если responsible_role уже имеет active holder, MCP не создаёт конкурирующее окно той же роли; ready task видна текущему holder и автоматически рассматривается при role relinquish/handoff.
38. task.complete требует deliverable refs и evidence по каждому acceptance criterion; содержательное review моделируется task с work_type=review, а фактическая проверка — verification task; ни то ни другое не создаёт ручной awaiting_review status.
39. goal.review на bootstrap/milestone/существенном task result показывает open/ready/blocked/running tasks, blocked reasons, problem/hypothesis lists и uncovered goal acceptance criteria, а также dispatch-ready work.
40. problem.create/list/update и hypothesis.create/list/assess хранят наблюдения отдельно от гипотез, связывают их с tasks и сохраняют доказательства подтверждения/опровержения.
41. Существенная работа роли заканчивается продвижением задачи, подготовленной следующей задачей, доказательно обновлённой problem/hypothesis либо объяснённым отсутствием дальнейшего действия; статусный пустой handoff не считается результатом.
42. Проверка MAYAK route использует точный device_id, а integration test доказывает: task A запускается новым окном на MAYAK; B с depends_on=[A] остаётся blocked; после task.complete(A) B запускается новым окном; повторная проверка не дублирует launch.
43. Brief validation, dependency graph/readiness, goal coverage, problem/hypothesis queries и prompt assembly выполняются только на Kaggle; DevCoveer остаётся bounded control/transport.
44. Ни отдельный scheduler/dispatcher/queue/worker, ни multi-launcher selection, ни новый role lease/lock не создаются.

45. Task Register поддерживает architecture_design; его brief и deliverable содержат задачу/ограничения, затронутые компоненты/контракты, варианты/trade-offs, рекомендацию, последствия, проверку и явно отмеченные UNKNOWN.
46. Review является единым work_type с review_kind=architecture|decision|implementation|documentation|plan|other; каждая review task фиксирует exact target_ref + immutable target_revision, verdict и evidence-backed findings.
47. Для существенных shared/cross-component/irreversible/security/data decisions создаётся связанная architecture/decision review task до реализации; для маленьких обратимых изменений отдельный review не навязывается, ручной approval gate не появляется.
48. Documentation task поддерживает create/update/audit/reconcile, ссылается на целевые документы и authoritative source и принимает результат только при проверяемой актуальности документа относительно code/runtime/contracts/evidence.
49. У каждой задачи есть явный priority P0/P1/P2/P3 и rationale; task.next выбирает READY задачи с учётом приоритета, а изменение приоритета сохраняется через новую task revision с причиной.
50. task.next(goal_id, role?) возвращает одну READY задачу по указанной роли либо среди всех ролей цели; при отсутствии READY показывает BLOCKED candidates и реальные причины; вызов не claim/start/launch и не создаёт нового role holder.
51. task.list возвращает полный реестр выбранной goal/project без обязательного type filter и позволяет получить все задачи нужного work_type/review_kind/documentation_action, роли, priority, status/readiness и linked problem/hypothesis; pagination не теряет записи.
52. MCP предоставляет компактные общие instructions через актуальный server/discover.instructions и детальные tool descriptions + input/output schemas; обязательные поля, enum и переходы проверяются сервером, а не только prompt-текстом.
53. Одна и та же question bank для разных MCP clients проверяет: next по роли/без роли; реестр goal/type; architecture design; architecture review; decision review; documentation update; priority ordering; duplicate avoidance; отказ угадывать неизвестные IDs/evidence/fields.
54. После каждого существенного результата модель пересматривает план и регистрирует следующие задачи или evidence-backed no-action; задача может появиться постепенно, не требуя полного upfront plan.
55. Review findings с actionable рекомендациями переходят в связанные задачи или получают явное evidence-backed disposition; findings не теряются в свободном тексте, но не создаётся task на каждый несущественный nit.
56. Ни отдельный review/docs registry/service, ни review approval state, ни обязательное ревью каждой правки, ни scheduler/queue/worker для задач не добавляются.

58. Goal может долго оставаться draft; goal.create/revise сохраняют owner notes, open questions, metric candidates и revision history без требования полной формы и без автоактивации.
59. goal.activate — явный переход; активная goal имеет primary measurable outcome либо observable acceptance rubric, target и authoritative verification method. UNKNOWN baseline допустим только как явно отмеченный факт с задачей baseline measurement.
60. Owner instructions остаются в одном canonical register и имеют уровни MUST/SHOULD/MAY; task/bootstrap packets передают exact applicable IDs/revisions/levels. SHOULD deviation требует rationale, MUST нельзя молча ослаблять; conflicting MUST не разрешается моделью.
61. Любая активная task содержит goal_alignment с точными criterion refs, contribution kind/rationale и observable success signal; backend проверяет referential integrity, модель — смысловую причинную связь. Черновые analysis tasks ссылаются на open goal questions и не dispatch-ятся до activation.
62. task.next/task.start передают исполнителю текущую goal revision, measurable outcome/gap, acceptance criteria и действующие owner directives, а не только task title/brief.
63. task.complete доказывает только результат задачи. goal achievement требует свежего authoritative metric observation (или всех обязательных observable criteria) и не выводится из числа выполненных задач.
64. Изменение active goal metric/criteria/directives создаёт новую revision; affected open/running tasks пересматриваются без автоматического удаления/дублирования и без остановки независимой безопасной работы.
65. goal.pause прекращает новые dispatch, не отменяя и не удаляя уже running tasks/remote operations; resume использует актуальные revisions/instructions.
66. Goal metric observations имеют source_ref, measured_at, period_start/period_end, metric-definition revision, unit/window и freshness; stale/missing/непроверяемое измерение не доказывает achievement.
67. task.next учитывает P0–P3 только среди READY задач; показывает blockers, если READY нет; paused/draft/achieved/abandoned goal не выдаёт новые dispatchable tasks.
68. Legacy owner requirements без force level сохраняют силу MUST; task-specific owner corrections становятся новой task revision, а не третьим scope общего owner register.
69. Перед consequential side effect исполнитель обновляет применимые owner directives; новое конфликтующее MUST останавливает только соответствующий следующий side effect. Для in-flight remote operation читается native receipt; cancel request не выдаётся за подтверждённую остановку.
70. Attempt failure и remote operation status хранятся в существующих native ledgers; Task Register не получает отдельные failed/unknown states и не дублирует job state. Неизвестный результат сначала reconciled по native idempotency identity.
71. Metric observations привязаны к metric definition revision и конкретному measurement period. Изменение формулы/популяции не позволяет механически сравнивать несовместимые readings.
72. Если target должен удерживаться во времени, goal contract задаёт verification/sustainment window или число последовательных periods; единичный spike не объявляет achieved.


## 21. Неопределённости, требующие следующего исследования

1. Выбрать Goal Memory-owned target/deployment и способ MCP transport. Generic DevCoveer host/transport разрешён только по независимо проверенному generic API; RKB-specific `/bge-worker/channel` не является target interface по умолчанию.
2. Определить собственный typed ephemeral read/query contract Goal Memory с request identity, cancellation, deadlines и отдельным resource-release receipt; RKB QUERY/QUERY_RESULT semantics служат reference.
3. Определить собственный allowlisted durable mutation lifecycle Goal Memory, own intent/result/ack ledger, idempotency keys и reconnect reconciliation; RKB DISPATCH/RESULT/ACK/RecoveryJournal изучаются как модель, но не используются как RKB service dependency.
4. Спроектировать Goal Memory-owned PostgreSQL instance/cluster/database, owner lifecycle, generations, private socket, roles, schema `goal_memory`, ordered migration pin and grants; подтвердить собственные backup/snapshot, WAL/replay and restore boundaries.
5. Определить собственную Goal Memory indexing/admission pipeline, BGE model/process и fairness/search reserve. Не регистрировать producer или использовать permits в RKB BgeQueue.
6. Зафиксировать точный live Goal Memory run/provider/target pin, PG version/extensions, database_generation/writer_generation, own backup version and restore/readiness receipts; RKB receipts не являются доказательством Goal Memory readiness.
7. Добавить end-to-end tests на Goal Memory-owned ASGI/transport/worker boundary: ATTACH-equivalent generation, read roundtrip, durable append settlement, ACK vs RESOURCE_RELEASED, reconnect/lost ACK, claim fencing, own PG restore and BGE lag.
8. Для production acceptance отдельно проверить deployed Goal Memory target, реальные read/write в его собственный PG, FTS immediately after commit, eventual BGE semantic hit и blind retrieval из другого agent window; сохранить operation/request/session IDs и exact source refs.
9. Определить Gold query set, scope/identity boundary tests, latency/recall и contribution to Goal Memory's own BGE/resource budget; RKB frame/spool limits не копировать без измерений.
10. Какие source connectors нужны для наполнения global memory, чтобы не копировать уже канонические docs/skills и сохранить exact source refs?
11. Где canonical project/goal requirement stores и как MCP add/list подключится к ним без дублирования; как authenticated owner principal ограничивает withdrawal/supersession?
12. Какой точный device_id соответствует MAYAK и как текущая host integration связывает task.create/task-state events с существующим chatgpt_start(..., request_id)?
13. Где находятся exact canonical tables/schema для Goal, Task/work_item, Incident, Problem, Hypothesis и owner requirements в Goal Memory-owned control store или generic host API; какие из них authoritative, как связаны revisions/FKs/project identity, какие minimal fields можно расширить, и входят ли они вместе с applied receipts в собственный Goal Memory backup/restore? Не использовать RKB domain tables как owner store; переиспользовать generic control store только при доказанном контракте; не выводить physical mapping из memory_entry DDL и не создавать второй backlog?
14. Как task.start согласуется с existing role claim/active holder и какое событие role relinquish уже доступно для повторного dispatch?
15. Какую protocol revision и какие MCP clients реально используют; проверить tool/schema visibility и behavior question bank для ChatGPT/OpenCode/Codex.

Следующий этап — реализация собственного Goal Memory runtime и PostgreSQL по проверенным RKB техническим паттернам: typed handlers, own PG owner/schema/migrations/grants, own durability/recovery and indexing pipeline, then source-backed acceptance. Не добавлять лишние конкурирующие компоненты внутри Goal Memory, но не подменять его собственные DB/backup/worker boundaries ресурсами РКБ.
## 22. Источники и связанные документы

### RKB-comments
- [Canonical Slack coordination thread](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798199123337329)
- [v36 raw ledger](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798378537431139)
- [v36 inference ledger reconciliation](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798378626749479)
- [Invalid kaggle_RKB dispatch source trace](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798208685937389)
- [Nested alias smoke correctly classified as not auth failure](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798207423228149)
- [Official Kaggle push v7](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798325095467589)
- [Separate GetKernel/403 evidence](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798378486953329)
- [PG Lab integration/provisioning seam](https://mira-projects.slack.com/archives/C0C8RT9JB2P/p1798380359968899)
- Repository: [rkb-comment](https://github.com/onedayonemasterpiece/rkb-comment/tree/chatgpt/restore-kaggle-control-plane-20261222)
- [Owner requirements register](https://github.com/onedayonemasterpiece/rkb-comment/blob/chatgpt/restore-kaggle-control-plane-20261222/docs/requirements/USER_REQUIREMENTS.md)
- [RKB goal prompt](https://github.com/onedayonemasterpiece/rkb-comment/blob/chatgpt/restore-kaggle-control-plane-20261222/docs/operations/RKB_COMMENTS_GOAL_PROMPT_2026-12-27.txt)
- [RKB PG/OpenCode Lab contract](https://github.com/onedayonemasterpiece/rkb-comment/blob/chatgpt/restore-kaggle-control-plane-20261222/docs/operations/RKB_PG_OPENCODE_LAB.md)
- [Kaggle warm debugging skill](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/2fe836d741b45c821fbc4ebca245c6e269e0855f/.agents/skills/kaggle-warm-debugging/SKILL.md)

### RKB runtime source used as a technical reference (not a shared runtime)

**Normative architecture and persistence**
- [RKB architecture: one Kaggle PG/BGE writer, outbound WSS, request classes, generations and resource control](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/05ee41f8c0c6166508230d99fa1ebd6ae2ea1a46/docs/architecture.md)
- [RKB storage: Dataset-primary PG base/WAL, remote durability, ACK and recovery](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/c7bf1a40635662f354b9c57da52bbfce3883ea94/docs/storage.md)
- [Accepted durable work on the existing WSS channel](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/9b7f8fb5f7328104df6d768e58c37e424539a239/docs/testing/accepted-source-wss.md)
- [Kaggle target runtime composition and owned PG preparation](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/df6afe5a4baf808978f12ad53c85cb2dcea59292/docs/testing/kaggle-target-runtime-composition.md)

**Implementation pins inspected**
- [WSS ASGI channel route and frame/claim handling — bge_channel.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/32690e52db3ea39f9c077d513325a8ca75b27293/src/regional_knowledge/bge_channel.py)
- [BgeQueue — bge_queue.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/cbbc879c562c3629b3d9b88e92236bbdc75cddfd/src/regional_knowledge/bge_queue.py)
- [Kaggle PG/BGE TargetRuntime — kaggle_target_runtime.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/115e3d9a1b36a0d6200a2ffeeae01b5ec3b78e8d/src/regional_knowledge/kaggle_target_runtime.py)
- [Owned non-root PostgreSQL — kaggle_owned_pg.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/ffa4921e3b9ea23574f5eacab1ffb03d0c23bc2c/src/regional_knowledge/kaggle_owned_pg.py)
- [Dataset checkpoint/publisher and recovery code — kaggle_dataset_checkpoint.py](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/80fa327a0b8330ab024943d7892c27c5fd7ce9d1/src/regional_knowledge/kaggle_dataset_checkpoint.py)

**Source tests**
- [Generated WSS worker and actual local ASGI channel tests](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/c88ad196fc6deb46fdfb073c93327a3e8a9df9f5/tests/test_bge_wss_worker.py)
- [QUERY/WELCOME/READY/QUERY_RESULT/resource-release roundtrip](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/5d8f6158b3a375926f3834bad3d905a8197476cc/tests/test_kaggle_query_roundtrip.py)
- [Accepted source command WSS/reconnect/receipt verification](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/b00bcc5a4b2e8a1227b2e601a302e75560b226b2/tests/test_source_history_wss.py)

These test files cover RKB's local ASGI/WSS wiring with deterministic peers and synthetic/stubbed dependencies; they are evidence about the donor implementation, not Goal Memory tests and not a live provider/TLS/restore acceptance receipt. For Goal Memory, treat them as pattern/fixture design references only: implement and test its own handlers, transport/runtime, PG owner/schema, backup/restore and production readback.
### Existing idea-hub design to reuse
- [LADENO: asynchronous tasks, operational memory and continuations](ladeno-asynchronous-task-memory-and-agent-continuations-2026-08-29.md)
- [Cross-project live operating model](cross-project-live-operating-model.md)
- [Development execution routing](development-execution-routing.md)
- [ChatGPT memory retrospective](chatgpt-memory-retrospective-2026-08-27.md)

### RKB architectural contracts studied as references
- [RKB architecture: DevCoveer thin control + one Kaggle PostgreSQL/BGE writer](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/main/docs/architecture.md)
- [RKB BGE-M3 Kaggle contract: one resident model, 1024-d FP32, 256-token passages, 512-token input limit](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/main/docs/bge-kaggle.md)
- [RKB BGE-only/Kaggle-only boundary](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/main/docs/operations/bge-kaggle-only.md)
- [RKB asynchronous automatic indexing and existing BgeQueue/controller](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/main/docs/operations/automatic-indexing.md)
- [RKB storage and Dataset recovery contract](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/main/docs/storage.md)
- [RKB request classes, durable ACKs and non-blocking read path](https://github.com/onedayonemasterpiece/regional-knowledge-base/blob/main/docs/user-request-load-management.md)

### External technical contracts
- [MCP 2026-07-28 specification](https://modelcontextprotocol.io/specification/2026-07-28)
- [MCP tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
- [MCP resources](https://modelcontextprotocol.io/specification/2026-07-28/server/resources)
- [MCP 2026-07-28 changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog)
- [Kaggle Notebooks](https://www.kaggle.com/docs/notebooks)
- [Kaggle API](https://www.kaggle.com/docs/api)

---

**Текущий вывод:** одна общая память с тремя scope: global/project/role. Role scope не является ACL: любая роль читает записи других ролей и project memory; один агент может пометить запись несколькими role keys. Собственный Goal Memory PostgreSQL хранит нормализованные канонические записи title/body, typed filter/lifecycle columns, FTS projection, чистые text chunks и BGE vectors; основной текст не упакован в JSON. goal_id — только lifecycle tag для удаления временных записей после завершения цели. DevCoveer остаётся тонким control/identity/transport relay и асинхронным durable intake; отдельный Goal Memory target выполняет PG/FTS/BGE/chunking/hybrid search и владеет backup/restore. Лексический индекс доступен после commit в Goal Memory PG, BGE vectorization идёт асинхронно в его собственной indexing/admission pipeline. RKB — reference model only.


## 23. Уточнённая модель: свободно продолжаемый трёхуровневый journal

Предыдущая версия ошибочно описывала память как отдельную долгоживущую транзакцию исполнителя, которую надо открыть и обязательно закрыть. Это не соответствует поведению независимых окон, которые могут оборваться без предупреждения.

### 23.1. Что означает «транзакционная память»

Транзакционность относится к каждой отдельной записи в БД, а не к жизненному циклу окна:
- агент формирует короткую запись о значимом результате;
- memory.append делает один INSERT и COMMIT;
- запись сразу видна поиску;
- следующая запись создаёт следующий commit.

Не существует открытой транзакции, которая переживает окно. Не требуется work.open, work.close, completion state или финальный handoff. Если окно умерло после пятой записи, пять записей сохранены. Следующее окно читает пятую и продолжает. Если последняя запись оборвалась по смыслу, новый исполнитель дописывает продолжение и при необходимости сверяет первичные receipts.

### 23.2. Три scope и goal_id как lifecycle tag

Память состоит только из трёх scope:
- Global — общие знания, доступные из разных проектов;
- Project — знания и решения конкретного проекта, общие для всех его ролей;
- Role — фактическая рабочая история одной или нескольких ролей проекта.

goal_id не создаёт отдельную Goal Memory и не задаёт доступ. Он лишь помечает временную запись, которую надо удалить при завершении соответствующей цели. Записи project/role без goal_id являются постоянными и могут переживать несколько целей.

Пример role record:
> Scope=role; role_keys=[PG Steward, Global Driver]. Проверено, что ошибка прежнего окна была в неверном tool alias, а не в Kaggle auth. Успешный официальный push receipt v7 находится здесь: [ссылка]. Следующее полезное действие — проверить текущий установленный kaggle_cli path через canonical DevCoveer route.

Эту запись находит любая роль текущего проекта: фильтр по PG Steward или Global Driver можно применить для сужения, но для чтения он не требуется. Агент, ведущий несколько ролей, записывает одну строку с несколькими role_keys, а не дублирует body. Если вывод важен всем ролям проекта, он записывается в project scope.

### 23.3. Свободное продолжение при смерти окна

Смерть окна — штатный сценарий, не exceptional state:
- записи, которые успели commit, остаются в журнале;
- незавершённая работа не получает блокирующий статус;
- не нужен handoff от умершего экземпляра;
- не нужен lock/lease, который требуется освобождать;
- следующий экземпляр не ждёт предыдущего;
- он ищет последние и релевантные записи роли, читает упомянутые источники и продолжает.

Последняя запись не обязана содержать итог или next action. Это полезно, но не условие сохранности. Запись вида «сейчас проверяю X, увидел Y, причина пока не ясна» всё равно помогает следующему окну. Агент может дописать новую информацию без завершения предыдущей записи.

Чтобы минимизировать потерю между действием и памятью, агент пишет в журнал сразу после значимого шага, а для уже автоматически записанных task/operation/provider receipts указывает существующую ссылку вместо дублирования содержимого.

### 23.4. Минимальная дисциплина исполнителя

В инструкции текущего host/Task Launcher должно быть одно рабочее правило:
- перед действиями прочитать подходящие global/project entries и role entries всех ролей проекта; необязательный role filter использовать только для сужения;
- по ходу работы append-ить значимые findings, attempts, rejected hypotheses, changes, tests, receipts и next steps;
- перед переключением большого направления или контекста сделать короткую запись о текущем положении.

Это не означает запись каждого сообщения, внутренней мысли или каждого heartbeat. Записывается то, что другой экземпляр иначе должен был бы выяснять заново.

**Не требовать завершить журнал перед смертью/закрытием окна.** Нельзя превращать пропущенный append, отсутствие финального summary или незакрытую работу в отказ выполнять следующую задачу. Следующий экземпляр просто читает то, что уже есть.

### 23.5. Как должен работать быстрый поиск

Первый выбор — PostgreSQL full-text search в том же долговечном хранилище, где коммитятся записи. Scope/project/role/time filters позволяют искать:
- свежую ленту одной или нескольких ролей;
- релевантные совпадения FTS по вопросу или симптому;
- общие project decisions и устойчивые знания;
- временный контекст одной цели через goal_id, если это нужно для продолжения или cleanup.

FTS индексирует только title/body; обычные индексы — project_id, role_keys, goal_id и время. Role filter не является ACL. По точным идентификаторам и slug используется точное/обычное строковое совпадение. Поиск возвращает компактный текст и первичные ссылки. Полный текст больших логов в память не импортируется.

Если сам Kaggle Notebook session ephemeral, durability обеспечивается не DevCoveer-side corpus database, а выбранным RKB Dataset-primary snapshot/recovery contract и подтверждённым continuation/replay для принятых writes. После завершения Kaggle session следующий writer восстанавливает закреплённую PG base и durable tail до READY. DevCoveer хранит лишь короткий pending raw spool и control/receipt metadata; weekly Yandex backup и Dataset retention работают по общему RKB storage contract. До аудита live run/version нельзя заявлять, что design target уже deployed.

### 23.6. Как сделать запись регулярной без блокировок

Использовать существующий путь системных/Task Launcher instructions для start и continuation. memory.append должен быть доступным стандартным инструментом активной цели. Existing task registry, session evidence и Direct Ops receipts используются как первичные evidence; Role Memory содержит короткую человечески понятную интерпретацию и ссылки на них.

Успех механизма измеряется тем, пишет ли агент в процессе и использует ли следующий агент найденные записи. Не вводить:
- обязательный open/close transaction;
- lifecycle state machine со статусами completed/blocked/unknown/yielded;
- server-side close gate;
- transaction handles и version gates для каждой записи;
- роль-эксклюзивные leases/locks;
- отдельный watchdog или механизм пробуждения окон.

В интегрированных host actions можно сохранить ссылки на operation receipts уже существующими средствами. Не нужно для этого оборачивать все действия отдельным executor API. Любое действие вне этого пути остаётся в рамках обычной ответственности исполнителя записать его результат в journal; неинтегрированный клиент не блокируется из-за отсутствия специального hook.

### 23.7. Новые критерии проверки

Пилот проходит, если:
1. Окно A читает global, project и role memory, включая записи другой роли.
2. По ходу работы A добавляет содержательные записи с evidence refs.
3. Окно A принудительно завершается без handoff/close.
4. Окно B, назначенное на другую роль, через PostgreSQL находит записи A без специального разрешения.
5. Окно C, ведущее две роли, может добавить одну запись с двумя role keys без дублирования текста.
6. BGE retrieval находит смысловые перефразировки по чистому body/chunk text, не по JSON или metadata.
7. Завершение goal удаляет только временные project/role rows с соответствующим goal_id; persistent role/project/global rows остаются.

Главный результат — не полнота lifecycle-протокола. Это сохранение и обнаружение реального хода работы при произвольной смерти экземпляров.

## 24. Применение devserver-simplicity

Применён [devserver-simplicity skill](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/main/skills/devserver-simplicity/SKILL.md), прочитан из main (blob dbc6271eecf2ba12a261bdcf6f009424cc432412). Его ключевое правило — каждый новый механизм должен устранять конкретный наблюдавшийся дефект, который не покрыт уже имеющимся решением.

### Три обязательных ответа

1. **Кто замечает и как часто:** владелец цели и все роли — после существенного анализа/результата, когда нужно выбрать следующий шаг, передать его другой роли, найти приоритетную задачу по роли или проверить, не устарели ли архитектурное решение и документация.
2. **Конкретный сбой / owner decision:** владелец требует явных задач на архитектурное проектирование, архитектурное и общее review решений, актуализацию документации; явных P0–P3 приоритетов; возможности получить next по роли или по всем ролям и полный реестр по goal/type; встроенных инструкций MCP, чтобы модель не угадывала.
3. **Корень:** прежний work_item backlog не выражал эти виды работы и не давал простой навигации next/list; tool availability сама по себе не объясняла модели последовательность анализа → задача → review/verification → docs → follow-up. При этом существующие task register, role claims, goal review и Task Launcher уже дают основу — требуется расширить их контракты и инструкции, а не строить параллельную инфраструктуру.

### Простота решения

| Элемент | Наблюдавшийся дефект | Существующее средство и почему недостаточно | Решение |
|---|---|---|---|
| Global/project/role scopes without role ACL | Общие знания смешиваются с временной историей одной цели или теряются между проектами; роли не должны изолировать друг друга | Worklog, skills и GitHub docs остаются владельцами источников, но не дают одного search scope | Один journal: global/project/role; role filter только поисковое сужение; goal_id только cleanup tag |
| memory.append | Findings остаются в контексте умирающего окна, агент не видит ценности записи | Task logs фиксируют вызовы, но не смысловую интерпретацию; пассивный API не показывает результат записи | Быстрый durable append с наглядным PG/FTS/BGE receipt и объяснением кому поможет finding |
| memory.search | Следующее окно заново ищет известную процедуру/результат и не понимает ценность уже сохранённого знания | Разрозненные хранилища не дают scope-aware fast retrieval | FTS + BGE hybrid с evidence-backed reason-to-reuse; search перед дорогими действиями |
| Async BGE | Новая запись должна быть найдена сразу, но embedding может выполняться позже | RKB уже имеет один resident BGE process и BgeQueue/controller | Добавить memory producer в ту же BgeQueue; не создавать отдельную очередь |
| Cleanup | Завершённая цель не должна навечно удерживать временный контекст | Existing goal completion и PG delete/retention path покрывают нужный lifecycle | Удалять только rows с соответствующим goal_id; persistent global/project/role entries оставить |
| Host instruction | Агент не пишет в общий журнал автоматически | Нынешний start/continue path уже инжектирует operating/reuse context | Расширить текущую инструкцию, не добавлять второй host |
| Storage placement | Тяжёлый corpus/index/vector workload не должен мигрировать на DevCoveer | RKB target уже разделяет thin control и Kaggle writer | Повторно использовать RKB placement; проверить exact deployed receipt/snapshot before claiming live acceptance |
| Compute placement | DevCoveer не должен становиться локальным compute host или fallback для memory/search workload | RKB уже разделяет control/transport и Kaggle compute plane, но прежняя формулировка не запрещала явно все локальные расчёты и search post-processing | Закрепить Kaggle-only compute для всего append/search/data path; DevCoveer оставить bounded control/transport и короткий workspace metadata control |
| Goal outcome + task alignment | Вся работа может быть выполнена формально, но не приближать измеримый результат; исполнитель может не понимать, зачем его task нужна | Goal record и acceptance criteria уже существуют, но не содержат достаточно строгой метрической связи task→goal и metric readback | Один primary outcome + criteria/guardrails, task.goal_alignment и goal context в next/start; не создавать отдельную KPI platform |
| Owner directive strength | Рекомендация может быть ошибочно понята как hard blocker или hard order — как необязательная подсказка | Owner requirements register уже каноничен, но не различает force level | Добавить MUST/SHOULD/MAY к существующей записи и передавать applicable directives в каждом task packet |
| Goal draft and lifecycle | Цель приходится оформлять сразу целиком или она может случайно перейти в работу | Goal record уже есть, но нет описанного draft→active→pause→achieved/abandoned contract | Явные goal.create/revise/activate/transition, долгий draft без auto-start, no second goal service |
| Task register | Роли могут закончить расследование статусом/обсуждением без следующего исполнимого шага; задачи бывают пустыми | Существующий work_item backlog уже содержит основу полей, но не проверяет полноту и не связан с исполнением | Переиспользовать его как task register; task.create валидирует готовый brief, creator отвечает за содержание, responsible_role за исполнение |
| Architecture/review/documentation tasks | Архитектурное проектирование, проверка решений и актуализация docs не представлены как явные следующие виды работы; review findings могут потеряться | Один work_item уже позволяет расширить work_type; отдельные ADR/review/docs сервисы не нужны | architecture_design + общий review с review_kind + documentation с action; exact review target, evidence-backed findings и doc source/acceptance в одном task register |
| Priority / task.next / task.list | Следующему окну сложно однозначно получить приоритетную задачу своей роли или показать все задачи выбранного типа | Текущий task register и существующий goal scope позволяют фильтровать; нет необходимости во втором board | Явный P0-P3+rationale; task.next (role optional) и полный task.list с type/subtype/priority/status/readiness filters |
| MCP usage instructions | Tool discovery сам по себе не объясняет модели, когда и как связывать анализ, создание задач, review и documentation | MCP уже передаёт tool metadata/schema; protocol discovery предоставляет server instructions, tool descriptions и schemas | Короткая server instruction + подробные tool descriptions/schemas + backend validation и question-bank test; не новая обучающая служба |
| Dependency DAG | Зависимые задачи можно начать раньше prerequisites или они остаются незамеченными после завершения prerequisite | В work_item уже было поле predecessor/dependencies, но не было определённой all-of acyclic semantics и автопересчёта | Только простой DAG в рамках goal; ready/blocked вычислять на Kaggle и запускать dependents при task.complete |
| MAYAK auto-launch | Появление готовой задачи само по себе не создаёт исполнителя/новое окно | Существующий Task Launcher уже создаёт новый чат и принимает explicit device_id + idempotent request_id; его job ledger уже знает delivery status | Связать task events с существующим chatgpt_start, всегда явный MAYAK device_id, без fallback и без новой queue/scheduler |
| Problem/hypothesis registers | Найденные проблемы и объяснения растворяются в Worklog/Slack, их нельзя удобно увидеть списком и проверить | Memory journal даёт историю, но не typed status/links между проблемой, гипотезой и задачей | Добавить компактные typed records и list/assess функции в existing Kaggle PG/control store; evidence links, без BGE corpus копий |
| Goal task review / role output | Цель может иметь задачи, но никто гарантированно не разбирает, что ready, blocked и какие acceptance gaps без задач | goal.bootstrap, role claim and canonical Slack thread already exist, но task coverage/dispatch не встроены | Расширить goal.bootstrap/review и role instructions; не вводить отдельный coordinator, close gate или периодический scheduler |
| Role worktree continuity | Новое окно принимает чужой dirty tree за мусор и повторяет работу в свежем checkout | Git inventory/status показывает физические деревья, но сам по себе не знает их role binding и не даёт инструкций преемнику | Сохранить preferred worktree в существующем project control state; dirty не является триггером create; worktree operations + dynamic what/where/how/why instructions |
| Owner requirement register | Требования теряются между project/goal, а агент может ошибочно решить конфликт и отменить owner intent | Документы и goal prompts содержат owner statements, но нет единого typed add/list/review/proposal/owner-confirm contract | MCP façade над canonical project/goal register; agent proposals are non-mutating; only authenticated owner decision can withdraw/supersede; preserve audit history |
| Periodic owner review | Требования читаются при старте, но забываются при продолжении работ; напоминание на каждый tool call создаст шум | Bootstrap и текущий milestone cadence уже дают точки сверки | Review at bootstrap and meaningful phase/milestone/role/plan checkpoints; acknowledge exact revisions; no per-action spam or new scheduler |

### Что сознательно удалено из предлагаемого дизайна

- WorkTransaction, RoleMemoryProjection и отдельный MemoryEvent workflow поверх обычных записей;
- work.open, work.resume, work.close;
- sequence cursors, transaction handles и per-write version gates;
- обязательный handoff, close gate и lifecycle statuses;
- role locks/leases, retries, repair flows, timer/watchdog и новая очередь;
- отдельный SQLite journal или mirrored DevCoveer searchable index;
- отдельный memory-specific broker/BgeQueue/worker и второй BGE model process;
- BGE weights на DevCoveer; отдельная новая BGE model/space вместо существующего RKB contract;
- Dataset version на каждую память/запись вместо обычного RKB snapshot cadence;
- отдельный worktree manager/service и новый generic workspace daemon;
- auto-create новой ветки/worktree на каждом старте окна;
- трактовку dirty status как признака чужого/непригодного workspace;
- автоматические clean/reset/stash/delete при role switch или handoff;
- отдельный task scheduler, dispatcher daemon, task queue, worker pool или второй launcher;
- отдельные architecture/review/documentation registries или review approval workflow/service;
- обязательное ревью каждой правки, полный Gantt/upfront plan и task на каждый tool call;
- произвольный multi-launcher selection/fallback/round-robin вместо fixed MAYAK route;
- OR/conditional dependency language, отдельный workflow engine и графовый сервис;
- task states awaiting_review/awaiting_owner/needs_manual/unknown как блокирующие normal-flow gates;
- отдельные task role leases/locks и второй механизм role ownership.

BGE-M3 используется не как новый инфраструктурный элемент, а как дополнительная асинхронная projection в уже существующем Kaggle BgeQueue/controller.

### Контроль границ

Это архитектурное упрощение, а не заявление о внедрённом Goal Memory runtime. Код Goal Memory MCP и её PG schema ещё не созданы; tool registration, MAYAK dispatch, production memory operations, latency и host usage не проверены. Read-only RKB source audit теперь дополнительно подтвердил конкретные донорские точки: /bge-worker/channel через channel_route, ATTACH/WELCOME/READY generation lifecycle, QUERY/QUERY_RESULT, durable DISPATCH/RESULT/RESULT_ACK, RESOURCE_RELEASED/resource probes, BgeQueue, ControlSpool/RecoveryJournal, OwnedDatabase/TargetRuntime и Dataset checkpoint/recovery. Это source-level evidence, а не live Goal Memory deployment receipt. Осталось проверить актуальный Kaggle run/provider version/Dataset pin, подключить typed Memory handlers и goal_memory migrations к уже существующему runtime, проверить BgeQueue producer/admission, task register/control store, host-to-launcher dispatch, exact MAYAK device_id и реальные resource baselines/limits. Если существующий механизм уже покрывает часть задачи, соответствующую новую часть не создавать.

### Итог

Память — свободно пополняемый журнал с тремя scope: global, project и role; role не является ACL. Отдельно действует authoritative owner requirement register со scope project и goal; удаление/withdrawal/supersession возможно только по явному authenticated owner decision, а сверка проводится на значимых checkpoints без spam. Цель — это версионируемый измеримый outcome с критериями и guardrails; её можно долго накапливать как draft, явно активировать, ставить на паузу, возобновлять и завершать только по source-backed evidence. В том же owner requirements register инструкции различаются по силе MUST/SHOULD/MAY и передаются каждой исполняющей роли. Отдельно существует единый task register для goal execution и отдельные typed problem/hypothesis lists. Роли постепенно формируют задачи после существенных результатов: analysis, architecture_design, review (architecture/decision/implementation/documentation/plan), development, configuration, deployment, launch, verification и documentation (create/update/audit/reconcile). У задач есть P0-P3 приоритет с rationale; task.next выдаёт следующую READY задачу по роли или по всем ролям, task.list показывает полный реестр goal/project и фильтрует его по типам, приоритету, status/readiness и связям. Review привязан к точной revision и выдаёт findings с evidence; документационные задачи сверяют docs с authoritative source. task.create принимает только подготовленный brief, зависимости — простой acyclic all-of DAG, а готовые задачи запускаются новыми окнами строго через существующий Task Launcher на фиксированном MAYAK device_id. task completion требует deliverable и acceptance evidence и решения о follow-up/no-action; goal.review показывает ready/blocked/running задачи, dependency reasons, unresolved problems/hypotheses и uncovered goal acceptance criteria. Короткая инструкция MCP и self-describing tools направляют модель; backend schemas/validation не позволяют заменить доказательства догадками. Role work не заканчивается пустым status-only отчётом: следующий шаг — verified task result, подготовленная задача или evidence-backed no-action rationale. PostgreSQL хранит нормализованные memory и typed goal/task/problem/hypothesis records; временные memory rows с goal_id удаляются без удаления owner requirements или task history. Отдельно project/role control state связывает роль с primary/secondary Git worktrees; dirty checkout продолжается, а не заменяется автоматически. DevCoveer — только bounded control/transport и минимальный workspace metadata host; все content/data compute, DAG/readiness/coverage calculations, FTS/BGE и result assembly выполняются на Kaggle. При недоступности/перегрузке Kaggle применяется pending/backpressure, а не local fallback. Реальные DevCoveer resource ceilings, Task Launcher wiring и MAYAK device_id подтверждаются аудитом до deployment.


## 25. Компонентная модель: сначала найти готовое, затем проектировать новое

Архитектурное проектирование начинается не с чистого листа. До выбора структуры решения исполнитель обязан выяснить, какие пригодные компоненты, проверенные процедуры, схемы, интеграции и работающие референсные решения уже есть в проекте, общих знаниях и доступных системах. Это обязательная часть architecture_design, а не необязательный совет «поищи что-нибудь».

### 25.1. Что считать компонентом

Компонент — самостоятельная единица решения, которую имеет смысл повторно применить, адаптировать или использовать как образец. Это не каждая функция или файл. Каталог включает:
- программный модуль, библиотеку, API, интеграцию или готовую capability;
- схему данных, модель, контракт, миграционный шаблон;
- workflow, execution recipe, runbook, тестовый harness;
- архитектурный pattern/reference implementation, если повторяется не код, а принцип решения задачи;
- инфраструктурную или операционную capability с известными интерфейсом, ограничениями и доказательствами.

Нужно явно различать три уровня повторного применения:
1. **Reuse:** конкретная версия компонента совместима и может быть использована напрямую.
2. **Adapt:** компонент подходит после оговорённого адаптера/конфигурации/изменения; объём адаптации и риск видны в design brief.
3. **Pattern / inspiration:** решение показывает, как задача уже решалась, но его код/контракт/эксплуатационная готовность не подтверждены. Оно помогает спроектировать новое, но не считается готовым для production reuse.

### 25.2. Единый каталог, а не новый сервис

Компонентный каталог — типизированный слой в существующем project/goal control store и searchable knowledge corpus. Он не требует отдельной базы, MCP-сервера, marketplace, registry service или scheduler. Каталог хранит метаданные и точные ссылки на первичные артефакты, а не копирует репозитории, исходники, secrets или большие логи.

Компонентная запись включает:
- стабильный component_id, имя, тип, revision/version и статус жизненного цикла;
- назначение: какую проблему решает, для кого и при каких условиях;
- capabilities и границы ответственности: что входит и что намеренно не входит;
- inputs: типы, схема, обязательность, источник, единицы/семантика, классификация данных;
- outputs: формат, схема, гарантии, side effects и их границы;
- интерфейсы/API/events/files и точную версию контракта;
- зависимости, совместимость и составные связи с другими компонентами;
- среду исполнения, размещение, preconditions, identity/access requirements и ссылки на конфигурацию (без значений секретов);
- ограничения, известные failure modes, деградацию и recovery path;
- стоимость/ресурсы, throughput/latency/capacity limits, если они существенны;
- owner/maintainer, canonical source refs (repo/path/commit/package/doc), инструкции и примеры;
- validation level, last validated time, точные тесты/production receipts и evidence refs;
- supersedes/deprecation information и миграционный путь.

Отношения между записями ограничены полезными типами: depends_on, composes_with, implements, compatible_with, derived_from, supersedes. Не нужно строить произвольный граф ради графа: связь хранится только тогда, когда влияет на reuse, совместимость или миграцию.

### 25.3. Готовность компонента и доверие к его примеру

Нельзя путать описание, наличие кода и проверенную работоспособность. Минимально различаем:
- **observed:** существует и описан, но релевантная работоспособность не доказана;
- **tested:** указан воспроизводимый тест с результатом на exact version;
- **verified_in_use:** есть доказательство работы в конкретном реальном environment/use case;
- **production_verified:** точная версия подтверждена в целевом production-like/production контексте с известными границами.

Эти уровни не означают, что компонент подходит любой цели. Design task отдельно проверяет совместимость по inputs/outputs, contract revision, data/security boundary, runtime, зависимости, capacity, стоимости и текущей свежести evidence. Последний успешный receipt не доказывает текущую совместимость после изменения версии, интерфейса или environment.

Reference implementation с уровнем observed/tested может быть очень полезна как pattern, но модель обязана прямо говорить, что именно повторяется: алгоритм, data model, interface, operational sequence или failure handling. Нельзя называть production-ready то, что лишь выглядит убедительно в README или prompt.

### 25.4. Обязательный component discovery в architecture_design

Перед тем как рекомендовать архитектуру, architecture_design task обязан:
1. прочитать актуальные goal outcome, criteria, non-goals и owner MUST/SHOULD/MAY;
2. выполнить релевантный поиск в Component Catalog, проектных docs/code/recipes, общих reusable knowledge и доступных штатных capabilities;
3. просмотреть наиболее релевантные кандидаты и их actual source/evidence, а не только названия;
4. сопоставить кандидатов с нужными input/output contracts, runtime, data/security scope, dependencies, freshness, costs и failure/recovery constraints;
5. зафиксировать, что будет переиспользовано напрямую, адаптировано, взято как pattern либо отклонено — с причиной;
6. описать состав решения: выбранные компоненты и точные версии, интерфейсы между ними, адаптеры/новый glue code, ownership и validation path;
7. если готового компонента нет, записать область и запросы поиска, просмотренные источники и конкретный gap, который требует нового решения.

Результат входит в architecture_design brief/report и его acceptance evidence. Отсутствие кандидатов — допустимый результат только при проверяемом bounded search, а не при фразе «ничего не нашли». Не требуется исчерпывающий поиск по всему интернету: искать надо в известных и доступных местах, релевантных этой цели.

Architecture review проверяет наличие этого discovery record и корректность выбора. Ревью не требует искусственно использовать неподходящий компонент. Rationale «не используем» столь же важен, как «переиспользуем».

### 25.5. Когда создавать запись и как обновлять её

Каталог не должен превращаться в инвентаризацию каждого файла. Создавать component record стоит, когда артефакт:
- имеет самостоятельный контракт/границу;
- вероятно будет полезен более чем одной задаче/цели/проекту;
- уже повторно использовался или его повторное использование сэкономит заметное расследование/реализацию;
- имеет нетривиальные preconditions, ограничения, зависимости или recovery.

После заметного изменения контракта создаётся новая revision. Старый version pin остаётся читаемым; consumer должен явно обновить pin и проверить совместимость. Депрекация не удаляет ссылки из старых design manifests. Инцидент, regression, изменившийся provider или неудачная адаптация могут понизить validation level, добавить limitation или пометить несовместимый диапазон версий.

Новый компонент не регистрируется только потому, что его предложила модель. Нужен реальный artifact/source либо явно помеченный architecture pattern, maintainer/owner и evidence/limitations. Если reusable artifact пока не создан, architecture report фиксирует proposed component, но не выдаёт его за существующий.

### 25.6. Решение о составе как часть архитектуры цели

Для каждой существенной architecture_design task сохраняется компактный composition manifest: component_id + pinned revision/version, reuse mode, selected interface/contract, adapters/glue, data flow, dependencies, security boundary, responsible owner, evidence and known gaps. Если компонент не выбран — короткая причина. Manifest входит в обычный design deliverable или ADR, не образует второй реестр архитектурных решений.

Новая задача на реализацию ссылается на тот manifest/ревизию, который она реализует. При смене компонента или версии затронутые tasks проходят impact check: contracts, data migration, compatibility, tests, rollback и metric/guardrail. Не следует автоматически менять version pin в работающей задаче.

**Связь с goal:** component discovery — не самоцель. Выбранный компонент или pattern должен иметь тот же goal_alignment causal path, что и решение в целом: какие criteria/outcome он помогает выполнить, какой риск/стоимость снижает и как это будет проверено. Переиспользование, которое не приближает цель, не является преимуществом само по себе.

## 26. Инциденты: восстановление, а не только фиксация проблемы

Инцидент — ограниченное во времени событие с реальным или обоснованно подозреваемым влиянием на работающий продукт, данные, безопасность, доступность, целостность результата или способность выполнить критический goal. Он требует координированного triage/containment/recovery. Обычный дефект, идея, локальная ошибка разработки без текущего воздействия и новая гипотеза сами по себе не становятся инцидентами.

### 26.1. Инцидент и Problem — связанные, но разные сущности

Не смешивать:
- **Incident:** когда и где произошёл impact, насколько он серьёзен, как развивался, что сделали для ограничения ущерба и когда восстановили работу.
- **Problem:** сохраняющееся несоответствие или причина, которую ещё нужно устранить; может существовать до/после incident и порождать повторные incidents.
- **Hypothesis:** проверяемое объяснение причины или возможного исправления.
- **Task:** конкретная работа по containment, recovery, investigation, fix, verification или prevention.
- **Operation/receipt:** реальный запуск/внешний эффект, который подтверждается нативным provider/launcher evidence.

Один incident может быть связан с несколькими Problems и Hypotheses; один Problem может породить несколько incidents. Incident resolution не делает автоматически Problem resolved. Problem resolved требует доказательства, что причина/условие исправлены и предусмотренная проверка неповторения пройдена. Коммит или закрытая задача сами по себе этого не доказывают.

### 26.2. Где хранить

Incident — специализированный тип записи в существующем typed Problem/Goal control store, с incident-specific полями и transition rules. Не создаём отдельный incident service, queue, pager, on-call registry или дублирующий issue tracker. Большие логи, дампы и секреты остаются в исходных системах; запись содержит временную шкалу, impact, компактные факты и точные evidence refs.

Минимальная запись:
- incident_id, project и optional goal/component refs;
- observed_at, started_at (если известен), detected_at, resolved_at и timeline events;
- summary/symptoms, affected service/data/users/scopes, impact and estimated/confirmed blast radius;
- severity, confidence/unknowns и кто подтвердил классификацию;
- reporter, existing responsible role/current holder и incident lead (без введения новой роли);
- evidence/source refs, версии/HEAD/provider operation IDs и время снимка;
- containment, recovery/rollback actions и их actual receipts;
- linked problems, hypotheses, tasks and related prior incidents;
- customer/owner communication decision и факт/время сообщения, если оно требовалось;
- восстановительный verification evidence, monitoring window;
- review/RCA refs, corrective/preventive tasks и повторяемость.

Все изменения timeline и severity append-only с точным источником. Секреты, credentials и лишние персональные данные в incident record не копируются; для security/privacy incidents сохраняется chain-of-custody ссылка на закрытый evidence source и ограничивается раскрытие.

### 26.3. Severity и triage

Severity определяется фактическим impact и риском, а не количеством сообщений, приоритетом задачи или эмоциональностью автора. Базовые уровни:
- **S0 — critical:** подтверждённая/вероятная широкая потеря доступности, целостности или конфиденциальности, необратимая потеря данных либо остановка критического пути без безопасного обхода.
- **S1 — major:** существенная деградация критического workflow/goal, значимый набор пользователей/данных или повторяющийся отказ без надёжного обхода.
- **S2 — moderate:** локализованное влияние, ограниченный workaround, нет признаков широкого ущерба.
- **S3 — minor:** небольшой локальный эффект без существенного нарушения пользовательского или системного результата.

Это starting rubric, а не автоматически вычисляемый SLA. Проект может уточнить impact thresholds и response expectations через текущий owner requirements register. Модель может предложить severity, но при неясном impact обязана пометить UNKNOWN и назвать нужные факты; она не должна занижать severity из-за отсутствия полной диагностики. Владелец/ответственная роль подтверждает классификацию по evidence.

Incident создаётся как suspected, если impact ещё проверяется, но цена промедления существенна. Triage одновременно отвечает: что затронуто, что сейчас безопасно делать, какой ущерб возможен, что нужно сохранить, кто ведёт восстановление и какой следующий наблюдаемый сигнал подтвердит containment.

### 26.4. Lifecycle и правила действий

Компактный lifecycle:
- **detected:** есть свидетельство или обоснованное подозрение; сохраняется исходное evidence;
- **triaged:** зафиксированы impact/severity, ответственный и ближайшая безопасная стратегия;
- **mitigating:** ограничение влияния, защита данных/ресурсов, безопасный workaround;
- **recovering:** восстановление штатного пути/данных и проверка целостности;
- **monitoring:** восстановление выполнено, но нужно подтвердить устойчивость в заданном окне;
- **resolved:** восстановление подтверждено актуальными domain/readback evidence и закончено достаточное verification window;
- **closed:** post-incident review (когда обязателен) проведён, corrective/preventive actions представлены задачами либо аргументировано не требуются.

Не перепрыгивать от «сделали fix/push» сразу к resolved. Для transition указывается actor/source, время, evidence и unresolved unknowns. Если уже известен безопасный containment, его не надо задерживать ради полного root-cause analysis. Причина может оставаться UNKNOWN во время восстановления.

S0/S1 и повторяющиеся incidents требуют post-incident review: фактическая timeline, impact, contributing factors, что помогло/задержало обнаружение, какие предположения были неверны, какие меры предотвратят повтор. S2/S3 проходят пропорциональный review при повторе или по решению owner. Review не означает обязательный длинный документ: достаточен проверяемый record плюс связанные задачи.

### 26.5. Связь с задачами и активной целью

Все действия делаются через существующий Task Register и native execution/launcher path:
- containment/recovery tasks получают приоритет P0/P1 с incident rationale; ordinary work не исчезает и не отменяется автоматически;
- task содержит incident_id, exact acceptance/restore signal и evidence requirements;
- при наличии affected active goal задача ссылается на соответствующий criterion/guardrail и goal_alignment;
- если incident — проектная эксплуатационная обязанность вне active goal, связь указывается на конкретное owner requirement/operational obligation; MCP не выдумывает goal только ради заполнения поля;
- incident review и postmortem findings создают конкретные fix/prevention tasks, если действие действительно следует из evidence;
- параллельная unrelated work может продолжаться, если не конфликтует с containment, shared resources или owner MUST.

Исполнитель получает в task packet: incident status/severity/impact, свежую timeline delta, affected components and version pins, relevant procedures, current owner directives, last known recovery attempt/receipt, linked problems/hypotheses и exact restore condition. Перед consequential action перепроверяются новые MUST и реальный status in-flight operations по прежним правилам.

### 26.6. Повтор, closure и обратная связь в компоненты

Повторный impact не замалчивается под старым closed incident: создаётся новый incident, связанный с предыдущим и общим Problem. Так сохраняются длительность, частота и повторяемость. Incident history должна показывать detect-to-contain, contain-to-restore, total impact window и recurrence без ложной точности, если timestamps UNKNOWN.

Post-incident review обновляет:
- Problem/Hypothesis records и confidence/evidence;
- reusable component: ограничения, failure modes, last validated version, recovery recipe, verification level;
- memory/VERIFIED_PROCEDURE: только реально полезные и provenance-backed findings;
- tests/monitoring/runbooks и component composition manifest;
- owner-visible guardrails или metric definition, если incident выявил пробел.

Нельзя «закрыть инцидент» одной красивой сводкой, когда service всё ещё деградирует, evidence потеряно, повторяемая причина не имеет action либо recovery не проверен. И наоборот, не надо удерживать закрытие из-за необязательной документационной полировки, если impact устранён, обязательный review завершён и остаточные действия заведены обычными задачами.

## 27. Что ещё должно проверяться при проектировании решения

Компонентный поиск и incident lifecycle вскрывают несколько поперечных требований, которые легко забыть, если проектировать только функциональный happy path. Для каждого существенного решения проверяются применимые пункты, а неприменимость можно кратко отметить:
- **Security and data boundaries:** какие данные читаются/пишутся, классификация, least privilege, tenant/project boundary, секреты, untrusted inputs/prompt injection, provenance и кому разрешён каждый side effect.
- **Reliability and recovery:** failure modes, retries/idempotency, partial success, graceful degradation, timeouts, backup/restore, rollback, data reconciliation и что делать при потерянном ответе.
- **Operability:** observability signals, exact authoritative source of status, useful logs/traces/receipts, runbook, incident threshold, recovery verification и владелец эксплуатации.
- **Compatibility and migration:** API/schema/version contracts, old/new coexistence, migration order, data backfill, rollback/forward-fix, component pins и consumers, которых затронет изменение.
- **Cost and capacity:** compute/storage/network budget, provider quotas, throughput/latency, concurrency limits и поведение под нагрузкой; не считать номинальный slot фактической пропускной способностью.
- **External dependency risk:** источник правды, rate limits, auth model, version drift, failure semantics, data retention и точный recovery path у каждого критичного provider.
- **Measurement and evaluation:** primary outcome vs leading indicators, guardrails, baseline/target/source/freshness, representative test/eval set и критерий прекращения бесполезных экспериментов.
- **Human authority and reversibility:** кто решает конфликт MUST, необратимые side effects, публикацию/удаление, data migration и рискованный rollback; какие действия можно делать безопасно без ожидания.
- **Knowledge quality:** негативные результаты и неудачные попытки фиксируются как evidence, но не становятся вечной универсальной истиной; applicability, version, expiry/revalidation trigger должны быть видны.

Это checklist риска, не обязательная форма с десятками заполнений. В architecture_design brief отмечаются только затрагиваемые границы и material UNKNOWNs. Риск-ориентированный review обязателен для consequential security/data/destructive/external-write changes; trivial local change не обрастает формальным gate.

## 28. Дополнение к MCP surface без новых сервисов

Ниже — дополнительные операции поверх уже существующих control store, memory search и typed Problem/Task records. Реальный runtime contract остаётся неподтверждённым до аудита; здесь зафиксирована целевая семантика.

| Operation | Что делает | Обязательная семантика |
|---|---|---|
| component.search / component.list | Найти кандидатов по назначению, capability, inputs/outputs, runtime, maturity и тегам | Возвращает version, validation level, last validated, exact source/evidence refs, limits и applicability; не ранжирует один лишь по названию |
| component.get | Прочитать точную revision | Не подменяет pinned revision на latest |
| component.register / component.revise | Добавить reusable asset/pattern или новую revision | Требует artifact/source, purpose, interfaces, owner/maintainer, limits и evidence level; revision append-only |
| incident.create / incident.get / incident.list | Зафиксировать и просмотреть incident | В той же базе Problems; severity, impact, timeline, links и exact source refs |
| incident.transition / incident.event | Перевести incident или дописать timeline event | Проверяет разрешённые переходы, actor, evidence и gates; события append-only |
| incident.review | Зафиксировать post-incident review | Timeline/impact/contributing factors, recovery proof, recurrence and corrective tasks; review proportional to severity |

component.search переиспользует существующий поиск и typed filters; не создаёт ещё одну поисковую систему. incident.* — специализированный контракт для incident rows внутри существующего Problem store; не создаёт parallel incident database. Фактическое место регистрации tool, транзакции и schema — UNKNOWN до read-only runtime audit.

## 29. Новые критерии архитектурной приёмки

Эти критерии продолжают ранее перечисленные 1–72; они не означают, что соответствующий runtime уже реализован.

| # | Критерий |
|---:|---|
| 73 | Каждая существенная architecture_design task выполняет и фиксирует поиск существующих компонентов, recipes, patterns и штатных capabilities до рекомендации новой архитектуры. |
| 74 | Discovery evidence показывает bounded search scope, запросы/источники, рассмотренные exact component revisions и причины reuse/adapt/pattern/reject. |
| 75 | Отсутствие подходящего компонента подтверждено поиском и конкретным gap; это не вывод из отсутствия знания у текущего окна. |
| 76 | Компонент различает purpose, boundaries, capabilities, inputs/outputs/contracts, dependencies, runtime, data/security scope, owner, limits, cost/capacity и recovery. |
| 77 | Validation level отделяет observed, tested, verified_in_use и production_verified; pattern/inspiration не выдаётся за production-ready asset. |
| 78 | Architecture deliverable содержит composition manifest с точными component versions, interfaces, adapters/glue, ownership, evidence и gaps. |
| 79 | Version/contract change создаёт новую component revision; consumers проходят impact/compatibility/migration/rollback review, старые pins сохраняются. |
| 80 | Component record создаётся только для самостоятельного повторно полезного asset/pattern; каталог не превращается в список каждого файла/функции. |
| 81 | Incident отличим от Problem, Hypothesis, Task и execution operation; повторные incidents связаны с общим problem, но не стирают отдельную timeline. |
| 82 | Incident record содержит timestamped timeline, impact/blast radius, severity, affected goals/components, owner/role, evidence and actual action receipts. |
| 83 | Severity не выводится только из task priority/числа сообщений; UNKNOWN impact не маскируется как low severity. |
| 84 | Incident lifecycle отделяет detection, triage, mitigation, recovery, monitoring, resolution and closure; переходы требуют соответствующих evidence. |
| 85 | Fix/push/commit/cancel request сами по себе не подтверждают recovery; resolved требует актуального domain readback и verification window. |
| 86 | S0/S1 и повторяющиеся incidents проходят evidence-backed post-incident review; corrective/preventive actions становятся обычными Tasks либо имеют обоснованный no-action result. |
| 87 | Incident response использует существующие role claims, Task Register и native launcher receipts; отдельные incident workers/queues/schedulers не создаются. |
| 88 | Новые incident tasks имеют priority rationale и incident_id; active-goal tasks имеют criterion/guardrail alignment, а project obligations без goal ссылаются на owner requirement. |
| 89 | Incident response не отменяет автоматически unrelated work и не прекращает in-flight operation без подтверждённого native action/readback. |
| 90 | Security/privacy incident evidence сохраняет provenance/chain of custody и не копирует secrets или лишние personal data в общий журнал. |
| 91 | Post-incident review обновляет связанные Problems/Hypotheses, компонентные limitations/validation и подтверждённые reusable procedures. |
| 92 | Design brief проверяет применимые security, reliability/recovery, operability, compatibility/migration, capacity/cost, external-dependency and human-authority boundaries. |
| 93 | Каталог/incident записи не подменяют primary goal outcome; количество компонентов, incidents, tasks и reviews не является метрикой достижения цели. |


## 30. Обязательное использование компонентов и активных incidents в MCP workflow

Каталог и incident records полезны только тогда, когда модель действительно получает их в правильной точке работы. Поэтому MCP server/discover.instructions и соответствующие tool descriptions должны учить не просто названиям tools, а двум явным рабочим маршрутам.

### 30.1. Architecture-design route

Когда создаётся или исполняется существенная architecture_design task:
1. MCP/task packet показывает точный goal revision, measurable outcome, applicable owner directives и design constraints.
2. Исполнитель делает component.search до рекомендации решения; затем component.get читает exact revisions потенциально пригодных кандидатов и evidence.
3. До завершения design deliverable обязателен component discovery record и composition manifest либо проверяемое no-fit/new-build rationale.
4. task.complete для architecture_design проверяет наличие требуемых структурных полей, exact component refs и evidence refs. Backend не заявляет, что он семантически доказал fit: architecture review проверяет причинную и техническую обоснованность выбора.
5. Если каталог/tool/source недоступен, исполнитель явно пишет UNKNOWN и создаёт конкретную unblock/analysis task либо запрашивает владельца; он не заявляет, что поиск выполнен, и не заменяет проверку выдуманным списком.

Это design contract, не повод блокировать быстрый локальный fix или exploratory spike, который не претендует на завершённую архитектуру. Для substantive architecture design обход поиска недопустим.

### 30.2. Incident-aware route

При bootstrap, goal.review, task.next и task.start MCP показывает active incidents, которые затрагивают выбранный project, goal, component или текущую операцию. Компактный контекст содержит incident_id, severity, status, last timeline event/time, known impact, UNKNOWNs, responsible role/current holder, affected component version pins, last recovery receipt и exact restore condition. Полные logs остаются по evidence refs и открываются по необходимости.

При новом наблюдении потенциального инцидента модель:
- отделяет текущий impact от гипотезы о причине;
- при существенном риске регистрирует suspected incident, сохраняя исходные evidence refs;
- выполняет triage/containment по безопасному owner-authorized пути;
- создаёт/продолжает связанные tasks с incident_id и приоритетом по impact;
- не смешивает requested operation/cancel с фактическим provider outcome;
- переводит incident к resolved только после domain restore evidence + verification window; затем проводит обязательный review.

MCP не должен притворяться системой автоматического мониторинга, если источник событий не подключён и не проверен. incident.create из model observation не равен автоматически обнаруженному outage. Владелец/ответственная роль видит источник, время, uncertainty и предлагаемую severity.

### 30.3. Backend validation и граница model judgment

Backend обязан проверять тип записи, обязательные поля, точные IDs/revisions, ссылки на существующие candidate versions, допустимые enum/transitions, append-only timeline, ссылочную целостность и evidence-gated closure. Для architecture_design он требует discovery proof/manifest; для incident lifecycle — valid state transition и restore/review evidence.

Модель отвечает за то, что нельзя надёжно свести к schema validation: релевантность search scope, пригодность компонента к цели, корректность data/security fit, правдоподобность blast radius/severity, реальная причинная связь task→goal и качество post-incident analysis. При недостатке источников эти значения остаются UNKNOWN, а не превращаются в уверенную догадку.

Добавление этих instructions не требует нового host/agent. Используются существующие bootstrap/task packet и MCP tool contracts; тестируется на реальных клиентах только после фактической регистрации и audit runtime.


### 30.4. Дополнительные критерии интеграционной приёмки

| # | Критерий |
|---:|---|
| 94 | Substantive architecture_design не может завершиться без фактически выполненного component.search, просмотра exact candidate evidence и сохранённого discovery result либо bounded no-fit rationale. |
| 95 | Bootstrap/goal.review/task.next/task.start возвращают релевантные active incidents из authoritative incident store, а не только исторические memory hits. |
| 96 | При недоступном tool/source модель явно показывает search/context UNKNOWN и не маркирует поиск, triage или verification как выполненные. |
| 97 | Backend проверяет component revisions, validation enum, source refs, incident transition graph, append-only timeline и доказательства resolved/closed gates. |
| 98 | Реальные ChatGPT/OpenCode/Codex clients получают достаточные instructions и schema и проходят проверку выбора tools до заявления runtime-verified acceptance. |
| 99 | MCP не выдаёт себя за live monitoring/alerting system без подтверждённого event source и не приписывает incident detection только факту создания записи агентом. |


## 31. Модель надёжности: точка отказа должна иметь точную границу

Один из главных рисков — модель видит «инструмент» как одну способность, хотя фактический путь состоит из нескольких независимых границ. Ни одна предыдущая ступень не доказывает следующую:

1. tool обнаружен клиентом;
2. tool зарегистрирован и вызывается по действующему contract;
3. connector/host подключён;
4. выбран ожидаемый principal/account/tenant;
5. этому principal разрешено конкретное действие;
6. доступен именно target resource/environment;
7. выполнены предусловия действия (state/version/quota/data);
8. запрос действительно отправлен;
9. provider принял запрос и присвоил operation/request identity;
10. операция завершилась;
11. реальный domain effect подтверждён readback.

Например, существование tool не доказывает подключение; connected account не доказывает право на конкретный resource; HTTP success не всегда доказывает завершение асинхронной операции; terminal provider status не всегда доказывает бизнес-результат. Модель обязана называть последнюю доказанную границу и не делать вывод дальше неё.

Не нужно выполнять полный preflight для каждой безвредной операции чтения. Точная проверка требуется перед consequential side effect, новой identity/resource boundary или после факта, который мог изменить авторизацию/предусловия.

## 32. Авторизация и capability: никаких угадываний и обходных путей

### 32.1. Проверять право на конкретное действие

Для значимого внешнего действия авторизация описывается узкой связкой:
- provider/connector и точный endpoint/action;
- ожидаемый principal, account и tenant/workspace;
- target resource/environment;
- необходимые scopes/permissions;
- допустимые предусловия;
- evidence ref, время проверки и, когда доступно, срок действия.

В журнал и task packet записываются только не секретные identity refs и признаки полномочий. Tokens, cookies, passwords, private keys, recovery codes и полные authorization headers никогда не помещаются в memory, Worklog, task description или component catalog. Для доступа хранятся ссылки на управляемый connector/account, но не секреты.

**Tool discovery ≠ connection ≠ authentication ≠ authorization ≠ resource access.** Проверять нужно именно тот route, principal и target, которые будут использованы. Generic «login успешен», список доступных tools или наличие CLI не доказывают право на конкретную публикацию/удаление/запуск.

### 32.2. Узкий preflight непосредственно перед side effect

Перед consequential action модель проверяет только относящиеся к нему условия:
- правильный tool/operation и точная schema;
- ожидаемая identity/account/tenant;
- действие и target разрешены;
- exact resource существует и доступен;
- input/version/preconditions корректны;
- известны side-effect semantics и способ reconciliation;
- актуальные MUST не запрещают действие.

Если host/provider умеет безопасно проверить permission/dry-run на exact target, использовать это. Не эмулировать dry-run реальным write. Не запускать «проверочную публикацию/удаление», чтобы узнать разрешения.

Подтверждённая identity/scope может повторно использоваться в пределах той же сессии и той же границы полномочий, пока evidence не истекло и не произошло событие invalidation. Не требовать повторной авторизации после каждого чтения. Изменение account/tenant, переключение provider/endpoint, token expiry/revocation, 401/403 или owner correction инвалидирует только затронутую проверку.

### 32.3. Классификация auth/access ошибок

Смысл HTTP/provider кодов определяется конкретным контрактом, а не угадывается глобально:
- 401 часто означает отсутствие/истечение/непригодность authentication, но модель проверяет семантику данного provider;
- 403 часто означает недостаточную permission/policy при известной identity; повтор того же запроса без изменения grant/policy бессмысленен;
- 404 может означать отсутствующий resource либо скрытие недоступного resource; при неопределённой provider semantics это UNKNOWN, а не доказательство отсутствия объекта;
- 429 означает throttling только в той мере, как это определяет provider; учитывается его Retry-After/rate policy;
- network timeout/connection reset не говорит, дошёл ли write до provider;
- 5xx после отправки не доказывает, что side effect не произошёл.

Auth/permission failure локализуется до пары principal + action + resource + provider. Не объявлять весь аккаунт, connector или provider недоступным по одному отказу одного endpoint. Не переключать account/tenant, не расширять scopes, не подменять credential route и не обходить ACL без явного owner-authorized пути. Никогда не просить пользователя вставить секрет в чат; требуется штатное безопасное подключение/изменение grant владельцем.

**Стоп-условие:** если точная identity или право на действие неизвестны, не начинать этот side effect. Независимые безопасные чтения, подготовка, анализ и задачи без этой permission могут продолжаться.

## 33. Неопределённый результат операции: UNKNOWN — это не разрешение на retry

### 33.1. Не смешивать task, attempt и provider operation

Остаётся действующее разделение: Task — требуемая работа; Attempt — одна попытка исполнителя; Operation — реальный запрос/запуск во внешней системе. Использовать текущие Task Launcher/provider ledgers и их native request/job/operation IDs. Новый operation service или собственный parallel status ledger не добавляется.

Для reasoning удобно нормализовать evidence в пять epistemic categories (это не новая backend state machine):
- NOT_SUBMITTED: есть достоверное доказательство, что запрос не отправлялся/отвергнут локально до передачи;
- REJECTED_BEFORE_ACCEPTANCE: provider доказанно отверг запрос до принятия;
- ACCEPTED/RUNNING: provider receipt подтверждает принятие или выполнение с exact operation ID;
- TERMINAL: provider сообщает terminal success/failure/cancel с exact operation identity;
- UNKNOWN: ответ потерян, timeout/reset произошёл после возможной отправки, provider вернул неоднозначный результат или evidence недостаточно.

UNKNOWN — знание модели о состоянии, не фактический статус провайдера и не terminal failure. Нельзя автоматически превращать его в FAILED, CANCELLED, NOT_SUBMITTED или READY_TO_RETRY.

### 33.2. Ключи и доказательство effectively-once

Перед side-effect request использовать idempotency/request key, если его поддерживает штатный путь. Для Task Launcher продолжать передавать существующий request_id; для provider сохранять exact native idempotency/operation/request ID. Один logical action не должен получать новый key только из-за потерянного ответа.

Невозможно честно обещать exactly-once для внешней системы, если provider не поддерживает idempotency и authoritative reconciliation. Цель — избежать duplicate effects практическим контрактом:
1. один logical intent получает стабильный request identity;
2. после uncertain response искать именно этот запрос в native provider/launcher ledger;
3. если найден — продолжать наблюдение/доменную проверку того же operation;
4. если authoritative lookup доказывает, что запрос не был принят, разрешён безопасный retry по тем же предусловиям;
5. если lookup не authoritative или provider не позволяет отличить «не найдено» от «ещё не видно», результат остаётся UNKNOWN; conflicting duplicate side effect не запускается.

Если provider не поддерживает idempotency, перед повтором нужен authoritative domain readback, который обнаруживает уже произведённый эффект. Если и такого readback нет, повторное действие требует owner decision или documented safe recovery protocol.

### 33.3. Timeout, cancel и retry

- Timeout означает «не получили ответ вовремя», а не «операция остановлена».
- Cancel request означает «попросили отменить», а не «операция остановлена»; нужна terminal cancellation receipt/readback.
- Provider acceptance означает enqueue/acceptance, не конечный продуктовый успех.
- Terminal success не заменяет проверку нужного domain object/effect.
- 5xx/lost response после возможной передачи — сначала reconcile, не resend.
- Нельзя запускать второй экземпляр write, когда первый ACCEPTED, RUNNING или UNKNOWN.
- Повтор разрешён только при доказанном non-submission/rejection либо terminal failure и явной retry-safe семантике.
- Для read-only и доказанно идемпотентной операции retry может быть безопасен, но учитывает provider throttling/backoff и актуальные permissions.

Если reconciliation не сработал: зафиксировать один точный unresolved blocker (operation identity, last receipt, query attempted, source limitation, next authoritative check/owner decision), остановить только конфликтующий side effect, продолжить независимую безопасную работу. Не запускать бесконечные status polls и не требовать владельца для каждого обычного provider error.

## 34. Единая таблица отказов и следующего безопасного действия

| Наблюдение | Что доказано | Следующий безопасный шаг | Чего не делать |
|---|---|---|---|
| Tool не найден/discovery error | Клиент не подтвердил доступность tool | Проверить точный discover surface и зарегистрированное имя/schema | Не выдумывать tool alias/аргументы, не обвинять provider auth |
| Connector disconnected | Текущего рабочего transport/session нет | Использовать штатный reconnect/connection flow или зафиксировать отсутствие доступа | Не искать обходной аккаунт/не просить секрет в чате |
| Principal/account не тот | Identity mismatch | Остановить side effect; выбрать только owner-authorized account path | Не переключать tenant/account молча |
| 401/expired auth | Конкретный вызов не прошёл auth по provider semantics | Reauth через безопасный штатный путь; затем повторить точный preflight | Не повторять тот же запрос и не пересоздавать секреты в логах |
| 403/permission | Конкретному principal не разрешено действие либо действует policy | Проверить минимально нужное разрешение; эскалировать владельцу, если grant нужен | Не расширять scopes, обходить ACL или повторять без изменения permission |
| Resource 404/ambiguous | Не доказано, отсутствует ли объект или скрыт доступ | Уточнить provider semantics/проверить через авторизованный read path | Не создавать дубликат ресурса |
| Invalid schema/enum/argument | Запрос не соответствует contract | Читать актуальный tool schema и исправлять конкретный параметр | Не повторять прежний payload |
| 429/rate limit | Provider ограничил текущий запрос | Соблюдать provider Retry-After/rate policy и не запускать параллельный дубль | Не делать быстрые циклические retries |
| Network error до отправки, факт доказан | Side effect не submitted | Разрешён retry при прежних предусловиях | Не объявлять provider outage из одного локального сбоя |
| Timeout/reset после возможной отправки | Operation outcome UNKNOWN | Reconcile по exact request/operation ID и domain readback | Не считать timeout отказом; не отправлять новый write |
| 5xx после отправки | Неизвестно, был ли side effect | Reconcile по exact identity; provider-specific semantics | Не делать blind retry |
| Provider accepted/queued | Operation принята | Отслеживать один native operation receipt до terminal, затем domain readback | Не считать задачу/цель завершённой |
| Cancel requested | Запрос отмены отправлен | Проверить terminal status того же operation | Не считать cancel ack остановкой |
| Local test passed | Проверен тестовый сценарий | Проверить exact runtime/provider/domain effect | Не выдавать тест за production readiness |

Ошибка должна иметь классификацию на уровне действия и source evidence. Общие фразы «авторизация сломана», «Kaggle недоступен» или «задача провалилась» недопустимы без доказательства области отказа.

## 35. Защита от тупиков и взаимных блокировок

### 35.1. Различать зависимость и ожидание ресурса

Task dependency — причинный prerequisite, который проверяется существующим acyclic DAG. Resource wait — временная зависимость от role holder, external provider, quota, account permission или другого ограниченного ресурса. Эти отношения нельзя молча записывать как одно и то же.

Текущая task dependency graph должна оставаться DAG. Для конкретного диагностического ответа система может построить временный wait-for graph из уже имеющихся task dependencies, active role claims, provider operation receipts и текущих resource waits. Это derived view, не постоянный lock/lease registry. Если в нём обнаружен цикл, MCP показывает полный цикл и его реальные рёбра: какая задача чего ждёт, кто/что удерживает ресурс и какое событие освободит зависимость.

### 35.2. Не допускать hold-and-wait

Применять порядок «сначала проверить, затем занять, потом выполнить»:
- не claim/start-ить задачу, пока её prerequisites, необходимая identity/permission и критические capability не готовы к фактическому выполнению;
- не держать эксклюзивный resource/role assignment, пока ждёшь owner grant, внешнюю зависимость или prerequisite;
- не захватывать несколько взаимно исключающих ресурсов заранее; запрашивать минимально необходимый ресурс на минимальный участок действия;
- не выполнять вложенные ожидания под удерживаемым ресурсом;
- после завершения/безопасной передачи работы освобождать существующую accountability/claim штатным handoff/relinquish способом.

Role claim остаётся обозначением ответственности и текущего holder, а не новым общим mutex. Нельзя добавлять role lock service или lease timeout. Если holder жив и работает, не запускать дубль той же роли; если holder явно завершил/передал работу, следующий может принять её. Если holder status UNKNOWN, сначала reconcile точный window/operation; не освобождать его по выдуманному TTL и не запускать duplicate side effect.

### 35.3. Разрешение заблокированных задач

Каждый computed blocker должен указывать:
- точную зависимость/ресурс/permission и связанный source ref;
- кто/что может устранить blocker;
- наблюдаемый сигнал его снятия;
- следующее разрешённое действие;
- можно ли продолжить независимую работу.

Если action owner неизвестен, нужна одна корректно адресованная owner decision, а не круговая передача между ролями. Если подходящей роли нет — не назначать случайную; вернуть role gap и предложить owner решение в рамках существующей роли/charter модели. Не вводить новую роль автоматически.

### 35.4. Выход из тупика

Если task.next не находит READY work:
1. отличить реальный DAG cycle от обычных upstream waits, authorization blocker, provider operation in flight, role holder, отсутствующей capability или отсутствия подходящей роли;
2. для cycle показать полный цикл и предложить revise/cancel одного ошибочного dependency только с обоснованием;
3. для внешнего ожидания не создавать повторяющиеся «проверить снова» tasks — определить единственное следующее событие/source check;
4. для недоступной permission/capability подготовить независимую работу, не требующую её, и отдельно запросить необходимое решение;
5. если ни одной безопасной работы нет, честно вернуть NO_ACTIONABLE_WORK + exact blocker + single next action; не создавать искусственную задачу для заполнения очереди.

Task cancellation/reparenting меняет только соответствующие dependencies через обычный task.revise с историей. Не удалять downstream tasks и не помечать их done автоматически.

## 36. Защита от циклов и бессмысленных повторов

### 36.1. Повторять можно только при изменившихся основаниях

Использовать существующие attempt/operation receipts для определения повторяющегося действия. Для сравнения достаточно компактного fingerprint: provider/tool + operation + target + существенные input/version refs + failure class/code + environment/permission revision.

Если предыдущая попытка с тем же fingerprint дала тот же отказ и с тех пор не изменились inputs, permissions, environment, provider state или evidence, повтор запрещён: он не является новым экспериментом. Следующий шаг должен менять гипотезу, input, capability, environment или способ проверки.

Исключения: provider прямо требует повтор по Retry-After/согласованной rate policy; операция read-only/idempotent; либо предыдущий receipt доказал, что запрос не был отправлен. Даже тогда не запускать конкурентные дубли.

### 36.2. Гипотезы и эксперименты

Каждый диагностический эксперимент формулирует:
- одну различимую гипотезу;
- ожидаемый наблюдаемый результат для каждого значимого исхода;
- exact input/version/route и evidence source;
- что изменится в плане при каждом результате.

Повтор того же теста без изменившихся условий или новой наблюдаемой информации не повышает знание и не создаёт новую задачу. Если тест не различает гипотезы, изменить тест, а не повторять его. Отвергнутая гипотеза остаётся исторической записью и не может «воскреснуть» без нового evidence.

### 36.3. Loop guards для разных уровней

- Tool loop: не вызывать один и тот же failing tool с идентичными аргументами без нового основания.
- Auth loop: не повторять login/refresh/permission request по кругу; исправление identity/grant должно быть подтверждено exact preflight.
- Operation loop: после неопределённого результата reconcile один logical request, не создавая новый operation key.
- Task loop: не плодить задачи с одинаковым intent/fingerprint; существующую task revise/continue.
- Hypothesis loop: не повторять недифференцирующий эксперимент.
- Goal loop: при стагнации primary metric возвращаться к causal model/guardrails, а не выпускать серию похожих tasks.
- Incident loop: повторяющийся impact получает новый incident instance, но не создаёт бесконечные одинаковые monitoring/restart tasks; нужен конкретный сигнал и recovery/containment action.
- Dependency loop: проверять полный DAG до task.create/revise и при cross-goal dependencies.
- Context loop: не перечитывать неизменившиеся документы бесконечно; после receipt/context revision получать только delta, когда это безопасно.

### 36.4. Без бесконечного polling

Не вводить фоновые polling loops, watchdogs или общий retry scheduler. Read/status checks выполняются по событию и по необходимости:
- после запуска операции — проверить receipt по нативному пути;
- при status UNKNOWN — один точный reconciliation pass по native ID;
- далее ждать авторитетного события/следующего внешнего сигнала или дать владельцу понятный blocker;
- повторные проверки допустимы только при новом provider receipt/event, истечении declared provider backoff или пользовательском запросе, а не через бесконечный tight loop.

Для monitoring/sustainment заранее задаётся содержательное окно и authoritative source; оно не означает, что MCP должен непрерывно опрашивать источник самостоятельно.

## 37. Минимальный reliability contract для consequential action

Перед необратимым/внешним write или другим значимым side effect кратко ответить на шесть вопросов:

1. Who / where? Какая точная identity/account/tenant и target resource?
2. Can do? Какое evidence подтверждает permission на именно эту операцию?
3. What exactly? Какой tool contract, input, version и precondition используются?
4. Duplicate safe? Есть ли idempotency/request identity и exact reconciliation/readback path?
5. How to prove? Какой authoritative receipt и domain signal докажет требуемый результат?
6. How to stop/recover? Что делать при timeout/partial success/cancel/rollback и где требуется owner decision?

Если ответ неизвестен, блокируется только соответствующий side effect, а не вся goal/task/session. Модель сохраняет UNKNOWN, источник и одно следующее разрешённое действие. Для безопасного чтения или локальной подготовки достаточно обычной проверки действующего tool contract; не переносить все шесть шагов на каждую harmless action.

## 38. Защита от переусложнения reliability

Добавление каждой новой защиты проходит проверку:
- какой наблюдавшийся failure mode устраняет;
- почему его нельзя закрыть существующим owner register, task/operation receipts, role claim, dependency DAG, component recipe или provider contract;
- кто и по какому сигналу заметит её пользу;
- не дублирует ли она источник истины;
- можно ли представить её derived validation/decision, а не новым persisted state/service;
- как избежать ручного обслуживания, таймеров, фоновых retries и ложных gates.

В частности, не добавлять отдельный auth registry/vault, universal capability broker, custom operation ledger, lock/lease manager, deadlock service, circuit-breaker service, retry queue, polling scheduler, incident monitor без event source, или новый набор task/operation statuses. Использовать:
- existing connector/account identity и owner-authorized grant flow;
- проверенные execution recipes + component records;
- native Task Launcher/provider request IDs, idempotency keys and receipts;
- текущий Task Register и DAG;
- существующий role claim/handoff;
- derived wait-for graph и компактные failure fingerprints;
- явные UNKNOWN + evidence refs.

Цель защиты — не обещать отсутствие всех отказов. Цель — локализовать точку отказа, не допустить опасного повторения, не удерживать ресурсы без пользы и всегда показывать безопасный следующий шаг.


## 39. Критерии приёмки отказоустойчивости, авторизации и завершения тупиков

Эти критерии продолжают 1–99. Они проверяют отсутствие опасных предположений и повторов, а не обещают, что внешние провайдеры не будут отказывать.

| # | Критерий |
|---:|---|
| 100 | Execution context отличает tool discovery, registration/schema, connector connection, principal identity, permission, target access, preconditions, provider acceptance, terminal outcome и domain readback. |
| 101 | Для consequential action permission evidence scoped по provider/endpoint, principal, account/tenant, action, resource, scopes и времени; account-level «доступ есть» не считается достаточным. |
| 102 | Secrets/tokens/cookies/private keys не попадают в memory, Worklog, task packet, component catalog или incident timeline; используются только safe identity refs. |
| 103 | Изменение account/tenant/provider/endpoint, expiry/revocation, auth denial или owner correction инвалидирует только затронутую проверку; implicit account fallback и silent scope escalation запрещены. |
| 104 | Auth/provider errors классифицируются по конкретной provider semantics и локализуются до действия/ресурса; 401/403/404/429/5xx не становятся без доказательств глобальным диагнозом. |
| 105 | Ошибка/timeout после возможной отправки side effect создаёт epistemic UNKNOWN, а не terminal failure/not-submitted; из UNKNOWN запрещён blind retry. |
| 106 | Один logical side effect сохраняет существующий request/idempotency identity между повторным чтением и reconciliation; потерянный ответ не создаёт новый ключ автоматически. |
| 107 | «Не найдено» очищает UNKNOWN только если provider lookup доказанно authoritative и его consistency semantics позволяют сделать такой вывод. |
| 108 | Cancel request/ack не означает остановку; требуется terminal provider receipt/readback для того же operation ID. |
| 109 | Provider terminal success не заменяет domain postcondition/readback; частичный side effect после terminal failure проверяется до retry. |
| 110 | Dependency DAG и derived wait-for graph выявляют прямые, транзитивные и cross-goal cycles по существующим task/resource/claim links. |
| 111 | Исполнитель не держит один exclusive resource, ожидая другой prerequisite/resource; role claim остаётся accountability, не общим mutex/lease. |
| 112 | Holder считается завершённым/освободившим ответственность только по authoritative terminal/handoff evidence, не по выдуманному TTL или возрасту сообщения. |
| 113 | Каждый blocker показывает exact edge/resource/permission, source, owner/action, signal for unblocking и возможность независимой работы. |
| 114 | При отсутствии READY work и безопасного действия MCP возвращает NO_ACTIONABLE_WORK + один точный blocker/next step; не создаёт искусственные задачи и не зацикливается. |
| 115 | Одинаковая попытка с теми же target/input/version/failure/environment/permission revision не повторяется без нового основания или provider-mandated backoff. |
| 116 | Диагностический эксперимент имеет различимую гипотезу, ожидаемый signal и решение, которое меняется в зависимости от результата; тот же недифференцирующий тест не повторяется. |
| 117 | Нет фоновых бесконечных retry/poll/watchdog циклов; reconciliation по exact native identity запускается по событию/запросу/явному provider backoff. |
| 118 | Архитектура не обещает exactly-once для provider без соответствующей idempotency/reconciliation capability; предел гарантии явно указан. |


### 33.4. Наблюдения об operation state не могут откатывать историю

Нормализованное состояние конкретной provider operation развивается только вперёд: UNKNOWN может быть разрешён авторитетным receipt; ACCEPTED может перейти в RUNNING или terminal; RUNNING может перейти в terminal; terminal observation не переходит обратно. Повторный receipt того же состояния допустим как дополнительное evidence.

Ошибка следующего status request (например, 401/403/timeout/404) не переписывает уже доказанный operation state. Это отдельный failure текущей проверки. Если позже появляется противоречащий authoritative receipt, он сохраняется как conflict для reconciliation, а не молча перезаписывает историю и не открывает retry.


| 119 | Наблюдения об одном provider operation монотонны: ACCEPTED → RUNNING → terminal; временная ошибка следующего status lookup не откатывает уже доказанное состояние. |
| 120 | Противоречащие authoritative receipts сохраняются как conflict для reconciliation; ни один из них не удаляется/переписывается и конфликт не разрешает новый side effect до выяснения. |


## 40. Технический доступ не равен полномочию владельца

Нельзя сводить право совершить side effect к наличию работающего token/account. Для consequential action должны одновременно выполняться три разных условия:
1. **Technical permission:** provider признаёт principal и разрешает конкретное действие над конкретным resource.
2. **Owner authority:** действие не запрещено current MUST и укладывается в явную цель/объём поручения/owner decision. Для действия, требующего отдельного согласия, должна существовать точная owner-origin ссылка на него.
3. **Task/goal authority:** действие входит в scope задачи и имеет goal_alignment/incident rationale; исполнитель не расширяет поручение на соседний resource или более широкий эффект.

Ни одно условие не заменяет другое. Provider permission не переопределяет owner MUST. Owner request не создаёт технический access grant. Наличие задачи не означает согласие на необозначенные необратимые side effects.

Используется текущий owner requirements register и точный source запроса/задачи; отдельный approval registry не создаётся. Явное согласие, уже содержащееся в конкретном owner task/request и покрывающее этот side effect, не нужно запрашивать повторно. Отдельное подтверждение нужно только когда scope действительно выходит за данное полномочие или текущая инструкция конфликтует/неясна.

## 41. Частично выполненный многошаговый workflow

Последовательность из нескольких внешних действий нельзя считать атомарной, если провайдер не предоставляет подтверждённую транзакцию. Один workflow может частично завершиться: шаг A создал объект, шаг B загрузил файл, шаг C не выполнился. Повтор всего workflow «с начала» способен создать дубликаты или перезаписать уже правильный результат.

Правила:
- перед первым side effect известны логический порядок шагов, postcondition каждого шага и receipt/readback, который подтвердит его результат;
- каждый шаг использует существующий task/attempt и native provider operation/request identity; собственного saga/operation store не добавлять;
- после сбоя по каждому предыдущему side effect читается точный terminal receipt и/или domain readback; proven-success steps не повторяются;
- следующий шаг выбирается только после разрешения предыдущего шага: VERIFIED_SUCCESS — перейти далее; NOT_SUBMITTED/REJECTED — допустимо исправить и повторить по правилам provider; RUNNING/UNKNOWN/partial effect — сначала reconcile; terminal failure с частичным эффектом — проверить компенсацию;
- если provider имеет реальную transactional API, использовать её; не имитировать атомарность последовательностью обычных вызовов;
- компенсация (delete/rollback/restore) сама является новым side effect: ей нужны своя техническая permission, owner authority, preconditions, request identity и readback. Компенсация может отказать или быть неполной, поэтому её нельзя называть rollback до domain verification;
- после recovery продолжать с первого неподтверждённого шага, не пересоздавая доказанные результаты.

Для необратимого шага до выполнения нужно знать, существует ли компенсация, её ограничения и кто вправе принять остаточный риск. Если компенсации нет, это явно фиксируется в design brief и может требовать owner decision до операции.

Эта модель использует existing Task/Attempt receipts и provider ledgers. Последовательность шагов — обычный deliverable/plan текущей задачи, не новый workflow engine.


| 121 | Technical provider permission, owner authority/current MUST and task/goal scope are independent requirements; any one missing blocks the relevant side effect. |
| 122 | A multi-step workflow resumes from the first non-success step after exact readback; previously verified successful side effects are not replayed. |
| 123 | Compensation/rollback is treated as a new side effect with its own technical permission, owner authority, request identity, preconditions and domain verification. |
| 124 | An idempotency key is reused only for the same logical intent and provider-compatible payload; a changed payload cannot reuse the old key. |
| 125 | UNKNOWN reports identify why evidence is unknown (not checked, unavailable, stale, ambiguous, conflicting or unobservable) without adding a parallel status/register system. |
| 126 | Provider permission failure does not globally disable unrelated actions; owner denial does not get bypassed by technical capability; task-scope mismatch does not get silently widened. |



## 42. Отказоустойчивое исполнение: окно агента — расходуемый worker, а не владелец задачи

**Исходное эксплуатационное допущение владельца:** типичное окно агента может работать примерно 5–20 минут и затем перестать отвечать, не сделать финальный report, не выполнить заключительные проверки или исчезнуть посреди действия. Это рабочая модель отказов, а не измеренный универсальный SLA. Архитектура не должна зависеть от того, какой из этих вариантов произошёл.

Главное изменение модели: **долгоживущая задача и её доказанный результат принадлежат durable task/receipt storage; окно агента владеет только временной попыткой исполнения.** Ни контекст модели, ни открытая вкладка, ни финальное сообщение окна не являются единственным местом хранения прогресса.

Смерть, закрытие, зависание или молчание окна:
- не переводит задачу в done, failed или cancelled;
- не отменяет доказанные checkpoints и provider receipts;
- не требует финального сообщения, handoff или освобождения ресурса умершим исполнителем;
- не обнуляет уже выполненные work units;
- не даёт следующему окну права повторять неизвестный внешний side effect;
- не мешает продолжать независимые READY задачи.

### 42.1. Четыре независимых объекта

Не смешивать:

1. **Task** — постоянный желаемый deliverable, его критерии, зависимости и связь с goal.
2. **Execution attempt** — ограниченная по времени попытка конкретного окна; попыток у одной задачи может быть сколько угодно.
3. **Durable checkpoint** — проверяемая точка прогресса, уже сохранённая вне окна.
4. **Provider operation** — внешняя операция, которая может продолжаться после смерти окна и имеет собственный native request/operation ID.

Attempt может исчезнуть; task, committed checkpoint и provider operation от этого не исчезают. Финальный report — удобное резюме, но не транзакция, не commit и не источник истины.

### 42.2. Прогресс сохраняется порциями, а не в конце окна

Большую работу нужно делить на **осмысленные resumable work units**, соразмерные acceptance criteria и независимой проверке. Не создавать отдельную Task на каждое мелкое действие: work unit — часть deliverable/checklist текущей задачи, а не новый workflow engine.

Для каждого значимого work unit исполнитель:
1. читает последний durable checkpoint и проверяет, что его входные версии/артефакты ещё актуальны;
2. до consequential side effect фиксирует точный intent, preconditions и logical request identity в существующем Task/attempt event path;
3. выполняет ограниченную порцию работы;
4. сохраняет результат в общем долговечном месте (уже существующий shared artifact store, Git commit/branch, PostgreSQL или authoritative provider storage), а не только в scratch текущего окна;
5. делает readback/hash/receipt check и добавляет checkpoint, ссылающийся на точный artifact/evidence ref, unit ID, task revision и attempt ID;
6. продолжает со следующего unit.

Checkpoint считается durable только если artifact доступен следующему окну и проверка его содержимого прошла. Текст «сделано», локальный файл без передачи, незакоммиченный dirty diff, обещание «проверю в конце» и heartbeat checkpoint не являются.

**Интервал:** checkpoint на каждой законченной смысловой порции и непосредственно до/после side effect; для длительной порции — ориентир не оставлять больше 1–2 минут новой невосстановимой работы. Это ограничивает объём повторного труда при окне 5–20 минут, но не вводит периодический timer. Для операций, которые нельзя дробить, сначала сохраняется план/intent, затем используется native resumable operation и её receipt.

Если окно умерло между внешним действием и checkpoint, следующий исполнитель сверяет provider receipt и domain readback. Если эффект доказан, он может сформировать недостающую checkpoint-ссылку на уже существующий результат; если эффект UNKNOWN, он не повторяет действие. Дублировать сам результат ради того, чтобы «восстановить checkpoint», нельзя.

### 42.3. Передача исполнения и защита от воскресшего старого окна

Одного отсутствия heartbeat недостаточно: окно может быть медленным, потерять канал или продолжать внешнюю операцию. Но ожидание сообщения от умершего окна также недопустимо. Нужна минимальная защита от двух параллельно действующих исполнителей.

**Сначала используется уже существующий Task/Task Launcher claim, exact request/job ID, task revision и workspace/operation guards.** Не вводить отдельный execution generation/fencing field, если эти механизмы уже обеспечивают single-writer для одного target. Новую монотонную generation можно рассматривать только после runtime-аудита, если обнаружен конкретный stale-writer defect, который существующая claim/receipt/expected-HEAD защита не покрывает; это не предпосылка для обычного resume.

- task.start использует текущую task revision и штатный native claim/Launcher request identity; если в существующем backend уже есть атомарный claim/CAS — использовать его без второго механизма.
- Обычный start разрешён, когда предыдущая попытка имеет authoritative terminal receipt.
- Takeover использует существующие task/role claim, exact operation receipt, same-worktree identity и DevCoveer expected_head/expected_workspace_digest там, где они уже поддерживаются. Старому окну запрещается новый side effect на том же target, пока другой исполнитель ведёт этот target. Не создавать общий lock/lease. Если audit докажет, что поздний stale write реально проходит сквозь эти границы, добавить только узкую server-side compare-and-swap защиту на этот конкретный write path.
- Каждый checkpoint/action сохраняет exact task revision, attempt/job/request ID и target identity в существующем receipt/event path. Существующий backend guard/expected-head используется на серверной границе; prompt не считается fencing.
- Одновременные takeover выполняются через существующую атомарную семантику claim/revision, если она доступна. Не заявлять, что гонка закрыта, если такая гарантия runtime не проверена; пока не проверена — не запускать два overlapping writes в один target, но остальные workstreams продолжаются.
- Передача не требует того же model/window/account identity. Новый executor может быть другой моделью/сессией, если её capability, provider identity, permissions и role charter подходят.
- Role claim остаётся обозначением ответственности/capability, а не mutex. Защита одного task write path опирается на текущую task revision/claim, same-target ownership и существующий workspace/provider guard.

**Нельзя выдавать fencing за работающую гарантию, пока existing write guards не проверены на всех consequential paths.** Если внешний connector/API вызывается напрямую и обходит task/workspace/provider guard, этот конкретный target остаётся без overlapping writes до terminal proof; независимые milestones продолжаются. Не вводить новую generation только ради теоретического stale-writer случая.

### 42.4. Что происходит с уже отправленными операциями

Новый current task revision/claim и expected-head guard ограничивают поздние записи в тот же target там, где такие проверки уже существуют; они не могут магически отменить запрос, который уже ушёл провайдеру.

Поэтому successor до повторения side effect:
- читает exact native operation/request ID из Task/Launcher/provider receipts;
- принимает последнее authoritative state, не откатывая его из-за нового timeout/status-read failure;
- если operation RUNNING — присоединяется к тому же operation или продолжает независимую часть задачи;
- если UNKNOWN — делает bounded reconciliation, без нового request ID и blind retry;
- если terminal success — делает domain readback и засчитывает уже выполненный шаг;
- повторяет только после доказанного NOT_SUBMITTED/rejection либо terminal failure с проверенным отсутствием partial effect и только с тем же logical intent/idempotency semantics.

Если окно умерло после отправки запроса, но до сохранения operation ID, используется имеющийся provider/Launcher request identity и точный target/time/intent для поиска. Если authoritative lookup не существует или retention истёк, результат остаётся UNKNOWN; эта неопределённость ограничивает только конфликтующий side effect.

### 42.5. Автоматически подхватывает следующий подходящий исполнитель

task.next/task.get должны отличать:
- новую READY задачу;
- resumable task после terminal attempt;
- task, где прежний executor потерян и existing current claim/workspace/provider guards позволяют безопасно продолжить тот же target;
- task, ожидающую конкретную provider operation;
- task, где takeover write пока небезопасен из-за неразрешённой exact provider operation или отсутствия доказанной target-level single-writer защиты.

Resume packet содержит только нужный continuation context:
- measurable goal/outcome, criteria и task alignment;
- актуальные MUST/SHOULD/MAY и текущие revisions;
- последнюю task revision и attempt/request identity;
- checkpoints с artifact refs и verification status;
- последнюю незавершённую work unit;
- exact operation IDs/status/evidence, partial effects и UNKNOWN reasons;
- актуальные dependencies, blockers, component versions и active incidents;
- следующее безопасное действие и явно запрещённый повтор.

Нельзя требовать от successor перечитать всю историю проекта, ждать финального handoff или повторно выполнять завершённые units. Полная история остаётся доступной по ссылкам, но packet начинает с последнего доказанного состояния.

Кандидат на takeover выбирается по capability и реальной доступности permission, а не по тому, кто был предыдущим исполнителем. Если прежняя роль/identity недоступна, ищется другой подходящий executor. Если подходящего нет — один точный capability/auth blocker; не устраивать ping-pong между ролями и не создавать дублирующие задачи.

### 42.6. Завершение задачи не зависит от финальной активности окна

Все acceptance criteria должны быть проверяемы по durable artifacts/receipts. Их нельзя оставлять как «исполнитель должен не забыть сделать в конце».

- task.complete принимает доказательства по каждому обязательному критерию, с exact refs и актуальными revisions.
- Backend выполняет доступные структурные проверки; независимый verifier/reviewer может проверить смысловые и domain criteria.
- Если исполнитель написал «готово», но не приложил доказательства, задача остаётся open/resumable. Это не terminal failure и не повод создавать дубликат.
- Если executor успел сохранить все результаты, но умер до итоговой проверки/report, следующий подходящий verifier проверяет существующие результаты и завершает задачу без повторного исполнения.
- Если verifier тоже умер, его проверка может быть повторно назначена; evidence и уже подтверждённые критерии сохраняются.
- Goal outcome всё равно проверяется отдельно по authoritative metric/acceptance; количество попыток, окон и checkpoints не считается прогрессом цели.

### 42.7. Повторные смерти, отсутствие прогресса и защита от циклов

Количество попыток не должно иметь маленький искусственный предел: при случайных смертях окон следующая попытка обязана продолжать task, а не требовать owner intervention. Но бесконечное повторение того же неразбиваемого шага — отдельный дефект.

Правило антизацикливания:
- сравнить checkpoint position до и после каждой прерванной попытки;
- если два последовательных прерывания оставили тот же checkpoint и тот же work unit, следующий resume packet требует изменить способ исполнения: уменьшить unit, вынести длительную работу в native resumable operation, сменить подходящего executor/runtime или выявить конкретную внешнюю зависимость;
- третья одинаковая попытка без изменения плана не считается разумным автоматическим продолжением;
- при появлении нового checkpoint/receipt нормальное продолжение разрешено независимо от числа предыдущих попыток.

Два прерывания — диагностический порог для re-plan, а не глобальный лимит retries. Он не должен блокировать безопасное продолжение после реального прогресса.

### 42.8. Необходимые изменения в текущем MCP surface

Не создавать отдельный Worker Registry, lease manager, heartbeat service, checkpoint database, retry queue, watchdog или workflow engine. Использовать текущие Task Register/Task Launcher, append-only task/memory journal, shared artifact storage и native provider ledgers.

Используются существующие операции и receipts:
- task.start: текущий claim/task revision + exact Launcher request/job identity; отдельный generation field не обязателен.
- task.checkpoint: один append в существующий Task event/journal path с durable artifact/readback ref; отдельная checkpoint database/tool не создаётся, если текущего append хватает.
- task.next/task.get: возвращают resumable continuation packet, не требуют прежнее окно или финальный handoff.
- task.complete: проверяет criteria/evidence независимо от закрытия окна.
- side effects: используют уже существующие provider idempotency/request IDs, task claim, same-target ownership и expected_head/workspace guards. Любой новый fence допустим только после доказанного обхода этих механизмов.

Heartbeat может помогать обнаружению проблем, но не является checkpoint, proof of death, unlock signal или источником прогресса. Отдельный scheduler/watchdog не нужен: takeover происходит при следующем нормальном task.next/task.start, когда есть доступное окно.

### 42.9. Границы гарантии и условия реального внедрения

При durable task/artifact storage, используемых native task/Launcher claims, exact provider idempotency/receipts, target-level workspace guards и доступном reconciliation смерть любого числа отдельных окон не теряет уже committed progress и не завершает задачу сама по себе. Следующий подходящий исполнитель может многократно подхватывать её с последнего проверенного unit.

Нельзя честно обещать абсолютное завершение, если одновременно недоступны durable storage, все подходящие исполнители, authoritative provider lookup или существующая target-level single-writer protection. В этих случаях задача сохраняет доказанный прогресс, показывает точный UNKNOWN/blocker и не делает опасный повтор. Результат не объявляется достигнутым без outcome evidence.

**Runtime WATCH:** пока не подтверждены точные single-writer guarantees существующего task claim/workspace guards на всех consequential write paths, доступность артефактов следующему окну и provider lookup/retention. Отдельная execution generation не считается обязательным implementation prerequisite.

| # | Критерий архитектурной приёмки |
|---:|---|
| 127 | Task outcome и durable progress не привязаны к жизни, финальному сообщению или локальной памяти конкретного окна. |
| 128 | Execution attempt отдельно идентифицирован и может завершиться без перевода Task в done/failed/cancelled. |
| 129 | Checkpoint ссылается на durable artifact и readback evidence; ephemeral scratch/summary/heartbeat не считается сохранённым результатом. |
| 130 | Work units соответствуют проверяемым частям deliverable; долгие units уменьшаются при повторной потере прогресса, но task не дробится на бессмысленные микро-задачи. |
| 131 | Перед side effect и после существенного unit сохраняются intent/receipt/checkpoint refs, так что successor находит точную последнюю безопасную границу. |
| 132 | task.start использует существующий атомарный claim/revision/Launcher identity, если он имеется; не добавляет отдельное generation поле без доказанного stale-writer отказа. |
| 133 | Heartbeat/возраст окна сами по себе не доказывают смерть и не разрешают takeover write path. |
| 134 | Takeover перекрывает stale writes существующими server-side task/Launcher/workspace/provider guards; prompt-only координация не считается защитой. Новый fence добавляется только после конкретного runtime evidence, что текущие guards пропускают stale write. |
| 135 | Старое окно не может начать overlapping side effect или перезаписать канонический артефакт в том же target; используется существующий claim/expected-head/provider request identity, без обязательной отдельной generation. |
| 136 | Уже отправленная операция не считается остановленной fencing: successor сначала сверяет exact provider/Launcher receipt и domain effect. |
| 137 | Если текущие native claim/expected-head/provider guards не подтверждены, безопасный режим — no overlapping write для этого target + read-only reconciliation; другие независимые tasks продолжаются. |
| 138 | Resume packet содержит последний durable checkpoint, незавершённый unit, partial effects, current directives, blockers и exact operation IDs; финальный handoff необязателен. |
| 139 | Подходящий successor может быть другой моделью/окном/ролью при наличии требуемых capabilities и permissions; прежняя identity не закрепляет задачу. |
| 140 | Несколько последовательных смертей не удаляют checkpoints и сами по себе не исчерпывают разрешение продолжать задачу. |
| 141 | Две последовательные прерванные попытки без продвижения по тому же unit запускают re-segmentation/strategy change, а не третий идентичный blind retry. |
| 142 | task.complete определяется criterion evidence и может быть вызван successor/verifier; отсутствие final report не является blocker. |
| 143 | Поздний final report или write с устаревшей task revision/HEAD не перезаписывает актуальный Task/Goal/target; применяется существующая revision/expected-head guard. |
| 144 | Provider ACCEPTED/RUNNING/UNKNOWN после смерти окна не порождает duplicate operation; используется reconciliation и исходный logical request identity. |
| 145 | Goal metric/acceptance остаётся независимой от числа окон, попыток, checkpoints и task completion events. |
| 146 | Если write path обходит существующий claim/expected-head/idempotency mechanism, takeover write ограничивается только этим target до terminal proof; остальные milestone/task workstreams продолжаются. Исправление обхода допустимо только при подтверждённом runtime failure. |



### 42.10. Когда подхватывать молчащую задачу: stale candidate без ложного «доказательства смерти»

В следующем обычном task.next вычисляется, требует ли текущая attempt takeover. Это **derived candidate**, а не persisted task state и не lease expiry.

Учитываются:
- время последнего durable checkpoint / содержательного task event;
- ожидаемая длительность текущего work unit;
- наличие provider/Launcher operation, чей native receipt всё ещё показывает реальный прогресс;
- последняя попытка, task revision и native Launcher/request identity.

Для обычного bounded unit начальный ориентир — около 5 минут без нового durable-прогресса. Это выбранный для моделирования стартовый порог относительно указанного владельцем окна 5–20 минут, а не универсальная константа. Для явно долгой work unit используется её ожидаемая длительность и native resumable operation. Heartbeat может дополнять картину, но не заменяет durable progress.

task.next показывает «TAKEOVER_CANDIDATE: no durable progress for N; current window death not proven», а не «agent dead». Это позволяет следующему окну быстро подхватить зависшую задачу. Takeover одного write target допускается через existing task claim/revision и target-level guards; если они не обеспечивают single-writer, новое окно не делает overlapping write до exact terminal receipt, но продолжает независимую работу.

Если native operation имеет актуальный RUNNING/progress receipt, successor присоединяется к ней вместо запуска дубликата или fencing её владельца. Если старое окно физически ещё считает/читает, но давно не сохраняет progress, его поздние task/artifact writes должны отсекаться существующими revision/expected-head guards. Если такой guard отсутствует, этот же target не получает конкурентного writer; другие target/tasks не блокируются.

Порог не запускает ничего сам по себе: никаких cron, poll loop или watchdog. Он оценивается при обычном task.next/task.get и может быть скорректирован по измеренной длительности work units.

| 147 | task.next вычисляет stale takeover candidate по durable-progress age и expected unit duration; это suspicion, не доказательство смерти. |
| 148 | Начальный ориентир 5 минут без durable progress применяется только к обычным bounded units без advancing native operation; длительные units учитывают свой expected duration. |
| 149 | Active native operation с подтверждённым progress приводит к attach/reconcile, а не к duplicate start или преждевременному takeover. |
| 150 | Если existing claim/workspace/provider guards подтверждённо исключают overlapping write, successor может подхватить молчащую attempt без ожидания final report; отдельная generation не обязательна. |
| 151 | Stale threshold не создаёт scheduler/watchdog и не меняет task state; это derived candidate, рассчитанный по запросу task.next. |



## 43. Ценность каждой исполнительской попытки: не просто прочитать и исчезнуть

Короткое окно (обычно 5–20 минут по эксплуатационному допущению владельца) не должно быть потрачено только на bootstrap, чтение истории или повторный status polling. task.start должен возвращать **execution slice**: один конкретный результативный work unit, его ожидаемую ценность, связь с goal criterion, first action, нужные источники/инструменты, checkpoint/evidence и безопасное условие остановки.

### 43.1. Что считается результатом окна

Для штатно завершившейся попытки в существующем task/attempt event path должен быть виден хотя бы один outcome:

- TASK_DELIVERED — задача/критерии выполнены с точными evidence refs;
- VERIFIED_PROGRESS — закончена и проверена часть задачи, сохранён durable artifact/checkpoint;
- TASK_CREATED_OR_REVISED — реальная новая работа обнаружена по gap/problem/criterion, прошла duplicate check и получила goal_alignment;
- REVIEW_FINDINGS_RECORDED — ревью закончено; findings и verdict записаны, target task при необходимости возвращена на доработку;
- PRIORITY_DECISION — задачи просмотрены на фоне цели/документов/метрик, есть обоснованное изменение порядка либо подтверждённая причина сохранить текущий порядок после реальной проверки;
- BLOCKER_ADVANCED — блокер устранён либо его точная причина доказана, подготовлен конкретный unblock path/owner decision, независимая работа не простаивает;
- VERIFIED_NO_ACTION — authoritative evidence показывает, что outcome уже достигнут или дальнейшее действие не требуется/небезопасно.

**Не являются самостоятельной ценностью:** bootstrap, чтение GitHub/документов или memory, heartbeat, список просмотренных tools, status polling, общие рассуждения, memory append без результата задачи. Это вспомогательные операции, а не конечный вклад.

Необходимо различать полезный прогресс и ложную активность. «Прочитал 12 документов» не считается contribution, пока это не превратилось в решение, review, task revision, durable finding, устранённый blocker или evidence-backed no-action.

### 43.2. Как не блокировать работу строгим close protocol

Не добавлять отдельный window.close, work.done, mandatory handoff, supervisor или второй журнал. В штатном порядке contribution записывается через уже существующий task/attempt receipt или task event и ссылается на артефакт. При abrupt death запись может отсутствовать; correctness и continuity строятся на последних committed checkpoints/receipts, не на посмертном отчёте.

Если окно пытается закончить нормальную работу без contribution, MCP должен показать, что реально изменилось и чего ещё не хватает; пустой отчёт не закрывает попытку как полезную. При мгновенной смерти до первого полезного события гарантировать contribution невозможно — это физическая граница системы. Поэтому execution slice должен быть узким, а первый low-risk substantive action должен идти сразу после минимального bootstrap, не после длинного чтения всего корпуса.

task.start по возможности возвращает expected_contribution и first_action. task.checkpoint, task.revise, task.complete или существующий attempt receipt материализует результат. Новый объект WindowValue не нужен.

### 43.3. Продолжение задачи vs завершение отдельной попытки

Task может длиться несколько окон, но каждое нормальное окно должно приносить один проверяемый вклад. Успешный takeover не является самостоятельным вкладом; полезно то, что successor сделал после него. Вкладом может быть часть реализации, проверенный finding, создание обоснованной follow-up task, ревью с результатом или изменение приоритетов на основании новых данных.

Если в течение окна нет готового deliverable, агент должен:
1. найти безопасный и независимый work unit (например, подготовить/проверить prerequisite);
2. либо сделать содержательный review/приоритизацию и устранить обнаруженный backlog gap;
3. либо доказательно локализовать blocker и сформировать конкретный unblock action;
4. только если outcome уже достигнут/нет дальнейшей нужной работы — дать VERIFIED_NO_ACTION.

Не создавать пустую задачу только ради отчёта. Если причина отсутствия работы — отсутствие permission/owner decision, показать ровно это, не гонять окна по кругу.

## 44. Review и возврат на доработку: почему задача вернулась, должно быть видно из её тела

Отдельный Comments service/API не нужен. Рекомендуемый canonical путь — append-only **Review & rework history** внутри новой revision тела существующей Task через task.revise. Если Task Register уже имеет native comments, их можно использовать дополнительно, но архитектура не требует новый comment store, таблицу или tool.

Каждый review результат сохраняет:
- exact target task ID + reviewed task revision/commit/artifact;
- reviewer role/window и timestamp/source;
- verdict: accept / revise / reject / inconclusive;
- finding ID или устойчивую локальную ссылку; severity;
- criterion/owner requirement, expected result и observed result;
- точный evidence ref и location;
- consequence/impact;
- concrete requested change (не «исправить замечания», а что именно);
- recheck instructions и acceptance condition;
- связанные follow-up task IDs, если нужен отдельный кусок работы.

Для revise:
1. review task завершается с findings и evidence;
2. target task остаётся той же задачей и получает новую revision, где body содержит reviewer summary, все actionable findings, конкретные правки и критерии перепроверки;
3. target persisted status возвращается в open; blocked/ready вычисляется по dependency;
4. новая задача не создаётся, если речь о продолжении того же deliverable. Новую linked task создают только для самостоятельного независимого результата, которого нельзя чисто включить в исходный scope;
5. повторный reviewer видит предыдущие findings и их resolution state, не начинает ревью с пустого листа.

Таким образом, исполнитель и следующий reviewer понимают не только, что задача вернулась, но **почему именно**, что требуется изменить и как будет проверено исправление. Старые формулировки не удаляются.

Два последовательных возврата по одному и тому же finding без нового evidence — сигнал пересмотреть формулировку задачи, критерий, reviewer interpretation или подход. Третий идентичный возврат не выполняется автоматически: назначается независимый adjudication/Goal Prioritizer и при необходимости owner decision. Это диагностический предел повторения одного и того же feedback, а не ограничение числа нормальных ревизий.

## 45. Приоритизация цели и задач: одна accountability, не новый отдел

Задачи не должны получать приоритет только при создании и навечно оставаться в старом порядке. Нужна ясная ответственность за целостный task board.

В RKB pilot эту ответственность несёт **Global Driver** в рамках уже существующего charter. Для другого проекта MCP назначает goal prioritization одной из имеющихся accountabilities; это не обязательная пятая роль, не отдельный постоянный агент и не новый registry.

При meaningful prioritization checkpoint ответственная роль смотрит:
1. goal statement, measurable outcome, metric baseline/current/target/gap/trend и acceptance criteria;
2. действующие MUST/SHOULD/MAY и новые owner corrections;
3. canonical project docs/architecture/roadmap и источники изменений;
4. все задачи выбранной цели: status/readiness/dependencies, priority rationale, age, acceptance coverage, review returns, attempts/checkpoints и evidence;
5. связанные Problems/Hypotheses, Components и active Incidents;
6. текущие blockers, доступные capabilities/roles и фактическую пропускную способность.

Приоритеты остаются понятными P0–P3:
- **P0:** актуальная угроза безопасности/данным/production или критический немедленный blocker;
- **P1:** ближайший критический путь к измеримому outcome, обязательный критерий или разблокировка нескольких важных задач;
- **P2:** обычный полезный путь к критериям и prerequisites;
- **P3:** необязательное улучшение, уборка, отложенная оптимизация.

Это качественная оценка с короткой причиной, а не скрытый числовой score. Readiness — отдельная ось: blocked P0 не маскируется как ready; приоритетным может быть его конкретный unblock prerequisite. task.next выбирает среди READY задач, а blocker summary показывает критические blocked items.

Переоценка происходит при реальном изменении фактов: новая metric observation, owner directive, incident severity/impact, completion/cancellation dependency, новый review finding, снятие blocker, изменение scope/target или обнаружение устаревшей документации. Если ничего значимого не изменилось, task.next использует текущие приоритеты; нельзя менять их при каждом открытии окна. Каждое изменение хранит rationale + evidence/source + prior/new priority в task revision.

Responsibility за приоритизацию не превращает её в gate: если Goal Prioritizer недоступен, существующий подтверждённый порядок продолжает работать; P0/security/MUST изменения всё равно учитываются по authoritative evidence. Другие исполнители могут брать READY задачи по текущим приоритетам, не ожидая отдельного заседания.

## 46. Память мотивирует и ускоряет работу, но не заменяет GitHub и первоисточники

Уточнение к 5.4:

- При старте goal/task MCP показывает до 1–3 memory hits, привязанных к точной цели, критерию, роли и типу работы. Каждый hit объясняет «что уже известно / чем поможет / что перепроверить», а не просто выводит similarity score.
- При обнаружении того же известного blocker/ошибки MCP показывает прошлую причину и успешный или отвергнутый путь; исполнитель обязан сопоставить preconditions, а не повторять операцию вслепую.
- Если memory hit ссылается на GitHub document/code/PR, актуальный branch/HEAD и точный источник всё равно открываются для задачи, затрагивающей этот материал. Memory экономит поиск, но не доказывает актуальность source.
- По завершении содержательного вклада MCP предлагает короткий append, когда появилось reusable knowledge: новая подтверждённая процедура, причина отказа, lesson, interface/contract, decision rationale или source map. Запись должна иметь applicability, provenance, source ref (repo path + commit SHA / artifact / receipt), freshness и ограничения.
- Если запись только дублирует уже доступный документ, memory вместо документа не обновляется. Документ изменяется в GitHub; память может получить краткий указатель на новую revision, чтобы следующее окно быстрее нашло её.
- Memory-only activity, чтение и количество записей не считаются прогрессом goal/task. Качество памяти видно по использованным релевантным hit, уменьшению повторного расследования и корректному устареванию ссылок, а не по объёму корпуса.

## 47. Сходимость к результату: ограниченные циклы, а не вечный backlog

Goal может быть долгоживущим, но путь достижения результата не должен превращаться в бесконечную генерацию похожих задач.

### 47.1. Цикл достижения результата

Используется уже существующий goal/task lifecycle:

measure gap → prioritize READY work → execute a small outcome slice → verify → update evidence/metrics → reprioritize only on changed facts → repeat

У каждого значимого цикла есть:
- критерий/metric gap, который он закрывает;
- небольшой ожидаемый outcome и проверяемые acceptance;
- текущая приоритетная последовательность задач;
- доказательство, что предыдущая работа сдвинула критерий, leading indicator, blocker или quality guardrail;
- условие завершения/перепланирования.

Не добавлять отдельные Iteration/Sprint entities. Это checkpoint-и в существующих goal.review, task revisions и metric observations.

### 47.2. Триггеры перепланирования и прекращения повторов

- Две последовательные execution attempts без продвижения по одному work unit — re-segmentation/change of approach, не третий идентичный retry.
- Два возврата на доработку по одному и тому же finding — independent adjudication и исправление критерия/brief/approach; третий идентичный review return без новой evidence запрещён.
- Стагнация primary metric/leading indicator оценивается по milestone/debug-run iterations и заранее заданному observation window; число завершённых Tasks само по себе не запускает stop/replan. Использовать текущую engineering/run evidence из раздела 54.
- Новая задача создаётся только для конкретного uncovered criterion, blocker, validated problem/hypothesis, incident, review finding или обязательной политики. Duplicate intent обновляет существующую задачу.
- Когда primary outcome и обязательные критерии доказанно выполнены, goal достигает achieved, даже если необязательные P2/P3 задачи ещё открыты. Их закрывают/отменяют/переносят по отдельному rationale; нулевой backlog не является критерием успеха.
- Если доказательств достижения нет, но ни одна гипотеза не продвигается, Goal Prioritizer фиксирует конкретный replan/owner decision. Не генерировать задачи ради сохранения активности и не оставлять агентам бесконечную задачу «улучшать ещё».

### 47.3. Не превращать диагностические пороги в бюрократические лимиты

Два no-progress attempt и два одинаковых review return остаются диагностическими сигналами. Счётчик завершённых задач не применяется: смена подхода привязана к отсутствию новых evidence/движения по milestone и реальным debug-run boundaries. Любое новое доказательство или изменившееся условие меняет следующий шаг.

| # | Критерий архитектурной приёмки |
|---:|---|
| 152 | Штатно завершаемая attempt оставляет один проверяемый task/goal contribution из определённого набора; bootstrap, memory read, heartbeat и polling не засчитываются самостоятельно. |
| 153 | task.start выдаёт узкий execution slice, expected contribution и первый содержательный шаг; длительный контекстный обзор не подменяет работу. |
| 154 | Contribution ссылается на task/attempt event, artifact, review finding, task revision или source evidence; отдельный Window Value Register/close service не создаётся. |
| 155 | При abrupt death до final report остаются прежние durable checkpoints; отсутствие закрывающего сообщения не блокирует successor. |
| 156 | review revise/reject имеет точные finding/criterion, observed-vs-expected, evidence/location, requested change и recheck acceptance. |
| 157 | Причина возврата задачи хранится в append-only revision тела самой Task; отдельная Comments subsystem не обязательна. |
| 158 | Возврат на доработку сохраняет task ID и prior review history, открывает новую revision и status=open; дубликат той же задачи не создаётся. |
| 159 | Повтор двух одинаковых rework returns без нового evidence требует independent adjudication/replan; бесконечный одинаковый review ping-pong запрещён. |
| 160 | Goal-level prioritization закреплена за существующей accountability (Global Driver в RKB pilot); отдельная постоянная роль/service не обязательна. |
| 161 | Prioritizer проверяет goal metric/criteria, owner directives, canonical docs, полный task board, dependencies, reviews, incidents и blockers. |
| 162 | Priority rationale и evidence source сохраняются в новой revision; изменения приоритета запускаются значимыми изменениями фактов, а не каждым новым окном. |
| 163 | Priority (P0–P3) не смешивается с readiness; blocked P0 не запускается как READY, а конкретный unblock task может получить соответствующий priority. |
| 164 | Если prioritizer недоступен, текущие валидные приоритеты продолжают действовать; review role не становится глобальным bottleneck. |
| 165 | Memory hits в bootstrap/task packet объясняют практическую пользу и ведут к exact source refs; agent prompt мотивирует проверять и переиспользовать их. |
| 166 | Memory append предлагается после reusable evidence/findings; memory read/write сами по себе не считаются выполнением задачи/достижением goal. |
| 167 | Memory сохраняет provenance/достоверность/применимость; GitHub docs/code/PR и первичные runtime sources остаются каноническими и проверяются на актуальной revision. |
| 168 | Task creation/complete/review используют текущий task register и canonical source evidence; memory не заменяет документные или code changes. |
| 169 | Две попытки без продвижения по тому же unit вызывают re-segmentation/change of approach, а не идентичный blind retry. |
| 170 | Три последовательные завершённые задачи без primary metric или выбранного leading-indicator progress запускают causal review и остановку похожего task spam. |
| 171 | Два повторных возврата по одному finding вызывают adjudication/brief revision; одинаковый третий return без новой evidence не допускается. |
| 172 | Task factory создаёт работу только из конкретного goal gap/problem/hypothesis/incident/review/policy; дубликаты обновляют существующую задачу. |
| 173 | Доказанное достижение goal не блокируется остатком необязательного backlog; outcome/criteria, а не нулевое число задач, определяют achievement. |
| 174 | После достижения цели остаточные задачи получают explicit keep/cancel/re-scope rationale, а не запускаются автоматически по инерции. |
| 175 | Replan thresholds являются диагностическими signals, не timers/global retry ceiling и сбрасываются при реальном progress/new evidence. |



## 48. Инженерная декомпозиция цели на вехи, компоненты и доказуемую цепочку поставки ценности

### 48.1. Развести пять разных понятий

Предыдущая модель слишком сближала запуск окна и итерацию. Теперь различать:

1. **Goal** — конечное изменение продукта/системы и его authoritative outcome evidence.
2. **Milestone** — инженерно законченная capability/value slice, которая является существенной частью пути к Goal и имеет свои acceptance criteria.
3. **Task** — ограниченная работа, создающая конкретный artifact, изменение, эксперимент, проверку, документацию или новую обоснованную задачу.
4. **Agent window / execution attempt** — временный исполнительский процесс, который может умереть в любой момент и не обязан завершать Task.
5. **Engineering iteration** — цикл: observe → hypothesis → smallest change/experiment → local checks → real target-runtime debug run → terminal evidence/output readback → next conclusion/change.

Открытие окна, чтение контекста, heartbeat, commit или локальные тесты сами по себе не являются engineering iteration и не доказывают движение к Goal. Несколько окон могут составлять одну инженерную итерацию; одно окно может завершить одну итерацию, если успело получить и проверить реальный run result.

### 48.2. Как представить Milestones без отдельного сервиса и второго backlog

Milestone — структурированная секция в versioned Goal decomposition/architecture artifact, а не новый runtime service, очередь или обязательная отдельная таблица. Группировка задаётся существующими acceptance criterion refs; Tasks ссылаются на те же criterion refs через уже имеющийся goal_alignment. Dependencies — существующий task DAG.

Каждая milestone-секция содержит:
- **Value/capability:** какую работающую способность или доказанную предпосылку получит продукт/следующая milestone;
- **Consumer:** кто/какой следующий компонент реально использует этот результат;
- **Deliverable:** точный artifact (CLI, module, plugin, notebook, docs, config, deployed route, verified data/output);
- **Criteria:** наблюдаемые acceptance criteria, включая негативные ограничения/guardrails;
- **Composition:** exact reusable component versions, adapters/contracts/data flow и justified new code;
- **Dependencies:** какие другие milestone criteria/tasks должны быть закрыты до неё;
- **Cross-cutting constraints:** auth/identity, размер артефакта, runtime/version, ресурсный бюджет, security/data boundary, provider/launcher limits, restore/rollback/observability;
- **Accountability:** одна ответственная роль за результат milestone, исполнители по capabilities и verifier;
- **Verification ladder:** локальный distinguishing test, integration test и реальный target-runtime debug run там, где capability зависит от runtime;
- **Run recipe:** exact target/runtime/kernel/service, tested artifact/source revision, безопасный вход/fixture, expected observable, operation/request identity, exact log/output/receipt readback и критерий успеха/отказа;
- **Next consumer/milestone:** какая следующая часть решения становится реально исполнимой после принятия этой.

Milestone принимается не по статусу или числу выполненных Tasks. Для runtime-dependent capability нужен exact successful debug run + output/domain readback. Для чисто документной/архитектурной capability достаточно проверяемого canonical artifact и независимого acceptance; не надо притворяться, что для неё требуется Kaggle launch.

**Не добавлять** отдельный milestone.status, milestone queue, milestone scheduler, iteration registry, run planner service, отдельный milestone tool или milestone_id в каждую Task, пока существующей Goal criterion mapping + task DAG достаточно. Состояние milestone вычисляется по evidence связанных criterion refs и run receipts. Если later runtime audit покажет, что criterion refs не позволяют получить такую связь, расширять существующий Goal/task record минимально; не создавать параллельный регистр.

### 48.3. Обязательная декомпозиция — один раз, с точечным пересмотром по существенным фактам

При активации большой/многокомпонентной цели назначенный Solution Architect/Decomposer готовит:
1. outcome/value chain;
2. компонентную карту и существующие reusables/patterns;
3. milestone graph с acceptance и run boundary;
4. зависимости и критический путь;
5. перечень важных NFR/ограничений/бюджетов;
6. первую ближайшую runnable slice;
7. план реальных debug runs, начиная с минимального end-to-end vertical slice;
8. риски, hypotheses и самый дешёвый experiment по каждому критическому UNKNOWN.

Полную декомпозицию не нужно вылизывать до начала любой работы: строится достаточно точная карта всего критического пути и ближайших вех, а дальние участки уточняются по мере поступления evidence. Первый реальный запуск нужно приблизить, а не отодвинуть до идеальной документации.

Повторная декомпозиция запускается только при материальном изменении:
- новая/изменённая owner MUST или цель/metric/scope;
- новый существенный runtime constraint или failure, не покрытый текущим graph;
- falsified hypothesis, меняющая architecture/sequence;
- реальный debug run показал другую dependency/component boundary;
- компонент/контракт/провайдер изменился несовместимо;
- incident, security boundary, capacity или artifact-size limit изменяет решение.

Не передекомпозировать цель при каждом новом окне, heartbeat, task completion или мелком test fix. Делать targeted revision только затронутой части графа, сохраняя исходные критерии и историю.

### 48.4. Автоматическая проверка полноты декомпозиции

До существенной реализации MCP/назначенная review accountability проверяет coverage matrix:

- каждый обязательный goal criterion покрыт одной или несколькими milestones;
- каждая milestone имеет конкретный consumer/value, deliverable и acceptance;
- каждый critical-path component имеет owner/accountability, interface/data contract и dependency;
- перед новым компонентом есть поиск существующих reusables/patterns;
- каждый материальный NFR/constraint прикреплён к месту, где его можно рано проверить;
- каждая runtime-dependent milestone имеет target, test/run recipe и output readback;
- каждая существенная hypothesis имеет distinguishing experiment;
- после каждой milestone есть конкретная следующая capability или конечный Goal criterion;
- нет orphan tasks/milestones, не имеющих causal path к product outcome.

Для большой цели независимый review work item на конкретную revision decomposition полезен; для локальной обратимой цели Decomposer может выполнить короткий self-check. Это не manual approval gate: если coverage gap найден, MCP формирует/обновляет exact task и позволяет параллельно выполнять уже корректно декомпозированные независимые части.

### 48.5. Веха — не обязательно пользовательский релиз, но обязательно проверяемая способность

Инфраструктурная milestone (например, «CLI действительно выполняет read-only поиск в PG и возвращает passage/source IDs») может не быть конечной пользовательской ценностью. Она всё равно нужна, если следующая capability зависит от неё. Её value/contribution — доказанная возможность, которая разблокирует следующий компонент.

Чтобы не перепутать engineering progress с конечной ценностью:
- milestone completion — промежуточный engineering evidence;
- goal progress — наблюдаемый primary outcome/acceptance, плюс релевантные ведущие сигналы;
- количество milestones/Tasks/commits/окон не является процентом достижения цели;
- milestone без потребителя или causal path к Goal не создаётся.

## 49. Реальные debug runs — часть поставки, а не финальный необязательный этап

### 49.1. Verification ladder и четыре разных доказательства

Для любой runtime-dependent milestone различать:

1. **Local proof:** compile/unit/regression — доказывает локальный контракт на данном input.
2. **Integration proof:** реальные компоненты собраны и взаимодействуют в тестовом/изолированном контексте.
3. **Target-runtime debug run:** выполнен exact run на настоящем целевом Notebook/kernel/provider/service/runtime, который будет использоваться продуктом.
4. **Output/domain readback:** получены и проверены output files, receipts, data records, passage IDs, final decisions или пользовательский артефакт из того же run.

Push accepted ≠ run started; QUEUED/RUNNING ≠ run completed; COMPLETE ≠ output transferred; output exists ≠ semantic acceptance. Все переходы должны иметь evidence из их authoritative источника.

### 49.2. Самый ранний безопасный реальный запуск

Архитектор не должен проектировать многонедельный кодовый этап без runnable boundary. Для каждой runtime milestone определить минимальный реальный debug run, способный опровергнуть наиболее рискованное предположение:

- реальный target/runtime и идентичность;
- минимальный безопасный fixture/inputs;
- точный артефакт и SHA/Notebook revision;
- один-два ключевых observable/expected outputs;
- тот же provider operation/request ID и version-qualified readback;
- безопасный scope (read-only/isolated/preview), rollback boundary.

Run может быть маленьким и не production-publish. Но он должен реально пройти через целевую среду и дать её собственный output/log/receipt. Локальный mock/simulator — полезная подготовка, но не подмена runtime evidence.

Каждая milestone планирует run в начале своего execution path, а не после завершения всех соседних milestones. Если существенный вопрос может быть разрешён коротким ранним запуском, это часто приоритетнее дальнейшего наращивания кода.

### 49.3. Как MCP удерживает путь к следующему запуску в фокусе

На goal.review/task.next возвращать:
- ближайшую incomplete milestone;
- её следующий runnable target/debug run;
- самый близкий недостающий prerequisite по task DAG;
- что именно должен изменить/доказать текущий Task;
- какие тесты и artifact revision нужны, чтобы запустить этот run;
- каков expected run cost/risk и безопасный вход;
- точный blocker, если run пока невозможен;
- независимые milestone/tasks, которые можно делать параллельно.

Это вычисляемый view из Goal decomposition, Tasks и provider receipts, а не persisted distance_to_run metric, дополнительная очередь или scheduler.

Приоритет внутри READY backlog:
1. актуальные security/data-loss/S0/S1 obligations и MUST;
2. безопасная работа по самому короткому критическому пути к ближайшему реальному debug run;
3. эксперимент, который снимает критическую неопределённость/разблокирует несколько компонентов;
4. остальные milestone tasks по goal contribution;
5. необязательная полировка.

Не выбирать лёгкую документационную/рефакторинговую задачу вместо подготовки реального запуска, когда runtime milestone готова к нему. Не останавливать независимый workstream только потому, что другой target ждёт текущую provider operation.

### 49.4. Что обязательно сохранять по результату run

Один run result записывается в существующий Task/attempt event и связывается с:
- target identity/kernel ID/version/service;
- exact source/Notebook revision or artifact SHA;
- native request/job/run ID;
- provider terminal status и внутренний application status (если разные);
- exact output/manifest/log/receipt refs;
- ключевые наблюдения и исход hypothesis (supported/rejected/inconclusive);
- criterion/milestone, который run проверял;
- следующая correction/следующий debug run.

Не хранить копию больших provider logs в Goal или Memory; сохранять authoritative refs и короткий вывод. Если операция уже запущена и окно умерло, successor присоединяется к этому exact run и получает readback; второй push с тем же кодом ради «нового окна» не запускается.

## 50. Блокер — это проверяемое утверждение о конкретном шаге, а не объяснение бездействия

### 50.1. Когда можно назвать препятствие блокером

Фраза агента «не могу», «нет доступа», «похоже слишком большой Notebook», «runtime недоступен» сама по себе не подтверждает blocker.

Обоснованный blocker содержит:
- exact target и шаг, который не удаётся выполнить;
- наблюдаемый error/limit/policy/receipt и источник;
- точные предусловия, которые не выполнены;
- что было проверено из уже доступных документов, tools, компонентов и альтернатив;
- какая часть Goal/task затронута (не распространять локальный сбой на всю цель);
- ближайший distinguishing probe/experiment или конкретный unblock deliverable;
- что можно делать параллельно.

Без доказательства это hypothesis, а не blocker. Не превращать UNKNOWN в task state, требующий человека; uncertainty хранится в evidence/reason. Операция с неопределённым provider outcome разрешается через native ledger/idempotency key. Если точный внешний target не удаётся выяснить, конфликтующий side effect не повторяется, но остальные milestone paths продолжаются.

### 50.2. Автоматический blocker-escape flow

Для каждого заявленного blocker агент/MCP применяет существующую разведку в таком порядке (не обязательно каждый пункт, прекращать после различающего evidence):
1. **Exact local facts:** открыть файл/ошибку/Notebook source/current HEAD, измерить размер/версию, проверить точный target и actual worktree.
2. **Deep Memory before re-invention:** выполнить широкий semantic + lexical поиск по сути наблюдаемого явления во всех доступных проектах, global/project/role scope и ролях; не ограничиваться текущим project или словами «blocker/блокер». Проверить первичные source refs, applicability и свежесть найденных решений по §56; затем открыть canonical docs и существующий peer component.
3. **Capability/identity:** discover tool schema/model/runtime catalog; сделать безопасный read-only capability probe конкретной identity/resource, а не общую «проверку аккаунта».
4. **Small distinguishing experiment:** запустить самый дешёвый тест, который различает конкурирующие hypotheses (например, serialize/size check, import-only test, smallest real kernel run, exact CLI command/readback).
5. **Alternative composition/path:** проверить уже существующий компонент, поддерживаемый transport, staged/attached artifact или другой безопасный route.
6. **Targeted unblock task:** если gap реален, создать/обновить одну задачу с точным deliverable, criterion refs, experiment/run и expected result.

Проверка уже подтверждённого факта повторно не проводится, если не изменилась relevant revision/environment/account/target. Тот же failed experiment с теми же inputs/версиями/permissions не повторяется. Если первая попытка дала новую информацию, следующий шаг меняет гипотезу или переменную. Если не дала — нужно расширить разведку/выбрать peer pattern/поменять experiment, а не запускать то же самое ещё одним окном.

### 50.3. Разблокировка не должна ждать и не должна останавливать всю цель

BLOCKED относится к конкретной операции/task/milestone prerequisite, а не ко всей Goal. Если один runtime target занят/недоступен:
- reconcile/observe только его exact operation;
- выбрать следующий независимый READY Task/модуль/документ/fixture;
- подготовить следующий version-pinned candidate, если он не конфликтует с активной попыткой;
- испытать другой независимый component/route;
- продолжать остальные milestones по приоритету.

Человеческое решение нужно только там, где действительно требуется owner authority/MUST или изменение самой цели. Это не должно превращаться в стандартный путь «сообщить и ждать»: безопасные независимые действия продолжаются, а конфликтующее действие остаётся неисполненным до законного основания. Если других безопасных действий нет, система должна честно показать единственную внешнюю зависимость и не выдумывать работу.

## 51. Гипотезы — рабочий механизм инженерного поиска, а не декоративные заметки

Использовать существующие Problem/Hypothesis records и Task/experiment evidence. Не создавать Hypothesis service, Experiment Registry или вторую очередь запусков.

Для каждой существенной неопределённости:
- один проверяемый statement;
- альтернативные объяснения, если они действительно конкурируют;
- ожидаемое наблюдение, если hypothesis верна;
- ожидаемое наблюдение, если она неверна;
- самый дешёвый distinguishing experiment;
- конкретный source/input/environment/identity revision;
- actual test/debug-run receipt и observed output;
- итог supported/rejected/inconclusive с evidence;
- новая рекомендуемая hypothesis/следующий эксперимент или correction.

inconclusive — результат эксперимента, а не причина оставить всю систему без действия. Выбирается следующий experiment, который добавит новую информацию. Повтор прежнего experiment допустим только после изменения relevant input/source/environment/provider state и с объяснением, что именно изменилось.

Debug run особенно ценен потому, что проверяет hypotheses на настоящем интеграционном boundary. После каждого run нужно обновить не только task status, но и problem/hypothesis conclusion, architecture assumptions и exact next action.

Проверка blocker hypothesis должна пытаться её опровергнуть: поиск существующего module/CLI/tool, проверка supported API, exact artifact measurement, runtime inventory, альтернативный route. Модель не должна принимать первую правдоподобную версию объяснения за root cause.

## 52. Ответственность за ценность, декомпозицию, инженерную работу и acceptance

Ответственности нужны, но они **не означают обязательное число постоянных агентов/ролей**. Существующие project role charters распределяют эти accountabilities; одну роль можно совместить с несколькими обязанностями в небольшом проекте, если не возникает конфликт acceptance.

| Accountability | За что отвечает | Кто в RKB Comments / общий принцип |
|---|---|---|
| Value Owner / Goal Sponsor | Что считается пользовательским результатом, scope, outcome metric, guardrails и owner MUST | Owner/sponsor; не требуется для каждой технической операции |
| Goal Integrator / Prioritizer | Целостность пути к value, critical path, последовательность milestones, приоритеты, сквозная интеграция | Global Driver |
| Solution Architect / Decomposer | Компонентная архитектура, decomposition completeness, interfaces, NFR, run boundaries и re-decomposition по фактам | Назначаемая архитектурная accountability; может совмещаться с Global Driver для небольшой цели |
| Analyst / Investigator | Данные, документы, hypotheses, distinguishing experiments, доказанное снятие блокеров | Аналитические work_type в существующих ролях |
| Component/Workstream Owner | Работоспособность своего компонента, артефакты, локальные и integration tests, evidence feed | PG Steward, FIOO, FQO по текущим RKB charters |
| Builder / Runtime Operator | Изменение кода/config/Notebook и реальный запуск на target runtime по exact task scope | Подходящий task executor; не обязан совпадать с sponsor |
| Verifier / Reviewer | Проверка конкретной revision, результатов milestone и end-to-end acceptance | Другая подходящая роль/окно для consequential boundary; для локального обратимого изменения может быть тот же executor с отдельной проверкой |

Global Driver является владельцем операционного движения к Goal, но не подменяет Value Owner и не должен писать/принимать весь код сам. Architect отвечает за декомпозицию, но не может один объявить собственную архитектуру принятой для большого критического проекта. Компонентные владельцы не могут объявлять весь продукт готовым на основании локального успеха.

MCP автоматически рекомендует accountability по незакрытой ответственности, capability и текущему покрытию. Это rotation/accountability в уже существующей роли, а не новый Role Registry. Если независимый verifier временно занят, другие Tasks продолжаются; acceptance конкретной критической milestone ожидает доказательства, а не весь Goal backlog.

## 53. Пример: инженерная декомпозиция RKB Comments

Это illustrative milestone graph на основании текущих canonical docs/tasks main, а не запись новых задач в RKB registry. Состояние и номера версий ниже служат примерами реальных границ; актуальные receipts всегда надо читать из канонического task packet и provider.

| Milestone | Рабочая capability / deliverable | Обязательное доказательство | Что разблокирует |
|---|---|---|---|
| M0 — Notebook envelope & reproducible build | Source-synchronized Notebook builder/verifier и полный source bundle в установленном byte envelope | Измеренный размер exact serialized .ipynb ≤ 1,000,000 bytes; hashes/manifest/source count и focused size regression на exact candidate | Любой реальный Notebook debug run |
| M1 — RKB CLI contract | Существующий CLI принимает запрос, корректно строит local read-only query и возвращает стабильные passage/source/provenance fields | CLI contract tests + actual invocation в подходящем isolated local PG fixture; exact command/output | PG Lab runtime integration |
| M2 — PG runtime substrate | Целевой Kaggle Notebook ставит/обнаруживает PostgreSQL/pgvector, Stage0 dependencies, восстанавливает разрешённый snapshot | Реальный versioned Kaggle run; Stage0/restore receipts, exact environment/version, checkpoint/readback | Работающий Main-local/PG-local read-only search |
| M3 — Real PG retrieval | В той же целевой среде CLI использует rkb_reader, read-only transaction/snapshot guard и возвращает реальные passages/source IDs | Реальный PG Lab debug run → SQL/read-only receipt → actual passage/source IDs/provenance; не mock | OpenCode integration |
| M4 — OpenCode model tool | Plugin реально регистрирует custom rkb_search; модель сама вызывает tool, который проходит через CLI в PG | Реальный OpenCode model-originated tool call, invocation ID, exact CLI/SQL output и returned passage/source IDs; Python prefetch не засчитывается | Model-grounded triage |
| M5 — Inference routes (Gemini/Gemma etc.) | Выбранная допустимая inference route вызывает модель с доступной RKB evidence и возвращает structured triage | Реальный call выбранного provider/model, usage/cost/availability receipt и output validation; каждый distinct route проверяется отдельно | Recall/quality evaluation |
| M6 — Comment filters & recall | Отбор комментариев оценивается по holdout с известным denominator и false-negative контроль | Реальные/репрезентативные samples, labels, denominator, precision/recall/false-negative analysis и раздельная проверка каждого filter predicate | Приемлемое качество отбора |
| M7 — Main integration | Main monitor/crawler связывает OpenCode tool, RKB evidence, filters/triage и output artifact | Реальный Main kernel run, actual model-tool invocation, output/checkpoint/manifest readback и exact chosen comments с provenance | Product acceptance |
| M8 — Repeatable product delivery | Система регулярно доставляет отобранные комментарии, переживает новые окна/runs и сохраняет качество/безопасность | Несколько последовательных exact production-like runs с resumable state, freshness/guardrails, output receipts; no VK writes в этапе разработки | Goal achieved |

**Почему M0 — отдельная ранняя milestone:** в RKB-MAIN-002 зафиксировано, что Main v37 Notebook = 300,491 bytes, а Base85 projection PG source bundle = 942,155 bytes; embedding вместе давало 1,242,646 bytes, что нарушало 1,000,000-byte envelope. В PG-001 уже существовал кандидат 950,825 bytes, прошедший 252 source hashes и локальные 105/105 Stage-C tests, но это не заменяло реальный PG Notebook run. Значит размер/packaging должен быть видимым ограничением до серии runtime pushes, а не поздним сюрпризом. См. canonical packets:
- rkb-comment/docs/operations/tasks/RKB-MAIN-002-opencode-local-rkb-tool-binding.md
- rkb-comment/docs/operations/tasks/RKB-PG-001-stagec-source-envelope.md
- rkb-comment/docs/operations/tasks/RKB-PG-004-saved-source-bundle-export.md
- rkb-comment/docs/operations/WINDOW_LIFECYCLE_AND_EXECUTION_RELIABILITY.md, sections 3/3a.

Milestones M2–M7 должны идти маленькими вертикальными slices. Например, после M1 не ждать пока готовы все inference routes и filters: как только M2/M3 дают безопасный путь, выполнить настоящий debug run получения passages; затем проверить OpenCode model tool. Если M4 раскрывает другой plugin/workdir issue, зафиксировать новую hypothesis/child task и продолжить независимую FQO/FIOO работу. Каждый run должен дать либо подтверждение, либо новый конкретный failure boundary.

## 54. Сходимость: путь к Goal измеряется приближением к работающей capability

Предыдущая v6 формулировка «три завершённые задачи без metric progress» слишком привязывала остановку к количеству Tasks. Для системной инженерной цели это не всегда корректно: task может быть подготовкой, а product metric отстаёт до end-to-end run. Теперь ориентир — milestones, hypotheses и реальные run results.

- Каждый Task, включая analysis, architecture_design, documentation, review и development, привязывается к goal criterion/конкретной milestone capability и оставляет ожидаемый artifact/decision/experiment.
- Каждая runtime-dependent milestone имеет следующий реальный debug-run boundary; task.next предпочитает READY prerequisite, который приближает этот run.
- После каждого реального run decomposition и hypothesis map обновляются по observed output. Это и есть основная engineering iteration.
- Несколько окон могут работать над одной milestone; каждое штатное окно оставляет полезную work unit, а не просто читает/обсуждает план. Погибшее окно не отменяет уже принятый artifact/run.
- Если один и тот же run повторяется без изменения tested artifact/input/target и не добавляет информации, запуск не повторяется. Сначала меняется hypothesis или вход.
- Если milestone долго не приближается к первому/следующему реальному run, Goal Integrator выполняет targeted blocker escape и меняет последовательность/компонент, а не открывает следующие абстрактные review/docs tasks.
- Конечная Goal achievement всё равно определяется primary outcome и mandatory acceptance, а не числом milestones или локальных run successes. Optional work не удерживает achieved.

**Отдельные диагностические счётчики не добавлять.** next_debug_run и его ближайший prerequisite вычисляются из существующего task DAG и run receipts. Не вводить iteration_count, progress_percent_by_tasks, blocker_age_sla, milestone_attempt_limit или новую delivery queue.

## 55. Simplicity audit по devserver-simplicity

Skill прочитан с canonical main: codex-devcoveer-mcp/skills/devserver-simplicity/SKILL.md (blob dbc6271eecf2ba12a261bdcf6f009424cc432412). Для новых архитектурных элементов:

| Added element | Concrete failure / owner-declared requirement | Existing mechanism checked and why insufficient | Decision |
|---|---|---|---|
| Goal decomposition into milestone sections | Owner explicitly requires large goals to be decomposed; RKB Main/PG actual work exposed late 1 MB packaging constraint and multiple independently failing capabilities | Flat task DAG/goal criteria can track tasks, but do not visibly prove outcome→component→milestone→run coverage; use same Goal artifact/task criterion refs, no new service | Keep minimal structured decomposition in Goal revision |
| Real target-runtime debug-run acceptance | RKB local 105/105 test success did not prove Stage0/PG/OpenCode/model-originated tool call; Main v37 had zero actual RKB tool calls | Existing Kaggle Task Launcher/native run receipts already exist; docs did not consistently make them milestone acceptance | Keep exact run receipt/readback on existing Task/attempt event; no new run scheduler |
| Hypothesis and blocker escape | RKB v13/v16/Stage0 and local binder/prefetch failures demonstrate wrong assumptions can consume multiple windows; owner requires root-cause reconnaissance | Existing Problem/Hypothesis + Task + local tests + provider log/output receipts suffice; need a cheaper distinguishing experiment path, not a blocker service | Keep experiment fields in existing Problem/Hypothesis/Task evidence |
| Accountability map | RKB already has four role owners with independent results; Goal Integrator/Global Driver owns cross-goal prioritization | Existing roles can host decomposer/analyst/builder/verifier accountabilities; fixed extra agents create role bureaucracy | Keep accountabilities, not new permanent roles |
| Next runnable debug target | RKB lifecycle already requires a changed, tested source-pinned Notebook and actual run; flat selection can over-select documentation/analysis | Existing task DAG/readiness and exact launcher receipts can derive nearest runnable milestone; no scheduler/count needed | Keep derived next_debug_run view only |
| Separate milestone service/table/iteration registry | No observed failure requires a second canonical state system | Existing Goal criterion refs + Task DAG + provider receipts already own required facts | Explicitly NOT added |
| New fencing generation/lease/watchdog | User requires repeated window takeover; no production stale-writer bypass has yet been shown in the current Task/Launcher runtime | Existing native task claims, Launcher request/job IDs, worktree guards and provider idempotency may already be enough | Reuse existing protections; generation only after observed guard bypass |
| Automatic blocker escalation/human approval queue | Normal workflow must not stop waiting for a person | Existing requirements authority and independent READY work suffice; human authority remains only for truly owner-only actions | No new approval queue/status/service |

**Three planning facts:** who notices/how often — Global Driver and component owners on every goal window and each exact Notebook/run cycle; concrete failure — late 1,000,000-byte envelope discovery, actual Stage0 module/bootstrap failures, zero model-originated RKB tool calls despite local binder, and local PASS without actual Notebook acceptance; root — goal/task work was not consistently tied to a complete component/milestone dependency map and its earliest real run/readback boundary.

| # | Acceptance criterion |
|---:|---|
| 176 | Goal activation for a substantial multi-component goal includes a versioned decomposition covering value outcome → capabilities/components → milestones → Tasks → verification/run receipts. |
| 177 | Milestones are criterion groups in the existing Goal decomposition artifact; no separate milestone service, scheduler, task registry or mandatory milestone status machine. |
| 178 | Every mandatory goal criterion maps to at least one milestone; every milestone has a consumer/value, deliverable, acceptance and a causal path to Goal outcome. |
| 179 | Every material technical constraint/NFR (size, runtime version, auth, provider, data, capacity, security, cost, recovery) is checked at the earliest boundary where it can be falsified. |
| 180 | Existing components/patterns are searched and exact versions/evidence considered before new architecture/code is proposed. |
| 181 | Every runtime-dependent milestone has a target-runtime debug-run recipe and exact output/readback acceptance; local tests alone cannot accept it. |
| 182 | The next runnable debug run and its nearest missing prerequisite can be derived from existing task DAG + run receipts without a new counter/queue. |
| 183 | Each window receives a bounded work unit toward the selected milestone and expected artifact/evidence; bootstrap/reading/status/heartbeat alone is not useful contribution. |
| 184 | Engineering iteration is defined by a real experiment/change → target-runtime run → result/readback → updated hypothesis/next action, not by opening a new agent window. |
| 185 | An active runtime run outliving its executor is observed/reconciled by exact native job/run ID; successor never duplicates that same run merely because its window died. |
| 186 | Provider push accepted, queued/running, terminal run, output transfer and semantic acceptance are distinct evidence boundaries. |
| 187 | A milestone run that fails creates a specific root-cause/hypothesis update and next distinguishing experiment; it does not block unrelated milestones. |
| 188 | Blocker claims identify exact target/step, observable source evidence, violated precondition, scope and cheapest next probe; unsupported self-reports remain hypotheses. |
| 189 | The blocker escape flow reuses current GitHub/docs, component discovery, tool schemas, runtime probes, Task/Problem/Hypothesis and provider receipts; no separate blocker-resolver service. |
| 190 | The same failed experiment with unchanged input/source/identity/environment cannot be blindly repeated; next attempt changes a relevant premise or chooses a different experiment. |
| 191 | Hypothesis records preserve prediction, falsifying test, actual evidence and supported/rejected/inconclusive conclusion; inconclusive selects a new information-gaining probe. |
| 192 | Important falsified hypothesis/runtime constraint updates the affected part of Goal decomposition; routine windows and trivial fixes do not trigger full redecomposition. |
| 193 | Value Owner, Goal Integrator/Prioritizer, Decomposer, Component Owner, Builder/Operator and Verifier responsibilities are assigned through current role charters; no extra permanent role required. |
| 194 | Goal Integrator prioritizes work that advances the nearest safe real debug run on the goal critical path, without displacing P0/MUST/security obligations. |
| 195 | A milestone is not accepted from source commit, local tests or provider push alone; its declared runtime proof and output readback are present. |
| 196 | A new task is a meaningful contribution only if it resolves a validated gap, is not a duplicate and has a concrete deliverable/experiment tied to a milestone/criterion. |
| 197 | Goal progress reporting distinguishes authoritative primary outcome, accepted milestone evidence, current next debug run and blockers; no task/window/commit-based fake percentage. |
| 198 | Repeated windows can continue one milestone from durable artifacts/receipts; number of windows does not reset milestone state or require full-context re-reading. |
| 199 | A blocker on one target/milestone limits only the conflicting operation; other READY components/milestones remain dispatchable. |
| 200 | The decomposition includes an end-to-end integration milestone; successful isolated components cannot by themselves declare the product achieved. |
| 201 | Milestones can be accepted in a useful sequence while other independent milestones proceed; no global wait-for-all-components barrier. |
| 202 | Real debug-run cadence is inherited from the active Goal/owner requirement and target platform constraints; no new generic timer is introduced. |
| 203 | Run evidence links to exact source/Notebook revision, native request/job/run ID, terminal state and same-run output/domain readback. |
| 204 | Only material owner/metric/scope/architecture/runtime/incident/hypothesis changes trigger targeted re-decomposition; ordinary execution does not. |
| 205 | Devserver-simplicity review rejects new milestone registry, run scheduler, iteration counter, blocker service, extra role or mandatory fence unless a concrete observed defect proves existing mechanisms insufficient. |



## 56. Memory-first escape: межпроектный семантический поиск и повторное использование решений

Этот раздел уточняет §§5, 13, 35–36 и 50. Он не вводит ещё один blocker workflow: он делает существующие memory.search и memory.append главным способом обнаружить и повторно использовать уже найденное знание.

### 56.1. Триггер — трение в работе, а не слово «блокер»

Глубокий поиск запускается, когда исполнитель наблюдает неожиданную ошибку, несовпадение ожидаемого и фактического результата, отсутствующий инструмент/файл/модуль, отказ permission/provider, непонятное отсутствие output, неудачный run, повторную безрезультатную попытку либо собирается отказаться от следующего действия. Не требуется, чтобы агент произнёс слово «блокер», создал BlockerClaim или перевёл Task в blocked. Поиск должен происходить до вывода «этого нельзя сделать», до обращения к Owner и до создания задачи, которая лишь повторяет уже известную диагностику.

Окно сначала фиксирует минимальные факты, необходимые для формулировки проблемы: что должно было произойти, что наблюдалось фактически, на какой границе/component/step, в каком runtime и с какими существенными версиями/identity/input refs. Это не требует полного расследования: нужен точный симптом и контекст, а не преждевременное объяснение причины.

### 56.2. Формулировать запрос по сути проблемы

Запрос строится как описание феномена и расхождения, а не как поиск слова «blocker», «ошибка» или другого ярлыка. Для одной проблемы можно использовать несколько смыслово различных формулировок, когда это помогает обнаружить аналогию:

- **Симптом и outcome:** наблюдаемое поведение, ожидаемое поведение и точное расхождение.
- **Граница и механизм:** какой шаг, API/tool, сериализация, transport, permission, runtime bootstrap, storage, model/plugin binding или provider boundary не ведёт себя ожидаемым образом.
- **Контекст переносимости:** проектный компонент, runtime/provider, версии, identity/resource и характер inputs — только те детали, которые реально различают причины.

Использовать естественную формулировку исходного языка, технические названия и известные синонимы/переводы, когда корпус многоязычный. Семантический поиск должен находить смысловые аналоги при других словах, именах проектов и формулировках. Точные коды, tool names, symbols, error fragments и версии добавляются как дополнительный lexical сигнал, но не должны быть единственным способом поиска.

### 56.3. Пространство поиска — вся доступная память, а не текущий проект

Для диагностического поиска используется существующий memory.search без неявного ограничения текущим project_id или role_keys:
- scope: global + project + role;
- project: все проекты, доступные текущей principal/tenant identity;
- roles: все роли и их записи; роль исполнителя не является ограничением чтения;
- goal_id и время: не ограничивать по умолчанию, поскольку прошлые и параллельные Goal могут содержать переносимый опыт; сужать только при обоснованной нерелевантности;
- источники: учитывать как общие знания, так и конкретные расследования/процедуры других проектов.

Это означает практически свободную исследовательскую область в пределах реально разрешённой памяти, а не обход ACL или границ приватности. Проектная принадлежность — сигнал контекста и переносимости, но не запрет на обнаружение аналогии. Обычный bootstrap сохраняет компактный current-project context; расширение применяется к диагностическому memory.search, а не ко всем окнам и каждому действию.

Использовать существующие независимые lexical FTS и dense/BGE ветки с текущей fusion. Не ставить FTS в качестве prefilter для dense. Не ограничивать запрос фиксированным списком проектов, ролей или точными словами. Если первый набор не даёт применимого знания, переформулировать запрос по механизму, по boundary и по expected/actual behavior; расширять поиск, пока появляются новые полезные кандидаты. Остановиться можно после нахождения source-backed применимого решения или когда последовательные смысловые формулировки больше не приносят новых релевантных evidence — не после произвольного маленького лимита по scope.

Если dense vectors ещё не готовы или BGE недоступен, честно использовать lexical-only результат согласно §13.6; отсутствие dense hits не означает отсутствия знания. Если Kaggle search plane недоступен, применять уже существующий durable request/backpressure contract. Не запускать локальную DevCoveer-индексацию или альтернативный поиск-корпус и не ставить всё выполнение на паузу.

### 56.4. Найденное знание — опыт для самостоятельного решения агента

Память возвращает похожие случаи, прежние решения, выводы, команды, ошибки и объяснения из других проектов. Агент сам решает, что из этого полезно: повторить известный путь, адаптировать его, соединить несколько решений, поискать глубже или отвергнуть нерелевантный hit. Это обычное инженерное суждение модели, а не отдельная процедура.

Не вводить обязательную проверку каждого hit, форму применимости, approval, validation gate или фиксированный checklist. Результат поиска уже содержит доступный контекст (excerpt, проект/scope, дату, matched_by и имеющиеся source refs); агент может открыть детали или первоисточник, когда это действительно поможет. Для consequential actions продолжают действовать обычные требования конкретного инструмента/проекта, но не создаётся дополнительный Memory-specific допуск.

Запись из другого проекта не обязана быть буквально переносимой: иногда полезен общий принцип, иногда — точная последовательность диагностики, иногда — объяснение, почему подход не сработал. Агент самостоятельно отделяет переносимое от специфичного и выбирает разумный следующий шаг. Не нужно заставлять его доказывать формальную «эквивалентность» двух ситуаций перед тем, как использовать найденную идею.

### 56.5. Не расследовать заново то, что память уже помогла решить

Если агент нашёл полезное прошлое решение, он может сразу использовать или адаптировать его и продолжить работу. Не нужно заново проходить все отвергнутые варианты, только потому что новое окно или другой проект. При реальном отличии текущей ситуации агент сам определит, что именно стоит перепроверить или изменить; если всё уже ясно — просто применит известное решение.

Цель — не обнулить инженерное суждение, а дать ему накопленный опыт. Повторять расследование имеет смысл только тогда, когда это принесёт новую информацию или изменились обстоятельства. Обычные тесты, проверки и receipts, нужные конкретной работе, остаются частью её нормального выполнения, а не новым условием использования Memory.

### 56.6. Одно найденное объяснение меняет поведение следующих окон

Когда агент получает полезный результат или объяснение, которое иначе пришлось бы заново выводить следующему окну, он сохраняет его обычным memory.append. Особенно важно сохранить явное объяснение Owner или коррекцию повторяющейся ошибки модели: одного объяснения должно хватать, чтобы будущие окна могли найти его и не задавали тот же вопрос, не повторяли ту же ошибку и не начинали прежнее расследование.

Для записи достаточно ясного человеческого содержания и подходящего scope: что выяснили, какой вывод/решение использовать, в каком контексте оно возникло и что не следует повторять. При наличии source refs их полезно приложить. Не требуется заполнять шаблон из обязательных полей, ждать формального runtime acceptance или заводить отдельное подтверждение для сохранения объяснения Owner. Scope выбирается по смыслу: global для общего принципа, project для проектного знания, role для практики роли.

Если позже выяснится, что прежнее объяснение устарело или нуждается в уточнении, агент добавляет новое знание и связывает его с прежним настолько, насколько это полезно. Не нужно молча переписывать историю или заставлять каждое окно выполнять процедуру supersession. Будущие окна должны увидеть актуальный вывод и причину supersession.

### 56.7. Отсутствие результата не является новым блокером

Если широкий поиск не нашёл применимого знания, это лишь отсутствие найденного аналога, а не доказательство невозможности. Исполнитель меняет смысловую формулировку/аспект поиска, затем продолжает обычную проверку canonical docs, installed capabilities, exact identity и дешёвого distinguishing experiment из §50. Если память временно недоступна, это не отменяет независимую работу и не создаёт blocker для всей Goal. Отсутствие hit само по себе не является основанием создавать Task, требовать Owner или повторять одинаковый запрос бесконечно.

### 56.8. Граница сложности

Используются только существующие memory.search, memory.append, FTS/pgvector/BGE, source refs, Problem/Hypothesis и Task/run evidence. Не добавлять cross-project search service, blocker keyword index, knowledge graph, promotion queue, similarity registry, новые persisted statuses, project-wide crawler или отдельного memory agent. Изменение — в поисковом поведении и инструкциях окна: шире искать, проверять переносимость, применять найденное и сохранять подтверждённое знание.

### 56.9. Acceptance criteria для memory-first unblocking (C206–C223)

- **C206:** необъяснённая ошибка/расхождение запускает глубокий memory search даже без слова «blocker».
- **C207:** запрос содержит наблюдаемое поведение, expected/actual outcome и affected component boundary.
- **C208:** поиск не ограничен текущим project_id.
- **C209:** поиск охватывает global/project/role записи и все доступные проекты.
- **C210:** роль текущего исполнителя не ограничивает чтение чужой role memory.
- **C211:** goal_id/time не сужают поиск без причины.
- **C212:** dense semantic retrieval находит смысловые переформулировки и межъязыковые аналоги; lexical FTS остаётся независимой веткой.
- **C213:** отсутствие точного совпадения запускает переформулировку по механизму/boundary/outcome, а не поиск ярлыка.
- **C214:** агент сам решает, как использовать найденную аналогию; отдельного hit-validation gate/approval нет.
- **C215:** решение из другого проекта может быть адаптировано по смыслу, не требуя формального доказательства полной эквивалентности.
- **C216:** обычные актуальные источники и ограничения target продолжают применяться там, где они уже нужны; Memory не добавляет отдельную проверку.
- **C217:** найденный полезный маршрут переиспользуется без повторного полного расследования.
- **C218:** если агент видит существенное отличие, он сам выбирает нужную перепроверку/эксперимент; это не обязательная стадия для каждого hit.
- **C219:** новая полезная процедура, результат или Owner correction сохраняется обычным memory.append.
- **C220:** scope записи выбирается по смыслу переносимого знания.
- **C221:** сохранённые отрицательные результаты помогают не повторять бесполезные действия без новой причины.
- **C222:** no-hit/unavailable Memory не останавливает независимую работу.
- **C223:** используются существующие search/append; никакого gate, validator, approval flow, service, schema, queue, role или status не добавляется.


## 57. Reusable Solution Memory: фиксировать не ход работы, а получившееся рабочее решение

Это именно та отдельная задача, о которой говорит владелец: импортировать в проектную Memory уже существующие проекты, извлечь из них отлаженные и эксплуатируемые решения, описать проблему, работающий подход, реальное применение, сильные/слабые стороны и найти их позже по смыслу запроса.

Найденный DevCoveer cross-project reuse layer — не эта Memory. Он представляет собой небольшой статический Git YAML каталог из восьми навигационных capability-карточек. Он может подсказать модели, в какой проект посмотреть, но не является корпусом подробных project solution narratives и не импортирует туда исходники/эксплуатационный опыт. Его нельзя считать местом назначения предлагаемого импорта.

**Историческая граница аудита:** прежняя редакция §57 делала вывод, что Goal Memory должна использовать существующий Kaggle-owned PostgreSQL, WSS channel, ControlSpool/RecoveryJournal, BgeQueue и Dataset recovery РКБ. Owner correction 2026-12-29 отменяет это решение: Goal Memory владеет отдельным PostgreSQL instance и собственными runtime/backup/restore resources. RKB main и его tests используются как работающая технологическая модель для адаптации patterns, но не как storage/runtime dependency. Ни Goal Memory schema, ни data, ни migration не добавляются в RKB project/repository/database. GM-0014 выбирает независимую Goal Memory topology; GM-0205/0206 реализуют её собственные migrations and grants.

Здесь по-прежнему разделяются две части:
- DevCoveer reuse navigation — небольшой статический каталог, который помогает найти донорские проекты, но не является памятью;
- наполнение встроенной Project Memory эксплуатационно проверенными решениями через memory.append и дальнейший поиск через memory.search.

Содержательная модель решения ниже описывает, что извлекать из проектов и сохранять с provenance. Goal Memory own transport/PG/runtime deployment is the selected ownership boundary; конкретная host/target configuration, migration, grants, producer/admission and end-to-end acceptance остаются implementation/design work.

### 57.1. Что считать достойным фиксации

Фиксировать не каждую закрытую Task и не каждый merge. Ценный объект — повторно используемая работающая capability / решение, которое:
- закрывает конкретную пользовательскую или инженерную потребность;
- имеет понятную границу: что именно делает и где заканчивается;
- реализовано в существующем коде/конфигурации/процессе, а не только описано как план;
- действительно работает: это подтверждается эксплуатационным результатом, реальным target-runtime run/readback либо воспроизводимым integration/end-to-end test (уровень доказательства указывается честно);
- достаточно понятно, чтобы другой агент мог решить, полезно ли оно для его задачи;
- не дублирует уже сохранённое решение без содержательного дополнения.

Одна Goal может дать несколько отдельных переиспользуемых решений, например: работающий transport path, retrieval capability и operational recovery procedure. И наоборот, закрытая Task может вообще не создавать Solution Memory entry, если она была промежуточным изменением, обычным cleanup или не дала самостоятельного повторно используемого результата.

### 57.2. Reuse catalog — навигация, а не проектная Memory

Реальная форма каталога DevCoveer полезна именно как короткая карта доноров. Его карточки используют:
- stable capability ID, вид донора (shared_library, product_service, reusable_pattern, extraction_candidate), owner repository;
- intents на естественные рабочие потребности, canonical_paths и exact source_observation (ref/scope);
- owns и excludes, чтобы модель не переносила чужую доменную ответственность;
- consumers с раздельными declaration, installed, served;
- quality_refs/incident relations, runtime_observation, readiness, warning, candidate_shared и reusable, когда это действительно известно.

Но каталог невелик, статичен и навигационен. Его восемь записей не описывают исчерпывающе все рабочие capabilities проектов. Например, VibePublish private media store в нём не выделен как отдельная самостоятельная карточка. Он не содержит полноценную обратную реконструкцию каждой capability и не является проектной Memory, куда автоматически поступает опыт.

Не нужно копировать всю reuse-card структуру в каждую запись проектной Memory. Каталог может оставаться картой «какие проекты/компоненты посмотреть», а project-memory import должен сохранять подробное знание, которое требуется находить в будущей задаче: что за проблема была, какой путь реально заработал, как он эксплуатируется, что хорошо получается, где пределы и какие source/runtime артефакты это показывают.

Формат содержательной записи должен быть свободным текстом, пока не изучены реальные API и chunking целевой Memory. Problem → working solution → when useful → limits — удачная смысловая связка, но не предписанный enum, JSON schema или token budget. Не утверждать заранее, что целевой Memory использует title/body, source_refs, FTS, BGE, фиксированные chunks или конкретные scopes: это надо подтвердить в настоящей реализации.

Пустые поля, обязательные таблицы и формальные оценки не требуются. Нельзя называть компонент надёжным, быстрым или масштабируемым только по наличию кода.

### 57.3. Единица описания — самостоятельная возможность, а не файл или Task

Запись должна быть достаточно узкой, чтобы другой агент мог применить найденный механизм к своей задаче, но её размер и число chunks должны определяться после изучения реального target Memory, а не заранее. Из DevCoveer reuse catalog видно, что одна capability может содержать несколько canonical paths, consumers, exclusions и quality refs; значит, «один файл = одно решение» и «одна Task = одна запись» — плохие единицы. Единица описания — самостоятельная возможность/паттерн, который решает узнаваемую потребность.

Если внутри одной product service есть разные независимые use-cases с разными правами и acceptance boundaries, их можно описывать отдельно. Например, VibePublish private media store имеет отдельную границу владения и проверки от public social publication; один общий заголовок «публикация медиа» способен скрыть эту разницу. Решение о разделении должно следовать из фактической самостоятельности capability и потребительского запроса.

Не добавлять отдельные embeddings, индекс или graph только из предположения. Сначала выяснить, как целевая Memory уже индексирует содержимое и как ей задают natural-language queries. Затем испытать Problem→Solution записи на этих реальных интерфейсах. Качество chunk boundary и retrieval нужно измерить, а не предполагать.

### 57.4. Обратная инженерия работающего результата

После существенного достижения Goal/милиestone полезно не просто перечислить сделанные Tasks, а реконструировать as-built solution в обратную сторону — от наблюдаемого результата к компонентам и механизму:

1. Какой конкретно результат сейчас возможен для пользователя/следующей системы, которого прежде не было?
2. Какая цепочка компонентов, interfaces, data flow и execution steps создаёт этот результат?
3. Какие реализации, настройки или operational details оказались необходимыми, а какие были необязательны?
4. На каком точном runtime/test/deployment evidence видно, что capability работает?
5. Какие режимы хорошо выдерживает, а где ограничения, цена, деградация или известный failure?
6. Какая часть решения переносится в другой проект как принцип/паттерн, а какая жёстко привязана к конкретному runtime, account, schema или deployment?

Реконструкция строится от реального implementation и эксплуатационных артефактов, а не копирует intended architecture из README. Если docs говорят одно, code/config делает другое, а runtime ведёт себя третьим образом, в записи описывается фактически работающий путь; несоответствие можно указать как важный operational lesson.

Эксплуатационные артефакты особенно ценны: CI/e2e test results, deployment manifests, service definitions, provider/run receipts, terminal outputs, metrics, resource measurements, restore/recovery procedure, incident/postmortem, known-good config и версия реально используемого интерфейса. Они отвечают не только «как написано», но и «работает ли, как запускается, как восстанавливается и где ломается». Утверждения о сильных/слабых сторонах берутся из таких наблюдений. Если производительность не измерялась — не писать «быстро»; если failover не проверялся — не писать «надёжно».

### 57.5. Не придумывать отдельную шкалу состояний

Не смешивать наличие кода с работающей capability. В DevCoveer уже есть полезное разделение, проверенное quality_inventory: main/source, selected checkout, dependency declaration, installed, served и acceptance — это разные факты. Тот же инструмент намеренно возвращает unknown, когда installed/served/acceptance не подтверждены. Использовать эту разницу в тексте и ссылках; не выводить deployment из commit, consumer install из declaration, или acceptance из тестов.

Типы shared_library, product_service, reusable_pattern, extraction_candidate в reuse catalog описывают вид донора/решения, а не статус его текущей эксплуатации. Например, shared library может иметь развернутую authority, но неизвестное состояние отдельных consumers; extraction candidate может иметь работающий code path, но не пройти нужный target matrix.

Для Memory достаточно коротко и честно описать, что именно фактически наблюдалось: source/code, repeatable tests, deployed/runtime receipt, production readback, consumer integration — с датой/версией и exact refs. Это не новый gate: агент сам использует уровень evidence при выборе решения, как уже делают quality_inventory и existing source/incident records.

### 57.6. Извлечение решений из уже существующих проектов

DevCoveer reuse catalog и OPQ work items — источники для поиска доноров, но не готовая система импорта в проектную Memory. OPQ-06/07/09 — смежные работы по выделению переносимых code patterns:
1. OPQ-06 — My Data Hub Kaggle + Events: сравнить два точных call paths и fixtures; извлечь только действительно эквивалентные transport/pagination/error/status primitives. Сохранить отдельные protected-master policies и business jobs; unknown mutation outcome reconcile, не blind replay.
2. OPQ-07 — Street Story + Events/My Data Hub: переиспользовать provenance, accepted-outcome и exact-replay boundaries там, где они подходят; сохранить LLM-first extraction, semantic deduplication и contradiction reasoning.
3. OPQ-09 — DevCoveer edge operators: выделять shared lock/receipt/renderer primitives только при естественном изменении, сохраняя typed product operations, allowlists и readiness checks.

Эти три задачи не решают пользовательскую задачу импорта проектного опыта в Memory и не должны подменять её.

Для настоящего Memory import нужен следующий практический путь:
1. Найти само хранилище. Установить owning project/service, реальную таблицу/модель записи, доступные write/read tools, scopes/ACL и фактическую семантику search. Проверить, как новые данные индексируются и как агент получает их в последующем поиске.
2. Сопоставить search path и source refs. Выяснить, какие поля и metadata реально учитывает retrieval; как открываются длинные записи; как агент переходит от memory hit к актуальному исходнику.
3. Выбрать несколько реальных доноров. Использовать текущие каталожные карточки как стартовую навигацию, но искать и другие зрелые проектные решения. Для каждого кандидата читать code, tests, configuration, deployment/runtime and operational evidence на точных revisions.
4. Реконструировать as-built решение. От результата пользователя назад через фактический runtime path, компоненты, интерфейсы, настройки, тесты, эксплуатационные receipts и incidents. Не копировать intended architecture из README как доказательство работы.
5. Импортировать в реальный Memory API. Сохранить Problem/need, рабочий механизм, где применим, ограничения и точные refs в том формате, который поддерживает найденная Memory. Это должно быть обычным используемым Memory write path, а не новым параллельным каталогом.
6. Проверить реальный retrieval. Запросить сохранённое из другого проекта/задачи естественным описанием, не называя owner project, source filename или внутренний component ID. Посмотреть, что реально вернул backend и смог ли агент применить решение.

Не начинать с массового импорта всех репозиториев и не придумывать API, если он ещё не найден. Первый pilot должен показать, что модель действительно находит сохранённое решение по задаче, а не просто получает красиво оформленный документ.

### 57.7. Что означает «хорошее решение» на разных эксплуатационных уровнях

Карточка не обязана содержать оценку по всем уровням. Она фиксирует только то, что известно и полезно:
- Functional: какую задачу решает; входы/выходы; ограничения корректности; что остаётся за пределами capability.
- Integration: какие компоненты/interfaces нужны; как подключить к другому проекту; какие контракты нельзя путать.
- Operational: запуск/остановка, конфигурация, наблюдение за состоянием, failure/recovery, идемпотентность и доступность результатов.
- Performance/capacity: latency/throughput/concurrency/size/resource use и при каких условиях они измерялись.
- Cost: стоимость provider/runtime/compute и границы zero-cost/quota, если есть подтверждённые факты.
- Reliability: длительность эксплуатации, воспроизводимость, failure modes, восстановление и проверенные границы устойчивости.
- Security/permissions: какие identity/ACL/secrets boundaries существенны; секретные значения не копировать.
- Maintainability/extensibility: как безопасно менять/расширять решение, что тесно связано с конкретной версией/владельцем.
- Human/operator ergonomics: сколько ручных шагов требуется, насколько понятно диагностировать проблему, какие действия опасны или легко перепутать.

Сильная сторона всегда связана с наблюдением, а не общим эпитетом. Ограничение тоже конкретно. Числа и результаты снабжаются исходным evidence. Если аспект не исследован — просто не включать его.

### 57.8. Как проверять, что модель действительно находит решение

Существующий reuse layer имеет реальное, но узкое подтверждение. Acceptance D06 от 2026-10-03 содержит четыре semantic smoke case:
- парафраз «realtime microphone / ordered audio» → live.audio-session;
- запрос о Kaggle lifecycle → kaggle.provider-operations;
- запрос про POI provenance → facts.accepted-outcome-provenance, с отказом от общего semantic engine;
- lost response / unknown effect → operations.durable-recovery.

Для D05/D06 сохранилась OpenCode task evidence dvt_f2564aff1d0c477fb1532d705b7630bd: модель получила compact navigation map в prompt и вернула все четыре semantic selection. Это доказательство того, что navigation map действительно доходила до модели и была использована хотя бы в этой целевой сессии, а не только существовала в исходниках.

Однако в этой конкретной task evidence видно только два user prompt и два assistant response. Модель не вызвала reuse_context для раскрытия подробных карточек; она работала по компактной карте id/kind/owner/intents. Это подтверждает semantic selection по navigation context, но не фактическое использование canonical_paths, owns/excludes, quality_refs и остальных деталей карточки в этой сессии. Ответы также делают выводы о границах, которые не все были в компактном контексте.

Четыре smoke-запроса — не массовый recall/precision benchmark и не доказательство, что агенты регулярно применяют reuse catalog в обычных рабочих задачах. Для реальной проектной Memory нужен отдельный слепой pilot: сохранить несколько готовых решений в целевой Memory, затем проверить их retrieval из другой задачи через реальный search interface.

### 57.9. Проверка не количества записей, а поисковой полезности

Импорт не считается успешным из-за числа записей или обработанных репозиториев. Сначала требуется baseline настоящего Memory search: его query contract, индексация, доступные фильтры/scopes и переход к исходным материалам пока не подтверждены этим аудитом.

Когда реальный search path найден, тестировать на слепых запросах из реальных use cases без названий owner project/filename/capability ID. Для каждого запроса важно не просто получить похожий текст, а: нашёл ли агент правильный donor; не выбрал ли семантически похожую, но доменно неверную capability; увидел ли ограничения; открыл ли нужный owning artifact; смог ли выполнить задачу с меньшим повторным исследованием.

Нужно сравнить обычный поиск без импортированных решений с поиском после pilot import, сохранив фактические выдачи и случаи пропуска/ложного совпадения. Фиксированный PASS порог заранее не придумывать: сначала получить baseline и реальные ошибки retrieval.

DevCoveer reuse_portfolio к этой оценке не относится: он проверяет source refs карточек и drift относительно baseline, а не качество поиска решений и не task-level usefulness.

### 57.10. Границы, чтобы не превратить это в свалку

- Не делать dump целого репозитория в Memory и не индексировать каждый source file как «решение».
- Не фиксировать intended design как working solution без фактической реализации/тестов.
- Не добавлять отдельный solution registry, graph, import crawler, review queue или новый сервис без найденной необходимости.
- Не копировать code/logs/config secrets в body; сохранять объяснение и exact source refs.
- Не делать по одной записи на каждую Task; записывать повторно используемые outcomes/capabilities.
- Не считать количество карточек, импортированных проектов или embeddings метрикой качества.
- Не смешивать DevCoveer reuse catalog с проектной Memory: первый является navigation map; вторая — место назначения, которое ещё предстоит точно идентифицировать.

Коротко: завершённая цель должна оставлять не только отчёт «что сделали», но и компактное описание «какую работающую проблему-решение мы теперь умеем воспроизводить, почему оно ценно и где его границы». Эта запись должна попасть в ту проектную Memory, которую агент реально может искать в следующих задачах; пока её конкретный write/read path не установлен, нельзя заявлять, что механизм уже существует.

## 58. Grounding audit: что уже существует и что реально показали проекты

Этот раздел добавлен после read-only reconnaissance через DevCoveer/Codex: были открыты текущие project checkouts, reuse catalog, existing test/acceptance reports, capability inventories и canonical project docs. Он заменяет общие предположения конкретными исходными примерами. Источники и refs ниже привязаны к прочитанным checkout commits; они не означают, что эти commits являются свежим remote main или текущим installed runtime.

### 58.1. Уже реализованный reuse layer

codex-devcoveer-mcp/docs/cross-project-reuse.md описывает Phase 1 именно как минимальный advisory layer, а не новую Memory/approval system:
- canonical Git YAML docs/quality/reuse-catalog.yaml;
- одинаковая compact navigation map в Direct Ops и OpenCode/task entrypoints;
- семантический donor selection делает текущая модель, runtime не маршрутизирует по keywords/ID;
- reuse_context раскрывает максимум пять явно выбранных карточек в bounded response;
- источники, incidents и receipts остаются у owning projects;
- quality_inventory отделяет source/main, selected checkout, dependency declaration, installed, served и accepted; отсутствие факта остаётся unknown.

В текущем readback 28.12.2026 каталог имеет восемь capability IDs и observed_on=2026-10-03; SHA каталога 4b8ef721… . reuse_portfolio вернул coverage_gaps=[], unchanged baseline и snapshot 99819523… . По коду reuse_portfolio этот результат означает только, что карточки имеют source SHA и не изменили baseline; он не доказывает свежесть каждого проекта или production acceptance. Phase-1 acceptance report от 03.10 содержит 341 passed, 4 skipped, D06 semantic smoke из четырёх случаев и статус поставки IMPLEMENTED_AND_DEPLOYED — AWAITING_CONTROL_REVIEW. При текущем quality_inventory installed/served/acceptance для большинства consumer projects остаются unknown. Поэтому Phase 1 — реальная реализованная основа, но не доказательство завершённой массовой project import или полного reuse quality.

Источники:
- [cross-project-reuse.md @ ccd5d9e](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/ccd5d9ebe9c12125640b5deb9a1ef2ca999828f4/docs/cross-project-reuse.md)
- [reuse-catalog.yaml @ ccd5d9e](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/ccd5d9ebe9c12125640b5deb9a1ef2ca999828f4/docs/quality/reuse-catalog.yaml)
- [Phase 1 acceptance report](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/ccd5d9ebe9c12125640b5deb9a1ef2ca999828f4/docs/reports/operational-quality-phase1-acceptance-20261003.md)
- [Reuse implementation and bounded output tests](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/ccd5d9ebe9c12125640b5deb9a1ef2ca999828f4/runtime/reuse_quality.py), [tests](https://github.com/onedayonemasterpiece/codex-devcoveer-mcp/blob/ccd5d9ebe9c12125640b5deb9a1ef2ca999828f4/tests/test_operational_quality_phase1.py).

### 58.2. Реальные donor examples и границы

| Проект / capability | Что прочитано и что ценно для поиска | Что нельзя обобщать или заявлять |
|---|---|---|
| events-bot-new / facts.accepted-outcome-provenance | caller-inventory.md перечисляет шесть production boundaries Smart Update; smart_update_state.py задаёт typed outcomes CREATED, MERGED, NOOP_EXACT_REPLAY, REJECTED_PRODUCT_POLICY, FAILED_TECHNICAL и legacy-only RETRY_SCHEDULED. Только принятые outcomes дают Event/publication side effects; producer ordinals сохраняют identity sibling items. Это хороший pattern для idempotent imports и provenance. | Это pattern donor, не общий semantic fact engine. OPQ-07 прямо сохраняет LLM-first extraction, contradiction reasoning и отдельную event/POI identity. Read checkout был dirty feature branch, а fresh remote main в quality inventory неизвестен; code/doc evidence не выдаётся за свежую production acceptance. |
| vibepublish / social.publication-media | Private Media Store имеет отдельную security/product boundary: Telegram DOCUMENT как durable media store, metadata/search отдельно от byte retrieval, hash verification, request-key idempotency, exact native readback. Документ сообщает 106 entries, 147 verified image documents, 128 distinct hashes; реальные byte reads message 218 и album 38–40; 40 focused tests + 204 schema subtests. | Это подтверждение конкретной media-store capability, а не всего VibePublish. Social publication contract сам говорит partial, not a runnable release и Not confirmed by user; catalog warning отмечает конфликт routes.yml с scoped acceptance. Не давать один общий VibePublish=production-ready статус. |
| codex-devcoveer-mcp / operations.durable-recovery | Process-recovery release описывает durable operation receipts keyed by physical checkout + request key, replay stored result without repeating uncertain operation, work checkpoint/resume and exact incident association. Phase-1 acceptance документирует live 3.31.1 release, lost-response/concurrent-retry scenarios и 341/4 source suite. Это donor для lost response, interrupted window и resumption. | Runtime observation каталога 3.30.0 датирована 03.10; текущий quality_inventory не подтверждает installed/served/acceptance. Исторический deployment report не заменяет свежий runtime receipt. |
| ai-resource-control / ai.resource-admission | Shared private SDK владеет Google resource authority, one-binding-one-live-lease, shared quota scope, Vault-backed key retrieval, а ordinary reserve/mark-sent/finalize отделены от Live lease. Read README/ADR описывают успешный authority REST smoke acquire v2 → wrapped key → decrypt → release и шесть quota scopes. | README одновременно говорит, что consumer rollout ещё не завершён; catalog consumer installed/served поля null. Успешная authority acceptance не означает принятие всех consumer apps. Не обобщать Google-specific quota policy на VK/Kaggle/прочих providers. |
| live-interaction / live.audio-session | Документы дают ясное reusable ownership split: framework owns ticket/session lifecycle, ordered bounded transport, PCM framing, ACK/backpressure и capability transitions; product owns auth, resource policy, tools, durable state и publish consent. | native-wss.md явно помечает 0.3.7-rc.1 как integration candidate, not stable production acceptance. ACK означает relay admission, не provider processing/tool success. Browser/native releases не взаимозаменяемы по одному номеру. |
| my-data-hub / kaggle.provider-operations | Есть конкретные provider contracts: immutable control classes, persist-before-side-effect provider intents, idempotency key, expected fingerprint, exact effect receipt, unknown-effect reconciliation. Хороший donor для управления внешними provider operations. | docs/17-kaggle-control-plane.md маркирует real operational matrix blocked; private Dataset canary passed, но private Notebook/master run matrix blocked на owner authentication. Поэтому catalog правильно помечает его extraction_candidate, а не proven generic provider library. |
| codex-devcoveer-mcp / edge.verified-publication | StreetStoryOperator — реальный narrow allowlisted operator: один repository/branch/service/hostname, exact release SHA, idempotency receipts; ProjectsHubEdgeOperator использует наследование от него. Кандидатны shared lock/receipt/renderer primitives. | Это не generic deploy-anywhere framework. OPQ-09 специально говорит сохранять отдельные typed operations, allowlists и readiness checks; refactor — только при естественном изменении. |

Прочитанные checkout commits: Events 8f9f70e2…, VibePublish c94ea40e…, DevCoveer ccd5d9eb…, AI Resource Control f3173807…, Live Interaction cbcba0b4…, My Data Hub 05e7c268…. Некоторые worktrees содержат untracked/dirty state; main source свежим remote readback не подтверждался в каждой выборке. Поэтому ссылки фиксируют точный прочитанный source, а не универсальный live status.

### 58.3. Что это меняет в задаче импорта в проектную Memory

1. Reuse catalog уже существует и используется по меньшей мере в проверенной OpenCode smoke-сессии. Он инжектируется в prompt; модель может выбирать donor по смыслу. Это полезный старт поиска исходного проекта.
2. Он не является проектной Memory и не пополняется моделями автоматически. YAML статичен; его осмысленное обновление — обычное изменение source file, а не автоматическое извлечение из выполненных целей.
3. Не путать тип донора с proven state. shared_library / product_service / reusable_pattern / extraction_candidate говорят, что за объект, а не что он сейчас установлен, обслуживается и принят у каждого consumer. Это уже разделено в quality_inventory.
4. Сохранять не только happy path. Реальные решения полезны вместе с owns/excludes, consumer boundaries, failure modes, incident refs и эксплуатационными ограничениями.
5. OPQ-06/07/09 не равны memory import. Это backlog по рефакторингу и переиспользованию code patterns, а не наполнению searchable project memory.
6. Точка назначения на уровне архитектуры определена: proven project solutions импортируются в встроенную Project Memory этого MCP через memory.append; canonical corpus и поиск размещены в Kaggle PostgreSQL, а транспорт — двусторонний authenticated WSS. memory_entry, memory.append, scope-модель и FTS/BGE являются проектными контрактами из §§4, 13, 14 и 17, а не утверждением о уже развёрнутых production tools/migrations.

Главный вывод: reuse catalog — небольшой навигационный слой и источник кандидатов-доноров, но не сама Project Memory и не механизм её автоматического пополнения. Следующая работа — наполнить и проверить предусмотренную архитектурой память source-backed, эксплуатационно проверенными решениями: source project → memory.append → PG commit/FTS visibility → async BGE projection → blind memory.search из другого окна. Искать отдельный внешний Memory service не требуется.

## 59. Реальное использование и пополнение DevCoveer reuse catalog: аудит 28.12.2026

### 59.1. Передача карты модели действительно реализована

В source builder scripts/build-clean-host-runtime.py:
- native Codex task prompt преобразуется в concatenation _requirements_prompt(project.path) + _reuse_prompt(project.path) + _first_prompt(...);
- OpenCode backend строит prompt boundary + requirements + reuse + prompt;
- clean runtime builder копирует docs/quality/reuse-catalog.yaml в installed runtime.
Эти участки присутствуют в read checkout codex-devcoveer-mcp commit ccd5d9ebe9c12125640b5deb9a1ef2ca999828f4. Acceptance test test_clean_host_canonical_runtime.py проверяет наличие prompt injection в обоих task entrypoints.

Отдельно сохранённая OpenCode evidence dvt_f2564aff1d0c477fb1532d705b7630bd показывает реальную выполненную smoke task на модели Nemotron 3 Ultra Free: карта из восьми capability IDs была вставлена в task prompt; модель семантически выбрала правильные четыре card candidates для paraphrased use cases. Это прямое доказательство фактической передачи и применения compact navigation context хотя бы в этой test task.

### 59.2. Что в действительности использовала модель

В указанной evidence четыре сообщения: два user prompts и два assistant answers. В tool history нет вызовов reuse_context; подробные карточки не раскрывались. Ответы были сделаны по compact summary с id/kind/owner/intents. Поэтому доказано:
- automatic prompt injection;
- semantic donor selection из короткой карты;
- работа на одном сохранённом OpenCode smoke task.

Не доказано:
- как часто карта используется в обычных рабочих задачах;
- как часто модель решает вызвать reuse_context и раскрывает canonical paths/owns/excludes/quality refs;
- что модель действительно переносит найденное решение в код/эксплуатацию и достигает лучшего outcome;
- широкая retrieval precision/recall на реальном портфеле задач.

Отсутствие строк reuse_context в доступном 30-дневном OpenCode journal не является доказательством отсутствия prompt use: prompt-injected text может не журналироваться как tool call. Это лишь подтверждает, что текущая observability не измеряет использование карты напрямую.

### 59.3. Автоматического пополнения каталога не найдено

Каталог — статический docs/quality/reuse-catalog.yaml с восемью capability records и observed_on=2026-10-03. В просмотренных runtime schemas и action dispatch нет dedicated append/import/promote operation для capability cards. Наличие generic project file-writing/Git capabilities не является автоматическим extraction pipeline.

Единственное найденное portfolio write action — reuse_portfolio_record. Оно записывает локальный JSON snapshot/digest и changed-card baseline для drift advisory. Оно не добавляет или изменяет содержимое YAML-карточек. reuse_portfolio также не доказывает, что проектные решения были импортированы или что модели их применили.

Следовательно, сомнение владельца обоснованно: каталог не самообучается и не пополняется автоматически после завершения целей. Его содержимое меняется как обычный source change/curation, если кто-то отдельно редактирует YAML.

### 59.4. Граница с запросом владельца

Нужный владельцу механизм — встроенная Project Memory как часть Goal Memory & Coordination MCP, а не отдельный внешний сервис. Её архитектурный контракт уже определён: один canonical journal в Kaggle PostgreSQL 17/pgvector; DevCoveer выполняет bounded auth/admission/transport; запросы и результаты идут в обе стороны по persistent authenticated WSS; PG commit сразу обеспечивает lexical/FTS visibility; существующая Kaggle BgeQueue асинхронно создаёт chunks и BGE-M3 vectors; memory.search выполняет lexical/dense/hybrid retrieval и result assembly на Kaggle. Схема и MCP contracts описаны в §§4, 13, 14 и 17.

Аудит существующих DevCoveer/RKB runtime sources не нашёл доказательства, что именно этот проектный MCP уже развёрнут с зарегистрированными tools и подключённым Kaggle endpoint. Это implementation/deployment evidence gap, не архитектурное UNKNOWN и не повод искать другой Memory service. Reuse catalog остаётся discovery-навигацией к источникам и не является corpus, write API или search index.

Следующая инженерная работа — добавить Goal Memory typed handler/producer к существующему RKB runtime, затем выполнить end-to-end доказательство: source project → memory.append через durable DISPATCH/RESULT/RESULT_ACK → canonical PG commit → immediate FTS readback → asynchronous BgeQueue/BGE ready → blind semantic memory.search через ephemeral QUERY из другого окна с возвратом exact source refs. Для append отдельно проверить lost-ACK-after-commit и reconnect с тем же idempotency key/claim.


## 60. Сквозной кейс: восстановление массового импорта RKB через Goal Memory & Coordination MCP

Это применение существующей модели к реальному RED incident, а не предложение нового Incident Manager. Используются уже описанные Goal, owner requirements, Incident, Problem, Hypothesis, Task Register, role worktree, memory journal, goal.review, native Task Launcher и provider receipts. Никакая новая очередь, планировщик, retry service или role lock для этого кейса не требуется.

**Статус этого раздела:** source-backed architecture/case study на 28 декабря 2026 года. Это не утверждение, что Goal Memory MCP уже исполняет данный workflow в production. Встроенная Project Memory определена canonical architecture §§4, 13, 14 и 17 (Kaggle PostgreSQL/pgvector + FTS, BGE-M3, двусторонний WSS). Исторический аудит §59 не нашёл доказательства deployed runtime, но не оставляет архитектуру памяти неопределённой; узким отдельным runtime gap остаётся host callback в MAYAK Task Launcher.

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

Если активной Goal с этим outcome ещё нет, восстановление описывается обычной Goal через тот же lifecycle: измеримый outcome, criteria, metric/guardrails и owner requirements. Специальный тип IncidentGoal не вводится. Incident отражает текущий impact/recovery, Problems — причины, а Tasks — конкретные шаги; все они связываются с той же Goal. Нельзя выдумывать goal_id: его получает только фактически созданная/активированная Goal.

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
3. Встроенная Project Memory задана canonical architecture; deployment её schema/tools/WSS endpoint и end-to-end PG/FTS/BGE receipts не подтверждены этим case study и требуют отдельной implementation/deployment проверки.
4. Последние Worklog/Restore Context snapshots старее PR/CI evidence; текущая информация должна перечитываться из authoritative sources.
5. PR #991 на момент чтения не был merged/deployed, CI #3553 ещё выполнялся.

Принцип простоты: не добавлять второй Incident Manager, task dispatcher, registry, queue, scheduler, polling loop, retry state machine, lease или database. Проверить и минимально подключить уже предусмотренные механизмы. В рамках этого case study production code не менялся.


### 60.7. Одна Goal для развития продукта и устранения инцидента

Исполняемое моделирование подтвердило, что incident remediation не требует отдельного вида цели. В симуляторе используется тот же Goal, что и в обычном сценарии развития продукта; различаются только outcome, criteria и связи:

- Goal хранит incident_refs и problem_refs.
- Incident ссылается на свою Goal и набор затронутых Problems, сохраняя собственный lifecycle.
- Problem принадлежит Goal и конкретному Incident, содержит hypothesis/task refs и требует evidence root-cause fix и non-reproduction для resolve.
- Task ссылается на Goal criteria, Incident, Problems и Hypotheses; ссылки на чужой Incident/Problem отвергаются общей task validation.
- Execution attempt, durable checkpoint и native operation по-прежнему отдельны от Task и не становятся новыми task statuses.

Для RKB одна обычная Goal формулируется как «восстановить корректный и устойчивый массовый импорт». Её primary metric — не менее 22 продуктивных потоков за 10 минут (11 Маяк + 11 Фрегат); completeness, TEXT, SEM, operation reconciliation и production readback — обязательные criteria/guardrails. Import Incident inc_1f6a2a96d6532556259f36a1 остаётся отдельной operational сущностью; OOM Incident inc_5f4e10379e99c863e550f9d6 не сливается с ним.

Состояние на входных данных модели: 8/22 продуктивных потоков; падение 1 078 → 76 принятых страниц за день (около 93%); одна из пяти смоделированных Problems закрыта доказательствами исправления orphaned NOT_SENT write, четыре остаются открытыми; import Incident остаётся в recovering; Goal не достигает achieved.

Общий Task DAG сначала выбирает reconciliation существующих ingestion/native operations. После него source/EOF, payload, SEM и throughput диагностика могут продвигаться независимо; production acceptance/deployment зависит от них. Смерть окна завершает только execution attempt: Task остаётся открытой, а следующий исполнитель начинает с reconciliation той же native operation identity.

Это уточняет связи между уже существующими типами и текущие правила валидации. Не вводятся IncidentGoal, новая очередь, Incident Manager, task dispatcher, retry service, registry или отдельный scheduler.

Предел проверки: целевой Python harness для интегрированного RKB-сценария прошёл. Вызов полного python tools/model_goal_lifecycle.py из исходного checkout в этой сессии отдельно не наблюдался; production Goal/Incident/Task store и runtime MCP также не проверялись.


### 60.8. Мультиагентное исполнение и forecast окон

Моделирование добавляет к существующему Task Register не новую очередь, а производную оценку исполнения. Нужны два разных счётчика:

- **Coordinator windows:** автоматические окна Goal, которые приходят с cadence проекта (в этом RKB-сценарии — один старт каждые 10 минут). Они делают bootstrap/review, сверяют Incident/Task/attempt receipts, dispatch-ят READY задачи и восстанавливают работу после неожиданной смерти исполнителя.
- **Task-execution windows:** отдельные окна, запущенные существующим ChatGPT Task Launcher для конкретной Task/attempt. Одно Task может потребовать несколько таких окон; каждое получает bounded execution slice, а не новую копию задачи.

Окно исполнителя живёт ориентировочно 5–20 минут. При штатном завершении/релинквише сохраняет checkpoint и отдаёт Task; следующая попытка может быть запущена event-driven через существующий Launcher. При неожиданной смерти committed progress и native operation identity сохраняются; следующий автоматический Goal window сверяет holder/launcher/operation receipt, выполняет reconcile и продолжает ту же Task. Пока interrupted Task не reconciled и не получила безопасный successor attempt, та же responsible_role не выдаётся другой задаче. После освобождения role claim сначала возобновляется прерванная Task, а не выбирается более новая задача той же роли. Task не переходит в terminal failed. Это правило использует текущие Task/role claim, не отдельную роль-очередь.

**Необходимая семантика dispatch:**

1. task.create, dependency-unblock, task.complete и штатный relinquish должны запускать готовые Task через тот же Launcher, с idempotent request ID, связанным с task_id/revision.
2. Смерть окна сама по себе не доказывает, что внешний side effect не произошёл. Для неё fallback — следующий периодический Goal window, который сначала проверяет native Launcher/provider identity, затем решает, можно ли сделать takeover.
3. Автоматические Goal windows могут перекрываться: при старте раз в 10 минут и жизни до 20 минут одновременно могут существовать два coordinator windows. Поэтому их goal.review/dispatch должны использовать существующий атомарный task/role claim и Launcher request idempotency; prompt-only проверка недостаточна.
4. Ограничение количества дочерних окон берётся из фактической доступности ролей, Task Launcher и provider/resource permits. Две READY tasks с одним responsible_role не считаются независимыми lanes: существующий role claim допускает только одного активного holder. Значение worker_slots в forecast — верхняя входная граница, а эффективная concurrency ограничивается также числом разных свободных role/claim lanes.

**Optional effort estimate на существующей Task:** автор Task может указать предполагаемые продуктивные минуты работы и basis. Оценка не обязательна для обычного исполнения; она нужна для time/window forecast. Фактические длительности, checkpoint/attempt receipts и число запусков постепенно заменяют исходные предположения. Неизвестная оценка остаётся UNKNOWN и показывает неполноту прогноза.

goal.review может вычислять прогноз как read-only projection из текущего Task DAG и его estimates:

- P50/P90 elapsed time до incident resolution/closure;
- периодические coordinator starts отдельно от child task-window starts;
- максимальная заданная параллельность, предполагаемые concurrent windows и узкие места;
- число дополнительных окон, ожидаемых при выбранном failure/dispatch сценарии;
- явные assumptions, confidence и исключённые внешние ожидания.

Прогноз не резервирует окна, не создаёт Task и не является SLA. Его не надо хранить в отдельной таблице/реестре или обслуживать scheduler-ом: пересчитывать из текущего DAG и receipts при существенном изменении плана.

**Важный runtime gap:** архитектура описывает dispatch по task events, но фактическая host-связка DevCoveer MCP → существующий chatgpt_start(MAYAK, request_id) пока не подтверждена. Если связь отсутствует и каждое продолжение ждёт следующий 10-minute coordinator window, ожидаемая задержка заметно растёт. Это надо проверить и подключить в существующем Host/Task Launcher, а не строить второй dispatcher.

 

Модель также проверяет recovery priority внутри существующей role claim: после смерти окна same-role work не должно обгонять прерванную Task. Следующий holder сначала reconciles её exact attempt/operation и продолжает её; только после безопасного перехода lane может принять другую Task той же роли. Это не требует отдельной role queue или lock manager.

### 60.9. Что моделирование требует от будущей реализации

| Способность | Уже предусмотрено дизайном | Что необходимо подтвердить/доработать |
|---|---|---|
| Incident / Problem / Hypothesis | Разные typed entities, один Incident связан с несколькими Problems, hypotheses проверяемы | Runtime store/tools, immutable timeline и evidence-gated transitions |
| Task planning | Один Task Register, priorities, dependencies, goal/problem/incident links | Реальная атомарность task.start/role claim и сохранение attempt receipts |
| Multi-agent dispatch | Native Task Launcher, idempotent request IDs и dispatch-ready tasks | Рабочий host callback на create/unblock/complete/relinquish, фактический MAYAK target и error/reconcile path |
| Window death | Durable Task/checkpoints, Attempt отдельно от Task, operation reconciliation | Доказать exact successor recovery, приоритет interrupted Task в том же role claim lane и fencing stale executor до нового side effect |
| Time/window forecast | В старом дизайне не был исполняемым расчётом | Optional Task effort estimates + derived P50/P90 projection в goal.review |
| Concurrency/resources | Role claims и provider resource permits | Измерить реальные launcher limits, доступные независимые роли и resource contention; не выводить их из числа активных окон |
| Incident closure | Restore readback, monitoring и S2 review | Реальные production metrics, заданное monitoring window и evidence для Incident + Problem + Goal отдельно |
| Cross-window knowledge | Goal Memory owns separate PG/pgvector + FTS, its own transport/target, indexing/admission and backup/restore; RKB is a working technical reference | Deploy and prove Goal Memory's own PG owner, typed handlers, migrations/grants, reconnect/idempotency, backup/restore and end-to-end receipts; no binding to RKB PG/runtime is implied |

Таким образом, основной архитектурный каркас уже содержит почти весь incident lifecycle. Главный пробел не в отсутствии IncidentGoal, а в end-to-end исполнении: надёжный dispatch из Task Register, продолжение после смерти окон, concurrency controls и измеримый прогноз объёма окон/времени. Данные функции используют существующие Goal/Task/Incident/Problem/Attempt/Launcher механизмы; отдельные scheduler, queue, worker registry или incident service не требуются.


Моделирование RKB показало конкретное следствие: T1 и T2 назначены одному backend responsible_role и поэтому идут последовательно; T3/T4 могут идти параллельно только при фактически доступных отдельных ingestion/performance claim lanes. Нельзя превращать количество READY tasks или доступных child windows в оценку параллельности без проверки role claims.

## 58. Owner correction — Goal Memory owns its PostgreSQL (2026-12-29)

**Нормативное решение владельца:** Goal Memory использует собственный PostgreSQL instance и владеет полным database/runtime lifecycle. RKB — работающая технологическая модель и источник проверенных engineering patterns, а не место размещения или владелец Goal Memory data.

Следовательно:
- Goal Memory самостоятельно владеет PG instance/cluster/database, process/service identity, private endpoint, database_generation/writer_generation, read/write roles, connection pools, schema/ledger, readiness, backup/snapshots, WAL/replay, restore and recovery.
- `goal_memory` schema, memory rows, Goal/Task/control records, migrations, grants, receipts, BGE projections and backups must never be written to or hosted by RKB's PostgreSQL instance, `rkb_v4`, RKB repository, RKB Kaggle notebook, RKB Dataset or RKB-owned worker/controller.
- GM-0005 is an RKB-only reference audit. Its findings may inform Goal Memory's own implementation, but its `OwnedPostgres`, `TargetRuntime`, private socket, roles, schema migrations and restore paths are not shared services or dependencies.
- GM-0006/GM-0007 study RKB admission/recovery as patterns. Goal Memory implements its own bounded indexing/admission, BGE worker, backup and restore, unless an independently verified generic DevCoveer capability is explicitly accepted by GM-0014. RKB BgeQueue, BGE process and Dataset are not reused as live resources.
- GM-0014 selects the independent Goal Memory runtime/deployment and any separately proven generic host seam. GM-0205/0206 implement Goal Memory-owned migrations and grants. All Goal Memory-specific code stays in `goal-memory-mcp`; no adapter, schema or runtime changes are made to RKB to host this product.

This owner correction supersedes any earlier architecture wording that suggested the same managed PostgreSQL instance/database, RKB-owned runtime, RKB BgeQueue, or RKB Dataset could host Goal Memory. Where older RKB case-study text describes RKB's own runtime, it remains a case study only and is not an integration instruction. No production PG, Kaggle or RKB resources were changed by this correction.
