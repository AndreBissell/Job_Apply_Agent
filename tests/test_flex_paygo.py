"""Flex PayGo for background letters (docs/flex-paygo-plan.md, experiment E2).

Step 1: client.py asks for Flex only inside ``flex_calls()``, only for listed models on Vertex's
global endpoint; a Flex failure (429, 5xx, timeout) is retried once on standard; the cost halves
only when the response says Flex served the call; the context stays on its own thread.
No network: a fake genai client records each call's config.
"""
from __future__ import annotations

import sqlite3
import threading
from types import SimpleNamespace

import pytest
from google.genai import types
from pydantic import BaseModel
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.llm import client
from app.llm.client import Usage
from app.models import LlmUsage, Profile

PRO, FLASH, LITE = "gemini-3.1-pro-preview", "gemini-3.8-flash", "gemini-3.1-flash-lite"


class FakeModels:
    """``client.models``: records each call's http_options; raises the queued errors first."""

    def __init__(self, traffic=types.TrafficType.ON_DEMAND_FLEX, errors=()):
        self.calls: list[dict] = []
        self.errors = list(errors)
        self.traffic = traffic

    def generate_content(self, *, model, contents, config):
        opts = config.http_options
        flex = bool(opts and (opts.headers or {}).get("X-Vertex-AI-LLM-Shared-Request-Type") == "flex")
        self.calls.append({"model": model, "flex": flex, "headers": dict(opts.headers or {}) if opts else {},
                           "timeout": opts.timeout if opts else None})
        if self.errors:
            raise self.errors.pop(0)
        traffic = self.traffic if flex else types.TrafficType.ON_DEMAND
        return SimpleNamespace(
            text='{"ok": true}',
            usage_metadata=SimpleNamespace(prompt_token_count=1_000_000, candidates_token_count=0,
                                           thoughts_token_count=0, cached_content_token_count=0,
                                           traffic_type=traffic),
        )


class ApiError(Exception):
    def __init__(self, code: int, text: str):
        super().__init__(text)
        self.code = code


class ReadTimeout(Exception):
    """Named like httpx's: the Flex timeout surfaces as one."""


