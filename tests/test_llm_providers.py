"""LLM provider adapters, tested against stubbed SDK clients (no network, no real model).

These tests check that PaperTrail calls the SDKs the way it intends and maps
their failure modes correctly. They are not live integration tests.
"""

from __future__ import annotations

from types import SimpleNamespace

import anthropic
import openai
import pytest
from pydantic import BaseModel, ValidationError

from papertrail.core.cache import Cache
from papertrail.core.config import Settings
from papertrail.core.errors import LLMError
from papertrail.providers.llm import build_llm
from papertrail.providers.llm.anthropic_provider import FALLBACK_BETA, AnthropicProvider
from papertrail.providers.llm.base import LLMProvider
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
        (openai.NotFoundError("no model", response=sdk_response(404), body=None), "api"),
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


@pytest.mark.parametrize(
    ("error", "kind"),
    [
        (anthropic.AuthenticationError("bad key", response=sdk_response(401), body=None), "auth"),
        (anthropic.RateLimitError("slow", response=sdk_response(429), body=None), "rate_limited"),
        (anthropic.NotFoundError("model", response=sdk_response(404), body=None), "api"),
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


async def test_identical_calls_are_served_from_cache():
    llm = ScriptedLLM([{"value": 1}, {"value": 2}, {"value": 3}], cache=Cache.in_memory())
    first = await llm.complete(system="s", user="u", schema=Answer)
    again = await llm.complete(system="s", user="u", schema=Answer)
    other = await llm.complete(system="s", user="different", schema=Answer)
    fresh = await llm.complete(system="s", user="u", schema=Answer, use_cache=False)
    assert (first.value, again.value, other.value, fresh.value) == (1, 1, 2, 3)
    assert llm.calls_made == 3


def test_factory_builds_the_selected_provider_only():
    assert build_llm(Settings(llm_provider="none", openai_api_key="sk-x")) is None
    openai_llm = build_llm(
        Settings(llm_provider="openai", openai_api_key="sk-x", openai_model="m1")
    )
    assert isinstance(openai_llm, OpenAIProvider) and openai_llm.model == "m1"
    claude = build_llm(Settings(llm_provider="anthropic", anthropic_api_key="sk-ant-x"))
    assert isinstance(claude, AnthropicProvider) and claude.model == "claude-opus-5-5"
