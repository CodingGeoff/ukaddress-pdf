import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from ukaddress import __version__
from ukaddress.cli import main

SOURCE_DIR = Path(__file__).resolve().parents[1] / "src"
SAMPLE_FILE = Path(__file__).resolve().parents[1] / "examples" / "sample.txt"


def test_detect_prints_readable_report(capsys):
    exit_code = main(["detect", "Send to 10 Downing Street, London SW1A 2AA today"])
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "检测到 1 处英国地址" in output
    assert "[1] 10 Downing Street, London SW1A 2AA" in output
    assert "置信度: 0.95" in output
    assert "门牌号: 10" in output
    assert "邮编: SW1A 2AA" in output


def test_detect_json_output(capsys):
    exit_code = main(["detect", "--json", "Send to 10 Downing Street, London SW1A 2AA today"])
    payload = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert len(payload) == 1
    assert payload[0]["address"]["street"] == "Downing Street"
    assert payload[0]["start"] == 8


def test_detect_returns_one_when_nothing_found(capsys):
    assert main(["detect", "nothing to see"]) == 1
    assert "未检测到英国地址" in capsys.readouterr().out
    assert main(["detect", "--json", "nothing to see"]) == 1
    assert json.loads(capsys.readouterr().out) == []


def test_detect_min_confidence_option(capsys):
    assert main(["detect", "--min-confidence", "0.8", "My postcode is SW1A 2AA"]) == 1
    capsys.readouterr()
    assert main(["detect", "--min-confidence", "0.5", "My postcode is SW1A 2AA"]) == 0


def test_detect_allow_no_postcode_option(capsys):
    assert main(["detect", "He lives at 10 Downing Street, London."]) == 1
    capsys.readouterr()
    assert main(["detect", "--allow-no-postcode", "--json", "He lives at 10 Downing Street, London."]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["text"] == "10 Downing Street, London"


def test_detect_reads_file(capsys, tmp_path):
    source = tmp_path / "letter.txt"
    source.write_text("Flat 2\n221B Baker Street\nLondon\nNW1 6XE\n", encoding="utf-8")
    assert main(["detect", "--file", str(source), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["address"]["sub_building"] == "Flat 2"
    assert payload[0]["address"]["postcode"] == "NW1 6XE"


def test_detect_reads_stdin(capsys, monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("Based in Leeds LS1 4AP"))
    assert main(["detect", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["text"] == "Leeds LS1 4AP"


def test_detect_redact(capsys):
    assert main(["detect", "--redact", "Send to 10 Downing Street, London SW1A 2AA today"]) == 0
    assert capsys.readouterr().out.strip() == "Send to [UK_ADDRESS] today"


def test_sample_file_finds_expected_addresses(capsys):
    assert main(["detect", "--file", str(SAMPLE_FILE), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert [item["address"]["postcode"] for item in payload] == [
        "SW1A 2AA",
        "NW1 6XE",
        "EH1 2NG",
        "CF10 3RB",
        "M1 1AE",
    ]


def test_parse_command(capsys):
    assert main(["parse", "--json", "Flat 3, 12 Hill Street, Mayfair, London W1J 5LS"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["sub_building"] == "Flat 3"
    assert payload["locality"] == "Mayfair"
    assert main(["parse", "10 Downing Street, London SW1A 2AA"]) == 0
    assert "街道: Downing Street" in capsys.readouterr().out


def test_postcode_command_valid(capsys):
    assert main(["postcode", "ch5 1aa"]) == 0
    output = capsys.readouterr().out
    assert "有效邮编: CH5 1AA" in output
    assert "跨境区域" in output
    assert main(["postcode", "--json", "sw1a2aa"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["valid"] is True
    assert payload["postcode"] == "SW1A 2AA"
    assert payload["nation"] == "England"


def test_postcode_command_invalid(capsys):
    assert main(["postcode", "QQ1 1AA"]) == 1
    assert "无效邮编" in capsys.readouterr().out
    assert main(["postcode", "--json", "QQ1 1AA"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["valid"] is False
    assert payload["error"]


def test_command_is_required():
    with pytest.raises(SystemExit) as raised:
        main([])
    assert raised.value.code == 2


def test_module_entry_point():
    completed = subprocess.run(
        [sys.executable, "-m", "ukaddress", "postcode", "--json", "EH1 2NG"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={"PYTHONPATH": str(SOURCE_DIR), "PYTHONIOENCODING": "utf-8"},
    )
    assert completed.returncode == 0
    assert json.loads(completed.stdout)["nation"] == "Scotland"


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as raised:
        main(["--version"])
    assert raised.value.code == 0
    assert __version__ in capsys.readouterr().out