@pytest.fixture()
def fake(monkeypatch):
    models = FakeModels()
    monkeypatch.setattr(client, "_get_gemini_client", lambda: SimpleNamespace(models=models))
    monkeypatch.setattr(client, "_throttle", lambda: None)
    monkeypatch.setattr(client.time, "sleep", lambda s: None)
    monkeypatch.setattr(client, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(client, "GEMINI_USE_VERTEX", True)
    monkeypatch.setattr(client, "GOOGLE_CLOUD_LOCATION", "global")
    monkeypatch.setattr(client, "_flex_skip_logged", set())
    return models


@pytest.fixture()
def usage_db(monkeypatch):
    eng = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(eng, "connect")
    def _fk_on(conn, _):
        if isinstance(conn, sqlite3.Connection):
            conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(eng)
    Session = sessionmaker(bind=eng, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(client, "_usage_session", lambda: Session())
    with Session() as s:
        s.add(Profile(id=1, name="Bob", email="bob@example.com", password_hash="x"))
        s.commit()
    yield Session
    Base.metadata.drop_all(eng)


def _call(model: str = PRO):
    return client._generate_gemini(model, "hi", types.GenerateContentConfig(system_instruction="s"))


# ---------------------------------------------------------------------------
# Headers: only inside the context, only for listed models on global Vertex
# ---------------------------------------------------------------------------
def test_outside_the_context_no_flex_headers(fake):
    _call()
    assert fake.calls == [{"model": PRO, "flex": False, "headers": {}, "timeout": None}]


@pytest.mark.parametrize("model", [PRO, FLASH, LITE])
def test_inside_the_context_every_tier_model_asks_for_flex(fake, model):
    with client.flex_calls():
        _call(model)
    (call,) = fake.calls
    assert call["flex"] and call["model"] == model
    assert call["headers"]["X-Vertex-AI-LLM-Request-Type"] == "shared"  # both headers: no PT first
    assert call["timeout"] == client.FLEX_TIMEOUT_MS == 1_800_000  # Google's 30-min maximum


def test_flex_models_are_the_three_default_tier_models():
    assert client.FLEX_MODELS == {PRO, FLASH, LITE}


def test_enabled_false_is_a_no_op_block(fake):
    with client.flex_calls(False):
        assert client.flex_wanted() is False
        _call()
    assert fake.calls[0]["flex"] is False


def test_context_ends_with_the_block_even_on_error(fake):
    with pytest.raises(RuntimeError):
        with client.flex_calls():
            raise RuntimeError("boom")
    assert client.flex_wanted() is False


def test_an_unlisted_model_goes_standard_and_says_why_once(fake, caplog):
    with client.flex_calls():
        _call("gemini-4-hydrogen")
        _call("gemini-4-hydrogen")
    assert [c["flex"] for c in fake.calls] == [False, False]
    assert sum("not on client.FLEX_MODELS" in r.message for r in caplog.records) == 1


@pytest.mark.parametrize("setting,value", [("GOOGLE_CLOUD_LOCATION", "us-central1"), ("GEMINI_USE_VERTEX", False)])
def test_not_global_vertex_goes_standard(fake, monkeypatch, setting, value):
    monkeypatch.setattr(client, setting, value)
    with client.flex_calls():
        _call()
    assert fake.calls[0]["flex"] is False


def test_the_original_config_is_not_changed(fake):
    config = types.GenerateContentConfig(system_instruction="s")
    with client.flex_calls():
        client._generate_gemini(PRO, "hi", config)
    assert config.http_options is None


# ---------------------------------------------------------------------------
# One standard retry when Flex can't serve
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("error", [
    ApiError(429, "429 RESOURCE_EXHAUSTED"),
    ApiError(503, "503 UNAVAILABLE"),
    ReadTimeout("timed out"),
])
def test_flex_failure_retries_once_on_standard(fake, error, caplog):
    fake.errors = [error]
    before = client.flex_fallbacks()
    with client.flex_calls():
        resp = _call()
    assert [c["flex"] for c in fake.calls] == [True, False]  # no Flex retry loop
    assert client._usage_from_gemini(resp).service_tier == "standard"
    assert client.flex_fallbacks() == before + 1
    assert any("retrying once on standard" in r.message and r.levelname == "WARNING" for r in caplog.records)


def test_a_429_with_a_long_retry_delay_still_falls_back(fake):
    """Flex capacity is not the standard quota: a long Flex delay is not a DailyQuotaError."""
    fake.errors = [ApiError(429, "429 RESOURCE_EXHAUSTED retryDelay: '900s'")]
    with client.flex_calls():
        _call()
    assert [c["flex"] for c in fake.calls] == [True, False]


def test_a_bad_request_on_flex_is_raised_not_retried(fake):
    fake.errors = [ApiError(400, "400 INVALID_ARGUMENT")]
    with client.flex_calls(), pytest.raises(ApiError):
        _call()
    assert len(fake.calls) == 1


def test_the_standard_retry_keeps_the_usual_backoff(fake):
    fake.errors = [ApiError(429, "429 flex"), ApiError(503, "503 UNAVAILABLE")]
    with client.flex_calls():
        _call()
    assert [c["flex"] for c in fake.calls] == [True, False, False]


# ---------------------------------------------------------------------------
# Honest cost: half only when the response says Flex
# ---------------------------------------------------------------------------
def test_service_tier_from_traffic_type():
    meta = lambda t: SimpleNamespace(usage_metadata=SimpleNamespace(traffic_type=t))  # noqa: E731
    assert client._usage_from_gemini(meta(types.TrafficType.ON_DEMAND_FLEX)).service_tier == "flex"
    assert client._usage_from_gemini(meta(types.TrafficType.ON_DEMAND)).service_tier == "standard"
    assert client._usage_from_gemini(meta("ON_DEMAND_FLEX")).service_tier == "flex"
    assert client._usage_from_gemini(meta(None)).service_tier is None


def test_cost_halves_only_for_flex():
    u = dict(input_tokens=1_000_000, output_tokens=100_000)
    std = client.estimate_cost_usd(PRO, Usage(**u))
    assert client.estimate_cost_usd(PRO, Usage(**u, service_tier="standard")) == std
    assert client.estimate_cost_usd(PRO, Usage(**u, service_tier=None)) == std
    assert client.estimate_cost_usd(PRO, Usage(**u, service_tier="flex")) == pytest.approx(std * client.FLEX_DISCOUNT)
    assert client.FLEX_DISCOUNT == 0.5


class _Out(BaseModel):
    ok: bool


def test_a_flex_served_call_logs_flex_at_half_price(fake, usage_db, monkeypatch):
    monkeypatch.setattr(client, "model_for", lambda tier, provider=None: PRO)
    with client.flex_calls():
        client.complete_json("s", "u", _Out, tier="strong", task="generate_letter")
    client.complete_json("s", "u", _Out, tier="strong", task="generate_letter")
    with usage_db() as s:
        rows = s.scalars(select(LlmUsage).order_by(LlmUsage.id)).all()
    assert [r.service_tier for r in rows] == ["flex", "standard"]
    assert float(rows[0].cost_usd) == pytest.approx(float(rows[1].cost_usd) / 2)


def test_asked_for_flex_but_served_standard_is_full_price(fake, usage_db, monkeypatch):
    """The row says what Google served, not what was asked."""
    fake.traffic = types.TrafficType.ON_DEMAND
    monkeypatch.setattr(client, "model_for", lambda tier, provider=None: PRO)
    with client.flex_calls():
        client.complete_json("s", "u", _Out, tier="strong", task="generate_letter")
    with usage_db() as s:
        row = s.scalar(select(LlmUsage))
    assert row.service_tier == "standard"
    assert float(row.cost_usd) == pytest.approx(2.00)  # 1M input tokens at Pro's $2.00


# ---------------------------------------------------------------------------
# The context stays on its thread
# ---------------------------------------------------------------------------
def test_the_context_does_not_leak_to_another_thread():
    seen: dict[str, bool] = {}
    started, release = threading.Event(), threading.Event()

    def scorer():
        started.wait()
        seen["scorer"] = client.flex_wanted()
        release.set()

    t = threading.Thread(target=scorer)
    t.start()
    with client.flex_calls():
        seen["letters"] = client.flex_wanted()
        started.set()
        release.wait(5)
    t.join(5)
    assert seen == {"letters": True, "scorer": False}


def test_nested_blocks_restore_the_outer_value():
    with client.flex_calls():
        with client.flex_calls(False):
            assert client.flex_wanted() is False
        assert client.flex_wanted() is True
    assert client.flex_wanted() is False


def test_the_stub_log_records_the_context(monkeypatch, tmp_path):
    log, responses = tmp_path / "log.jsonl", tmp_path / "r.json"
    responses.write_text('{"t": {"ok": true}}', encoding="utf-8")
    monkeypatch.setattr(client, "LLM_PROVIDER", "stub")
    monkeypatch.setenv("LLM_STUB_LOG", str(log))
    monkeypatch.setenv("LLM_STUB_RESPONSES", str(responses))
    client.complete_json("s", "u", _Out, task="t")
    with client.flex_calls():
        client.complete_json("s", "u", _Out, task="t")
    import json
    assert [json.loads(line)["flex"] for line in log.read_text(encoding="utf-8").splitlines()] == [False, True]


# ===========================================================================
# Step 2: the setting, and who asks for Flex (background yes, clicked never)
# ===========================================================================
from pydantic import ValidationError  # noqa: E402

from app.api.profile import PreferencesUpdate, read_preferences, update_preferences  # noqa: E402
from app.llm.letter import production  # noqa: E402
from app.preferences import DEFAULTS, letter_settings, set_preferences  # noqa: E402
from tests.test_letter_production import Events, FakeEngines, FakeOneShot, add_match, db  # noqa: E402,F401


def test_the_setting_defaults_off(db):  # noqa: F811
    assert DEFAULTS["letter_flex_enabled"] is False
    assert letter_settings(db, 1)["flex"] is False


@pytest.mark.parametrize("stored,flex", [(True, True), (False, False), ("yes", False), (1, False), (None, False)])
def test_only_a_stored_true_turns_it_on(db, stored, flex):  # noqa: F811
    set_preferences(db, 1, {"letter_flex_enabled": stored})
    assert letter_settings(db, 1)["flex"] is flex


def test_the_api_round_trip(db):  # noqa: F811
    assert read_preferences(1, db)["letter_flex_enabled"] is False
    out = update_preferences(1, PreferencesUpdate(letter_flex_enabled=True), db)
    assert out["letter_flex_enabled"] is True
    assert read_preferences(1, db)["letter_flex_enabled"] is True
    update_preferences(1, PreferencesUpdate(letter_flex_enabled=False), db)
    assert letter_settings(db, 1)["flex"] is False


def test_the_api_refuses_a_non_bool():
    with pytest.raises(ValidationError):
        PreferencesUpdate(letter_flex_enabled="maybe")


class _Recorder:
    """Wraps a fake engine call and records whether Flex was asked for while it ran."""

    def __init__(self):
        self.flex: list[bool] = []


@pytest.fixture()
def seen():
    return _Recorder()


def _watch_engines(monkeypatch, db, rec):  # noqa: F811
    engines = FakeEngines(monkeypatch, db)
    run = production.run_letter

    def run_and_record(*a, **k):
        rec.flex.append(client.flex_wanted())
        return run(*a, **k)

    monkeypatch.setattr(production, "run_letter", run_and_record)
    return engines


@pytest.mark.parametrize("on", [True, False])
def test_background_pipeline_follows_the_setting(db, monkeypatch, seen, on):  # noqa: F811
    set_preferences(db, 1, {"letter_flex_enabled": on})
    add_match(db, 1, 90)
    _watch_engines(monkeypatch, db, seen)
    landed = production.run_work(production.Work(production.PIPELINE, 1), 1, Events(), db=db)
    assert landed.status == "done"
    assert seen.flex == [on]
    assert client.flex_wanted() is False  # the block ended with the work


def test_background_one_shot_follows_the_setting(db, monkeypatch):  # noqa: F811
    set_preferences(db, 1, {"letter_flex_enabled": True})
    add_match(db, 1, 78)
    oneshot = FakeOneShot(monkeypatch)
    real = oneshot.__call__
    flex: list[bool] = []
    monkeypatch.setattr(production, "generate_cover_letter",
                        lambda *a, **k: (flex.append(client.flex_wanted()), real(*a, **k))[1])
    production.run_work(production.Work(production.ONESHOT, 1), 1, Events(), db=db)
    assert flex == [True]


def test_a_clicked_letter_is_always_standard(db, monkeypatch, seen):  # noqa: F811
    set_preferences(db, 1, {"letter_flex_enabled": True})
    add_match(db, 1, 90)
    _watch_engines(monkeypatch, db, seen)
    production.generate_for(db, 1, 1, Events())
    with client.flex_calls():  # even when something up the stack asked for it
        production.generate_for(db, 1, 1, Events())
    assert seen.flex == [False, False]


def test_a_clicked_one_shot_is_always_standard(db, monkeypatch):  # noqa: F811
    set_preferences(db, 1, {"letter_flex_enabled": True, "letter_loop_enabled": False})
    add_match(db, 1, 90)
    oneshot = FakeOneShot(monkeypatch)
    real = oneshot.__call__
    flex: list[bool] = []
    monkeypatch.setattr(production, "generate_cover_letter",
                        lambda *a, **k: (flex.append(client.flex_wanted()), real(*a, **k))[1])
    production.generate_for(db, 1, 1, Events())
    assert flex == [False]


# ===========================================================================
# Step 3: the eval harness (run --flex, service_tier, the discount in cost_today, the Flex share)
# ===========================================================================
import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "scripts"))
import eval_checkpoints as ec  # noqa: E402
import letter_lab as lab  # noqa: E402
from tests import test_eval_checkpoints as tec  # noqa: E402
from tests.test_letter_lab_sets import DRIVER, ROOT, STUB, _write_split, frozen  # noqa: E402,F401

