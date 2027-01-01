import pytest

from python_setup_env.dotenv import format_env_value, parse_env_text, remove_assignments


class TestDotenv:
    """Test how env file text is read, written and trimmed."""

    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("PORT=8000", {"PORT": "8000"}),
            ("  export PORT = 8000  ", {"PORT": "8000"}),
            ("PORT=8000 # note", {"PORT": "8000"}),
            ("URL=http://localhost/#top", {"URL": "http://localhost/#top"}),
            ("TITLE='kept # \"text\"'", {"TITLE": 'kept # "text"'}),
            ('TITLE="first\\nsecond \\"quoted\\"" # note', {"TITLE": 'first\nsecond "quoted"'}),
            ("PORT=", {"PORT": ""}),
            ("# PORT=8000\n\nnot an assignment", {}),
            ("PORT=8000\nPORT=8100", {"PORT": "8100"}),
        ],
        ids=[
            "plain",
            "exported_and_spaced",
            "trailing_comment",
            "hash_inside_value",
            "single_quoted",
            "double_quoted",
            "blank",
            "no_assignment",
            "repeated",
        ],
    )
    def test_assignments_parsed(self, text: str, expected: dict[str, str]) -> None:
        """Test that each way of writing an assignment yields its value."""

        assert parse_env_text(text) == expected

    @pytest.mark.parametrize(
        "value",
        ["", "http://localhost:8000", "two words", "kept # hash", 'a "quote" and \\', "tab\tand\r\nlines"],
        ids=["blank", "unquoted", "space", "hash", "quote_and_backslash", "control_characters"],
    )
    def test_written_value_reads_back(self, value: str) -> None:
        """Test that a written value is read back unchanged."""

        assert parse_env_text(f"NAME={format_env_value(value)}") == {"NAME": value}

    def test_removal_keeps_other_lines(self) -> None:
        """Test that removing settings keeps every other character, line endings included."""

        text = "# PORT=1\r\nexport PORT = 8400\r\nPORT_NOTE=kept\r\n\n  NAME='a # b'\nPORT=2"

        assert remove_assignments(text, {"PORT"}) == "# PORT=1\r\nPORT_NOTE=kept\r\n\n  NAME='a # b'\n"
