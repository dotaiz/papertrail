"""LLM provider adapters, tested against stubbed SDK clients (no network, no real model).

These tests check that PaperTrail calls the SDKs the way it intends and maps
their failure modes correctly. They are not live integration tests.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import anthropic
import openai
import pytest
from pydantic import BaseModel, ValidationError

from papertrail.core.cache import Cache
from papertrail.core.config import Settings
from papertrail.core.errors import LLMError
from papertrail.core.text import UNTRUSTED_DATA_RULES, new_boundary, wrap_untrusted
from papertrail.providers.llm import build_llm
from papertrail.providers.llm.anthropic_provider import FALLBACK_BETA, AnthropicProvider
from papertrail.providers.llm.base import LLMProvider, api_detail
from papertrail.providers.llm.openai_provider import OpenAIProvider

try:  # current SDK releases are built on httpx2; older ones on httpx
    import httpx2 as sdk_httpx
except ImportError:  # pragma: no cover
    import httpx as sdk_httpx

pytestmark = pytest.mark.anyio


class Answer(BaseModel):
    value: int


def sdk_response(status: int) -> sdk_httpx.Response:
    return sdk_httpx.Response(
        status, request=sdk_httpx.Request("POST", "https://api.example.test/v1")
    )


class Recorder:
    """Async callable that records keyword arguments and replays scripted results."""

    def __init__(self, *results):
        self.results = list(results)
        self.calls: list[dict] = []

    async def __call__(self, **kwargs):
        self.calls.append(kwargs)
        result = self.results.pop(0) if len(self.results) > 1 else self.results[0]
        if isinstance(result, BaseException):
            raise result
        return result


# --- OpenAI ------------------------------------------------------------------------------


def openai_provider(*results) -> tuple[OpenAIProvider, Recorder]:
    parse = Recorder(*results)
    client = SimpleNamespace(responses=SimpleNamespace(parse=parse))
    return OpenAIProvider("sk-test", "test-model", client=client), parse


def openai_ok(parsed=None, status="completed", reason=None, output=()):
    return SimpleNamespace(
        status=status,
        output_parsed=parsed,
        incomplete_details=SimpleNamespace(reason=reason) if reason else None,
        output=list(output),
    )


async def test_openai_structured_call():
    provider, parse = openai_provider(openai_ok(Answer(value=7)))
    result = await provider.complete(system="sys", user="usr", schema=Answer, max_output_tokens=123)
    assert result == Answer(value=7)
    call = parse.calls[0]
    assert (
        call["model"] == "test-model" and call["instructions"] == "sys" and call["input"] == "usr"
    )
    assert call["text_format"] is Answer and call["max_output_tokens"] == 123
    assert call["store"] is False
    assert "temperature" not in call


@pytest.mark.parametrize(
    ("error", "kind"),
    [
        (openai.AuthenticationError("bad key", response=sdk_response(401), body=None), "auth"),
        (openai.PermissionDeniedError("no", response=sdk_response(403), body=None), "auth"),
        (openai.NotFoundError("no model", response=sdk_response(404), body=None), "model"),
        (openai.RateLimitError("slow down", response=sdk_response(429), body=None), "rate_limited"),
        (openai.InternalServerError("boom", response=sdk_response(500), body=None), "api"),
        (
            openai.APITimeoutError(request=sdk_httpx.Request("POST", "https://api.example.test")),
            "timeout",
        ),
        (
            openai.APIConnectionError(
                request=sdk_httpx.Request("POST", "https://api.example.test")
            ),
            "network",
        ),
    ],
)
async def test_openai_errors_are_mapped(error, kind):
    provider, _ = openai_provider(error)
    with pytest.raises(LLMError) as caught:
        await provider.complete(system="s", user="u", schema=Answer)
    assert caught.value.kind == kind
    assert "sk-test" not in str(caught.value)


async def test_openai_truncation_refusal_and_empty_output():
    provider, _ = openai_provider(openai_ok(status="incomplete", reason="max_output_tokens"))
    with pytest.raises(LLMError) as caught:
        await provider.complete(system="s", user="u", schema=Answer)
    assert caught.value.kind == "truncated"

    refusal = SimpleNamespace(content=[SimpleNamespace(type="refusal")])
    provider, _ = openai_provider(openai_ok(output=[refusal]))
    with pytest.raises(LLMError) as caught:
        await provider.complete(system="s", user="u", schema=Answer)
    assert caught.value.kind == "refusal"

    provider, parse = openai_provider(openai_ok())
    with pytest.raises(LLMError) as caught:
        await provider.complete(system="s", user="u", schema=Answer)
    assert caught.value.kind == "invalid_output"
    assert len(parse.calls) == 2  # invalid output is retried exactly once


# --- Anthropic ---------------------------------------------------------------------------


def anthropic_provider(*, beta=(), plain=(), refusal_fallback=True):
    beta_parse, plain_parse = (
        Recorder(*beta) if beta else Recorder(None),
        Recorder(*plain) if plain else Recorder(None),
    )
    client = SimpleNamespace(
        beta=SimpleNamespace(messages=SimpleNamespace(parse=beta_parse)),
        messages=SimpleNamespace(parse=plain_parse),
    )
    provider = AnthropicProvider(
        "sk-ant-test", "claude-test", client=client, refusal_fallback=refusal_fallback
    )
    return provider, beta_parse, plain_parse


def anthropic_ok(parsed=None, stop_reason="end_turn", category=None):
    return SimpleNamespace(
        parsed_output=parsed,
        stop_reason=stop_reason,
        stop_details=SimpleNamespace(category=category) if category else None,
    )


async def test_anthropic_structured_call_opts_in_to_refusal_fallback():
    provider, beta, plain = anthropic_provider(beta=[anthropic_ok(Answer(value=3))])
    result = await provider.complete(system="sys", user="usr", schema=Answer, max_output_tokens=456)
    assert result == Answer(value=3)
    call = beta.calls[0]
    assert call["model"] == "claude-test" and call["max_tokens"] == 456 and call["system"] == "sys"
    assert call["messages"] == [{"role": "user", "content": "usr"}]
    assert call["output_format"] is Answer
    assert call["betas"] == [FALLBACK_BETA] and call["fallbacks"] == "default"
    # Parameters that current Claude models reject are never sent.
    assert not {"temperature", "top_p", "thinking", "tool_choice"} & set(call)
    assert plain.calls == []


async def test_anthropic_fallback_option_is_dropped_when_unsupported():
    rejected = anthropic.BadRequestError(
        "fallbacks: not supported for this model", response=sdk_response(400), body=None
    )
    provider, beta, plain = anthropic_provider(
        beta=[rejected], plain=[anthropic_ok(Answer(value=1))]
    )
    assert (await provider.complete(system="s", user="u1", schema=Answer)).value == 1
    assert (await provider.complete(system="s", user="u2", schema=Answer)).value == 1
    assert len(beta.calls) == 1 and len(plain.calls) == 2  # asked once, then remembered
    assert "betas" not in plain.calls[0] and "fallbacks" not in plain.calls[0]


async def test_anthropic_fallback_can_be_disabled_and_other_400s_surface():
    provider, beta, plain = anthropic_provider(
        plain=[anthropic_ok(Answer(value=2))], refusal_fallback=False
    )
    await provider.complete(system="s", user="u", schema=Answer)
    assert beta.calls == [] and len(plain.calls) == 1

    bad = anthropic.BadRequestError("max_tokens too large", response=sdk_response(400), body=None)
    provider, _, plain = anthropic_provider(beta=[bad])
    with pytest.raises(LLMError) as caught:
        await provider.complete(system="s", user="u", schema=Answer)
    assert caught.value.kind == "api" and plain.calls == []


async def test_anthropic_stop_reasons_are_checked_before_reading_output():
    provider, _, _ = anthropic_provider(
        beta=[anthropic_ok(Answer(value=1), stop_reason="refusal", category="cyber")]
    )
    with pytest.raises(LLMError) as caught:
        await provider.complete(system="s", user="u", schema=Answer)
    assert caught.value.kind == "refusal" and "cyber" in caught.value.message

    provider, _, _ = anthropic_provider(beta=[anthropic_ok(None, stop_reason="max_tokens")])
    with pytest.raises(LLMError) as caught:
        await provider.complete(system="s", user="u", schema=Answer)
    assert caught.value.kind == "truncated"

    # Newer models can stop without matching the schema: malformed output, retried once.
    unmatched = anthropic_ok(Answer(value=9), stop_reason="schema_enforcement_failed")
    provider, beta, _ = anthropic_provider(beta=[unmatched, anthropic_ok(Answer(value=3))])
    assert (await provider.complete(system="s", user="u", schema=Answer)).value == 3
    assert len(beta.calls) == 2


async def test_the_providers_own_explanation_goes_to_the_log_not_the_message(caplog):
    """A bare "HTTP 400" cannot be acted on; the reason is logged, the report stays generic."""
    # Providers sometimes repeat part of the request in an error, the key included.
    reason = (
        "Key sk-ant-test-0a1b2c3d was accepted, but this model needs 30-day data retention,\n"
        "  which this organization has turned off."
    )
    refused = anthropic.BadRequestError(
        "bad request", response=sdk_response(400), body={"error": {"message": reason}}
    )
    provider, _, _ = anthropic_provider(beta=[refused])
    with caplog.at_level("WARNING"), pytest.raises(LLMError) as caught:
        await provider.complete(system="s", user="u", schema=Answer)
    assert caught.value.message == "Anthropic API error (HTTP 400)."
    assert "needs 30-day data retention, which this organization" in caplog.text
    assert "sk-ant-test" not in caplog.text

    caplog.clear()
    refused = openai.BadRequestError(
        "bad request",
        response=sdk_response(400),
        body={
            "message": "Incorrect API key provided: sk-test-9z8y7x. " + "Unsupported value. " * 40
        },
    )
    provider, _ = openai_provider(refused)
    with caplog.at_level("WARNING"), pytest.raises(LLMError) as caught:
        await provider.complete(system="s", user="u", schema=Answer)
    assert caught.value.message == "OpenAI API error (HTTP 400)."
    assert "Unsupported value" in caplog.text and len(caplog.records[0].getMessage()) < 400
    assert "sk-test" not in caplog.text

    caplog.clear()
    provider, _ = openai_provider(
        openai.InternalServerError("x", response=sdk_response(500), body=None)
    )
    with caplog.at_level("WARNING"), pytest.raises(LLMError):
        await provider.complete(system="s", user="u", schema=Answer)
    assert "the provider gave no further detail" in caplog.text


@pytest.mark.parametrize(
    ("error", "kind"),
    [
        (anthropic.AuthenticationError("bad key", response=sdk_response(401), body=None), "auth"),
        (anthropic.RateLimitError("slow", response=sdk_response(429), body=None), "rate_limited"),
        (anthropic.NotFoundError("model", response=sdk_response(404), body=None), "model"),
        (anthropic.InternalServerError("boom", response=sdk_response(500), body=None), "api"),
        (
            anthropic.APITimeoutError(
                request=sdk_httpx.Request("POST", "https://api.example.test")
            ),
            "timeout",
        ),
        (
            anthropic.APIConnectionError(
                request=sdk_httpx.Request("POST", "https://api.example.test")
            ),
            "network",
        ),
    ],
)
async def test_anthropic_errors_are_mapped(error, kind):
    provider, _, _ = anthropic_provider(beta=[error])
    with pytest.raises(LLMError) as caught:
        await provider.complete(system="s", user="u", schema=Answer)
    assert caught.value.kind == kind
    assert "sk-ant-test" not in str(caught.value)


# --- shared behaviour --------------------------------------------------------------------


class ScriptedLLM(LLMProvider):
    name = "scripted"

    def __init__(self, results, **kwargs):
        super().__init__("m", **kwargs)
        self.results = list(results)

    async def _complete(self, system, user, schema, max_output_tokens):
        result = self.results.pop(0)
        if isinstance(result, BaseException):
            raise result
        return schema.model_validate(result)


async def test_schema_violations_are_rejected_then_retried_once():
    def invalid():
        try:
            Answer.model_validate({"value": "not a number"})
        except ValidationError as exc:
            return LLMError("invalid_output", str(exc)[:50])

    llm = ScriptedLLM([invalid(), {"value": 5}])
    assert (await llm.complete(system="s", user="u", schema=Answer)).value == 5
    assert llm.calls_made == 2

    llm = ScriptedLLM([invalid(), invalid(), {"value": 5}])
    with pytest.raises(LLMError):
        await llm.complete(system="s", user="u", schema=Answer)
    assert llm.calls_made == 2

    llm = ScriptedLLM([LLMError("rate_limited", "429"), {"value": 5}])
    with pytest.raises(LLMError):
        await llm.complete(system="s", user="u", schema=Answer)
    assert llm.calls_made == 1  # the SDK already retried; PaperTrail does not pile on


def test_anything_shaped_like_a_key_is_masked_before_it_is_logged():
    echoed = (
        "Incorrect API key provided: sk-proj-AbC123_def-456ghi789. You can find your "
        "key in the account settings."
    )
    shown = api_detail(echoed)
    assert "sk-proj" not in shown and "456ghi789" not in shown
    assert shown.startswith("Incorrect API key provided: [hidden]") and "account settings" in shown
    assert api_detail("Authorization: Bearer abc.def-ghi was refused") == (
        "Authorization: [hidden] was refused"
    )
    token = "a1B2c3D4" * 6  # 48 characters with no break: a token, whatever it is called
    assert api_detail(f"credential {token} has expired") == "credential [hidden] has expired"
    assert api_detail("Unsupported value: 'x'.") == "Unsupported value: 'x'."  # ordinary text stays
    assert api_detail("model claude-opus-5-5 not found") == "model claude-opus-5-5 not found"


async def test_an_answer_the_sdk_cannot_read_is_malformed_output_not_a_crash(caplog):
    """A gateway's error page sent with status 200 makes an SDK raise whatever it raises."""
    unreadable = TypeError("'NoneType' object is not iterable")
    llm = ScriptedLLM([unreadable, {"value": 5}])
    with caplog.at_level("WARNING"):
        assert (await llm.complete(system="s", user="u", schema=Answer)).value == 5
    assert llm.calls_made == 2 and "could not be read (TypeError)" in caplog.text

    llm = ScriptedLLM([unreadable, KeyError("content")])
    with pytest.raises(LLMError) as caught:
        await llm.complete(system="s", user="u", schema=Answer)
    assert caught.value.kind == "invalid_output" and llm.calls_made == 2
    assert caught.value.message == "The LLM provider's answer could not be read."
    assert isinstance(caught.value.__cause__, KeyError)

    # Stopping the session is not an unreadable answer.
    llm = ScriptedLLM([asyncio.CancelledError()])
    with pytest.raises(asyncio.CancelledError):
        await llm.complete(system="s", user="u", schema=Answer)
    assert llm.calls_made == 1


