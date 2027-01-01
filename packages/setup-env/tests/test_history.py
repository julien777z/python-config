from collections.abc import Callable
from pathlib import Path

from python_setup_env.history import read_past_example_values


class TestHistory:
    """Test which earlier example defaults git history yields."""

    def test_each_setting_keeps_own_defaults(
        self, project: Path, commit_example: Callable[[str], None]
    ) -> None:
        """Test that every replaced or removed default is listed under its own setting."""

        commit_example("FIRST=one\nSECOND=kept\nTHIRD='three # text'\n")
        commit_example("FIRST=two\nSECOND=kept\n")
        commit_example("FIRST=three\nSECOND=kept\n")

        assert read_past_example_values(project) == {
            "FIRST": {"one", "two"},
            "THIRD": {"three # text"},
        }

    def test_no_repository(self, tmp_path: Path) -> None:
        """Test that a copy without git history has no earlier defaults."""

        assert read_past_example_values(tmp_path) == {}
