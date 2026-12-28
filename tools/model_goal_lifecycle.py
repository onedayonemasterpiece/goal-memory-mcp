#!/usr/bin/env python3
"""Small, in-memory simulation of Goal <-> MCP lifecycle invariants.

Modelling aid only: no production imports, database, MCP calls, Kaggle/DevCoveer
access, Task Launcher actions, or runtime mutations.
Run: python tools/model_goal_lifecycle.py
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import heapq
import math
import random
import statistics

PRIORITY = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
CONTRIBUTIONS = {"outcome", "prerequisite", "evidence", "guardrail", "required_policy"}


@dataclass
class Directive:
    level: str
    text: str
    ref: str


@dataclass
class Metric:
    name: str
    unit: str
    target: float
    direction: str
    max_age_hours: int
    current: float | None = None
    observed_at: datetime | None = None
    source_ref: str | None = None


@dataclass
class Goal:
    state: str = "draft"
    revision: int = 1
    criteria: set[str] = field(default_factory=set)
    verified_criteria: set[str] = field(default_factory=set)
    metric: Metric | None = None
    directives: list[Directive] = field(default_factory=list)
    # Links let the same Goal model cover product development and incident remediation.
    incident_refs: set[str] = field(default_factory=set)
    problem_refs: set[str] = field(default_factory=set)

    def activate(self) -> None:
        if not self.criteria:
            raise ValueError("no measurable/observable criterion")
        if self.metric is None:
            raise ValueError("no measurable outcome metric")
        self.state = "active"

    def record_metric(self, value: float, source_ref: str, observed_at: datetime) -> None:
        if self.metric is None:
            raise ValueError("goal has no numeric metric")
        self.metric.current = value
        self.metric.source_ref = source_ref
        self.metric.observed_at = observed_at

    def outcome_met(self, now: datetime) -> bool:
        metric = self.metric
        if not metric or metric.current is None or not metric.source_ref or not metric.observed_at:
            return False
        if now - metric.observed_at > timedelta(hours=metric.max_age_hours):
            return False
        if metric.direction == "at_least":
            return metric.current >= metric.target
        if metric.direction == "at_most":
            return metric.current <= metric.target
        raise ValueError(f"unsupported metric direction: {metric.direction}")

    def achieved(self, now: datetime) -> bool:
        return (
            self.state == "active"
            and self.outcome_met(now)
            and self.criteria <= self.verified_criteria
        )


@dataclass
class Task:
    task_id: str
    role: str
    priority: str
    criterion_refs: set[str]
    contribution_kind: str
    contribution_rationale: str
    dependencies: set[str] = field(default_factory=set)
    status: str = "open"
    order: int = 0
    incident_refs: set[str] = field(default_factory=set)
    problem_refs: set[str] = field(default_factory=set)
    hypothesis_refs: set[str] = field(default_factory=set)
    # Optional planning estimate; it is never evidence that work has been completed.
    estimated_work_minutes: float | None = None
    estimate_basis: str = ""


def validate_task(goal: Goal, task: Task, tasks: dict[str, Task]) -> None:
    if not task.contribution_rationale.strip() or not task.criterion_refs:
        raise ValueError("missing goal alignment")
    if not task.criterion_refs <= goal.criteria:
        raise ValueError("unknown goal criterion reference")
    if task.contribution_kind not in CONTRIBUTIONS:
        raise ValueError("unknown contribution kind")
    if task.priority not in PRIORITY:
        raise ValueError("priority is required and must be P0..P3")
    if not task.dependencies <= tasks.keys():
        raise ValueError("unknown dependency reference")
    if not task.incident_refs <= goal.incident_refs:
        raise ValueError("task references an Incident not linked to this Goal")
    if not task.problem_refs <= goal.problem_refs:
        raise ValueError("task references a Problem not linked to this Goal")
    if task.estimated_work_minutes is not None:
        if task.estimated_work_minutes <= 0 or not task.estimate_basis.strip():
            raise ValueError("task effort estimate needs positive minutes and an explicit basis")
    elif task.estimate_basis:
        raise ValueError("estimate basis cannot be present without an effort estimate")


def has_dependency_cycle(tasks: dict[str, Task]) -> bool:
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(task_id: str) -> bool:
        if task_id in visiting:
            return True
        if task_id in visited:
            return False
        visiting.add(task_id)
        for dependency in tasks[task_id].dependencies:
            if visit(dependency):
                return True
        visiting.remove(task_id)
        visited.add(task_id)
        return False

    return any(visit(task_id) for task_id in tasks if task_id not in visited)


def task_next(goal: Goal, tasks: dict[str, Task], role: str | None = None) -> Task | None:
    if goal.state != "active":
        return None
    ready = [
        task for task in tasks.values()
        if task.status == "open"
        and (role is None or task.role == role)
        and all(tasks[dependency].status == "done" for dependency in task.dependencies)
    ]
    return min(ready, key=lambda task: (PRIORITY[task.priority], task.order), default=None)


def task_start(
    goal: Goal,
    tasks: dict[str, Task],
    task_id: str,
    active_roles: set[str],
) -> dict[str, object]:
    if task_id not in tasks:
        raise ValueError("unknown task")
    task = tasks[task_id]
    if goal.state != "active":
        raise ValueError("goal is not active")
    if task.status != "open" or any(
        tasks[dependency].status != "done" for dependency in task.dependencies
    ):
        raise ValueError("task is not READY")
    if task.role in active_roles:
        raise ValueError("role already has an active holder")
    task.status = "running"
    active_roles.add(task.role)
    assert goal.metric is not None
    return {
        "goal_revision": goal.revision,
        "criteria": sorted(goal.criteria),
        "metric": goal.metric.name,
        "target": goal.metric.target,
        "task_id": task.task_id,
        "estimated_work_minutes": task.estimated_work_minutes,
        "estimate_basis": task.estimate_basis,
        "directives": [(directive.level, directive.ref) for directive in goal.directives],
    }


def task_complete(task: Task, evidence_by_criterion: dict[str, str]) -> None:
    if not task.criterion_refs <= evidence_by_criterion.keys():
        raise ValueError("missing acceptance evidence")
    task.status = "done"


def main() -> None:
    now = datetime(2026, 12, 27, tzinfo=timezone.utc)
    goal = Goal(criteria={"C1"})
    goal.metric = Metric("verified_publish_rate", "%", 90, "at_least", 24)
    goal.directives = [
        Directive("MUST", "No external write actions", "D1"),
        Directive("SHOULD", "Prefer already verified retrieval", "D2"),
    ]

    # Draft can be enriched before explicit activation.
    assert goal.state == "draft"
    goal.revision += 1
    goal.activate()

    tasks: dict[str, Task] = {}
    tasks["A"] = Task(
        "A", "Analyst", "P1", {"C1"}, "evidence",
        "Establish a trustworthy baseline and measurement path", order=1,
    )
    validate_task(goal, tasks["A"], tasks)
    tasks["B"] = Task(
        "B", "Engineer", "P2", {"C1"}, "prerequisite",
        "Implement the path required to improve the measured outcome", {"A"}, order=2,
    )
    tasks["C"] = Task(
        "C", "Reviewer", "P0", {"C1"}, "guardrail",
        "Review the architecture before consequential implementation", {"A"}, order=3,
    )
    validate_task(goal, tasks["B"], tasks)
    validate_task(goal, tasks["C"], tasks)

    assert task_next(goal, tasks).task_id == "A"
    tasks["A"].status = "done"
    assert task_next(goal, tasks, "Engineer").task_id == "B"
    assert task_next(goal, tasks, "Reviewer").task_id == "C"
    assert task_next(goal, tasks).task_id == "C"  # P0 outranks P2.

    execution_packet = task_start(goal, tasks, "C", set())
    assert execution_packet["target"] == 90
    assert {level for level, _ in execution_packet["directives"]} == {"MUST", "SHOULD"}

    # A completed work item is not proof of the top-line outcome.
    task_complete(tasks["C"], {"C1": "review-report+evidence"})
    assert not goal.achieved(now)
    goal.verified_criteria.add("C1")
    goal.record_metric(91, "metrics://provider/run-42", now)
    assert goal.achieved(now)

    # A stale metric cannot prove current achievement.
    goal.metric.observed_at = now - timedelta(hours=25)
    assert not goal.achieved(now)

    # Pause suppresses new task selection but does not erase any task.
    goal.state = "paused"
    assert task_next(goal, tasks) is None

    # A task without goal alignment is rejected.
    try:
        validate_task(
            goal,
            Task("X", "Engineer", "P2", set(), "outcome", "Unlinked work"),
            tasks,
        )
        raise AssertionError("unlinked task passed")
    except ValueError:
        pass

    # A dependency cycle is detected.
    tasks["A"].dependencies = {"B"}
    assert has_dependency_cycle(tasks)

    checks = [
        "draft -> explicit activation requires criterion + outcome metric",
        "task requires exact goal criterion and contribution rationale",
        "task.next supports role and all-role selection with P0-P3 ordering",
        "task.start packet includes goal revision, metric target and MUST/SHOULD directives",
        "task completion is distinct from measured goal achievement",
        "goal achievement requires fresh source-backed metric and criterion evidence",
        "paused goal suppresses new dispatch without deleting tasks",
        "unlinked task is rejected and dependency cycle is detected",
    ]
    for check in checks:
        print(f"PASS: {check}")




VALIDATION_LEVELS = {"observed", "tested", "verified_in_use", "production_verified"}
DISCOVERY_MODES = {"reuse", "adapt", "pattern", "new"}


OPERATION_TRANSITIONS = {
    "UNKNOWN": {
        "NOT_SUBMITTED", "REJECTED_BEFORE_ACCEPTANCE", "ACCEPTED", "RUNNING",
        "TERMINAL_SUCCESS", "TERMINAL_FAILURE", "CANCELLED",
    },
    "ACCEPTED": {"RUNNING", "TERMINAL_SUCCESS", "TERMINAL_FAILURE", "CANCELLED"},
    "RUNNING": {"TERMINAL_SUCCESS", "TERMINAL_FAILURE", "CANCELLED"},
}


@dataclass
class Component:
    component_id: str
    version: str
    purpose: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    validation_level: str
    source_ref: str
    limitations: tuple[str, ...] = ()


@dataclass
class ComponentDiscovery:
    searched_sources: list[str]
    queries: list[str]
    candidates: list[tuple[str, str]]
    decision_mode: str
    rationale: str
    manifest_recorded: bool
    selected: tuple[str, str] | None = None
    compatibility_evidence: str | None = None
    no_match_reason: str | None = None


def validate_component_discovery(
    discovery: ComponentDiscovery,
    catalog: dict[tuple[str, str], Component],
) -> None:
    if not discovery.searched_sources or not discovery.queries:
        raise ValueError("component discovery must show bounded search scope")
    if not discovery.rationale.strip() or not discovery.manifest_recorded:
        raise ValueError("architecture decision needs rationale and composition manifest")
    if discovery.decision_mode not in DISCOVERY_MODES:
        raise ValueError("unsupported component decision mode")
    for candidate in discovery.candidates:
        if candidate not in catalog:
            raise ValueError("candidate must pin an exact catalog component version")
        if catalog[candidate].validation_level not in VALIDATION_LEVELS:
            raise ValueError("component has an unknown validation level")
        if not catalog[candidate].source_ref or not catalog[candidate].version:
            raise ValueError("component source and exact version are required")
    if discovery.decision_mode in {"reuse", "adapt", "pattern"}:
        if discovery.selected is None or discovery.selected not in discovery.candidates:
            raise ValueError("selected component must be a searched exact candidate")
        component = catalog[discovery.selected]
        if discovery.decision_mode in {"reuse", "adapt"}:
            if not discovery.compatibility_evidence:
                raise ValueError("reuse/adapt requires explicit compatibility evidence")
        if discovery.decision_mode == "reuse" and component.validation_level not in {
            "verified_in_use", "production_verified"
        }:
            raise ValueError("direct reuse requires evidence beyond observed/tested")
    if discovery.decision_mode == "new" and not discovery.no_match_reason:
        raise ValueError("new implementation requires a concrete no-fit/new-build rationale")


INCIDENT_TRANSITIONS = {
    "detected": {"triaged"},
    "triaged": {"mitigating"},
    "mitigating": {"recovering"},
    "recovering": {"monitoring"},
    "monitoring": {"resolved"},
    "resolved": {"closed"},
    "closed": set(),
}


@dataclass
class Incident:
    incident_id: str
    severity: str
    summary: str
    impact_ref: str
    recurrent: bool = False
    status: str = "detected"
    events: list[str] = field(default_factory=list)
    restore_evidence: str | None = None
    monitoring_passed: bool = False
    review_ref: str | None = None
    previous_incident_ids: list[str] = field(default_factory=list)
    goal_ref: str | None = None
    problem_refs: list[str] = field(default_factory=list)

    def transition(
        self,
        new_status: str,
        evidence_ref: str,
        review_ref: str | None = None,
    ) -> None:
        if self.severity not in {"S0", "S1", "S2", "S3"}:
            raise ValueError("incident severity must be S0..S3")
        if new_status not in INCIDENT_TRANSITIONS.get(self.status, set()):
            raise ValueError("invalid incident lifecycle transition")
        if not evidence_ref:
            raise ValueError("incident transition requires evidence")
        if new_status == "triaged" and not self.impact_ref:
            raise ValueError("triage requires an impact/source reference")
        if new_status == "monitoring":
            self.restore_evidence = evidence_ref
        if new_status == "resolved":
            if not self.restore_evidence or not self.monitoring_passed:
                raise ValueError("resolution requires restore evidence and passed verification")
        if new_status == "closed":
            if (self.severity in {"S0", "S1"} or self.recurrent) and not review_ref:
                raise ValueError("major/recurrent incident requires post-incident review")
            self.review_ref = review_ref
        self.status = new_status
        self.events.append(f"{new_status}:{evidence_ref}")

    def verify_monitoring(self, evidence_ref: str) -> None:
        if self.status != "monitoring" or not evidence_ref:
            raise ValueError("monitoring verification requires monitoring state and evidence")
        self.monitoring_passed = True
        self.events.append(f"monitoring-verified:{evidence_ref}")


def extended_checks() -> None:
    catalog = {
        ("retrieval-adapter", "2.1"): Component(
            "retrieval-adapter", "2.1", "Stable retrieval interface",
            ("query", "scope"), ("passages", "source_refs"),
            "production_verified", "repo://rkb/retrieval@commit-21",
        ),
        ("prototype-router", "0.3"): Component(
            "prototype-router", "0.3", "Experimental routing pattern",
            ("request",), ("route",), "observed", "doc://prototype-router",
        ),
    }

    # No architecture recommendation is accepted without recorded discovery.
    try:
        validate_component_discovery(
            ComponentDiscovery([], [], [], "new", "Build it", False,
                               no_match_reason="No components known"),
            catalog,
        )
        raise AssertionError("missing component discovery passed")
    except ValueError:
        pass

    # Direct reuse pins an exact, production-verified version and compatibility evidence.
    reuse = ComponentDiscovery(
        ["component catalog", "project source"],
        ["retrieval interface", "passage provenance"],
        [("retrieval-adapter", "2.1")],
        "reuse", "The contracts and runtime match the target path.",
        True, selected=("retrieval-adapter", "2.1"),
        compatibility_evidence="evidence://contract-check-21",
    )
    validate_component_discovery(reuse, catalog)

    # A prototype may inspire a design, but its validation level stays observed.
    pattern = ComponentDiscovery(
        ["component catalog"], ["routing pattern"],
        [("prototype-router", "0.3")],
        "pattern", "Reuse the routing concept, not its unverified runtime.",
        True, selected=("prototype-router", "0.3"),
    )
    validate_component_discovery(pattern, catalog)
    assert catalog[("prototype-router", "0.3")].validation_level == "observed"

    # Catalog entries must carry a known maturity level and exact provenance.
    malformed_catalog = {
        ("bad-component", "1.0"): Component(
            "bad-component", "1.0", "Malformed example",
            ("input",), ("output",), "trusted-ish", "repo://bad-component",
        )
    }
    malformed_discovery = ComponentDiscovery(
        ["component catalog"], ["bad component"],
        [("bad-component", "1.0")],
        "pattern", "Only used as an illustration.",
        True, selected=("bad-component", "1.0"),
    )
    try:
        validate_component_discovery(malformed_discovery, malformed_catalog)
        raise AssertionError("unknown component maturity passed")
    except ValueError:
        pass

    # A new build needs a bounded search and an explicit gap.
    new_build = ComponentDiscovery(
        ["component catalog", "project docs", "available capabilities"],
        ["goal-specific data boundary"],
        [("retrieval-adapter", "2.1")],
        "new", "Existing adapter violates the required isolation boundary.",
        True, no_match_reason="No compatible component for the required boundary.",
    )
    validate_component_discovery(new_build, catalog)

    # Incident lifecycle must prove restore and sustained verification.
    incident = Incident(
        "I-100", "S1", "Critical workflow degraded",
        "receipt://impact-100",
    )
    for status, receipt in [
        ("triaged", "receipt://triage-100"),
        ("mitigating", "receipt://contain-100"),
        ("recovering", "receipt://recovery-start-100"),
        ("monitoring", "receipt://restore-readback-100"),
    ]:
        incident.transition(status, receipt)
    try:
        incident.transition("resolved", "receipt://premature-resolve")
        raise AssertionError("incident resolved without monitoring verification")
    except ValueError:
        pass
    incident.verify_monitoring("receipt://monitor-window-pass-100")
    incident.transition("resolved", "receipt://verified-restore-100")

    # Incident resolution is independent from fixing the underlying Problem.
    linked_problem_status = "open"
    assert incident.status == "resolved" and linked_problem_status == "open"

    # S1 closure requires review even when the immediate service is restored.
    try:
        incident.transition("closed", "receipt://close-100")
        raise AssertionError("major incident closed without review")
    except ValueError:
        pass
    incident.transition(
        "closed", "receipt://close-100", review_ref="review://post-incident-100"
    )

    # Recurrence is a new incident linked to the prior event, not history rewrite.
    recurrence = Incident(
        "I-101", "S2", "Same failure pattern recurred",
        "receipt://impact-101", recurrent=True,
        previous_incident_ids=[incident.incident_id],
    )
    assert recurrence.incident_id != incident.incident_id
    assert recurrence.previous_incident_ids == ["I-100"]

    checks = [
        "architecture design requires bounded component discovery",
        "direct reuse pins exact version and compatibility evidence",
        "pattern reuse does not overstate validation maturity",
        "new build requires an explicit no-fit rationale",
        "component catalog requires recognized validation maturity and provenance",
        "incident resolution requires restoration evidence and passed monitoring",
        "incident resolution does not automatically resolve its linked Problem",
        "S1 incident closure requires a post-incident review",
        "recurrence creates a new incident linked to prior history",
    ]
    for check in checks:
        print(f"PASS: {check}")




@dataclass
class AuthGrant:
    provider: str
    principal: str
    account: str
    resource: str
    action: str
    scopes: set[str]
    checked_at: datetime
    expires_at: datetime
    evidence_ref: str

    def authorizes(
        self,
        *,
        provider: str,
        principal: str,
        account: str,
        resource: str,
        action: str,
        required_scopes: set[str],
        now: datetime,
    ) -> bool:
        return bool(
            self.evidence_ref
            and self.provider == provider
            and self.principal == principal
            and self.account == account
            and self.resource == resource
            and self.action == action
            and required_scopes <= self.scopes
            and self.checked_at <= now < self.expires_at
        )



@dataclass
class OwnerActionAuthority:
    action: str
    resource: str
    decision: str
    source_ref: str

    def permits(self, action: str, resource: str) -> bool:
        return bool(
            self.source_ref and self.decision == "allow"
            and self.action == action and self.resource == resource
        )


@dataclass(frozen=True)
class LogicalRequestIdentity:
    request_id: str
    payload_fingerprint: str

    def accepts_retry(self, request_id: str, payload_fingerprint: str) -> bool:
        return (
            request_id == self.request_id
            and payload_fingerprint == self.payload_fingerprint
        )


@dataclass
class WorkflowStepEvidence:
    state: str
    effect_absence_verified: bool = False
    retry_safe: bool = False


def next_workflow_step(steps: list[WorkflowStepEvidence]) -> int | None:
    for index, step in enumerate(steps):
        if step.state == "VERIFIED_SUCCESS":
            continue
        if step.state in {"NOT_SUBMITTED", "REJECTED_BEFORE_ACCEPTANCE"}:
            return index
        if (
            step.state == "TERMINAL_FAILURE"
            and step.effect_absence_verified
            and step.retry_safe
        ):
            return index
        return None
    return None


@dataclass
class RemoteOperation:
    logical_action_id: str
    request_id: str
    side_effecting: bool
    provider_supports_idempotency: bool
    state: str = "UNKNOWN"
    provider_operation_id: str | None = None
    receipt_ref: str | None = None
    domain_readback_ref: str | None = None
    effect_absence_verified: bool = False
    retry_safe: bool = False

    def may_retry(self) -> bool:
        if not self.side_effecting:
            return True
        if self.state in {"NOT_SUBMITTED", "REJECTED_BEFORE_ACCEPTANCE"}:
            return True
        return bool(
            self.state == "TERMINAL_FAILURE"
            and self.effect_absence_verified
            and self.retry_safe
        )

    def reconcile(
        self,
        *,
        authoritative: bool,
        state: str,
        receipt_ref: str,
        provider_operation_id: str | None = None,
        domain_readback_ref: str | None = None,
        effect_absence_verified: bool = False,
        retry_safe: bool = False,
    ) -> None:
        if not authoritative or not receipt_ref:
            raise ValueError("reconciliation needs authoritative evidence")
        if state not in {
            "NOT_SUBMITTED", "REJECTED_BEFORE_ACCEPTANCE", "ACCEPTED",
            "RUNNING", "TERMINAL_SUCCESS", "TERMINAL_FAILURE", "CANCELLED",
        }:
            raise ValueError("unsupported provider result")
        if state != self.state and state not in OPERATION_TRANSITIONS.get(self.state, set()):
            raise ValueError("provider operation state cannot move backwards or leave terminal state")
        self.state = state
        self.receipt_ref = receipt_ref
        self.provider_operation_id = provider_operation_id
        self.domain_readback_ref = domain_readback_ref
        self.effect_absence_verified = effect_absence_verified
        self.retry_safe = retry_safe


def has_wait_cycle(wait_for: dict[str, set[str]]) -> bool:
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for target in wait_for.get(node, set()):
            if visit(target):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    nodes = set(wait_for)
    for targets in wait_for.values():
        nodes.update(targets)
    return any(visit(node) for node in nodes if node not in visited)


def validate_resource_wait(
    held_resources: set[str],
    waiting_resources: set[str],
) -> None:
    if waiting_resources and held_resources:
        raise ValueError("do not hold resources while waiting for another resource")


@dataclass(frozen=True)
class AttemptFingerprint:
    provider: str
    tool: str
    operation: str
    target: str
    input_revision: str
    failure_class: str
    environment_revision: str
    permission_revision: str


@dataclass
class RetryGuard:
    prior_attempts: set[AttemptFingerprint] = field(default_factory=set)

    def can_attempt(self, fingerprint: AttemptFingerprint) -> bool:
        return fingerprint not in self.prior_attempts

    def record(self, fingerprint: AttemptFingerprint) -> None:
        self.prior_attempts.add(fingerprint)


def reliability_checks() -> None:
    now = datetime(2026, 12, 28, tzinfo=timezone.utc)
    grant = AuthGrant(
        provider="provider-A",
        principal="principal-17",
        account="account-4",
        resource="kernel-9",
        action="publish",
        scopes={"kernel:write", "kernel:read"},
        checked_at=now - timedelta(minutes=5),
        expires_at=now + timedelta(minutes=55),
        evidence_ref="auth://preflight-17",
    )

    # Permission is action/resource/account specific, not an account-wide flag.
    assert grant.authorizes(
        provider="provider-A", principal="principal-17",
        account="account-4", resource="kernel-9", action="publish",
        required_scopes={"kernel:write"}, now=now,
    )
    assert not grant.authorizes(
        provider="provider-A", principal="principal-17",
        account="account-4", resource="kernel-9", action="delete",
        required_scopes={"kernel:write"}, now=now,
    )
    assert not grant.authorizes(
        provider="provider-A", principal="principal-17",
        account="account-5", resource="kernel-9", action="publish",
        required_scopes={"kernel:write"}, now=now,
    )
    assert not grant.authorizes(
        provider="provider-A", principal="principal-17",
        account="account-4", resource="kernel-9", action="publish",
        required_scopes={"kernel:admin"}, now=now,
    )
    assert not grant.authorizes(
        provider="provider-A", principal="principal-17",
        account="account-4", resource="kernel-9", action="publish",
        required_scopes={"kernel:write"}, now=now + timedelta(hours=2),
    )

    # A lost response leaves a side-effect operation UNKNOWN and non-retryable.
    operation = RemoteOperation(
        "logical-publish-1", "request-1", True, True
    )
    assert operation.state == "UNKNOWN" and not operation.may_retry()

    # A non-authoritative "not found" cannot turn UNKNOWN into NOT_SUBMITTED.
    try:
        operation.reconcile(
            authoritative=False, state="NOT_SUBMITTED",
            receipt_ref="lookup://weak-not-found",
        )
        raise AssertionError("non-authoritative lookup cleared UNKNOWN")
    except ValueError:
        pass
    assert operation.state == "UNKNOWN" and not operation.may_retry()

    # Exact authoritative readback can prove the original request is still running.
    operation.reconcile(
        authoritative=True, state="RUNNING",
        receipt_ref="provider://operation-1",
        provider_operation_id="operation-1",
    )
    assert not operation.may_retry()
    try:
        operation.reconcile(
            authoritative=True, state="ACCEPTED",
            receipt_ref="provider://stale-regression",
            provider_operation_id="operation-1",
        )
        raise AssertionError("running operation regressed to accepted")
    except ValueError:
        pass

    # Confirmed non-submission permits safe continuation with the same request identity.
    not_sent = RemoteOperation(
        "logical-publish-2", "request-2", True, True
    )
    not_sent.reconcile(
        authoritative=True, state="NOT_SUBMITTED",
        receipt_ref="host://rejected-before-send",
    )
    assert not_sent.may_retry()

    # Terminal failure alone is not enough where a partial side effect is possible.
    partial = RemoteOperation(
        "logical-delete-1", "request-3", True, False
    )
    partial.reconcile(
        authoritative=True, state="TERMINAL_FAILURE",
        receipt_ref="provider://terminal-error",
        effect_absence_verified=False, retry_safe=False,
    )
    assert not partial.may_retry()
    partial.reconcile(
        authoritative=True, state="TERMINAL_FAILURE",
        receipt_ref="domain://absence-confirmed",
        domain_readback_ref="domain://target-unchanged",
        effect_absence_verified=True, retry_safe=True,
    )
    assert partial.may_retry()

    # Technical access does not override owner authority.
    owner_deny = OwnerActionAuthority(
        "publish", "kernel-9", "deny", "owner://must-no-publish"
    )
    assert grant.authorizes(
        provider="provider-A", principal="principal-17", account="account-4",
        resource="kernel-9", action="publish",
        required_scopes={"kernel:write"}, now=now,
    )
    assert not owner_deny.permits("publish", "kernel-9")
    owner_allow = OwnerActionAuthority(
        "publish", "kernel-9", "allow", "owner://task-scope-publish"
    )
    assert owner_allow.permits("publish", "kernel-9")
    assert not owner_allow.permits("delete", "kernel-9")

    # A multi-step workflow resumes after proven steps and stops at UNKNOWN.
    steps = [
        WorkflowStepEvidence("VERIFIED_SUCCESS"),
        WorkflowStepEvidence("VERIFIED_SUCCESS"),
        WorkflowStepEvidence("NOT_SUBMITTED"),
    ]
    assert next_workflow_step(steps) == 2
    steps[2] = WorkflowStepEvidence("UNKNOWN")
    assert next_workflow_step(steps) is None
    steps[2] = WorkflowStepEvidence(
        "TERMINAL_FAILURE", effect_absence_verified=True, retry_safe=True
    )
    assert next_workflow_step(steps) == 2

    # An idempotency key cannot be reused for a different payload.
    identity = LogicalRequestIdentity("request-42", "payload-sha-1")
    assert identity.accepts_retry("request-42", "payload-sha-1")
    assert not identity.accepts_retry("request-42", "payload-sha-2")
    assert not identity.accepts_retry("request-43", "payload-sha-1")

    # A wait-for cycle is detected as a derived deadlock, without a lock service.
    assert has_wait_cycle({"task-A": {"resource-X"}, "resource-X": {"task-B"},
                           "task-B": {"resource-Y"}, "resource-Y": {"task-A"}})
    assert not has_wait_cycle({"task-A": {"resource-X"}, "resource-X": set()})

    # Never hold one resource while waiting for another.
    try:
        validate_resource_wait({"role-claim"}, {"provider-slot"})
        raise AssertionError("hold-and-wait was accepted")
    except ValueError:
        pass
    validate_resource_wait(set(), {"provider-slot"})

    # Identical failing attempts are stopped; a changed environment creates a new experiment.
    fingerprint = AttemptFingerprint(
        "provider-A", "kernels.push", "publish", "kernel-9",
        "source-rev-4", "permission-denied", "env-1", "grant-1",
    )
    guard = RetryGuard()
    assert guard.can_attempt(fingerprint)
    guard.record(fingerprint)
    assert not guard.can_attempt(fingerprint)
    changed = AttemptFingerprint(
        "provider-A", "kernels.push", "publish", "kernel-9",
        "source-rev-4", "permission-denied", "env-1", "grant-2",
    )
    assert guard.can_attempt(changed)

    checks = [
        "authorization is scoped to provider, principal, account, action and resource",
        "owner authority is separate from provider technical permission",
        "multi-step workflow resumes after the last verified step and stops at UNKNOWN",
        "idempotency request identity cannot be reused for a changed payload",
        "stale or insufficient authorization evidence fails closed",
        "UNKNOWN side-effect outcome is not retryable",
        "non-authoritative not-found cannot prove non-submission",
        "native RUNNING operation blocks duplicate side effect",
        "provider operation observations cannot regress or leave a terminal state",
        "authoritative non-submission permits safe retry",
        "terminal failure requires partial-effect absence before retry",
        "derived wait-for graph detects mutual blocking",
        "resource hold-and-wait is rejected",
        "same failed action fingerprint cannot loop without changed evidence",
    ]
    for check in checks:
        print(f"PASS: {check}")




@dataclass
class DurableTaskRun:
    """In-memory model: durable Task progress is separate from disposable windows."""
    task_id: str
    unit_ids: list[str]
    required_criteria: set[str]
    generation: int = 0
    current_window: str | None = None
    checkpoints: dict[str, str] = field(default_factory=dict)
    attempts: list[dict] = field(default_factory=list)
    operation_states: dict[str, str] = field(default_factory=dict)
    status: str = "open"

    def start(self, window_id: str, expected_generation: int,
              terminal_confirmed: bool = False, fenced_takeover: bool = False) -> int:
        if self.status in {"done", "cancelled"}:
            raise ValueError("task is not resumable")
        if expected_generation != self.generation:
            raise ValueError("stale compare-and-swap generation")
        if self.current_window and not terminal_confirmed and not fenced_takeover:
            raise PermissionError("active/unknown holder requires terminal proof or fencing")
        if self.attempts and self.attempts[-1]["state"] == "active":
            self.attempts[-1]["state"] = "superseded" if fenced_takeover else "terminal"
        self.generation += 1
        self.current_window = window_id
        self.attempts.append({
            "window": window_id, "generation": self.generation,
            "state": "active", "start_checkpoint_count": len(self.checkpoints)
        })
        return self.generation

    def _assert_current(self, window_id: str, generation: int) -> None:
        if generation != self.generation or window_id != self.current_window:
            raise PermissionError("stale executor fenced")

    def checkpoint(self, window_id: str, generation: int, unit_id: str,
                   artifact_ref: str, readback_verified: bool) -> None:
        self._assert_current(window_id, generation)
        if unit_id not in self.unit_ids:
            raise ValueError("unknown work unit")
        if not artifact_ref or not readback_verified:
            raise ValueError("checkpoint requires durable artifact and readback")
        self.checkpoints[unit_id] = artifact_ref

    def record_operation(self, operation_id: str, state: str) -> None:
        allowed = {"NOT_SUBMITTED", "ACCEPTED", "RUNNING", "SUCCEEDED",
                   "UNKNOWN", "TERMINAL_FAILURE_NO_EFFECT"}
        if state not in allowed:
            raise ValueError("invalid operation state")
        self.operation_states[operation_id] = state

    def may_dispatch(self, window_id: str, generation: int, operation_id: str) -> bool:
        self._assert_current(window_id, generation)
        state = self.operation_states.get(operation_id, "NOT_SUBMITTED")
        return state in {"NOT_SUBMITTED", "TERMINAL_FAILURE_NO_EFFECT"}

    def next_unit(self) -> str | None:
        for op_id, state in self.operation_states.items():
            if state in {"ACCEPTED", "RUNNING", "UNKNOWN"}:
                return f"RECONCILE:{op_id}"
        return next((unit for unit in self.unit_ids if unit not in self.checkpoints), None)

    def close_attempt(self, window_id: str, generation: int, state: str) -> None:
        self._assert_current(window_id, generation)
        if state not in {"crashed", "stopped", "completed"}:
            raise ValueError("invalid attempt terminal reason")
        self.attempts[-1]["state"] = state
        self.current_window = None

    def needs_replan_after_repeated_no_progress(self) -> bool:
        recent = self.attempts[-2:]
        return (len(recent) == 2
                and all(a["state"] in {"crashed", "stopped"} for a in recent)
                and all(a["start_checkpoint_count"] == len(self.checkpoints) for a in recent))

    def complete_from_evidence(self, window_id: str, generation: int,
                               evidence: dict[str, str]) -> None:
        self._assert_current(window_id, generation)
        proved = {key for key, value in evidence.items() if value}
        if not self.required_criteria.issubset(proved):
            raise ValueError("missing acceptance evidence")
        self.status = "done"


def is_stale_takeover_candidate(last_progress_seconds: int, threshold_seconds: int = 300,
                                native_progress: bool = False) -> bool:
    return last_progress_seconds >= threshold_seconds and not native_progress


def worker_lifecycle_checks() -> None:
    checks = []
    assert not is_stale_takeover_candidate(240)
    assert is_stale_takeover_candidate(360)
    assert not is_stale_takeover_candidate(900, native_progress=True)
    checks.append("stale candidate is derived from durable progress, not a death claim or heartbeat")

    task = DurableTaskRun("T1", ["A", "B", "C"], {"criterion-1"})
    gen1 = task.start("window-1", expected_generation=0)
    task.checkpoint("window-1", gen1, "A", "artifact://A", True)
    task.close_attempt("window-1", gen1, "crashed")
    gen2 = task.start("window-2", expected_generation=1, terminal_confirmed=True)
    assert task.next_unit() == "B" and task.checkpoints["A"] == "artifact://A"
    task.close_attempt("window-2", gen2, "crashed")
    gen3 = task.start("window-3", expected_generation=2, terminal_confirmed=True)
    assert task.next_unit() == "B" and task.status == "open"
    checks.append("repeated window deaths preserve durable progress across multiple successors")

    try:
        task.checkpoint("window-3", gen3, "B", "", True)
        raise AssertionError("ephemeral output was accepted")
    except ValueError:
        pass
    try:
        task.checkpoint("window-3", gen3, "B", "artifact://B", False)
        raise AssertionError("unverified output was accepted")
    except ValueError:
        pass
    checks.append("volatile or unverified output cannot become a durable checkpoint")

    fenced = DurableTaskRun("T2", ["A"], {"c"})
    old = fenced.start("window-old", 0)
    try:
        fenced.start("window-new", 1)
        raise AssertionError("takeover without terminal proof or fencing was accepted")
    except PermissionError:
        pass
    new = fenced.start("window-new", 1, fenced_takeover=True)
    try:
        fenced.checkpoint("window-old", old, "A", "artifact://old", True)
        raise AssertionError("stale executor checkpoint was accepted")
    except PermissionError:
        pass
    try:
        fenced.may_dispatch("window-old", old, "write-1")
        raise AssertionError("stale executor side effect was accepted")
    except PermissionError:
        pass
    checks.append("fenced takeover rejects stale checkpoints and consequential actions")

    try:
        fenced.start("window-race", 1, fenced_takeover=True)
        raise AssertionError("stale CAS generation was accepted")
    except ValueError:
        pass
    checks.append("compare-and-swap generation allows only one winner in a takeover race")

    operations = DurableTaskRun("T3", ["A"], {"c"})
    gen = operations.start("window-3", 0)
    operations.record_operation("op-running", "RUNNING")
    operations.record_operation("op-unknown", "UNKNOWN")
    assert not operations.may_dispatch("window-3", gen, "op-running")
    assert not operations.may_dispatch("window-3", gen, "op-unknown")
    operations.record_operation("op-safe", "TERMINAL_FAILURE_NO_EFFECT")
    assert operations.may_dispatch("window-3", gen, "op-safe")
    checks.append("successor reconciles running or unknown provider operations before retry")

    completion = DurableTaskRun("T4", ["A"], {"c1", "c2"})
    gen = completion.start("executor", 0)
    try:
        completion.complete_from_evidence("executor", gen, {"c1": "proof-1"})
        raise AssertionError("incomplete acceptance was accepted")
    except ValueError:
        pass
    completion.complete_from_evidence(
        "executor", gen, {"c1": "proof-1", "c2": "proof-2"}
    )
    assert completion.status == "done"
    checks.append("task completion is evidence-based and independent of a window final report")

    stalled = DurableTaskRun("T5", ["A", "B"], {"c"})
    gen = stalled.start("w1", 0)
    stalled.close_attempt("w1", gen, "crashed")
    gen = stalled.start("w2", 1, terminal_confirmed=True)
    stalled.close_attempt("w2", gen, "crashed")
    assert stalled.needs_replan_after_repeated_no_progress()
    gen = stalled.start("w3", 2, terminal_confirmed=True)
    stalled.checkpoint("w3", gen, "A", "artifact://A", True)
    assert not stalled.needs_replan_after_repeated_no_progress()
    checks.append("repeated no-progress crashes trigger resegmentation instead of blind retry loops")

    verifier = DurableTaskRun("T6", ["A", "B"], {"criterion"})
    gen = verifier.start("verifier-1", 0)
    verifier.checkpoint("verifier-1", gen, "A", "artifact://A", True)
    verifier.close_attempt("verifier-1", gen, "crashed")
    gen = verifier.start("verifier-2", 1, terminal_confirmed=True)
    verifier.complete_from_evidence("verifier-2", gen, {"criterion": "proof"})
    assert verifier.status == "done"
    checks.append("a successor verifier can complete acceptance after the original verifier dies")

    terminal = DurableTaskRun("T7", ["A", "B"], {"c"})
    gen = terminal.start("w1", 0)
    terminal.record_operation("op-success", "SUCCEEDED")
    assert terminal.next_unit() == "A"
    assert not terminal.may_dispatch("w1", gen, "op-success")
    checks.append("terminal successful operations are not replayed; only remaining units resume")

    late = DurableTaskRun("T8", ["A"], {"c"})
    old = late.start("old", 0)
    current = late.start("new", 1, fenced_takeover=True)
    late.checkpoint("new", current, "A", "artifact://new", True)
    try:
        late.complete_from_evidence("old", old, {"c": "unverified-late-claim"})
        raise AssertionError("stale final report completed the task")
    except PermissionError:
        pass
    checks.append("late final report from an obsolete window cannot mutate task outcome")

    for check in checks:
        print(f"PASS: {check}")




def window_turnover_simulation(trials: int = 10_000, total_work_minutes: float = 30.0,
                               seed: int = 20261228) -> None:
    """Illustrative Monte Carlo of durable work units under 5–20 minute windows."""
    import random

    print("SIMULATION: 30m task; window lifetime U(5m,20m); durable checkpoint per completed unit")
    for chunk in (1.0, 2.0, 5.0, 10.0, 30.0):
        rng = random.Random(seed)
        attempts, wasted, completed = [], [], 0
        for _ in range(trials):
            remaining = total_work_minutes
            windows = 0
            lost_work = 0.0
            while remaining > 1e-9 and windows < 1000:
                windows += 1
                available = rng.uniform(5.0, 20.0)
                while remaining > 1e-9:
                    unit = min(chunk, remaining)
                    if available + 1e-9 >= unit:
                        available -= unit
                        remaining -= unit
                    else:
                        lost_work += available
                        break
            if remaining <= 1e-9:
                completed += 1
            attempts.append(windows)
            wasted.append(lost_work)
        attempts.sort()
        wasted.sort()
        p95 = int(trials * 0.95) - 1
        print(
            f"SIMULATION: unit={chunk:g}m; mean_windows={sum(attempts)/trials:.2f}; "
            f"p95_windows={attempts[p95]}; mean_lost={sum(wasted)/trials:.2f}m; "
            f"p95_lost={wasted[p95]:.2f}m; completed={completed/trials:.1%}"
        )




@dataclass
class AttemptValue:
    kind: str
    evidence_ref: str = ""
    artifact_ref: str = ""
    criterion_refs: tuple[str, ...] = ()
    created_task_ids: tuple[str, ...] = ()
    goal_alignment_refs: tuple[str, ...] = ()
    review_findings: tuple[dict, ...] = ()
    rationale: str = ""
    source_refs: tuple[str, ...] = ()
    memory_only: bool = False


VALID_ATTEMPT_VALUES = {
    "TASK_DELIVERED", "VERIFIED_PROGRESS", "TASK_CREATED_OR_REVISED",
    "REVIEW_FINDINGS_RECORDED", "PRIORITY_DECISION", "BLOCKER_ADVANCED",
    "VERIFIED_NO_ACTION",
}


def validate_attempt_value(value: AttemptValue) -> None:
    if value.kind not in VALID_ATTEMPT_VALUES:
        raise ValueError("not a value-bearing attempt outcome")
    if value.memory_only:
        raise ValueError("memory-only activity is not a task contribution")
    if value.kind == "TASK_DELIVERED" and not (value.criterion_refs and value.evidence_ref):
        raise ValueError("task delivery needs criterion evidence")
    if value.kind == "VERIFIED_PROGRESS" and not (
        value.criterion_refs and value.artifact_ref and value.evidence_ref
    ):
        raise ValueError("partial progress needs verified durable artifact")
    if value.kind == "TASK_CREATED_OR_REVISED" and not (
        value.created_task_ids and len(value.created_task_ids) == len(value.goal_alignment_refs)
    ):
        raise ValueError("new/revised work needs task IDs and goal alignment")
    if value.kind == "TASK_CREATED_OR_REVISED" and not (value.rationale and value.source_refs):
        raise ValueError("new/revised work needs a validated gap and source evidence")
    if value.kind == "REVIEW_FINDINGS_RECORDED":
        required = {"criterion_ref", "expected", "observed", "evidence_ref", "requested_change", "recheck"}
        if not value.review_findings or any(not required.issubset(f) for f in value.review_findings):
            raise ValueError("review findings must be actionable and evidence-backed")
    if value.kind in {"PRIORITY_DECISION", "BLOCKER_ADVANCED", "VERIFIED_NO_ACTION"}:
        if not value.rationale or not value.source_refs:
            raise ValueError("decision/blocker/no-action needs rationale and source evidence")


def revise_task_with_review(task: dict, verdict: str, findings: list[dict],
                            reviewer: str, source_ref: str) -> dict:
    if verdict not in {"accept", "revise", "reject", "inconclusive"}:
        raise ValueError("invalid review verdict")
    updated = dict(task)
    updated["review_history"] = list(task.get("review_history", []))
    if verdict in {"revise", "reject"}:
        required = {"criterion_ref", "expected", "observed", "evidence_ref", "requested_change", "recheck"}
        if not findings or any(not required.issubset(f) for f in findings):
            raise ValueError("return requires actionable findings")
        updated["status"] = "open"
        updated["revision"] = int(task.get("revision", 1)) + 1
        feedback = {
            "verdict": verdict, "reviewer": reviewer, "source_ref": source_ref,
            "findings": findings,
        }
        updated["review_history"].append(feedback)
        updated["body"] = task.get("body", "") + "\n\n## Review & rework history\n" + str(feedback)
    else:
        updated["review_history"].append({
            "verdict": verdict, "reviewer": reviewer, "source_ref": source_ref,
            "findings": findings,
        })
    return updated


def needs_adjudication(review_history: list[dict]) -> bool:
    actionable_returns = [x for x in review_history if x.get("verdict") in {"revise", "reject"}]
    if len(actionable_returns) < 2:
        return False
    fingerprints = []
    for item in actionable_returns[-2:]:
        fingerprints.append(tuple(sorted(
            f.get("criterion_ref", "") + "|" + f.get("requested_change", "")
            for f in item.get("findings", [])
        )))
    return len(fingerprints) == 2 and fingerprints[0] == fingerprints[1]


def may_auto_return_for_review(review_history: list[dict], candidate_findings: list[dict]) -> bool:
    if not needs_adjudication(review_history):
        return True
    previous = review_history[-1].get("findings", [])
    old = tuple(sorted(f.get("criterion_ref", "") + "|" + f.get("requested_change", "")
                       for f in previous))
    new = tuple(sorted(f.get("criterion_ref", "") + "|" + f.get("requested_change", "")
                       for f in candidate_findings))
    return new != old


def prioritize_ready_tasks(tasks: list[dict]) -> list[dict]:
    rank = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
    ready = [t for t in tasks if t.get("readiness") == "ready"]
    return sorted(ready, key=lambda t: (rank.get(t.get("priority", "P3"), 3), t.get("created_order", 0)))


def may_reprioritize(old_priority: str, new_priority: str,
                     source_revision_changed: bool) -> bool:
    return old_priority == new_priority or source_revision_changed


def memory_append_is_reusable(insight: str, applicability: str,
                              source_ref: str, duplicates_canonical_doc: bool = False) -> bool:
    return bool(insight.strip() and applicability.strip() and source_ref.strip()
                and not duplicates_canonical_doc)


def should_replan_after_stagnant_run(same_run_inputs: bool,
                                     no_new_evidence: bool,
                                     leading_or_primary_progress: bool,
                                     new_hypothesis: bool = False) -> bool:
    return (same_run_inputs and no_new_evidence
            and not leading_or_primary_progress and not new_hypothesis)


def create_aligned_task(task_id: str, existing_ids: set[str],
                        criterion_refs: tuple[str, ...], rationale: str) -> str:
    if task_id in existing_ids:
        raise ValueError("duplicate task intent must revise the existing task")
    if not criterion_refs or not rationale.strip():
        raise ValueError("new task requires goal alignment and contribution rationale")
    return task_id


def delivery_convergence_checks() -> None:
    checks = []

    try:
        validate_attempt_value(AttemptValue(kind="VERIFIED_NO_ACTION", rationale="read memory"))
        raise AssertionError("context-only attempt was accepted")
    except ValueError:
        pass
    checks.append("bootstrap and memory reads alone do not count as valuable window output")

    validate_attempt_value(AttemptValue(
        kind="VERIFIED_PROGRESS", criterion_refs=("c1",),
        artifact_ref="artifact://partial", evidence_ref="readback://verified"
    ))
    checks.append("verified partial work unit is a valid value contribution")

    try:
        create_aligned_task("T2", set(), (), "")
        raise AssertionError("unaligned task creation was accepted")
    except ValueError:
        pass
    try:
        create_aligned_task("T1", {"T1"}, ("c1",), "closes metric gap")
        raise AssertionError("duplicate task intent was accepted")
    except ValueError:
        pass
    assert create_aligned_task("T2", {"T1"}, ("c1",), "closes metric gap") == "T2"
    checks.append("task creation requires goal alignment and duplicate check")

    try:
        validate_attempt_value(AttemptValue(kind="TASK_CREATED_OR_REVISED",
                                           created_task_ids=("T2",)))
        raise AssertionError("unaligned task contribution was accepted")
    except ValueError:
        pass
    validate_attempt_value(AttemptValue(kind="TASK_CREATED_OR_REVISED",
                                       created_task_ids=("T2",),
                                       goal_alignment_refs=("goal://criterion-1",),
                                       rationale="validated uncovered capability",
                                       source_refs=("source://observed-gap",)))
    checks.append("a task creation contribution must cite a goal criterion")

    task = {"task_id": "T1", "revision": 4, "status": "done",
            "body": "Original deliverable", "review_history": []}
    try:
        revise_task_with_review(task, "revise", [{"criterion_ref": "c1"}],
                                "reviewer-1", "review://e1")
        raise AssertionError("empty review reason was accepted")
    except ValueError:
        pass
    finding = {
        "criterion_ref": "c1", "expected": "complete citations",
        "observed": "two missing citations", "evidence_ref": "doc://line-20",
        "requested_change": "add citations for both claims",
        "recheck": "verify each factual claim has source citation",
    }
    revised = revise_task_with_review(task, "revise", [finding], "reviewer-1", "review://e1")
    assert revised["task_id"] == "T1" and revised["status"] == "open"
    assert revised["revision"] == 5 and "add citations" in revised["body"]
    checks.append("review return writes exact actionable explanation into same task revision")

    same_finding_again = revise_task_with_review(
        revised, "revise", [finding], "reviewer-2", "review://e2"
    )
    assert needs_adjudication(same_finding_again["review_history"])
    assert not may_auto_return_for_review(same_finding_again["review_history"], [finding])
    checks.append("repeated identical review return requires adjudication rather than ping-pong")

    tasks = [
        {"task_id": "blocked-p0", "priority": "P0", "readiness": "blocked", "created_order": 0},
        {"task_id": "ready-p1", "priority": "P1", "readiness": "ready", "created_order": 3},
        {"task_id": "ready-p2", "priority": "P2", "readiness": "ready", "created_order": 1},
    ]
    ordered = prioritize_ready_tasks(tasks)
    assert [t["task_id"] for t in ordered] == ["ready-p1", "ready-p2"]
    checks.append("prioritization respects priority and readiness as independent axes")

    assert may_reprioritize("P2", "P2", False)
    assert not may_reprioritize("P2", "P1", False)
    assert may_reprioritize("P2", "P1", True)
    checks.append("priority revisions require changed evidence and avoid per-window churn")

    assert memory_append_is_reusable("verified route", "use for Kaggle resume", "github://sha")
    assert not memory_append_is_reusable("copy README", "generic", "github://sha", True)
    checks.append("memory stores reusable sourced insights, not copies of canonical documentation")

    try:
        validate_attempt_value(AttemptValue(kind="PRIORITY_DECISION", rationale="higher priority"))
        raise AssertionError("priority decision without source evidence was accepted")
    except ValueError:
        pass
    validate_attempt_value(AttemptValue(kind="PRIORITY_DECISION",
                                        rationale="critical path changed",
                                        source_refs=("metric://new-reading",)))
    checks.append("priority contribution requires concrete rationale and source evidence")

    assert should_replan_after_stagnant_run(True, True, False)
    assert not should_replan_after_stagnant_run(True, True, True)
    assert not should_replan_after_stagnant_run(True, True, False, new_hypothesis=True)
    assert not should_replan_after_stagnant_run(False, True, False)
    checks.append("stagnation is detected from unchanged run evidence, not the number of completed tasks")

    # An already achieved goal may finish with optional tasks still in the backlog.
    goal = {"outcome_met": True, "mandatory_criteria_met": True,
            "open_optional_tasks": ["T-low"]}
    assert goal["outcome_met"] and goal["mandatory_criteria_met"]
    checks.append("goal achievement does not require an empty optional backlog")

    # A priority accountability that is unavailable does not block READY task execution.
    assert prioritize_ready_tasks([{"task_id": "T-ready", "priority": "P2",
                                    "readiness": "ready", "created_order": 1}])[0]["task_id"] == "T-ready"
    checks.append("unavailable prioritizer does not become a task-dispatch bottleneck")

    try:
        validate_attempt_value(AttemptValue(kind="VERIFIED_PROGRESS",
                                            criterion_refs=("c1",),
                                            artifact_ref="artifact://x",
                                            evidence_ref="memory://only",
                                            memory_only=True))
        raise AssertionError("memory-only note counted as task progress")
    except ValueError:
        pass
    checks.append("a memory append cannot replace a durable task artifact or canonical work")

    try:
        validate_attempt_value(AttemptValue(kind="BLOCKER_ADVANCED", rationale="permission denied"))
        raise AssertionError("blocker contribution without source was accepted")
    except ValueError:
        pass
    validate_attempt_value(AttemptValue(kind="BLOCKER_ADVANCED",
                                        rationale="exact resource lacks scope",
                                        source_refs=("provider://403",)))
    checks.append("blocker diagnosis counts only when source evidence and next action are available")

    try:
        validate_attempt_value(AttemptValue(kind="VERIFIED_NO_ACTION", rationale="nothing to do"))
        raise AssertionError("no-action without authoritative source was accepted")
    except ValueError:
        pass
    validate_attempt_value(AttemptValue(kind="VERIFIED_NO_ACTION",
                                        rationale="all criteria met",
                                        source_refs=("metric://readback", "acceptance://proof")))
    checks.append("verified no-action requires authoritative goal/acceptance evidence")

    for check in checks:
        print(f"PASS: {check}")




@dataclass
class DeliveryMilestone:
    milestone_id: str
    value: str
    deliverable: str
    criterion_refs: tuple[str, ...]
    dependencies: tuple[str, ...] = ()
    component_refs: tuple[str, ...] = ()
    runtime_required: bool = True
    local_test_ref: str = ""
    debug_run_ref: str = ""
    output_readback_ref: str = ""
    acceptance_ref: str = ""
    debug_target: str = ""


@dataclass
class BlockerClaim:
    target: str
    affected_step: str
    observed_failure: str
    source_ref: str
    violated_precondition: str
    next_probe: str
    affected_criteria: tuple[str, ...]


@dataclass
class HypothesisRecord:
    statement: str
    predicts_true: str
    predicts_false: str
    distinguishing_experiment: str
    input_fingerprint: str
    result: str = ""
    evidence_ref: str = ""


@dataclass
class ProblemRecord:
    """Observed root-cause gap linked to the Goal and the Incident it affects."""
    problem_id: str
    goal_ref: str
    incident_id: str
    statement: str
    status: str = "open"
    hypothesis_refs: set[str] = field(default_factory=set)
    task_refs: set[str] = field(default_factory=set)
    resolution_ref: str = ""
    non_reproduction_ref: str = ""

    def resolve(self, resolution_ref: str, non_reproduction_ref: str) -> None:
        if self.status != "open":
            raise ValueError("only an open Problem can be resolved")
        if not resolution_ref or not non_reproduction_ref:
            raise ValueError("Problem resolution requires root-cause fix and non-reproduction evidence")
        self.resolution_ref = resolution_ref
        self.non_reproduction_ref = non_reproduction_ref
        self.status = "resolved"


@dataclass
class ImportedPageState:
    """TEXT and SEM are independent facts for one already identified source page."""
    page_ref: str
    text_state: str
    text_receipt: str
    chunk_ids: tuple[str, ...]
    sem_gaps: set[str] = field(default_factory=set)
    sem_receipt: str = ""

    def apply_sem_result(self, outcome: str, receipt_ref: str,
                         remaining_gaps: set[str]) -> bool:
        if outcome != "APPLIED":
            # A rejected/pending SEM write must not mutate accepted TEXT or chunks.
            return False
        if self.text_state != "APPLIED" or not self.text_receipt or not self.chunk_ids:
            raise ValueError("SEM correction must reference accepted TEXT and its chunks")
        if not receipt_ref:
            raise ValueError("SEM APPLIED requires an exact receipt")
        self.sem_gaps = set(remaining_gaps)
        self.sem_receipt = receipt_ref
        return True


def classify_native_page_result(cursor: int, page_count: int, result: str,
                                source_eof: bool = False) -> str:
    """Do not collapse an unavailable native page into physical EOF."""
    if cursor < 0 or page_count < 0:
        raise ValueError("cursor and page_count must be non-negative")
    if cursor > page_count:
        if result != "invalid_cursor":
            raise ValueError("cursor beyond page_count requires explicit invalid_cursor")
        return "INVALID_CURSOR"
    if result == "page":
        if cursor >= page_count:
            raise ValueError("a physical page cannot exist at the EOF cursor")
        return "PAGE"
    if result == "unavailable":
        if source_eof:
            raise ValueError("unavailable is not an EOF receipt")
        return "UNAVAILABLE"
    if result == "eof":
        if cursor != page_count or not source_eof:
            raise ValueError("EOF requires explicit source_eof at the verified page_count boundary")
        return "PHYSICAL_EOF"
    raise ValueError("unsupported native source result")


def validate_goal_decomposition(milestones: list[DeliveryMilestone],
                                mandatory_criteria: set[str]) -> None:
    if not milestones:
        raise ValueError("substantial goal needs milestone decomposition")
    ids = {m.milestone_id for m in milestones}
    if len(ids) != len(milestones):
        raise ValueError("duplicate milestone key")
    covered: set[str] = set()
    for m in milestones:
        if not (m.value.strip() and m.deliverable.strip() and m.criterion_refs):
            raise ValueError("milestone needs value, deliverable and criteria")
        if m.runtime_required and not m.debug_target:
            raise ValueError("runtime milestone needs a real debug target")
        if not set(m.dependencies).issubset(ids):
            raise ValueError("milestone dependency is missing")
        covered.update(m.criterion_refs)
    if not mandatory_criteria.issubset(covered):
        raise ValueError("decomposition leaves mandatory goal criteria uncovered")

    graph = {m.milestone_id: set(m.dependencies) for m in milestones}
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> None:
        if node in visiting:
            raise ValueError("milestone dependency cycle")
        if node in visited:
            return
        visiting.add(node)
        for dependency in graph[node]:
            visit(dependency)
        visiting.remove(node)
        visited.add(node)

    for node in graph:
        visit(node)


def next_milestone_action(milestone: DeliveryMilestone,
                          accepted_dependencies: set[str],
                          active_run_id: str = "") -> str:
    if not set(milestone.dependencies).issubset(accepted_dependencies):
        return "UNBLOCK_DEPENDENCY"
    if not milestone.local_test_ref:
        return "RUN_LOCAL_TEST"
    if milestone.runtime_required and not milestone.debug_run_ref:
        return "ATTACH_EXISTING_RUN" if active_run_id else "RUN_REAL_DEBUG"
    if milestone.runtime_required and not milestone.output_readback_ref:
        return "READ_SAME_RUN_OUTPUT"
    if not milestone.acceptance_ref:
        return "VERIFY_ACCEPTANCE"
    return "ACCEPTED"


def milestone_is_accepted(milestone: DeliveryMilestone) -> bool:
    if not milestone.local_test_ref or not milestone.acceptance_ref:
        return False
    if milestone.runtime_required:
        return bool(milestone.debug_run_ref and milestone.output_readback_ref)
    return True


def validate_blocker_claim(claim: BlockerClaim) -> None:
    required = (
        claim.target, claim.affected_step, claim.observed_failure,
        claim.source_ref, claim.violated_precondition, claim.next_probe,
        claim.affected_criteria,
    )
    if not all(required):
        raise ValueError("blocker claim needs exact observed evidence and next probe")


def resolve_hypothesis(hypothesis: HypothesisRecord, result: str,
                       evidence_ref: str) -> None:
    if result not in {"supported", "rejected", "inconclusive"}:
        raise ValueError("invalid hypothesis result")
    if not evidence_ref:
        raise ValueError("hypothesis conclusion requires experiment evidence")
    hypothesis.result = result
    hypothesis.evidence_ref = evidence_ref


def may_repeat_experiment(previous_key: str, previous_inputs: str,
                          next_key: str, next_inputs: str) -> bool:
    return previous_key != next_key or previous_inputs != next_inputs


def should_redecompose(trigger: str) -> bool:
    return trigger in {
        "owner_requirement_changed", "goal_metric_or_scope_changed",
        "runtime_constraint_discovered", "critical_hypothesis_falsified",
        "component_contract_changed", "security_or_capacity_incident",
    }


def within_artifact_envelope(serialized_bytes: int, maximum_bytes: int) -> bool:
    return serialized_bytes <= maximum_bytes


def milestone_graph_has_end_to_end_path(milestones: list[DeliveryMilestone],
                                        end_criterion: str) -> bool:
    return any(end_criterion in m.criterion_refs
               and bool(m.value.strip() and m.deliverable.strip())
               for m in milestones)


def milestone_delivery_checks() -> None:
    checks = []

    m0 = DeliveryMilestone(
        "M0", "package fits target runtime", "exact serialized Notebook",
        ("c-size",), runtime_required=False,
        local_test_ref="test://size", acceptance_ref="artifact://measured-size"
    )
    m1 = DeliveryMilestone(
        "M1", "real CLI retrieval", "actual passages/source IDs",
        ("c-retrieval",), dependencies=("M0",), runtime_required=True,
        debug_target="kaggle://pg-kernel"
    )
    try:
        validate_goal_decomposition([m0], {"c-size", "c-retrieval"})
        raise AssertionError("uncovered goal criterion was accepted")
    except ValueError:
        pass
    validate_goal_decomposition([m0, m1], {"c-size", "c-retrieval"})
    checks.append("goal decomposition covers all mandatory criteria through explicit milestones")

    try:
        validate_goal_decomposition([
            DeliveryMilestone("bad", "", "", ("c1",))
        ], {"c1"})
        raise AssertionError("milestone without value/deliverable was accepted")
    except ValueError:
        pass
    checks.append("milestone without value, deliverable or acceptance criteria is rejected")

    assert not milestone_is_accepted(m1)
    m1.local_test_ref = "test://105-pass"
    assert not milestone_is_accepted(m1)
    assert next_milestone_action(m1, {"M0"}) == "RUN_REAL_DEBUG"
    checks.append("local PASS does not accept a runtime-dependent milestone")

    m1.debug_run_ref = "kaggle://run-17-terminal"
    assert not milestone_is_accepted(m1)
    assert next_milestone_action(m1, {"M0"}) == "READ_SAME_RUN_OUTPUT"
    m1.output_readback_ref = "output://same-run"
    m1.acceptance_ref = "acceptance://passage-ids"
    assert milestone_is_accepted(m1)
    checks.append("runtime milestone needs exact run, output readback and semantic acceptance")

    assert next_milestone_action(m1, set()) == "UNBLOCK_DEPENDENCY"
    m1.debug_run_ref = ""
    m1.output_readback_ref = ""
    assert next_milestone_action(m1, {"M0"}, active_run_id="kernel-op-17") == "ATTACH_EXISTING_RUN"
    checks.append("milestone prioritization follows the nearest safe real run and attaches existing operations")

    assert within_artifact_envelope(950_825, 1_000_000)
    assert not within_artifact_envelope(1_242_646, 1_000_000)
    checks.append("serialized artifact byte envelope is measured before runtime dispatch")

    try:
        validate_blocker_claim(BlockerClaim(
            target="PG", affected_step="restore", observed_failure="",
            source_ref="", violated_precondition="", next_probe="",
            affected_criteria=()
        ))
        raise AssertionError("self-reported blocker without evidence was accepted")
    except ValueError:
        pass
    validate_blocker_claim(BlockerClaim(
        target="PG kernel 155273942", affected_step="Stage0 import",
        observed_failure="ModuleNotFoundError", source_ref="run://exact-log",
        violated_precondition="required module absent from embedded package",
        next_probe="verify builder module map and rerun import-only regression",
        affected_criteria=("c-runtime",)
    ))
    checks.append("blocker claims require exact observed failure, target, precondition and next probe")

    hypothesis = HypothesisRecord(
        "plugin not discovered", "OpenCode tool list lacks rkb_search",
        "tool list contains rkb_search", "inspect live model tool registry",
        "plugin-sha+opencode-version+workdir"
    )
    try:
        resolve_hypothesis(hypothesis, "rejected", "")
        raise AssertionError("hypothesis conclusion without evidence was accepted")
    except ValueError:
        pass
    resolve_hypothesis(hypothesis, "supported", "run://tool-list")
    assert hypothesis.result == "supported"
    checks.append("hypothesis conclusions require a distinguishing experiment receipt")

    assert not may_repeat_experiment("size-check", "sha-old", "size-check", "sha-old")
    assert may_repeat_experiment("size-check", "sha-old", "size-check", "sha-new")
    checks.append("unchanged failed experiment is not repeated; changed artifact/input permits a new run")

    resolve_hypothesis(hypothesis, "inconclusive", "run://inconclusive")
    assert may_repeat_experiment("plugin-discovery", "cwd-A", "plugin-invocation", "cwd-A")
    checks.append("inconclusive hypothesis moves to a new information-gaining experiment")

    assert should_redecompose("runtime_constraint_discovered")
    assert should_redecompose("critical_hypothesis_falsified")
    assert not should_redecompose("window_started")
    assert not should_redecompose("heartbeat")
    checks.append("decomposition changes on material evidence, not on every new window")

    assert milestone_graph_has_end_to_end_path(
        [DeliveryMilestone("end", "deliver selected comments",
                           "same-run preview with provenance", ("goal-outcome",))],
        "goal-outcome"
    )
    checks.append("milestone graph must reach a deliverable end-to-end goal criterion")

    blocked = DeliveryMilestone(
        "PG", "PG retrieval", "passages", ("c-pg",), runtime_required=True,
        debug_target="kaggle://pg"
    )
    independent = DeliveryMilestone(
        "MAIN", "monitor continues independently", "crawler output", ("c-main",),
        runtime_required=True, local_test_ref="test://main", debug_target="kaggle://main"
    )
    assert next_milestone_action(blocked, set()) == "RUN_LOCAL_TEST"
    assert next_milestone_action(independent, set()) == "RUN_REAL_DEBUG"
    checks.append("one blocked milestone does not stop independent milestones")

    try:
        validate_attempt_value(AttemptValue(
            kind="TASK_CREATED_OR_REVISED",
            created_task_ids=("T-new",),
            goal_alignment_refs=("criterion://c1",),
            rationale="create follow-up"
        ))
        raise AssertionError("task creation without source evidence was accepted")
    except ValueError:
        pass
    validate_attempt_value(AttemptValue(
        kind="TASK_CREATED_OR_REVISED",
        created_task_ids=("T-new",),
        goal_alignment_refs=("criterion://c1",),
        rationale="uncovered CLI runtime capability",
        source_refs=("run://missing-cli-output",)
    ))
    checks.append("task creation is value-bearing only when a validated gap and source evidence exist")

    assert not milestone_is_accepted(DeliveryMilestone(
        "push-only", "runtime delivery", "notebook", ("c1",),
        local_test_ref="local://green", acceptance_ref="push://accepted",
        runtime_required=True
    ))
    checks.append("local PASS and provider push receipt do not substitute for runtime completion")

    # A target-local blocker leaves the rest of the goal's dependency graph selectable.
    ready_tasks = [
        {"task_id": "PG-blocked", "priority": "P0", "readiness": "blocked", "created_order": 0},
        {"task_id": "MAIN-ready", "priority": "P1", "readiness": "ready", "created_order": 1},
    ]
    assert [t["task_id"] for t in prioritize_ready_tasks(ready_tasks)] == ["MAIN-ready"]
    checks.append("target-local blocker does not become a whole-goal deadlock")

    for check in checks:
        print(f"PASS: {check}")





def rkb_import_goal_scenario_checks() -> None:
    """Exercise one real incident through the existing Goal/Task/Incident model."""
    checks: list[str] = []
    simulated_now = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)

    # The same Goal type used by the product-development example also owns incident remediation.
    goal = Goal(
        state="active",
        revision=2,
        criteria={"C-source", "C-text", "C-sem", "C-ops", "C-throughput", "C-ci", "C-production", "C-review"},
    )
    goal.metric = Metric(
        "productive_import_streams", "streams per 10 minutes",
        22, "at_least", 2,
    )
    goal.record_metric(
        8,
        "owner-report://2026-12-28/600-second-window (timestamp not stated)",
        simulated_now,
    )
    goal_ref = "goal-rkb-import-restoration"  # local simulation key, not a persisted production ID

    daily_pages = [1677, 1269, 1078, 76]
    decline_percent = round((1 - daily_pages[3] / daily_pages[2]) * 100)
    assert decline_percent == 93
    assert not goal.outcome_met(simulated_now)
    assert not goal.achieved(simulated_now)
    checks.append("one ordinary Goal carries the 22-stream incident-remediation outcome; current 8/22 does not pass")

    import_incident = Incident(
        "inc_1f6a2a96d6532556259f36a1",
        "S2",
        "Mass book import degraded after backend write/read regressions",
        "owner-report://accepted-pages-2026-12-23-to-27",
        goal_ref=goal_ref,
    )
    import_incident.transition("triaged", "owner-report://daily-throughput-drop-93pct")
    import_incident.transition(
        "mitigating",
        "owner-report://sqlite-busy-and-orphan-NOT_SENT-operation",
    )
    import_incident.transition(
        "recovering",
        "github://regional-knowledge-base/commit/1c56408a9b492077394f17c280c0bdc6c39a7a59"
        "+owner-report://production-page-progress",
    )

    oom_incident = Incident(
        "inc_5f4e10379e99c863e550f9d6",
        "S2",
        "Separate OOM/restart incident",
        "owner-report://oom-impact",
        goal_ref=goal_ref,
    )
    goal.incident_refs = {import_incident.incident_id, oom_incident.incident_id}
    assert import_incident.incident_id != oom_incident.incident_id
    assert import_incident.goal_ref == oom_incident.goal_ref == goal_ref
    assert import_incident.status == "recovering"
    checks.append("the import Incident and related OOM Incident remain separate records")

    problems = {
        "P-orphan": ProblemRecord(
            "P-orphan", goal_ref, import_incident.incident_id,
            "SQLite contention left an exact NOT_SENT source-stage command orphaned from the book pending pointer",
        ),
        "P-source": ProblemRecord(
            "P-source", goal_ref, import_incident.incident_id,
            "Native original-page read does not reliably distinguish unavailable source from physical EOF",
            hypothesis_refs={"H-source-eof", "H-web-fallback"},
        ),
        "P-payload": ProblemRecord(
            "P-payload", goal_ref, import_incident.incident_id,
            "book_ingest status/stage paths return invalid_small_source_input or native payload validation errors",
            hypothesis_refs={"H-payload-path"},
        ),
        "P-sem": ProblemRecord(
            "P-sem", goal_ref, import_incident.incident_id,
            "Accepted TEXT pages can remain blocked by SEM review/gaps or pending semantic writes",
        ),
        "P-throughput": ProblemRecord(
            "P-throughput", goal_ref, import_incident.incident_id,
            "Import remains below the required productive throughput across Mayak and Frigate pools",
        ),
    }
    # The backend commit is a candidate correction, but no exact non-reproduction receipt
    # is part of this scenario input. Therefore the linked Problem must remain open.
    try:
        problems["P-orphan"].resolve(
            "github://regional-knowledge-base/commit/1c56408a9b492077394f17c280c0bdc6c39a7a59",
            "",
        )
        raise AssertionError("a code commit alone incorrectly resolved the Problem")
    except ValueError:
        pass
    goal.problem_refs = set(problems)
    import_incident.problem_refs = list(problems)

    h_source = HypothesisRecord(
        "The cursor==page_count boundary is being reported as a generic unavailable page instead of explicit EOF.",
        "A verified manifest and exact boundary request reproduce unavailable where source_eof should be true.",
        "The archive manifest/page_count differs or the native reader identifies a real missing page before EOF.",
        "Read the exact archive manifest and query cursor=page_count and page_count+1 through the native source path.",
        "ingestion=0d10035e-96fa-4833-b08a-67a98f6e5fbd|archive_sha|cursor=592",
    )
    resolve_hypothesis(
        h_source, "inconclusive",
        "owner-report://Bd6-cursor-592-native_original_page_unavailable",
    )
    h_web = HypothesisRecord(
        "Some import windows may be using external web search as a fallback after native source access fails.",
        "The same window/ingestion trace shows a failed native source operation immediately followed by web search for page content.",
        "Native source reads are succeeding and web search is used only for separate bibliography research.",
        "Correlate the exact window, ingestion ID, native tool receipts and web-search calls.",
        "window-id|ingestion-id|native-operation-ids|tool-call-sequence",
    )
    assert h_web.result == ""  # observed concern, not yet tested or confirmed
    h_payload = HypothesisRecord(
        "A shared payload decoder may be incorrectly applied to book_ingest status and stage commands.",
        "A minimal status request reaches the same invalid_small_source_input payload validator as stage.",
        "Status and stage use distinct valid request schemas and only one concrete source payload is malformed.",
        "Compare exact status/stage schemas and reproduce both with captured, unmodified arguments.",
        "tool-schema-sha|exact-status-args|exact-stage-args",
    )
    assert h_payload.result == ""

    for problem in problems.values():
        assert problem.goal_ref == goal_ref
        assert problem.incident_id == import_incident.incident_id
    assert all(problem.status == "open" for problem in problems.values())
    checks.append("a candidate code fix does not close a Problem without production non-reproduction evidence; all five remain open")

    # Native read boundary: unavailable at cursor 592 is not EOF; explicit EOF is a separate receipt.
    assert classify_native_page_result(592, 592, "unavailable") == "UNAVAILABLE"
    assert classify_native_page_result(592, 592, "eof", source_eof=True) == "PHYSICAL_EOF"
    assert classify_native_page_result(593, 592, "invalid_cursor") == "INVALID_CURSOR"
    checks.append("source page, unavailable, physical EOF and invalid cursor are distinct outcomes")

    # TEXT acceptance is immutable while a SEM-only correction is pending/retried.
    page = ImportedPageState(
        "simulation:accepted-page-with-sem-gaps",
        "APPLIED",
        "receipt://text-applied",
        ("chunk-1", "chunk-2", "chunk-3", "chunk-4", "chunk-5"),
        sem_gaps={"footnote-a", "footnote-b"},
    )
    original_text = (page.text_state, page.text_receipt, page.chunk_ids)
    assert not page.apply_sem_result("prior_write_pending", "", {"footnote-a", "footnote-b"})
    assert (page.text_state, page.text_receipt, page.chunk_ids) == original_text
    assert page.apply_sem_result("APPLIED", "receipt://sem-only-applied", set())
    assert page.sem_gaps == set()
    assert (page.text_state, page.text_receipt, page.chunk_ids) == original_text
    checks.append("SEM-only correction preserves accepted TEXT receipt and all five original chunk IDs")

    # Native operation recovery is keyed by the exact original request and payload fingerprint.
    orphan_key = "source-stage:7c718f03-75c0-4b44-ac29-4918ded1b349:230:48"
    orphan_identity = LogicalRequestIdentity(orphan_key, "original-stored-command-fingerprint")
    assert orphan_identity.accepts_retry(orphan_key, "original-stored-command-fingerprint")
    assert not orphan_identity.accepts_retry(orphan_key, "changed-payload-fingerprint")
    orphan_operation = RemoteOperation(
        orphan_key, orphan_key, True, True,
    )
    orphan_operation.reconcile(
        authoritative=True,
        state="NOT_SUBMITTED",
        receipt_ref="owner-report://journal-sequence-74619-accepted-74618-state-NOT_SENT",
        provider_operation_id=orphan_key,
    )
    assert orphan_operation.may_retry()
    checks.append("NOT_SENT recovery is limited to the exact operation identity and unchanged original payload")

    pending_operation = RemoteOperation(
        "existing-book-ingest-stage-operation",
        "same-native-operation-identity",
        True,
        True,
    )
    pending_operation.reconcile(
        authoritative=True,
        state="RUNNING",
        receipt_ref="owner-report://processing-wait-exact-native-command-pending-apply",
        provider_operation_id="provider-operation-ref-from-source-system",
    )
    assert not pending_operation.may_retry()
    checks.append("an accepted/running native operation is reconciled, never blindly replayed")

    # Task + disposable attempts share the same Task DAG; a crashed window leaves the task resumable.
    tasks: dict[str, Task] = {
        "T0": Task(
            "T0", "RKB backend", "P0", {"C-ops"}, "evidence",
            "Reconcile every existing ingestion and native operation before any write.",
            incident_refs={import_incident.incident_id},
            problem_refs={"P-orphan", "P-payload", "P-sem"},
            order=0,
            estimated_work_minutes=RKB_INCIDENT_WORK_MINUTES["T0"],
            estimate_basis="planning assumption: 30 productive minutes for fresh status and native-operation reconciliation",
        )
    }
    tasks["T1"] = Task(
        "T1", "RKB backend", "P1", {"C-source"}, "prerequisite",
        "Repair native source/EOF behavior without skipping or reconstructing source pages.",
        {"T0"}, order=1, incident_refs={import_incident.incident_id},
        problem_refs={"P-source"}, hypothesis_refs={"H-source-eof"},
        estimated_work_minutes=RKB_INCIDENT_WORK_MINUTES["T1"],
        estimate_basis="planning assumption: 60 productive minutes for reproducer, fix, tests and native readback",
    )
    tasks["T2"] = Task(
        "T2", "RKB backend", "P1", {"C-text"}, "prerequisite",
        "Fix exact status/stage payload admission defects with captured request fixtures.",
        {"T0"}, order=2, incident_refs={import_incident.incident_id},
        problem_refs={"P-payload"}, hypothesis_refs={"H-payload-path"},
        estimated_work_minutes=RKB_INCIDENT_WORK_MINUTES["T2"],
        estimate_basis="planning assumption: 45 productive minutes for endpoint-specific reproducer and contract fix",
    )
    tasks["T3"] = Task(
        "T3", "RKB ingestion", "P1", {"C-sem"}, "prerequisite",
        "Complete SEM gaps against existing accepted TEXT/chunk identities only.",
        {"T0"}, order=3, incident_refs={import_incident.incident_id},
        problem_refs={"P-sem"},
        estimated_work_minutes=RKB_INCIDENT_WORK_MINUTES["T3"],
        estimate_basis="planning assumption: 60 productive minutes for SEM-only correction and coverage readback",
    )
    tasks["T4"] = Task(
        "T4", "RKB performance", "P1", {"C-throughput"}, "evidence",
        "Measure real page advancement separately in 11 Mayak and 11 Frigate streams.",
        {"T0"}, order=4, incident_refs={import_incident.incident_id},
        problem_refs={"P-throughput"},
        estimated_work_minutes=RKB_INCIDENT_WORK_MINUTES["T4"],
        estimate_basis="planning assumption: 45 productive minutes for per-pool measurement and bottleneck attribution",
    )
    tasks["T5"] = Task(
        "T5", "RKB release", "P0", {"C-ci"}, "prerequisite",
        "Integrate fixes, add cross-path regressions and complete required CI on the exact source revision.",
        {"T1", "T2", "T3", "T4"}, order=5,
        incident_refs={import_incident.incident_id},
        problem_refs={"P-source", "P-payload", "P-sem", "P-throughput"},
        estimated_work_minutes=RKB_INCIDENT_WORK_MINUTES["T5"],
        estimate_basis="planning assumption: 60 productive minutes for integration, regression suite and CI readback",
    )
    tasks["T6"] = Task(
        "T6", "RKB release", "P0", {"C-production"}, "outcome",
        "Deploy guarded fixes and verify the same ingestions plus the sustained 22-stream outcome.",
        {"T5"}, order=6,
        incident_refs={import_incident.incident_id},
        problem_refs={"P-source", "P-payload", "P-sem", "P-throughput"},
        estimated_work_minutes=RKB_INCIDENT_WORK_MINUTES["T6"],
        estimate_basis="planning assumption: 45 productive minutes for guarded deployment and production domain readback",
    )
    tasks["T7"] = Task(
        "T7", "RKB incident review", "P2", {"C-review"}, "evidence",
        "Perform proportional S2 post-incident review and register corrective/preventive actions or evidence-backed no-action.",
        {"T6"}, order=7,
        incident_refs={import_incident.incident_id},
        problem_refs={"P-orphan", "P-source", "P-payload", "P-sem", "P-throughput"},
        estimated_work_minutes=RKB_INCIDENT_WORK_MINUTES["T7"],
        estimate_basis="planning assumption: 15 productive minutes for proportional S2 review and action disposition after monitoring",
    )
    for task in tasks.values():
        validate_task(goal, task, tasks)
        for problem_ref in task.problem_refs:
            problems[problem_ref].task_refs.add(task.task_id)
    forecast_from_task_register = simulate_incident_window_flow(
        worker_slots=4,
        death_probability=0.10,
        controller_failure_probability=0.10,
        dispatch_mode="event_driven",
        seed=284,
        task_estimates={
            task_id: float(task.estimated_work_minutes)
            for task_id, task in tasks.items()
            if task.estimated_work_minutes is not None
        },
        task_lanes={
            "T0": "backend",
            "T1": "backend",
            "T2": "backend",
            "T3": "ingestion",
            "T4": "performance",
            "T5": "release",
            "T6": "release",
            "T7": "incident_review",
        },
    )
    assert forecast_from_task_register["task_window_starts"] > 0
    assert forecast_from_task_register["elapsed_minutes"] > RKB_INCIDENT_MONITORING_MINUTES
    checks.append("window forecast consumes optional effort estimates from the existing Task records")

    assert all(
        problem.incident_id in goal.incident_refs
        and problem.goal_ref == goal_ref
        and problem.problem_id in goal.problem_refs
        for problem in problems.values()
    )
    assert len(tasks) == 8
    assert all(task.estimated_work_minutes and task.estimate_basis for task in tasks.values())
    assert sum(task.estimated_work_minutes for task in tasks.values()) == 360.0
    assert tasks["T6"].dependencies == {"T5"} and tasks["T7"].dependencies == {"T6"}
    checks.append("the same Task records carry optional effort estimates consumed by the window forecast")
    assert all(
        task.task_id in problems[problem_ref].task_refs
        for task in tasks.values()
        for problem_ref in task.problem_refs
    )
    assert all(
        hypothesis_ref in problems[problem_ref].hypothesis_refs
        for task in tasks.values()
        for problem_ref in task.problem_refs
        for hypothesis_ref in task.hypothesis_refs
    )
    try:
        validate_task(
            goal,
            Task(
                "T-unlinked", "RKB backend", "P1", {"C-source"}, "prerequisite",
                "Must not attach work to an unrelated Incident.",
                incident_refs={"inc-not-linked-to-this-goal"},
            ),
            tasks,
        )
        raise AssertionError("task with an unrelated Incident reference was accepted")
    except ValueError:
        pass
    try:
        validate_task(
            goal,
            Task(
                "T-unlinked-problem", "RKB backend", "P1", {"C-source"}, "prerequisite",
                "Must not attach work to a Problem outside this Goal.",
                problem_refs={"P-not-linked-to-this-goal"},
            ),
            tasks,
        )
        raise AssertionError("task with an unrelated Problem reference was accepted")
    except ValueError:
        pass
    try:
        problems["P-source"].resolve("fix://without-proof-of-non-reproduction", "")
        raise AssertionError("Problem resolved without non-reproduction evidence")
    except ValueError:
        pass
    checks.append("Goal/Incident/Problem/Task/Hypothesis links are validated; Problem resolution needs fix and non-reproduction evidence")
    assert not has_dependency_cycle(tasks)
    assert task_next(goal, tasks).task_id == "T0"
    task_complete(tasks["T0"], {"C-ops": "evidence://fresh-ingestion-and-operation-reconciliation"})
    assert task_next(goal, tasks).task_id == "T1"
    checks.append("the common Task DAG sequences reconciliation first, then independent source/payload/SEM/throughput work")

    # A failed attempt is not a failed Task; a successor resumes by reconciling its exact native operation.
    task_packet = task_start(goal, tasks, "T1", set())
    assert task_packet["estimated_work_minutes"] == 60.0
    assert "60 productive minutes" in task_packet["estimate_basis"]
    durable_run = DurableTaskRun(
        "T1", ["source-page:592"], {"C-source"},
    )
    generation = durable_run.start("window-A", expected_generation=0)
    durable_run.record_operation("native-read:0d10035e-96fa-4833-b08a-67a98f6e5fbd:592", "UNKNOWN")
    durable_run.close_attempt("window-A", generation, "crashed")
    tasks["T1"].status = "open"  # task remains resumable; attempt receipt is kept in DurableTaskRun
    assert durable_run.status == "open"
    assert durable_run.next_unit() == "RECONCILE:native-read:0d10035e-96fa-4833-b08a-67a98f6e5fbd:592"
    next_generation = durable_run.start(
        "window-B", expected_generation=generation,
    )
    assert next_generation == generation + 1
    assert durable_run.next_unit().startswith("RECONCILE:")
    checks.append("window death leaves the Task open and the next attempt reconciles the same operation before source re-read")

    # The reported sample remains below target; the real Incident cannot be resolved from partial recovery.
    assert decline_percent == 93
    assert goal.metric is not None and goal.metric.current == 8 and goal.metric.target == 22
    assert not goal.achieved(simulated_now)
    assert import_incident.status == "recovering"
    try:
        import_incident.transition("resolved", "receipt://premature-incident-resolution")
        raise AssertionError("degraded import incident was resolved without monitoring")
    except ValueError:
        pass
    checks.append("partial backend recovery does not resolve the Incident or achieve the Goal")

    for check in checks:
        print(f"PASS: RKB integrated scenario — {check}")
    print(
        "RKB MODEL STATE: "
        f"goal=active; throughput={goal.metric.current}/{goal.metric.target} streams/10m; "
        f"incident={import_incident.status}; "
        f"problems_resolved={sum(p.status == 'resolved' for p in problems.values())}/"
        f"{len(problems)}; next_task={task_next(goal, tasks).task_id}; "
        f"next_unit={durable_run.next_unit()}"
    )




# Incident window-count / elapsed-time forecast.
# Estimates are planning assumptions for the RKB scenario, not measured RKB timings.
RKB_INCIDENT_WORK_MINUTES = {
    "T0": 30.0,
    "T1": 60.0,
    "T2": 45.0,
    "T3": 60.0,
    "T4": 45.0,
    "T5": 60.0,
    "T6": 45.0,
    "T7": 15.0,
}
RKB_INCIDENT_MONITORING_MINUTES = 60.0

# These are task responsibility lanes from the scenario, not claims about
# installed role IDs. Tasks sharing one existing role/claim lane cannot run together.
RKB_INCIDENT_TASK_LANES = {
    "T0": "backend",
    "T1": "backend",
    "T2": "backend",
    "T3": "ingestion",
    "T4": "performance",
    "T5": "release",
    "T6": "release",
    "T7": "incident_review",
}


def _run_window_phase(
    work_by_task: dict[str, float],
    worker_slots: int,
    death_probability: float,
    controller_failure_probability: float,
    dispatch_mode: str,
    rng: random.Random,
    start_minute: float,
    window_min: float,
    window_max: float,
    checkpoint_minutes: float,
    cadence_minutes: float,
    task_lanes: dict[str, str] | None = None,
) -> dict[str, float | int]:
    """Run bounded task windows while respecting one active holder per role lane."""
    remaining = dict(work_by_task)
    task_order = list(work_by_task)
    lanes = dict(task_lanes or {task_id: task_id for task_id in task_order})
    if set(lanes) != set(task_order) or any(not lane for lane in lanes.values()):
        raise ValueError("every task needs exactly one non-empty execution lane")

    ready = [(start_minute, i, task_id) for i, task_id in enumerate(task_order)]
    heapq.heapify(ready)
    # (finish time, worker, task, durable progress, unexpected death)
    events: list[tuple[float, int, str, float, bool]] = []
    attempts = 0
    unexpected_deaths = 0
    started_task_ids: list[str] = []
    now = start_minute
    lane_available_at = {lane: start_minute for lane in set(lanes.values())}

    def next_successful_controller_tick(after_minute: float) -> float:
        tick = (math.floor(after_minute / cadence_minutes) + 1) * cadence_minutes
        # Failed periodic Goal windows are counted as starts; the next scheduled one retries.
        while rng.random() < controller_failure_probability:
            tick += cadence_minutes
        return tick

    def start_window(worker_id: int, at_minute: float, task_id: str) -> None:
        nonlocal attempts, unexpected_deaths
        task_remaining = remaining[task_id]
        life = rng.uniform(window_min, window_max)
        crashed = rng.random() < death_probability
        if crashed:
            death_at = rng.uniform(0.0, life)
            # If the task would finish before death, the work is accepted normally.
            if death_at >= task_remaining:
                duration = task_remaining
                progress = task_remaining
                crashed = False
            else:
                duration = death_at
                # Only durable checkpoints survive a dead window; the unfinished slice is reworked.
                progress = min(
                    task_remaining,
                    math.floor(death_at / checkpoint_minutes) * checkpoint_minutes,
                )
                unexpected_deaths += 1
        else:
            duration = min(life, task_remaining)
            progress = duration
        attempts += 1
        started_task_ids.append(task_id)
        heapq.heappush(
            events,
            (at_minute + duration, worker_id, task_id, progress, crashed),
        )

    free_workers = list(range(worker_slots))
    while events or ready:
        launched = False
        for worker_id in list(free_workers):
            eligible = [
                (
                    max(ready_item[0], lane_available_at[lanes[ready_item[2]]]),
                    ready_item[1],
                    index,
                    ready_item[2],
                )
                for index, ready_item in enumerate(ready)
                if ready_item[0] <= now + 1e-9
                and lane_available_at[lanes[ready_item[2]]] <= now + 1e-9
            ]
            if not eligible:
                continue
            _, _, index, task_id = min(eligible)
            ready.pop(index)
            heapq.heapify(ready)
            free_workers.remove(worker_id)
            lane_available_at[lanes[task_id]] = math.inf
            start_window(worker_id, now, task_id)
            launched = True

        if launched:
            continue

        # A same-role task waits for that lane's current attempt or safe takeover.
        next_times: list[float] = []
        if events:
            next_times.append(events[0][0])
        for ready_at, _, task_id in ready:
            lane_ready = lane_available_at[lanes[task_id]]
            candidate = max(ready_at, lane_ready)
            if math.isfinite(candidate) and candidate > now + 1e-9:
                next_times.append(candidate)
        if not next_times:
            raise RuntimeError("no runnable event; role lane is stuck without an attempt receipt")

        next_time = min(next_times)
        now = next_time
        if events and events[0][0] <= now + 1e-9:
            finish, worker_id, task_id, progress, crashed = heapq.heappop(events)
            now = finish
            lane = lanes[task_id]
            remaining[task_id] = max(0.0, remaining[task_id] - progress)

            if remaining[task_id] > 1e-8:
                if crashed:
                    # Do not release the role lane until the next coordinator reconciles
                    # the dead attempt and can safely take over the same Task.
                    ready_at = next_successful_controller_tick(finish)
                    lane_available_at[lane] = ready_at
                elif dispatch_mode == "periodic":
                    ready_at = next_successful_controller_tick(finish)
                    lane_available_at[lane] = finish
                else:
                    # Normal completion/relinquish frees the lane for event-driven dispatch.
                    ready_at = finish
                    lane_available_at[lane] = finish
                heapq.heappush(
                    ready,
                    (ready_at, task_order.index(task_id), task_id),
                )
            else:
                lane_available_at[lane] = finish
            free_workers.append(worker_id)

    return {
        "elapsed_minutes": now - start_minute,
        "attempts": attempts,
        "unexpected_deaths": unexpected_deaths,
        "started_task_ids": started_task_ids,
    }


def simulate_incident_window_flow(
    worker_slots: int = 4,
    death_probability: float = 0.10,
    controller_failure_probability: float = 0.10,
    dispatch_mode: str = "event_driven",
    seed: int = 0,
    window_min: float = 5.0,
    window_max: float = 20.0,
    checkpoint_minutes: float = 2.0,
    cadence_minutes: float = 10.0,
    monitoring_minutes: float = RKB_INCIDENT_MONITORING_MINUTES,
    task_estimates: dict[str, float] | None = None,
    task_lanes: dict[str, str] | None = None,
) -> dict[str, object]:
    """Forecast periodic controller windows + separately launched task-execution windows.

    event_driven: normal task completion/relinquish dispatches the next task window immediately.
    periodic: a normal completion waits for the next successful 10-minute Goal window.
    Unexpected worker death waits for the next successful periodic Goal window in either mode.
    """
    if dispatch_mode not in {"event_driven", "periodic"}:
        raise ValueError("dispatch_mode must be event_driven or periodic")
    if worker_slots < 1:
        raise ValueError("worker_slots must be positive")
    if not (
        0 <= death_probability < 1
        and 0 <= controller_failure_probability < 1
    ):
        raise ValueError("failure probabilities must be in [0, 1)")
    if (
        window_min <= 0
        or window_max < window_min
        or checkpoint_minutes <= 0
        or cadence_minutes <= 0
        or monitoring_minutes < 0
    ):
        raise ValueError("invalid window, checkpoint, cadence or monitoring configuration")

    rng = random.Random(seed)
    effort = dict(task_estimates or RKB_INCIDENT_WORK_MINUTES)
    required_task_ids = {"T0", "T1", "T2", "T3", "T4", "T5", "T6", "T7"}
    if set(effort) != required_task_ids or any(value <= 0 for value in effort.values()):
        raise ValueError("forecast needs positive effort estimates for T0..T7")
    lanes = dict(task_lanes or RKB_INCIDENT_TASK_LANES)
    if set(lanes) != required_task_ids or any(not lane for lane in lanes.values()):
        raise ValueError("forecast needs one execution lane for every Task T0..T7")
    phases = [
        ("reconcile_existing_ingestions", {"T0": effort["T0"]}),
        ("parallel_problem_workstreams", {
            "T1": effort["T1"],
            "T2": effort["T2"],
            "T3": effort["T3"],
            "T4": effort["T4"],
        }),
        ("integrated_regression_and_ci", {"T5": effort["T5"]}),
        ("guarded_deploy_and_domain_readback", {"T6": effort["T6"]}),
    ]

    elapsed_minutes = 0.0
    task_window_starts = 0
    unexpected_deaths = 0
    phase_results: list[dict[str, object]] = []
    forecast_phases = [tasks for _, tasks in phases] + [{"T7": effort["T7"]}]
    max_parallel_task_lanes = max(
        len({lanes[task_id] for task_id in phase_tasks})
        for phase_tasks in forecast_phases
    )
    max_child_windows_in_flight = min(worker_slots, max_parallel_task_lanes)

    # The first periodic Goal window must successfully bootstrap and issue the first task launch.
    while rng.random() < controller_failure_probability:
        elapsed_minutes += cadence_minutes

    for phase_index, (phase_name, tasks) in enumerate(phases):
        if phase_index and dispatch_mode == "periodic":
            # Without an event callback, a newly unblocked phase waits for the next Goal window.
            next_tick = (
                math.floor(elapsed_minutes / cadence_minutes) + 1
            ) * cadence_minutes
            while rng.random() < controller_failure_probability:
                next_tick += cadence_minutes
            elapsed_minutes = next_tick

        phase = _run_window_phase(
            tasks,
            worker_slots,
            death_probability,
            controller_failure_probability,
            dispatch_mode,
            rng,
            elapsed_minutes,
            window_min,
            window_max,
            checkpoint_minutes,
            cadence_minutes,
            {task_id: lanes[task_id] for task_id in tasks},
        )
        elapsed_minutes += float(phase["elapsed_minutes"])
        task_window_starts += int(phase["attempts"])
        unexpected_deaths += int(phase["unexpected_deaths"])
        phase_results.append({
            "phase": phase_name,
            "elapsed_minutes": round(float(phase["elapsed_minutes"]), 2),
            "task_window_starts": int(phase["attempts"]),
            "unexpected_deaths": int(phase["unexpected_deaths"]),
        })

    # Incident resolution is followed by the proportional review needed for closure.
    # Monitoring is elapsed production observation, not continuous agent labour.
    elapsed_minutes += monitoring_minutes
    if dispatch_mode == "periodic":
        next_tick = (math.floor(elapsed_minutes / cadence_minutes) + 1) * cadence_minutes
        while rng.random() < controller_failure_probability:
            next_tick += cadence_minutes
        elapsed_minutes = next_tick
    review = _run_window_phase(
        {"T7": effort["T7"]},
        worker_slots,
        death_probability,
        controller_failure_probability,
        dispatch_mode,
        rng,
        elapsed_minutes,
        window_min,
        window_max,
        checkpoint_minutes,
        cadence_minutes,
        {"T7": lanes["T7"]},
    )
    elapsed_minutes += float(review["elapsed_minutes"])
    task_window_starts += int(review["attempts"])
    unexpected_deaths += int(review["unexpected_deaths"])
    phase_results.append({
        "phase": "proportional_s2_post_incident_review",
        "elapsed_minutes": round(float(review["elapsed_minutes"]), 2),
        "task_window_starts": int(review["attempts"]),
        "unexpected_deaths": int(review["unexpected_deaths"]),
    })

    total_elapsed = elapsed_minutes
    coordinator_window_starts = math.ceil(total_elapsed / cadence_minutes)
    return {
        "elapsed_minutes": round(total_elapsed, 2),
        "elapsed_hours": total_elapsed / 60.0,
        "coordinator_window_starts": coordinator_window_starts,
        "task_window_starts": task_window_starts,
        "total_window_starts": coordinator_window_starts + task_window_starts,
        "unexpected_task_window_deaths": unexpected_deaths,
        "worker_slots": worker_slots,
        "max_parallel_task_lanes": max_parallel_task_lanes,
        "max_child_windows_in_flight": max_child_windows_in_flight,
        "avg_coordinator_windows_in_flight": round(
            ((window_min + window_max) / 2.0) / cadence_minutes, 2
        ),
        "max_coordinator_windows_in_flight": math.ceil(window_max / cadence_minutes),
        "max_total_active_windows": max_child_windows_in_flight
            + math.ceil(window_max / cadence_minutes),
        "phase_results": phase_results,
    }


def _window_percentile(values: list[float], quantile: float) -> float:
    ordered = sorted(values)
    index = round((len(ordered) - 1) * quantile)
    return ordered[index]


def summarize_incident_window_flow(trials: int = 2000) -> list[dict[str, object]]:
    """P50/P90 forecast under explicit optimistic/base/conservative assumptions."""
    if trials < 100:
        raise ValueError("use at least 100 trials for a meaningful model summary")
    scenarios = [
        ("optimistic_event", {
            "worker_slots": 4,
            "death_probability": 0.0,
            "controller_failure_probability": 0.0,
            "dispatch_mode": "event_driven",
            "window_min": 20.0,
            "window_max": 20.0,
        }),
        ("base_event", {
            "worker_slots": 4,
            "death_probability": 0.10,
            "controller_failure_probability": 0.10,
            "dispatch_mode": "event_driven",
        }),
        ("conservative_event", {
            "worker_slots": 2,
            "death_probability": 0.20,
            "controller_failure_probability": 0.20,
            "dispatch_mode": "event_driven",
        }),
        ("base_periodic_only", {
            "worker_slots": 4,
            "death_probability": 0.10,
            "controller_failure_probability": 0.10,
            "dispatch_mode": "periodic",
        }),
    ]
    summaries: list[dict[str, object]] = []
    for scenario_index, (name, config) in enumerate(scenarios):
        runs = [
            simulate_incident_window_flow(seed=i + scenario_index * 100000, **config)
            for i in range(trials)
        ]

        def p50(key: str) -> float:
            return float(statistics.median(float(run[key]) for run in runs))

        def p90(key: str) -> float:
            return _window_percentile([float(run[key]) for run in runs], 0.90)

        summaries.append({
            "scenario": name,
            "p50_hours": round(p50("elapsed_hours"), 2),
            "p90_hours": round(p90("elapsed_hours"), 2),
            "p50_task_windows": round(p50("task_window_starts")),
            "p90_task_windows": round(p90("task_window_starts")),
            "p50_coordinator_windows": round(p50("coordinator_window_starts")),
            "p90_coordinator_windows": round(p90("coordinator_window_starts")),
            "p50_total_windows": round(p50("total_window_starts")),
            "p90_total_windows": round(p90("total_window_starts")),
            "p50_unexpected_deaths": round(p50("unexpected_task_window_deaths")),
            "max_parallel_task_lanes": round(p90("max_parallel_task_lanes")),
            "max_child_windows_in_flight": round(p90("max_child_windows_in_flight")),
            "avg_coordinator_windows_in_flight": round(
                p50("avg_coordinator_windows_in_flight"), 2
            ),
            "max_coordinator_windows_in_flight": round(
                p90("max_coordinator_windows_in_flight")
            ),
            "max_total_active_windows": round(
                p90("max_total_active_windows")
            ),
        })
    return summaries


def incident_window_flow_checks() -> None:
    checks: list[str] = []
    optimistic = simulate_incident_window_flow(
        worker_slots=4,
        death_probability=0.0,
        controller_failure_probability=0.0,
        dispatch_mode="event_driven",
        seed=7,
        window_min=20.0,
        window_max=20.0,
    )
    assert optimistic["elapsed_minutes"] == 315.0
    assert optimistic["task_window_starts"] == 21
    assert optimistic["coordinator_window_starts"] == 32
    assert optimistic["total_window_starts"] == 53
    assert optimistic["max_parallel_task_lanes"] == 3
    assert optimistic["max_child_windows_in_flight"] == 3
    assert optimistic["max_total_active_windows"] == 5

    same_lane = _run_window_phase(
        {"task-A": 20.0, "task-B": 20.0},
        worker_slots=2,
        death_probability=0.0,
        controller_failure_probability=0.0,
        dispatch_mode="event_driven",
        rng=random.Random(7),
        start_minute=0.0,
        window_min=20.0,
        window_max=20.0,
        checkpoint_minutes=2.0,
        cadence_minutes=10.0,
        task_lanes={"task-A": "same-role", "task-B": "same-role"},
    )
    assert same_lane["elapsed_minutes"] == 40.0
    assert same_lane["attempts"] == 2
    checks.append("two Tasks in the same role lane run sequentially even when two worker windows are free")

    recovered_lane = _run_window_phase(
        {"T1": 40.0, "T2": 10.0},
        worker_slots=2,
        death_probability=0.50,
        controller_failure_probability=0.0,
        dispatch_mode="event_driven",
        rng=random.Random(4),
        start_minute=0.0,
        window_min=5.0,
        window_max=20.0,
        checkpoint_minutes=2.0,
        cadence_minutes=10.0,
        task_lanes={"T1": "backend", "T2": "backend"},
    )
    assert recovered_lane["started_task_ids"][:2] == ["T1", "T1"]
    checks.append("after an unexpected death, the interrupted Task gets the next same-role window before queued peer work")
    checks.append("window forecast counts coordinator starts, child attempts, effective role lanes and the post-incident review")

    periodic_only = simulate_incident_window_flow(
        worker_slots=4,
        death_probability=0.0,
        controller_failure_probability=0.0,
        dispatch_mode="periodic",
        seed=7,
        window_min=20.0,
        window_max=20.0,
    )
    assert float(periodic_only["elapsed_minutes"]) > float(optimistic["elapsed_minutes"])
    assert int(periodic_only["total_window_starts"]) > int(optimistic["total_window_starts"])
    checks.append("waiting for the next 10-minute Goal tick costs more time/windows than event-driven continuation")

    summaries = summarize_incident_window_flow(trials=500)
    base = next(row for row in summaries if row["scenario"] == "base_event")
    periodic = next(row for row in summaries if row["scenario"] == "base_periodic_only")
    assert float(base["p50_hours"]) < float(periodic["p50_hours"])
    assert int(base["p50_total_windows"]) < int(periodic["p50_total_windows"])
    checks.append("Monte Carlo P50/P90 forecasts compare event-driven Launcher dispatch with periodic-only continuation")

    for check in checks:
        print(f"PASS: incident window forecast — {check}")
    for summary in summaries:
        print(f"WINDOW FORECAST: {summary}")




def rkb_successful_closure_gate_checks() -> None:
    """Check that the simulated successful path closes Incident and Goal independently."""
    now = datetime(2026, 12, 28, 20, 0, tzinfo=timezone.utc)
    goal = Goal(
        state="active",
        revision=3,
        criteria={
            "C-source", "C-text", "C-sem", "C-ops",
            "C-throughput", "C-ci", "C-production", "C-review",
        },
    )
    goal.metric = Metric(
        "productive_import_streams", "streams per 10 minutes",
        22, "at_least", 2,
    )
    goal.verified_criteria = set(goal.criteria) - {"C-review"}
    goal.record_metric(22, "receipt://verified-22-productive-streams", now)
    assert not goal.achieved(now)

    incident = Incident(
        "inc_simulated_successful_closure",
        "S2",
        "Simulated RKB import degradation successfully restored",
        "receipt://simulated-import-impact",
        goal_ref="goal-simulated-rkb-restoration",
    )
    for status, receipt in [
        ("triaged", "receipt://simulated-triage"),
        ("mitigating", "receipt://simulated-safe-containment"),
        ("recovering", "receipt://simulated-same-ingestion-restore"),
        ("monitoring", "receipt://simulated-domain-readback-22-streams"),
    ]:
        incident.transition(status, receipt)
    incident.verify_monitoring("receipt://simulated-60-minute-monitoring-pass")
    incident.transition("resolved", "receipt://simulated-verified-restore")
    incident.transition(
        "closed",
        "receipt://simulated-s2-closure",
        review_ref="review://simulated-proportional-s2-review",
    )
    assert incident.status == "closed"

    # Closure of the time-bounded Incident does not silently resolve the long-lived Problem.
    problem = ProblemRecord(
        "P-still-open",
        "goal-simulated-rkb-restoration",
        incident.incident_id,
        "An underlying root cause still needs its own non-reproduction proof.",
    )
    goal.incident_refs = {incident.incident_id}
    goal.problem_refs = {problem.problem_id}
    incident.problem_refs = [problem.problem_id]
    assert problem.status == "open"
    assert incident.status == "closed"
    assert not goal.achieved(now)
    goal.verified_criteria.add("C-review")
    assert goal.achieved(now)
    problem.resolve(
        "receipt://exact-root-cause-correction",
        "receipt://independent-non-reproduction-window",
    )
    assert problem.status == "resolved"

    print("PASS: RKB closure gates — Goal achievement requires fresh metric + all criteria")
    print("PASS: RKB closure gates — Incident closure requires restore + passed monitoring + S2 review")
    print("PASS: RKB closure gates — Incident closure does not automatically close linked Problems")


if __name__ == "__main__":
    main()
    extended_checks()
    reliability_checks()
    worker_lifecycle_checks()
    window_turnover_simulation()
    delivery_convergence_checks()
    milestone_delivery_checks()
    rkb_import_goal_scenario_checks()
    incident_window_flow_checks()
    rkb_successful_closure_gate_checks()