async def test_the_cache_does_not_depend_on_the_random_delimiter_name():
    """Each prompt wraps external text in a delimiter with a new random name. If that name
    were part of the cache key, no request would ever be found in the cache again."""
    llm = ScriptedLLM([{"value": 1}, {"value": 2}, {"value": 3}], cache=Cache.in_memory())

    def ask(text: str, **kwargs):
        boundary = new_boundary()
        return llm.complete(
            system=UNTRUSTED_DATA_RULES.format(boundary=boundary),
            user=f"Summarise:\n{wrap_untrusted(text, boundary)}",
            schema=Answer,
            **kwargs,
        )

    first = await ask("the same abstract")
    again = await ask("the same abstract")
    other = await ask("another abstract")
    assert (first.value, again.value, other.value) == (1, 1, 2)
    assert (llm.calls_made, llm.cache_hits) == (2, 1)
    assert (await ask("the same abstract", use_cache=False)).value == 3  # asked for afresh
    assert (await ask("the same abstract")).value == 3 and llm.cache_hits == 2


async def test_identical_calls_are_served_from_cache():
    llm = ScriptedLLM([{"value": 1}, {"value": 2}, {"value": 3}], cache=Cache.in_memory())
    first = await llm.complete(system="s", user="u", schema=Answer)
    again = await llm.complete(system="s", user="u", schema=Answer)
    other = await llm.complete(system="s", user="different", schema=Answer)
    fresh = await llm.complete(system="s", user="u", schema=Answer, use_cache=False)
    assert (first.value, again.value, other.value, fresh.value) == (1, 1, 2, 3)
    assert llm.calls_made == 3


