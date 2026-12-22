"""The two interfaces: command line and local web API. Both drive the same agent."""

from __future__ import annotations

import asyncio
import io
import json
import shutil
import string
import subprocess
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from papertrail import cli
from papertrail.agent.research_agent import ResearchAgent
from papertrail.core.config import Settings
from papertrail.core.store import SessionStore
from papertrail.core.text import doi_url, normalize_doi
from papertrail.models.research import PeerReviewFilter
from papertrail.ui.app import create_app
from tests.conftest import FROZEN_YEAR, LOCAL, FakeLLM, make_http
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


def fake_session(monkeypatch, tmp_path):
    for name in ("LLM_PROVIDER", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "none")
    monkeypatch.setenv("PAPERTRAIL_DATA_DIR", str(tmp_path / "data"))

    def fake_llm(settings, cache):  # whatever LLM a session asks for, it gets a fake
        return FakeLLM() if settings.llm_enabled else None

    def agent_with_fake_network(settings, **kwargs):
        return ResearchAgent(
            settings, http=make_http(default_routes()), llm_factory=fake_llm, **kwargs
        )

    monkeypatch.setattr("papertrail.agent.research_agent.ResearchAgent", agent_with_fake_network)
    return ["--env-file", str(tmp_path / "none.env"), "research", "-y", "-n", "5", "-f", "md"]


def test_a_terminal_that_cannot_show_a_character_does_not_stop_the_session(monkeypatch, tmp_path):
    """A title can hold any character. A Windows code page, which Python uses there when
    the output goes to a file or another program, cannot encode most of them."""
    argv = fake_session(monkeypatch, tmp_path)
    raw = io.BytesIO()
    terminal = io.TextIOWrapper(raw, encoding="cp1252")
    monkeypatch.setattr("sys.stdout", terminal)
    topic = "federated learning in medical imaging with \u03b2-divergence"
    code = cli.main([*argv, topic, "-o", str(tmp_path / "out")])
    terminal.flush()
    printed = raw.getvalue().decode("cp1252")

    assert code == 0
    assert "with ?-divergence" in printed and "Report ready: 5 papers" in printed
    report = next((tmp_path / "out").glob("*.md")).read_text(encoding="utf-8")
    assert "\u03b2-divergence" in report  # the files are UTF-8 whatever the terminal is


def test_the_report_is_written_before_the_results_are_printed(monkeypatch, tmp_path):
    """Whatever goes wrong while printing the results, the files are already there."""

    class TerminalThatGoesAway(io.StringIO):
        def write(self, text: str) -> int:
            if "Limitations of this search" in text:
                raise BrokenPipeError
            return super().write(text)

    argv = fake_session(monkeypatch, tmp_path)
    monkeypatch.setattr("sys.stdout", TerminalThatGoesAway())
    with pytest.raises(BrokenPipeError):
        cli.main([*argv, "federated learning in medical imaging", "-o", str(tmp_path / "out")])
    assert [p.suffix for p in (tmp_path / "out").iterdir()] == [".md"]


def test_cli_can_choose_the_llm_for_one_session(monkeypatch, tmp_path, capsys):
    argv = fake_session(monkeypatch, tmp_path)
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    topic, out = "federated learning in medical imaging", ["-o", str(tmp_path / "out")]

    assert cli.main([*argv, topic, *out, "--model", "claude-haiku-5-5"]) == 0
    assert "LLM: anthropic / claude-haiku-5-5" in capsys.readouterr().out
    assert cli.main([*argv, topic, *out, "--provider", "none"]) == 0
    printed = capsys.readouterr()
    assert "LLM: none" in printed.out and "No LLM chosen" in printed.err
    assert cli.main([*argv, topic, *out, "--provider", "openai"]) == 1
    assert "OPENAI_API_KEY is not set" in capsys.readouterr().err


