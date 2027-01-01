from io import StringIO

import pytest
from dotenv import dotenv_values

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
            ("TITLE='kept' # it's a note", {"TITLE": "kept"}),
            ("FOLDER='C:\\'", {"FOLDER": "C:\\"}),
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
            "single_quoted_before_comment",
            "single_quoted_trailing_backslash",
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
        [
            "",
            "http://localhost:8000",
            "two words",
            "kept # hash",
            'say "hi"',
            "it's",
            "back\\slash",
            "two\\\\slashes",
            "ending\\",
            "pa$$word",
            "pa$word",
            '{"a":"b$c"}',
            "two\nlines",
            "tab\tand\r\nline",
            "it's pa$$word",
            'it\'s "$word"',
            "ending$\\",
        ],
        ids=[
            "blank",
            "unquoted",
            "space",
            "hash",
            "double_quote",
            "single_quote",
            "backslash",
            "two_backslashes",
            "trailing_backslash",
            "two_dollars",
            "dollar_name",
            "json_with_dollar",
            "two_lines",
            "control_characters",
            "single_quote_and_dollar",
            "both_quotes_and_dollar",
            "dollar_and_trailing_backslash",
        ],
    )
    def test_written_value_reads_back(self, value: str) -> None:
        """Test that a written value is read back unchanged here and by python-dotenv."""

        line = f"NAME={format_env_value(value)}"

        assert parse_env_text(line) == {"NAME": value}
        assert dotenv_values(stream=StringIO(line)) == {"NAME": value}

    @pytest.mark.parametrize(
        ("value", "written"),
        [("pa$$word", "'pa$$word'"), ("it's pa$$word", "'it\\'s pa$$word'"), ('say "hi"', "'say \"hi\"'")],
        ids=["dollar", "single_quote_and_dollar", "double_quote"],
    )
    def test_single_quotes_keep_text_literal(self, value: str, written: str) -> None:
        """Test that text other readers would expand or leave escaped is written in single quotes."""

        assert format_env_value(value) == written

    def test_removal_keeps_other_lines(self) -> None:
        """Test that removing settings keeps every other character, line endings included."""

        text = "# PORT=1\r\nexport PORT = 8400\r\nPORT_NOTE=kept\r\n\n  NAME='a # b'\nPORT=2"

        assert remove_assignments(text, {"PORT"}) == "# PORT=1\r\nPORT_NOTE=kept\r\n\n  NAME='a # b'\n"
