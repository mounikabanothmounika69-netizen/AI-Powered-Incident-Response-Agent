"""Unit tests for log_parser.parse_logs."""

from member3_ai_agent.log_parser import parse_logs


def test_empty_and_whitespace_logs() -> None:
    empty_result = parse_logs("")
    assert empty_result["is_empty"] is True
    assert empty_result["input_valid"] is True
    assert empty_result["line_count"] == 0
    assert empty_result["keywords"] == []

    ws_result = parse_logs("   \n\t  \r\n  ")
    assert ws_result["is_empty"] is True
    assert ws_result["input_valid"] is True


def test_invalid_inputs_handled_safely() -> None:
    for bad_input in (None, 12345, ["error line"], {"msg": "boom"}):
        result = parse_logs(bad_input)  # type: ignore[arg-type]
        assert result["input_valid"] is False
        assert result["is_empty"] is True
        assert len(result["parse_notes"]) > 0


def test_single_line_timestamp_and_keywords() -> None:
    log = "   2026-12-18T22:07:16Z   ERROR   Database   connection   timeout   FAILED  "
    result = parse_logs(log)

    assert result["is_empty"] is False
    assert result["is_multiline"] is False
    assert "2026-12-18T22:07:16Z" in result["timestamps"]
    assert "ERROR" in result["keywords"]
    assert "TIMEOUT" in result["keywords"]
    assert "FAILED" in result["keywords"]
    assert "   " not in result["cleaned_logs"]


def test_multiline_stack_trace_preserved() -> None:
    logs = """
    2026-12-18 14:22:01 CRITICAL Payment worker crashed
    
    Traceback (most recent call last):
      File "app/worker.py", line 88, in process_job
        charge_card(order_id)
    RuntimeError: Unhandled EXCEPTION while charging card
    WARNING retrying job failed
    """
    result = parse_logs(logs)

    assert result["is_empty"] is False
    assert result["is_multiline"] is True
    assert result["has_stack_trace"] is True
    assert "2026-12-18 14:22:01" in result["timestamps"]
    assert "CRITICAL" in result["keywords"]
    assert "TRACEBACK" in result["keywords"]
    assert "EXCEPTION" in result["keywords"]
    assert "WARNING" in result["keywords"]
    assert "FAILED" in result["keywords"]
    assert any("worker.py" in line for line in result["lines"])
    assert len(result["error_lines"]) >= 3


def test_syslog_timestamp_extraction() -> None:
    log = "Dec 18 22:07:16 api-server[412]: ERROR Network connection refused"
    result = parse_logs(log)
    assert "Dec 18 22:07:16" in result["timestamps"]
    assert "ERROR" in result["keywords"]
    assert "REFUSED" in result["keywords"]