def test_cli_says_when_the_sources_cannot_be_reached(monkeypatch, tmp_path, capsys):
    """Offline, the command line must not claim that no papers met the filters."""
    down = lambda request: httpx.Response(503)  # noqa: E731

    def agent_without_network(settings, **kwargs):
        http = make_http({host: down for host in default_routes()})
        return ResearchAgent(settings, http=http, **kwargs)

    for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("papertrail.agent.research_agent.ResearchAgent", agent_without_network)
    monkeypatch.setenv("PAPERTRAIL_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("LLM_PROVIDER", "none")
    out_dir = tmp_path / "out"
    argv = ["--env-file", str(tmp_path / "none.env"), "research", "valid topic words", "-y"]
    assert cli.main([*argv, "-n", "5", "-o", str(out_dir)]) == 1
    output = capsys.readouterr().out
    assert "could not be reached" in output and "internet connection" in output
    assert "openalex: HTTP 503" in output
    assert "No papers met the filters" not in output
    assert not out_dir.exists()  # nothing worth exporting


def test_serve_refuses_a_port_that_is_already_taken(tmp_path, capsys):
    import socket

    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen(1)
        port = taken.getsockname()[1]
        code = cli.main(["--env-file", str(tmp_path / "none.env"), "serve", "--port", str(port)])
    error = capsys.readouterr().err
    assert code == 1
    assert f"Port {port} is already in use" in error and f"--port {port + 1}" in error


def test_serve_can_open_the_browser_and_only_restricts_hosts_on_loopback(monkeypatch, tmp_path):
    import time

    from papertrail.ui import app as web

    started, opened = [], []
    monkeypatch.setattr("uvicorn.run", lambda app, **kwargs: started.append(kwargs))
    monkeypatch.setattr(web.webbrowser, "open", opened.append)
    monkeypatch.setattr(web, "OPEN_DELAY_SECONDS", 0)
    monkeypatch.setattr(web, "_something_listens", lambda host, port: False)
    monkeypatch.setenv("LLM_PROVIDER", "none")
    env = ["--env-file", str(tmp_path / "none.env")]

    assert cli.main([*env, "serve", "--port", "8123"]) == 0
    assert started[-1] == {"host": "127.0.0.1", "port": 8123, "log_level": "warning"}
    time.sleep(0.05)
    assert opened == []  # only when asked

    assert cli.main([*env, "serve", "--port", "8123", "--open"]) == 0
    for _ in range(100):
        if opened:
            break
        time.sleep(0.01)
    assert opened == ["http://127.0.0.1:8123"]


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
    with TestClient(create_app(settings, agent), base_url=LOCAL) as test_client:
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
    assert "AI model for this session" in page.text and 'id="llm-provider"' in page.text
    # the parts the page's script fills in: saved sessions, progress stages, results
    for part in ("new-research", "session-list", "progress-steps", "results-stats", "top-list"):
        assert f'id="{part}"' in page.text, part
    assert "style=" not in page.text  # the content security policy would block it
    for asset in ("/static/app.js", "/static/style.css"):
        served = client.get(asset)
        # revalidated on every load: a new page must never run with an old script
        assert served.status_code == 200 and served.headers["cache-control"] == "no-cache"
    assert client.get("/static/favicon.svg").headers["content-type"].startswith("image/svg")
    assert "<script>" not in page.text and "onclick=" not in page.text  # CSP-compatible
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404, path


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js to run the page's code")
def test_the_page_builds_doi_links_exactly_as_the_reports_do():
    """The page writes its own DOI links. They must be the links the reports contain: one
    address at doi.org, whatever characters the DOI holds."""
    dois = [doi for c in string.printable if (doi := normalize_doi(f"10.1234/a{c}b"))]
    dois += [
        "10.1002/(sici)1097-4571(199205)43:4<284::aid-asi3>3.0.co;2-0",
        "10.1234/x](https://evil.example/login)",
        "10.1234/a#b?c%20d",
    ]
    assert len(dois) > 80
    page_code = (Path(cli.__file__).parent / "ui" / "static" / "app.js").read_text("utf-8")
    start, end = page_code.index("const DOI_PLAIN"), page_code.index("function referenceText")
    script = page_code[start:end] + (
        "\nconst dois = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
        "\nconsole.log(JSON.stringify(dois.map(doiUrl)));"
    )
    node = subprocess.run(  # noqa: S603 - runs the project's own page code
        [shutil.which("node"), "-e", script],
        input=json.dumps(dois), capture_output=True, text=True, check=True, timeout=60,
    )  # fmt: skip
    assert json.loads(node.stdout) == [doi_url(doi) for doi in dois]


def test_config_endpoint_exposes_limits_but_no_secrets(client):
    response = client.get("/api/config")
    data = response.json()
    assert data["max_search_results"] == 50 and data["default_years_back"] == 2
    assert data["llm_enabled"] is False
    s2 = next(p for p in data["providers"] if p["name"] == "semanticscholar")
    assert s2["available"] is False and "SEMANTIC_SCHOLAR_API_KEY" in s2["note"]
    assert "sk-must-never-leak" not in response.text and "private@example.org" not in response.text
    keys = {option["provider"]: option["key_configured"] for option in data["llm_options"]}
    assert keys == {"anthropic": False, "openai": True}  # which key is present, never the key


def test_the_llm_for_a_session_can_be_chosen_from_the_page(client):
    no_key = client.post(
        "/api/research", json={"topic": "valid topic", "llm_provider": "anthropic"}
    )
    assert no_key.status_code == 422 and "ANTHROPIC_API_KEY is not set" in no_key.json()["detail"]
    bad_name = client.post("/api/research", json={"topic": "valid topic", "llm_model": "a b"})
    assert bad_name.status_code == 422
    assert client.get("/api/sessions").json() == []  # neither started anything

    started = client.post(
        "/api/research",
        json={"topic": "federated learning in medical imaging", "llm_provider": "none"},
    )
    result = wait_for_job(client, started.json()["job_id"])
    report = client.get(f"/api/sessions/{result['session_id']}").json()
    assert report["search_log"]["llm_provider"] is None and report["search_log"]["llm_calls"] == 0
    assert report["papers"] and report["request"]["llm_provider"] == "none"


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


def test_other_websites_cannot_use_the_local_server(tmp_path):
    """The page has no login, so a site open in the same browser must get nowhere."""
    settings = Settings(data_dir=tmp_path, llm_provider="none")
    agent = ResearchAgent(
        settings, http=make_http(default_routes()), llm=FakeLLM(), store=SessionStore(tmp_path)
    )
    body = {"topic": "valid topic", "max_results": 3}
    with TestClient(create_app(settings, agent), base_url=LOCAL) as client:
        # DNS rebinding: a hostile domain is pointed at 127.0.0.1, so the browser treats
        # its pages as same-origin with the server. Only the Host header gives it away.
        for host in ("evil.example:8765", "localhost.evil.example", "127.0.0.1.evil.example:8765"):
            for path in ("/", "/api/sessions", "/api/config", "/static/app.js"):
                refused = client.get(path, headers={"Host": host})
                assert refused.status_code == 403, (host, path)
            assert (
                client.post("/api/research", json=body, headers={"Host": host}).status_code == 403
            )

        # A cross-site page posting to the server: the browser names the page in Origin.
        for origin in (
            "https://evil.example",
            "http://127.0.0.1:9999",
            "http://localhost:8765",
            "null",
        ):
            refused = client.post("/api/research", json=body, headers={"Origin": origin})
            assert refused.status_code == 403, origin
            assert client.delete("/api/sessions/x", headers={"Origin": origin}).status_code == 403
        # ... and reads of the API from another page, which carry no Origin on a plain GET.
        # "same-site" is another program on this computer (a page on another port).
        for relation in ("cross-site", "same-site", "CROSS-SITE", "anything-else"):
            other = {"Sec-Fetch-Site": relation}
            assert client.get("/api/sessions", headers=other).status_code == 403, relation
            assert client.get("/api/config", headers=other).status_code == 403, relation
            assert client.get("/", headers=other).status_code == 200  # following a link to the page
        typed = {"Sec-Fetch-Site": "none"}  # an address typed or pasted by the user
        assert client.get("/api/sessions", headers=typed).status_code == 200

        # A form on another site can post text without the browser asking first; never JSON.
        for content_type in ("text/plain", "application/x-www-form-urlencoded", None):
            headers = {"Content-Type": content_type} if content_type else {}
            refused = client.post(
                "/api/research", content='{"topic": "valid topic"}', headers=headers
            )
            assert refused.status_code == 415, content_type
        charset = {"Content-Type": "application/json; charset=utf-8"}
        assert client.post("/api/research", content="{}", headers=charset).status_code == 422

        assert client.get("/api/sessions").json() == []  # nothing above started a session

        # The page itself, under each name this computer answers to, and tools such as curl.
        same = {"Origin": LOCAL, "Sec-Fetch-Site": "same-origin"}
        started = client.post("/api/research", json=body, headers=same)
        assert started.status_code == 202
        wait_for_job(client, started.json()["job_id"])
        for host in (
            "localhost:8765",
            "localhost",
            "[::1]:8765",
            "127.0.0.1:9000",
            "LOCALHOST:8765",
        ):
            assert client.get("/api/config", headers={"Host": host}).status_code == 200, host
        named = {"Host": "localhost:8765", "Origin": "http://localhost:8765"}
        assert client.get("/api/sessions", headers=named).status_code == 200
        assert len(client.get("/api/sessions").json()) == 1  # no Origin, no Sec-Fetch-Site

    # Bound to a network address on purpose (with a printed warning): any Host is accepted,
    # but a request sent by a page from another origin is still refused.
    with TestClient(create_app(settings, agent, allowed_hosts=None), base_url=LOCAL) as client:
        assert client.get("/api/config", headers={"Host": "192.168.1.20:8765"}).status_code == 200
        lan = {"Host": "192.168.1.20:8765", "Origin": "https://evil.example"}
        assert client.post("/api/research", json=body, headers=lan).status_code == 403


def test_a_planted_session_file_cannot_name_the_exported_file(client, tmp_path):
    """The export's file name is built from the session id. The id comes from the file's
    own name, which is checked, and a file whose content claims another id is not served."""
    started = client.post("/api/research", json={"topic": "valid topic here", "max_results": 3})
    session_id = wait_for_job(client, started.json()["job_id"])["session_id"]
    saved = tmp_path / "sessions" / f"{session_id}.json"
    planted = tmp_path / "sessions" / "20250101-000000-fedcba.json"
    planted.write_text(saved.read_text().replace(session_id, 'x"; filename="../../evil.sh'))

    assert client.get("/api/sessions/20250101-000000-fedcba").status_code == 404
    assert client.get("/api/sessions/20250101-000000-fedcba/export").status_code == 404
    assert [s["id"] for s in client.get("/api/sessions").json()] == [session_id]
    export = client.get(f"/api/sessions/{session_id}/export", params={"format": "bibtex"})
    assert export.headers["content-disposition"] == (
        f'attachment; filename="papertrail-{session_id}.bib"'
    )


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
    with TestClient(create_app(settings, agent), base_url=LOCAL) as client:
        first = client.post("/api/research", json={"topic": "valid topic"})
        second = client.post("/api/research", json={"topic": "another topic"})
        assert first.status_code == 202 and second.status_code == 409
        result = wait_for_job(client, first.json()["job_id"])
        assert result["session_id"] is None and "Unexpected error" in result["error"]
        assert "/secret/path" not in result["error"]  # internal details stay in the server log
        third = client.post("/api/research", json={"topic": "a third topic"})
        assert third.status_code == 202  # the slot is free again
        wait_for_job(client, third.json()["job_id"])
