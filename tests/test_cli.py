import json
import subprocess
import sys
from pathlib import Path

import pytest


def run_cli(*args):
    script = Path(__file__).resolve().parents[1] / "main.py"
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True)


@pytest.mark.parametrize(("name", "expected"), [
    ("supported", ["Supported", "Supported"]),
    ("unsupported", ["Unsupported", "Unsupported"]),
    ("mixed", ["Supported", "Partially Supported", "Contradicted", "Unsupported", "Contradicted"]),
])
def test_examples(name, expected):
    process = run_cli("--example", name)
    assert process.returncode == 0, process.stderr
    report = json.loads(process.stdout)
    assert [item["verdict"] for item in report["results"]] == expected


def test_default_demo_from_another_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    demo = run_cli()
    assert demo.returncode == 0, demo.stderr
    assert demo.stdout == run_cli("--example", "mixed").stdout


@pytest.mark.parametrize(("policy", "answer", "expected"), [
    ("A refund takes 7 days.", "Refunds take 7 days.", "Supported"),
    ("Refunds are processed within 7 business days.", "Refunds take 14 business days.", "Contradicted"),
    ("Refunds are processed within 7 days.", "Refunds take 3 days.", "Unsupported"),
    ("Customers receive ₹500 after 7 days.", "Customers receive ₹500 after 9 days.", "Contradicted"),
    ("Customers receive ₹500 after 7 days.", "Customers receive ₹600 after 7 days.", "Contradicted"),
    ("Customers receive ₹500 after 7 days.", "Customers receive ₹500 before 7 days.", "Unsupported"),
    ("Customers receive ₹500 after 7 days.", "Customers receive ₹500 after 1 week.", "Supported"),
    ("Customers receive ₹500 after 7 days.", "Customers receive $500 after 9 days.", "Unsupported"),
    ("If you subscribe, shipping is free and returns are free.", "Returns are free.", "Unsupported"),
    ("Returns are allowed only for unopened items.", "Returns are allowed.", "Unsupported"),
    ("Customers pay return shipping.", "Merchants pay return shipping.", "Unsupported"),
    ("The warranty covers parts.", "The warranty does not cover parts.", "Contradicted"),
    ("Delivery takes 2–5 days.", "Delivery takes 5 days.", "Unsupported"),
    ("Delivery takes 2–5 days.", "Delivery takes 2–7 days.", "Unsupported"),
    ("Returns are free.", "Returns are not mandatory.", "Unsupported"),
])
def test_policy_edges(policy, answer, expected):
    process = run_cli("--reference", policy, "--answer", answer)
    assert process.returncode == 0, process.stderr
    result, = json.loads(process.stdout)["results"]
    assert result["verdict"] == expected


def test_custom_text():
    process = run_cli("--reference", "Shipping costs ₹50.", "--answer", "Shipping costs ₹90.")
    assert process.returncode == 0, process.stderr
    result, = json.loads(process.stdout)["results"]
    assert result["verdict"] == "Contradicted"
    assert result["evidence"] == "Shipping costs ₹50."


@pytest.mark.parametrize("args", [
    ["--example", "unknown"],
    ["--reference", "Policy"],
    ["--answer", "Claim"],
    ["--example", "mixed", "--reference", "Policy", "--answer", "Claim"],
])
def test_invalid_arguments(args):
    process = run_cli(*args)
    assert process.returncode == 2
    assert "error:" in process.stderr
    assert not process.stdout
