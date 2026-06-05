from visual_agent.tool_call_parser import parse_tool_call


def test_parse_valid_tool_call_with_extra_text() -> None:
    raw = (
        "Next:\n<think>\nI should click the visible button.\n</think>\n"
        '<tool_call>\n{"name":"computer_use","arguments":{"action":"left_click","coordinate":[523,411]}}\n</tool_call>'
    )

    parsed = parse_tool_call(raw)

    assert parsed.valid_json
    assert parsed.valid_action
    assert parsed.thought == "I should click the visible button."
    assert parsed.action_name == "left_click"
    assert parsed.simplified_action() == {"action": "left_click", "coordinate": [523, 411]}


def test_reject_out_of_range_coordinate() -> None:
    raw = '<tool_call>{"name":"computer_use","arguments":{"action":"left_click","coordinate":[1200,411]}}</tool_call>'

    parsed = parse_tool_call(raw)

    assert parsed.valid_json
    assert not parsed.valid_action
    assert "coordinate" in parsed.errors[0]


def test_parse_json_without_tool_call_tag() -> None:
    raw = '```json\n{"name":"computer_use","arguments":{"action":"terminate","status":"success"}}\n```'

    parsed = parse_tool_call(raw)

    assert parsed.valid_json
    assert parsed.valid_action
    assert parsed.action_name == "terminate"


def test_parse_open_url() -> None:
    raw = '<tool_call>{"name":"computer_use","arguments":{"action":"open_url","url":"http://localhost:3000"}}</tool_call>'

    parsed = parse_tool_call(raw)

    assert parsed.valid_json
    assert parsed.valid_action
    assert parsed.simplified_action() == {"action": "open_url", "url": "http://localhost:3000"}
