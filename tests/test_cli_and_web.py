"""The two interfaces: command line and local web API. Both drive the same agent."""

from __future__ import annotations

import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient

from papertrail import cli
from papertrail.agent.research_agent import ResearchAgent
from papertrail.core.config import Settings
from papertrail.core.store import SessionStore
from papertrail.models.research import PeerReviewFilter
from papertrail.ui.app import create_app
from tests.conftest import FROZEN_YEAR, FakeLLM, make_http
from tests.test_agent_end_to_end import default_routes

# --- CLI ---------------------------------------------------------------------------------


def parse(*argv: str):
    return cli.build_parser().parse_args(["research", *argv])


def test_cli_asks_for_depth_and_count_when_not_given(monkeypatch, capsys):
    answers = iter(["", "abc", "500", "7"])
    prompts = []

    def fake_input(prompt):
        prompts.append(prompt)
        return next(answers)

    monkeypatch.setattr("builtins.input", fake_input)
    request = cli.build_request(
        parse("graph neural networks"), Settings(llm_provider="none"), interactive=True
    )
    assert "How many years back" in prompts[0] and "[2]" in prompts[0]
    assert "How many papers" in prompts[1] and "max 50" in prompts[1]
    assert request.window == (FROZEN_YEAR - 2, FROZEN_YEAR)  # Enter keeps the default
    assert request.max_results == 7  # invalid answers are asked again
    assert "between 1 and 50" in capsys.readouterr().out


def test_cli_flags_skip_the_prompts(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt: pytest.fail("should not prompt"))
    args = parse("topic words", "--years-back", "5", "-n", "12", "--exclude-preprints", "--open-access",
                 "--sources", "arxiv,crossref", "--types", "preprint", "--no-foundational", "--min-relevance", "60")  # fmt: skip
    request = cli.build_request(args, Settings(llm_provider="none"), interactive=True)
    assert request.window[0] == FROZEN_YEAR - 5 and request.max_results == 12
    assert request.peer_review is PeerReviewFilter.EXCLUDE_PREPRINTS and request.open_access_only
    assert request.sources == ["arxiv", "crossref"] and not request.include_foundational
    assert request.min_relevance == 60


def test_cli_non_interactive_defaults_and_cap(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda prompt: pytest.fail("should not prompt"))
    settings = Settings(llm_provider="none")
    request = cli.build_request(parse("topic words"), settings, interactive=False)
    assert request.max_results == 50 and request.window[0] == FROZEN_YEAR - 2

    capped = cli.build_request(parse("topic words", "-n", "400"), settings, interactive=False)
    assert capped.max_results == 50
    assert "capped at 50" in capsys.readouterr().err

    explicit = cli.build_request(
        parse("topic words", "--from-year", "2015", "--to-year", "2018", "-n", "5"), settings, True
    )
    assert explicit.window == (2015, 2018)


def test_cli_rejects_unknown_formats_and_reports_config_errors(monkeypatch, capsys, tmp_path):
    with pytest.raises(SystemExit):
        parse("topic", "--format", "docx")
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert cli.main(["--env-file", str(tmp_path / "missing.env"), "sessions"]) == 2
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err


def test_cli_research_command_end_to_end(monkeypatch, tmp_path, capsys):
    for name in ("LLM_PROVIDER", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "none")
    monkeypatch.setenv("PAPERTRAIL_DATA_DIR", str(tmp_path / "data"))

    def agent_with_fake_network(settings, **kwargs):
        return ResearchAgent(settings, http=make_http(default_routes()), llm=FakeLLM(), **kwargs)

    monkeypatch.setattr("papertrail.agent.research_agent.ResearchAgent", agent_with_fake_network)
    out_dir = tmp_path / "out"
    code = cli.main(["--env-file", str(tmp_path / "none.env"), "research", "federated learning in medical imaging",
                     "-y", "-n", "5", "-o", str(out_dir), "-f", "md,bib"])  # fmt: skip
    output = capsys.readouterr().out
    assert code == 0
    assert "[done] Report ready: 5 papers" in output and "Limitations of this search" in output
    assert sorted(p.suffix for p in out_dir.iterdir()) == [".bib", ".md"]

    assert cli.main(["--env-file", str(tmp_path / "none.env"), "sessions"]) == 0
    session_id = capsys.readouterr().out.split()[0]
    assert (
        cli.main(
            [
                "--env-file",
                str(tmp_path / "none.env"),
                "export",
                session_id,
                "-f",
                "csv",
                "-o",
                str(out_dir),
            ]
        )
        == 0
    )
    assert (out_dir / f"papertrail-{session_id}.csv").is_file()
    assert cli.main(["--env-file", str(tmp_path / "none.env"), "export", "nope"]) == 1


# --- web API -----------------------------------------------------------------------------


