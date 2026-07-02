"""Tests for Mattermost bare command aliases.

Mattermost users often type gateway commands as ordinary words (``help``) in a
chat box rather than slash commands (``/help``).  The gateway should support
that ergonomically without turning normal conversational text into commands.
"""

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from gateway.config import GatewayConfig, Platform, PlatformConfig
from gateway.platforms.base import MessageEvent, MessageType
from gateway.session import SessionEntry, SessionSource, build_session_key


def _make_source(platform: Platform = Platform.MATTERMOST) -> SessionSource:
    return SessionSource(
        platform=platform,
        user_id="u1",
        chat_id="c1",
        user_name="tester",
        chat_type="group",
    )


def _make_event(text: str, *, platform: Platform = Platform.MATTERMOST) -> MessageEvent:
    return MessageEvent(
        text=text,
        message_type=MessageType.TEXT,
        source=_make_source(platform),
        message_id="m1",
    )


def _make_runner():
    from gateway.run import GatewayRunner

    runner = object.__new__(GatewayRunner)
    runner.config = GatewayConfig(
        platforms={Platform.MATTERMOST: PlatformConfig(enabled=True, token="***")}
    )
    adapter = MagicMock()
    adapter.send = AsyncMock()
    runner.adapters = {Platform.MATTERMOST: adapter}
    runner._voice_mode = {}
    runner.hooks = SimpleNamespace(
        emit=AsyncMock(),
        emit_collect=AsyncMock(return_value=[]),
        loaded_hooks=False,
    )

    session_entry = SessionEntry(
        session_key=build_session_key(_make_source()),
        session_id="sess-1",
        created_at=datetime.now(),
        updated_at=datetime.now(),
        platform=Platform.MATTERMOST,
        chat_type="group",
    )
    runner.session_store = MagicMock()
    runner.session_store.get_or_create_session.return_value = session_entry
    runner.session_store.load_transcript.return_value = []
    runner.session_store.has_any_sessions.return_value = True
    runner.session_store.append_to_transcript = MagicMock()
    runner.session_store.rewrite_transcript = MagicMock()
    runner.session_store.update_session = MagicMock()
    runner._running_agents = {}
    runner._running_agents_ts = {}
    runner._pending_messages = {}
    runner._pending_approvals = {}
    runner._update_prompt_pending = {}
    runner._draining = False
    runner._session_db = None
    runner._reasoning_config = None
    runner._provider_routing = {}
    runner._fallback_model = None
    runner._show_reasoning = False

    def _allow_user(source):
        return True

    def _set_session_env(context):
        return []

    def _begin_session_run_generation(session_key):
        return 1

    runner._is_user_authorized = _allow_user
    runner._set_session_env = _set_session_env
    runner._should_send_voice_reply = lambda *args, **kwargs: False
    runner._begin_session_run_generation = _begin_session_run_generation
    runner._post_turn_goal_continuation = AsyncMock()
    from gateway.run import GatewayRunner as _GR
    runner._session_key_for_source = _GR._session_key_for_source.__get__(runner, _GR)
    runner._release_running_agent_state = _GR._release_running_agent_state.__get__(runner, _GR)
    return runner


@pytest.mark.asyncio
async def test_mattermost_bare_known_command_routes_to_slash_handler(monkeypatch):
    """Typing ``help`` in Mattermost should behave like ``/help``."""
    import gateway.run as gateway_run

    runner = _make_runner()
    runner._handle_help_command = AsyncMock(return_value="help handler reached")  # type: ignore[attr-defined]
    monkeypatch.setattr(
        gateway_run, "_resolve_runtime_agent_kwargs", lambda: {"api_key": "***"}
    )

    event = _make_event("help")
    result = await runner._handle_message(event)

    assert result == "help handler reached"
    assert event.text == "/help"
    runner._handle_help_command.assert_awaited_once()


@pytest.mark.asyncio
async def test_mattermost_bare_known_command_keeps_args(monkeypatch):
    """``verbose trace`` should route as ``/verbose trace``."""
    import gateway.run as gateway_run

    runner = _make_runner()
    runner._handle_verbose_command = AsyncMock(return_value="verbose handler reached")  # type: ignore[attr-defined]
    monkeypatch.setattr(
        gateway_run, "_resolve_runtime_agent_kwargs", lambda: {"api_key": "***"}
    )

    event = _make_event("verbose trace")
    result = await runner._handle_message(event)

    assert result == "verbose handler reached"
    assert event.text == "/verbose trace"
    assert event.get_command_args() == "trace"


@pytest.mark.asyncio
async def test_mattermost_bare_text_does_not_trigger_command(monkeypatch):
    """Conversational text with a command-looking first word stays chat text."""
    import gateway.run as gateway_run

    runner = _make_runner()
    runner._handle_help_command = AsyncMock(return_value="should not run")  # type: ignore[attr-defined]
    monkeypatch.setattr(
        gateway_run, "_resolve_runtime_agent_kwargs", lambda: {"api_key": "***"}
    )

    async def _capture_agent_path(event, source, _quick_key, run_generation):
        assert event.text == "help me understand this"
        return "agent response"

    runner._handle_message_with_agent = _capture_agent_path  # noqa: SLF001

    event = _make_event("help me understand this")
    result = await runner._handle_message(event)

    assert result == "agent response"
    assert event.text == "help me understand this"
    runner._handle_help_command.assert_not_awaited()


@pytest.mark.asyncio
async def test_bare_commands_are_mattermost_only(monkeypatch):
    """Other platforms keep their existing slash-only semantics."""
    import gateway.run as gateway_run

    runner = _make_runner()
    runner._handle_help_command = AsyncMock(return_value="should not run")  # type: ignore[attr-defined]
    monkeypatch.setattr(
        gateway_run, "_resolve_runtime_agent_kwargs", lambda: {"api_key": "***"}
    )

    async def _capture_agent_path(event, source, _quick_key, run_generation):
        assert event.text == "help"
        return "agent response"

    runner._handle_message_with_agent = _capture_agent_path  # noqa: SLF001

    event = _make_event("help", platform=Platform.TELEGRAM)
    result = await runner._handle_message(event)

    assert result == "agent response"
    assert event.text == "help"
    runner._handle_help_command.assert_not_awaited()
