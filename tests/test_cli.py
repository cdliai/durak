"""Tests for CLI module."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest


def test_cli_exists():
    """Test that CLI module exists and is importable."""
    from durak import cli

    assert cli is not None
    assert cli.cli is not None


def test_cli_clean_command():
    """Test clean command via subprocess."""
    test_text = "İSTANBUL'da harika bir gün!"
    result = subprocess.run(
        [sys.executable, "-m", "durak.cli", "clean", "-"],
        input=test_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0
    assert "istanbul" in result.stdout.lower()


def test_cli_clean_with_json_format():
    """Test clean command with JSON output format."""
    test_text = "İSTANBUL"
    result = subprocess.run(
        [sys.executable, "-m", "durak.cli", "clean", "-", "--format", "json"],
        input=test_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert "text" in data
    assert "char_count" in data


def test_cli_tokenize_command():
    """Test tokenize command via subprocess."""
    test_text = "Merhaba dünya"
    result = subprocess.run(
        [sys.executable, "-m", "durak.cli", "tokenize", "-"],
        input=test_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0
    assert "merhaba" in result.stdout.lower()
    assert "dünya" in result.stdout.lower()


def test_cli_tokenize_with_json_format():
    """Test tokenize command with JSON output format."""
    test_text = "Merhaba dünya"
    result = subprocess.run(
        [sys.executable, "-m", "durak.cli", "tokenize", "-", "--format", "json"],
        input=test_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert "tokens" in data
    assert "count" in data
    assert data["count"] == 2


def test_cli_lemmatize_command():
    """Test lemmatize command via subprocess."""
    result = subprocess.run(
        [sys.executable, "-m", "durak.cli", "lemmatize", "kitaplar", "evler"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0
    assert "kitap" in result.stdout
    assert "ev" in result.stdout


def test_cli_stopwords_command():
    """Test stopwords command via subprocess."""
    result = subprocess.run(
        [sys.executable, "-m", "durak.cli", "stopwords", "--format", "json"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0
    words = json.loads(result.stdout)
    assert isinstance(words, list)
    assert len(words) > 0
    assert "ve" in words


def test_cli_version_command():
    """Test version command via subprocess."""
    result = subprocess.run(
        [sys.executable, "-m", "durak.cli", "version"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0
    from durak import __version__, get_build_info

    assert f"Durak v{__version__} " in result.stdout
    assert get_build_info()["durak_version"] == __version__


def test_cli_normalize_command():
    """Test normalize command via subprocess."""
    test_text = "İSTANBUL"
    result = subprocess.run(
        [sys.executable, "-m", "durak.cli", "normalize", "-"],
        input=test_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0
    assert "istanbul" in result.stdout.lower()


def test_cli_process_command():
    """Test process command via subprocess."""
    test_text = "Merhaba dünya"
    result = subprocess.run(
        [sys.executable, "-m", "durak.cli", "process", "-"],
        input=test_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0
    assert "merhaba" in result.stdout.lower()


def test_cli_process_with_stopwords():
    """Test process command with stopword removal."""
    test_text = "Bu bir test"
    result = subprocess.run(
        [sys.executable, "-m", "durak.cli", "process", "-", "--remove-stopwords"],
        input=test_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0
    assert "test" in result.stdout.lower()


def test_cli_lemmatize_with_strategy():
    """Test lemmatize command with specific strategy."""
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "durak.cli",
            "lemmatize",
            "--strategy",
            "lookup",
            "kitaplar",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0


@pytest.mark.parametrize("output_format", ["json", "jsonl"])
def test_lemmatize_metrics_are_machine_readable(output_format):
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "durak.cli",
            "lemmatize",
            "kitaplar",
            "evler",
            "--metrics",
            "--format",
            output_format,
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if output_format == "json":
        payload = json.loads(result.stdout)
        assert payload["tokens"] == ["kitaplar", "evler"]
        assert payload["lemmas"] == ["kitap", "ev"]
        metrics = payload["metrics"]
    else:
        first, second, summary = map(json.loads, result.stdout.splitlines())
        assert first == {"token": "kitaplar", "lemma": "kitap"}
        assert second == {"token": "evler", "lemma": "ev"}
        metrics = summary["metrics"]
    assert metrics["total_calls"] == 2


@pytest.mark.parametrize(
    "args,text,expected",
    [
        (["process", "--no-lowercase"], "İZMİR", "İZMİR"),
        (["process", "-l"], "İZMİR", "izmir"),
        (["normalize", "--no-turkish-i"], "IĞDIR", "iğdir"),
        (["normalize"], "IĞDIR", "ığdır"),
        (
            ["tokenize", "--rejoin-suffixes", "--remove-stopwords"],
            "Ankara ’ da",
            "ankara'da",
        ),
    ],
)
def test_cli_text_flags(args, text, expected):
    from click.testing import CliRunner
    from durak.cli import cli

    result = CliRunner().invoke(cli, [*args, "-"], input=text)
    assert result.exit_code == 0, result.output
    assert result.output.strip() == expected
