from types import SimpleNamespace

from agent.conversation_loop import _emit_reasoning_progress_from_message


def test_visible_assistant_content_is_not_reported_as_reasoning_progress():
    events = []
    agent = SimpleNamespace(
        tool_progress_callback=lambda *args, **kwargs: events.append((args, kwargs)),
        _delegate_depth=0,
    )
    assistant_message = SimpleNamespace(
        content="这是最终回复，不应该出现在 Model thinking 里。",
        reasoning=None,
        reasoning_content=None,
    )

    _emit_reasoning_progress_from_message(agent, assistant_message)

    assert events == []


def test_structured_reasoning_is_reported_as_reasoning_progress():
    events = []
    agent = SimpleNamespace(
        tool_progress_callback=lambda *args, **kwargs: events.append((args, kwargs)),
        _delegate_depth=0,
    )
    assistant_message = SimpleNamespace(
        content="Final answer.",
        reasoning="Need live state before patching.",
        reasoning_content=None,
    )

    _emit_reasoning_progress_from_message(agent, assistant_message)

    assert events == [(("reasoning.available", "_thinking", "Need live state before patching.", None), {})]
