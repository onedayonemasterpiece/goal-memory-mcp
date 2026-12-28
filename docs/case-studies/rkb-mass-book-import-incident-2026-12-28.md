# RKB mass book-import incident — Goal Memory & Coordination MCP case study

## 60. Сквозной кейс: восстановление массового импорта RKB через Goal Memory & Coordination MCP

Это применение существующей модели к реальному RED incident, а не предложение нового Incident Manager. Используются уже описанные Goal, owner requirements, Incident, Problem, Hypothesis, Task Register, role worktree, memory journal, goal.review, native Task Launcher и provider receipts. Никакая новая очередь, планировщик, retry service или role lock для этого кейса не требуется.

**Статус этого раздела:** source-backed architecture/case study на 28 декабря 2026 года. Это не утверждение, что Goal Memory MCP уже исполняет данный workflow в production. В §59 отдельно установлено, что production Memory read/write/search path пока не найден; §11.6 помечает прямой host callback в MAYAK Task Launcher как UNKNOWN.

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
3. Реальный Project Memory read/write/search path не найден (§59).
4. Последние Worklog/Restore Context snapshots старее PR/CI evidence; текущая информация должна перечитываться из authoritative sources.
5. PR #991 на момент чтения не был merged/deployed, CI #3553 ещё выполнялся.

Принцип простоты: не добавлять второй Incident Manager, task dispatcher, registry, queue, scheduler, polling loop, retry state machine, lease или database. Проверить и минимально подключить уже предусмотренные механизмы. В рамках этого case study production code не менялся.
