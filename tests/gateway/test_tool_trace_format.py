"""Mattermost-friendly gateway tool trace formatting."""

from gateway.tool_trace import GatewayToolTraceFormatter, format_tool_trace_duration


def test_mattermost_trace_defaults_to_compact_summary_without_code_blocks():
    trace = GatewayToolTraceFormatter(platform="mattermost", max_arg_chars=0)
    trace.set_trace_url("https://langfuse.example/traces/trace-1")

    trace.tool_started(
        call_id="call-1",
        tool_name="terminal",
        args={"command": "kubectl get pods -n devbox", "timeout": 60},
    )
    started = trace.render()

    assert "🛠️ **Tool trace**" in started
    assert "🔎 Trace: https://langfuse.example/traces/trace-1" in started
    assert "1. 🖥️ `terminal`" in started
    assert "▶️ running" in started
    assert "kubectl get pods -n devbox" in started
    assert "```" not in started
    assert '"timeout": 60' not in started

    trace.tool_completed(call_id="call-1", duration=1.234, is_error=False, result="pod/a Running")
    completed = trace.render()

    assert "✅ 1.23s" in completed
    assert "pod/a Running" in completed
    assert "```" not in completed


def test_full_trace_mode_keeps_existing_code_block_detail():
    trace = GatewayToolTraceFormatter(platform="mattermost", detail_mode="full", max_arg_chars=0)

    trace.tool_started(
        call_id="call-1",
        tool_name="terminal",
        args={"command": "kubectl get pods -n devbox", "timeout": 60},
    )
    started = trace.render()

    assert "```bash\nkubectl get pods -n devbox\n```" in started
    assert "```json" in started
    assert '"timeout": 60' in started


def test_formats_reasoning_and_model_output_as_mattermost_blocks():
    trace = GatewayToolTraceFormatter(platform="mattermost")
    trace.add_reasoning("Need live deployment state before patching.")
    trace.add_assistant_output("I’ll check the deployment and runtime config first.")

    rendered = trace.render()

    assert "💭 **Model thinking**" in rendered
    assert "Need live deployment state before patching." in rendered
    assert "📝 **Model output**" in rendered
    assert "I’ll check the deployment and runtime config first." in rendered


def test_trace_formatter_can_suppress_reasoning_section():
    trace = GatewayToolTraceFormatter(platform="mattermost", include_reasoning=False)
    trace.add_reasoning("Need live deployment state before patching.")
    trace.add_assistant_output("I’ll check the deployment and runtime config first.")

    rendered = trace.render()

    assert "💭 **Model thinking**" not in rendered
    assert "Need live deployment state before patching." not in rendered
    assert "📝 **Model output**" in rendered


def test_minimal_trace_mode_shows_trace_and_status_only():
    trace = GatewayToolTraceFormatter(platform="mattermost", detail_mode="minimal")
    trace.set_trace_url("https://langfuse.example/traces/trace-1")
    trace.add_reasoning("Need live deployment state before patching.")
    trace.add_assistant_output("I’ll check the deployment and runtime config first.")
    trace.tool_started(
        call_id="call-1",
        tool_name="skill_view",
        args={"name": "course-materials-workflows"},
    )
    trace.tool_completed(
        call_id="call-1",
        duration=0.025,
        is_error=False,
        result={
            "success": True,
            "name": "course-materials-workflows",
            "content": "long skill body that should not leak into chat progress",
        },
    )

    rendered = trace.render()

    assert "🛠️ **Tool trace**" in rendered
    assert "🔎 Trace: https://langfuse.example/traces/trace-1" in rendered
    assert "1. ⚙️ `skill_view` — ✅ 25ms" in rendered
    assert "course-materials-workflows" not in rendered
    assert "long skill body" not in rendered
    assert "💭 **Model thinking**" not in rendered
    assert "📝 **Model output**" not in rendered


def test_trace_formatter_pretty_prints_json_string_results_in_full_mode():
    trace = GatewayToolTraceFormatter(platform="mattermost", detail_mode="full", max_arg_chars=0)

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


def test_trace_formatter_summarizes_json_string_results_by_default():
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

    assert "Result:" not in rendered
    assert "Mon Jun 01 12:00:00 UTC 2026" in rendered
    assert "```" not in rendered


def test_duration_format_uses_ms_for_fast_tools_and_minutes_for_long_tools():
    assert format_tool_trace_duration(0.042) == "42ms"
    assert format_tool_trace_duration(9.876) == "9.88s"
    assert format_tool_trace_duration(125.0) == "2m05s"