PRICE = (2.0, 12.0, 0.2)


def _u(tier=None, **kw):
    return {"run_id": 1, "task": "generate_letter", "tier": "strong", "model": "m", "input_tokens": 1_000_000,
            "cached_tokens": 0, "output_tokens": 100_000, "thinking_tokens": 0, "cost_usd": 3.2,
            "duration_ms": 1000, "service_tier": tier, **kw}


def test_the_checkpoint_discount_mirrors_the_client():
    assert ec.FLEX_DISCOUNT == client.FLEX_DISCOUNT


def test_by_task_keeps_the_flex_part_apart_only_when_there_is_one():
    assert "flex" not in ec._by_task([_u(), _u("standard")])["generate_letter"]
    t = ec._by_task([_u("flex"), _u("standard"), _u(None)])["generate_letter"]
    assert t["calls"] == 3 and t["in"] == 3_000_000
    assert t["flex"] == {"calls": 1, "in": 1_000_000, "cached": 0, "out": 100_000, "think": 0}


def test_cost_today_bills_the_flex_calls_at_the_discount():
    prices = {"m": PRICE}
    standard = ec.task_cost_at(ec._by_task([_u(), _u()])["generate_letter"], prices)
    assert standard == pytest.approx(6.4)  # 2 x (1M x $2 + 0.1M x $12)
    mixed = ec.task_cost_at(ec._by_task([_u("flex"), _u()])["generate_letter"], prices)
    assert mixed == pytest.approx(3.2 * 0.5 + 3.2)
    all_flex = ec.task_cost_at(ec._by_task([_u("flex"), _u("flex")])["generate_letter"], prices)
    assert all_flex == pytest.approx(3.2)
    assert ec.task_cost_at(ec._by_task([_u("flex")])["generate_letter"], {}) is None  # never guessed