async def test_token_use_is_counted_from_what_each_provider_reports():
    usage = SimpleNamespace(input_tokens=1200, output_tokens=340, total_tokens=1540)
    ok = openai_ok(Answer(value=1))
    ok.usage = usage
    cut_off = openai_ok(status="incomplete", reason="max_output_tokens")
    cut_off.usage = SimpleNamespace(input_tokens=50, output_tokens=8000)
    provider, _ = openai_provider(ok, cut_off, openai_ok(Answer(value=2)))
    await provider.complete(system="s", user="one", schema=Answer)
    with pytest.raises(LLMError):
        await provider.complete(system="s", user="two", schema=Answer)
    await provider.complete(system="s", user="three", schema=Answer)  # this response has no usage
    # A response that was cut off is still billed, so it is still counted.
    assert (provider.calls_made, provider.input_tokens, provider.output_tokens) == (3, 1250, 8340)

    # Anthropic reports cached prompt tokens separately; they are part of the input.
    message = anthropic_ok(Answer(value=3))
    message.usage = SimpleNamespace(
        input_tokens=900, cache_creation_input_tokens=100, cache_read_input_tokens=None,
        output_tokens=250,
    )  # fmt: skip
    odd = anthropic_ok(Answer(value=4))
    odd.usage = SimpleNamespace(input_tokens="many", output_tokens=True)  # ignored, not a crash
    claude, _, _ = anthropic_provider(beta=(message, odd))
    await claude.complete(system="s", user="one", schema=Answer)
    await claude.complete(system="s", user="two", schema=Answer)
    assert (claude.calls_made, claude.input_tokens, claude.output_tokens) == (2, 1000, 250)


def test_factory_builds_the_selected_provider_only():
    assert build_llm(Settings(llm_provider="none", openai_api_key="sk-x")) is None
    openai_llm = build_llm(
        Settings(llm_provider="openai", openai_api_key="sk-x", openai_model="m1")
    )
    assert isinstance(openai_llm, OpenAIProvider) and openai_llm.model == "m1"
    claude = build_llm(Settings(llm_provider="anthropic", anthropic_api_key="sk-ant-x"))
    assert isinstance(claude, AnthropicProvider) and claude.model == "claude-opus-5-5"
