"""Mattermost-friendly gateway tool trace formatting."""

from gateway.tool_trace import GatewayToolTraceFormatter, format_tool_trace_duration


def test_formats_terminal_tool_with_code_block_and_duration():
    trace = GatewayToolTraceFormatter(platform="mattermost", max_arg_chars=0)

    trace.tool_started(
        call_id="call-1",
        tool_name="terminal",
        args={"command": "kubectl get pods -n devbox", "timeout": 60},
    )
    started = trace.render()

    assert "🛠️ **Tool trace**" in started
    assert "1. 🖥️ `terminal`" in started
    assert "▶️ running" in started
    assert "```bash\nkubectl get pods -n devbox\n```" in started
    assert "```json" in started
    assert '"timeout": 60' in started

    trace.tool_completed(call_id="call-1", duration=1.234, is_error=False, result="pod/a Running")
    completed = trace.render()

    assert "✅ 1.23s" in completed
    assert "pod/a Running" in completed


def test_formats_reasoning_and_model_output_as_mattermost_blocks():
    trace = GatewayToolTraceFormatter(platform="mattermost", max_arg_chars=0)

    trace.add_reasoning("Need to inspect live deployment before editing.")
    trace.add_assistant_output("I’ll check the deployment and runtime config first.")

    rendered = trace.render()

    assert "💭 **Model thinking**" in rendered
    assert "Need to inspect live deployment before editing." in rendered
    assert "📝 **Model output**" in rendered
    assert "I’ll check the deployment and runtime config first." in rendered


def test_trace_formatter_pretty_prints_json_string_results():
    trace = GatewayToolTraceFormatter(platform="mattermost", max_arg_chars=0)

    trace.tool_started(
        call_id="call-1",
        tool_name="terminal",
        args={"command": "date"},
    )
    trace.tool_completed(
        call_id="call-1",
        duration=0.12,
        is_error=False,
        result='{"output":"Mon Jun 01 12:00:00 UTC 2026\\n","exit_code":0}',
    )

    rendered = trace.render()

    assert "Result:" in rendered
    assert '```json\n{\n  "output": "Mon Jun 01 12:00:00 UTC 2026\\n",\n  "exit_code": 0\n}\n```' in rendered
    assert '```text\n{"output"' not in rendered


def test_duration_format_uses_ms_for_fast_tools_and_minutes_for_long_tools():
    assert format_tool_trace_duration(0.042) == "42ms"
    assert format_tool_trace_duration(9.876) == "9.88s"
    assert format_tool_trace_duration(125.0) == "2m05s"