def _flex_usage():
    rows = tec._usage()
    for r in rows:
        if r["task"] == "check_claims":
            r["service_tier"] = "flex"
    return rows


def test_a_flex_checkpoint_passes_the_allowlist_and_reports_its_share():
    cp = tec._build(run_meta=tec._run(service_tier="flex"), usage=_flex_usage())
    assert cp["settings"]["service_tier"] == "flex"
    row = cp["letters"][0]
    assert row["by_task"]["check_claims"]["flex"]["calls"] == 2 and "flex" not in row["by_task"]["generate_letter"]
    assert ec.flex_share(cp) == pytest.approx(2 / 3)
    ec.check_allowlist(cp)


def test_an_old_run_has_no_service_tier_and_reads_as_standard():
    cp = tec._build()
    assert "service_tier" not in cp["settings"] and ec.service_tier(cp) == "standard"
    assert ec.flex_share(cp) == 0


@pytest.mark.parametrize("mutate", [
    lambda cp: cp["settings"].update(service_tier="turbo"),
    lambda cp: cp["letters"][0]["by_task"]["check_claims"]["flex"].update(quote="x"),
    lambda cp: cp["letters"][0]["by_task"]["check_claims"]["flex"].update(calls="two"),
    lambda cp: cp["letters"][0]["by_task"]["check_claims"].pop("calls"),
])
def test_the_allowlist_refuses_a_bad_flex_field(mutate):
    cp = tec._build(run_meta=tec._run(service_tier="flex"), usage=_flex_usage())
    mutate(cp)
    with pytest.raises(ec.CheckpointError):
        ec.check_allowlist(cp)


