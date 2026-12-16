import json
import subprocess
from pathlib import Path

import pytest

from getmeajob.config import DEFAULT_SEARCH_PROFILE
from getmeajob.evaluation import CodexEvaluator


@pytest.mark.parametrize('configured,explicit,expected', [
    (None, None, None), ('account-model', None, 'account-model'),
    ('account-model', 'override-model', 'override-model'),
])
def test_model_selection(monkeypatch, configured, explicit, expected):
    monkeypatch.delenv('GETMEAJOB_CODEX_MODEL', raising=False)
    if configured:
        monkeypatch.setenv('GETMEAJOB_CODEX_MODEL', configured)

    def run(command, **kwargs):
        if expected:
            assert command[command.index('--model') + 1] == expected
        else:
            assert '--model' not in command
        output = Path(command[command.index('--output-last-message') + 1])
        output.write_text(json.dumps({'recommendation': 'sprawdź', 'rationale': 'Test'}))
        return subprocess.CompletedProcess(command, 0, '', '')

    monkeypatch.setattr(subprocess, 'run', run)
    result = CodexEvaluator(model=explicit).evaluate({'remote_mode': 'remote'}, DEFAULT_SEARCH_PROFILE, {'facts': []})
    assert result['rationale'] == 'Test'


@pytest.mark.parametrize('error_line', ['', 'ERROR: Unsupported model'])
def test_error_excludes_echoed_candidate_prompt(monkeypatch, error_line):
    monkeypatch.setattr(subprocess, 'run', lambda command, **kwargs: subprocess.CompletedProcess(
        command, 1, 'PRIVATE PROFILE', 'PRIVATE PROFILE\n' + error_line,
    ))
    with pytest.raises(RuntimeError) as error:
        CodexEvaluator().evaluate({}, DEFAULT_SEARCH_PROFILE, {'facts': []})
    assert 'PRIVATE PROFILE' not in str(error.value)
    if error_line:
        assert error_line in str(error.value)


def test_executable_override(monkeypatch):
    monkeypatch.setenv('GETMEAJOB_CODEX_EXECUTABLE', '/custom/codex')
    assert CodexEvaluator().executable == '/custom/codex'
    assert CodexEvaluator(executable='/explicit/codex').executable == '/explicit/codex'


@pytest.fixture
def macos(monkeypatch):
    monkeypatch.setattr("platform.system", lambda: "Darwin")


def test_bundled_executable_and_path_fallback(monkeypatch, macos):
    monkeypatch.delenv('GETMEAJOB_CODEX_EXECUTABLE', raising=False)
    monkeypatch.setattr(Path, 'is_file', lambda path: path.as_posix() == '/Applications/ChatGPT.app/Contents/Resources/codex')
    monkeypatch.setattr('os.access', lambda *args: True)
    assert Path(CodexEvaluator().executable).as_posix() == '/Applications/ChatGPT.app/Contents/Resources/codex'
    monkeypatch.setattr(Path, 'is_file', lambda path: False)
    assert CodexEvaluator().executable == 'codex'


@pytest.mark.parametrize('bundled_path', [
    '/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex',
    '/Applications/Codex.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex',
])
def test_nested_app_bundle_is_preferred_over_legacy_and_path(monkeypatch, bundled_path, macos):
    monkeypatch.delenv('GETMEAJOB_CODEX_EXECUTABLE', raising=False)
    monkeypatch.setattr(Path, 'is_file', lambda path: path.as_posix() in {
        bundled_path, '/Applications/ChatGPT.app/Contents/Resources/codex',
    })
    monkeypatch.setattr('os.access', lambda *args: True)
    assert Path(CodexEvaluator().executable).as_posix() == bundled_path


def test_non_executable_bundle_falls_back_to_path(monkeypatch, macos):
    monkeypatch.delenv('GETMEAJOB_CODEX_EXECUTABLE', raising=False)
    monkeypatch.setattr(Path, 'is_file', lambda path: True)
    monkeypatch.setattr('os.access', lambda *args: False)
    assert CodexEvaluator().executable == 'codex'

@pytest.fixture
def windows(monkeypatch):
    monkeypatch.setattr("platform.system", lambda: "Windows")
    monkeypatch.delenv("GETMEAJOB_CODEX_EXECUTABLE", raising=False)
    monkeypatch.delenv("CODEX_APP_RUNTIME_CLI_PATH", raising=False)
    monkeypatch.setattr("shutil.which", lambda name: None)


def test_windows_runtime_before_path(windows, monkeypatch, tmp_path):
    cli = tmp_path / "Codex App" / "codex.exe"
    cli.parent.mkdir()
    cli.touch()
    monkeypatch.setenv("CODEX_APP_RUNTIME_CLI_PATH", str(cli))
    monkeypatch.setattr("shutil.which", lambda name: "other.exe")
    assert CodexEvaluator().executable == str(cli)


def test_windows_store_package(windows, monkeypatch, tmp_path):
    package = tmp_path / "Windows Apps" / "OpenAI.Codex_1"
    cli = package / "app/resources/codex.exe"
    cli.parent.mkdir(parents=True)
    cli.touch()
    monkeypatch.setattr(subprocess, "CREATE_NO_WINDOW", 0, raising=False)
    monkeypatch.setattr(subprocess, "run", lambda command, **kwargs: subprocess.CompletedProcess(
        command, 0, f"{package}\r\n", "",
    ))
    assert CodexEvaluator().executable == str(cli)


@pytest.mark.parametrize("available", ["codex.exe", "codex.cmd", None])
def test_windows_path(windows, monkeypatch, available):
    monkeypatch.setattr("shutil.which", lambda name: name if name == available else None)
    monkeypatch.setattr("getmeajob.codex_cli._store_cli", lambda: None)
    assert CodexEvaluator().executable == (available or "codex")


def test_windows_data_directory(windows, monkeypatch, tmp_path):
    from getmeajob.config import data_dir

    monkeypatch.delenv("GETMEAJOB_DATA_DIR", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert data_dir() == tmp_path / "GetMeAJob"
    monkeypatch.setenv("GETMEAJOB_DATA_DIR", str(tmp_path / "custom"))
    assert data_dir() == (tmp_path / "custom").resolve()