@pytest.fixture
def client(tmp_path):
    settings = Settings(
        data_dir=tmp_path, llm_provider="none", openai_api_key="sk-must-never-leak",
        semantic_scholar_api_key=None, contact_email="private@example.org",
    )  # fmt: skip
    agent = ResearchAgent(
        settings, http=make_http(default_routes()), llm=FakeLLM(), store=SessionStore(tmp_path)
    )
    with TestClient(create_app(settings, agent)) as test_client:
        yield test_client


def wait_for_job(client: TestClient, job_id: str) -> dict:
    with client.stream("GET", f"/api/research/{job_id}/events") as response:
        assert response.headers["content-type"].startswith("text/event-stream")
        body = "".join(response.iter_text())
    assert "event: progress" in body and "event: finished" in body
    import json

    return json.loads(body.rsplit("data: ", 1)[1].strip())


def test_page_and_static_assets_are_served_with_security_headers(client):
    page = client.get("/")
    assert page.status_code == 200 and "PaperTrail" in page.text
    assert (
        "How far back should I look?" in page.text and "How many papers do you want?" in page.text
    )
    assert page.headers["content-security-policy"].startswith("default-src 'self'")
    assert page.headers["x-content-type-options"] == "nosniff"
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/favicon.svg").headers["content-type"].startswith("image/svg")
    assert "<script>" not in page.text and "onclick=" not in page.text  # CSP-compatible


def test_config_endpoint_exposes_limits_but_no_secrets(client):
    response = client.get("/api/config")
    data = response.json()
    assert data["max_search_results"] == 50 and data["default_years_back"] == 2
    assert data["llm_enabled"] is False
    s2 = next(p for p in data["providers"] if p["name"] == "semanticscholar")
    assert s2["available"] is False and "SEMANTIC_SCHOLAR_API_KEY" in s2["note"]
    assert "sk-must-never-leak" not in response.text and "private@example.org" not in response.text


def test_research_request_validation(client):
    too_many = client.post("/api/research", json={"topic": "valid topic", "max_results": 51})
    assert too_many.status_code == 422
    assert client.post("/api/research", json={"topic": "x"}).status_code == 422
    assert (
        client.post(
            "/api/research", json={"topic": "valid topic", "year_from": 2030, "year_to": 2020}
        ).status_code
        == 422
    )
    assert client.get("/api/research/unknown/events").status_code == 404


def test_full_session_through_the_web_api(client):
    started = client.post(
        "/api/research",
        json={"topic": "federated learning in medical imaging", "years_back": 2, "max_results": 6},
    )
    assert started.status_code == 202
    result = wait_for_job(client, started.json()["job_id"])
    assert result["error"] is None
    session_id = result["session_id"]

    report = client.get(f"/api/sessions/{session_id}").json()
    assert len(report["papers"]) == 6
    assert report["request"]["year_from"] == FROZEN_YEAR - 2
    assert report["papers"][0]["relevance"]["total"] == 82
    assert [s["id"] for s in client.get("/api/sessions").json()] == [session_id]

    expectations = {"markdown": ("text/markdown", "# PaperTrail research report"), "bibtex": ("application/x-bibtex", "@"),
                    "csv": ("text/csv", "ref,relevance_score"), "json": ("application/json", '"papers"')}  # fmt: skip
    for fmt, (media_type, marker) in expectations.items():
        export = client.get(f"/api/sessions/{session_id}/export", params={"format": fmt})
        assert export.status_code == 200 and export.headers["content-type"].startswith(media_type)
        assert "attachment" in export.headers["content-disposition"] and marker in export.text
    assert (
        client.get(f"/api/sessions/{session_id}/export", params={"format": "exe"}).status_code
        == 400
    )

    assert client.delete(f"/api/sessions/{session_id}").status_code == 204
    assert client.get(f"/api/sessions/{session_id}").status_code == 404
    assert client.delete(f"/api/sessions/{session_id}").status_code == 404
    assert client.get("/api/sessions/..%2F..%2Fsecrets").status_code == 404


def test_only_one_session_runs_at_a_time_and_failures_reach_the_page(tmp_path):
    async def slow(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.3)
        return httpx.Response(200, text='{"results": []}')

    class FullDisk(SessionStore):
        def save(self, report):
            raise OSError("disk full: /secret/path")

    settings = Settings(data_dir=tmp_path, llm_provider="none", enabled_providers=["openalex"])
    agent = ResearchAgent(
        settings, http=make_http({"api.openalex.org": slow}), store=FullDisk(tmp_path)
    )
    with TestClient(create_app(settings, agent)) as client:
        first = client.post("/api/research", json={"topic": "valid topic"})
        second = client.post("/api/research", json={"topic": "another topic"})
        assert first.status_code == 202 and second.status_code == 409
        result = wait_for_job(client, first.json()["job_id"])
        assert result["session_id"] is None and "Unexpected error" in result["error"]
        assert "/secret/path" not in result["error"]  # internal details stay in the server log
        third = client.post("/api/research", json={"topic": "a third topic"})
        assert third.status_code == 202  # the slot is free again
        wait_for_job(client, third.json()["job_id"])