def test_halves_must_agree_on_the_service_tier():
    a = tec._run(service_tier="flex", results=[tec._result("acme-dev", 100)])
    b = tec._run(service_tier="standard", results=[tec._result("logico-ops", 101)])
    b["run_id"] = "other-half"
    with pytest.raises(ec.CheckpointError, match="service_tier"):
        ec.join_run_halves([a, b])


def test_compare_lists_the_tier_change_and_shows_the_share():
    old = tec._build()
    new = tec._build(run_meta=tec._run(service_tier="flex"), usage=_flex_usage())
    assert ("service_tier", "standard", "flex") in ec.settings_diff(old, new)
    assert ec._setting_cells(new, True)["service tier"] == "`flex` (67% of calls served by Flex)"
    assert "service tier" not in ec._setting_cells(old)  # older reports stay as they were


def test_a_resumed_run_records_a_tier_change_as_both():
    meta = {"commit": "a", "models": {}, "thinking": {}, "service_tier": "flex"}
    lab._merge_run_settings(meta, {"commit": "a", "models": {}, "thinking": {}, "service_tier": "standard"})
    assert meta["service_tier"] == "standard+flex"


def test_usage_rows_read_an_eval_db_from_before_the_column(tmp_path):
    db = tmp_path / "old.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE llm_usage (id INTEGER PRIMARY KEY, run_id INT, task TEXT, tier TEXT, model TEXT, "
                "input_tokens INT, cached_tokens INT, output_tokens INT, thinking_tokens INT, cost_usd REAL, "
                "duration_ms INT)")
    con.execute("INSERT INTO llm_usage VALUES (1, 7, 't', 'strong', 'm', 1, 0, 1, 0, 0.1, 5)")
    con.commit()
    con.close()
    (row,) = lab._usage_rows(db, [7])
    assert row["service_tier"] is None and row["task"] == "t"


