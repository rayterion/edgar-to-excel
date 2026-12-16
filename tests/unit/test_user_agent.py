"""Where the User-Agent comes from: the --user-agent flag, or else .env."""
import pytest

import coletar
import main

FROM_ENV = "Env Person env@company.com"
FROM_FLAG = "Flag Person flag@company.com"


@pytest.fixture
def env_file(monkeypatch, tmp_path):
    """A temporary .env and no SEC_USER_AGENT left over from the shell."""
    monkeypatch.setenv("SEC_USER_AGENT", "")  # so the original is restored
    monkeypatch.delenv("SEC_USER_AGENT")
    path = tmp_path / ".env"
    monkeypatch.setattr(main, "ENV_FILE", path)
    return path


def write_env(path, value):
    path.write_text(f'SEC_USER_AGENT="{value}"\n')


def test_without_the_flag_the_env_file_is_used(env_file):
    write_env(env_file, FROM_ENV)
    assert main.resolve_user_agent(None) == FROM_ENV


def test_flag_wins_over_the_env_file(env_file):
    write_env(env_file, FROM_ENV)
    assert main.resolve_user_agent(FROM_FLAG) == FROM_FLAG


def test_flag_wins_over_a_shell_variable(env_file, monkeypatch):
    monkeypatch.setenv("SEC_USER_AGENT", FROM_ENV)
    assert main.resolve_user_agent(FROM_FLAG) == FROM_FLAG


def test_flag_works_without_an_env_file(env_file):
    assert main.resolve_user_agent(FROM_FLAG) == FROM_FLAG


def test_env_file_is_not_even_loaded_when_the_flag_is_given(env_file, monkeypatch):
    loaded = []
    monkeypatch.setattr(main, "load_dotenv", loaded.append)
    main.resolve_user_agent(FROM_FLAG)
    assert loaded == []


@pytest.mark.parametrize("bad", ["", "   "])
def test_blank_flag_is_an_error_and_does_not_fall_back_to_env(env_file, bad):
    write_env(env_file, FROM_ENV)
    with pytest.raises(coletar.EdgarError, match="--user-agent is empty"):
        main.resolve_user_agent(bad)


def test_placeholder_in_the_flag_is_rejected(env_file):
    with pytest.raises(coletar.EdgarError, match="--user-agent is still the placeholder"):
        main.resolve_user_agent("edgar-to-excel your-email@example.com")


def test_missing_everywhere_mentions_both_ways_to_set_it(env_file):
    with pytest.raises(coletar.EdgarError, match=r"\.env.*--user-agent"):
        main.resolve_user_agent(None)


def test_flag_value_is_trimmed(env_file):
    assert main.resolve_user_agent(f"  {FROM_FLAG}  ") == FROM_FLAG