def test_run_flex_asks_for_flex_on_every_call_and_saves_the_tier(frozen, tmp_path):  # noqa: F811
    """Through the real CLI on the stub provider (no model, nothing spent): `--flex` puts every
    letter call inside flex_calls() and run.json says so; without it, standard."""
    import shutil
    import uuid

    _write_split(frozen, dev=["seek-9002"], test=["seek-9001"])
    responses, log = tmp_path / "stub.json", tmp_path / "stub.jsonl"
    responses.write_text(json.dumps({**STUB, "cover_letter": "Dear Hiring Manager, hello."}), encoding="utf-8")
    work = ROOT / "evals" / "work" / f"_pytest-{uuid.uuid4().hex[:8]}"
    env = {**os.environ, "LLM_PROVIDER": "stub", "LLM_STUB_RESPONSES": str(responses), "LLM_STUB_LOG": str(log),
           "PYTHONIOENCODING": "utf-8"}
    env.pop("DATABASE_URL", None)

    def lab_run(*argv):
        out = subprocess.run([sys.executable, "-c", DRIVER, str(work), str(frozen), *argv], cwd=ROOT, env=env,
                             capture_output=True, text=True, encoding="utf-8", timeout=180)
        return out.returncode, out.stdout + out.stderr

    def letter_calls():
        return [e["flex"] for e in map(json.loads, log.read_text(encoding="utf-8").splitlines())
                if e["task"] == "cover_letter"]

    try:
        assert lab_run("prepare", "--set", "v2")[0] == 0
        code, out = lab_run("run", "--set", "v2", "--split", "dev", "--engine", "oneshot", "--label", "f", "--flex")
        assert code == 0, out
        flex_meta = json.loads((work / "runs" / "f" / "run.json").read_text(encoding="utf-8"))
        assert letter_calls() == [True]
        code, out = lab_run("run", "--set", "v2", "--split", "dev", "--engine", "oneshot", "--label", "s")
        assert code == 0, out
        std_meta = json.loads((work / "runs" / "s" / "run.json").read_text(encoding="utf-8"))
        assert letter_calls() == [True, False]
    finally:
        shutil.rmtree(work, ignore_errors=True)
    assert flex_meta["service_tier"] == "flex" and std_meta["service_tier"] == "standard"
    (r,) = flex_meta["results"]
    assert r["flex_fallbacks"] == 0 and r["flex_calls"] == 0  # the stub logs no usage rows
    assert "flex_fallbacks" not in std_meta["results"][0]
