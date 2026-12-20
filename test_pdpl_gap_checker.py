"""Tests for pdpl_gap_checker. Run: python3 -m pytest -q  (or plain python3 test_pdpl_gap_checker.py)"""
import subprocess
import sys

from pdpl_gap_checker import analyse


def status(text, check_id):
    return {r["id"]: r["status"] for r in analyse(text)}[check_id]


def test_english_whole_word_only():
    # 'endpoint' must not match 'dpo'; 'childhood' must not match 'child'
    assert status("Our endpoint and childhood memories.", "dpo") == "gap"
    assert status("Our endpoint and childhood memories.", "children") == "gap"
    assert status("Contact our DPO about children.", "dpo") == "mentioned"
    assert status("Contact our DPO about children.", "children") == "mentioned"


def test_phrase_split_across_lines_matches():
    text = "We collect this data to provide\nour services to you."
    assert status(text, "purposes") == "mentioned"


def test_generic_incident_is_not_breach_coverage():
    assert status("Report any incident to the helpdesk.", "breach_notification") == "gap"
    assert status("We notify SDAIA of a personal data breach.", "breach_notification") == "mentioned"


def test_arabic_keywords_match():
    text = "نحصل على الموافقة قبل المعالجة، ويمكنك ممارسة حقوقك في حق الوصول وحق الحذف."
    assert status(text, "lawful_basis") == "mentioned"
    assert status(text, "data_subject_rights") == "mentioned"


def test_sample_policy_score():
    text = open("examples/sample_policy.txt", encoding="utf-8").read()
    results = analyse(text)
    gaps = [r for r in results if r["status"] == "gap"]
    assert len(results) == 16
    assert len(gaps) == 10  # 38% coverage


def test_empty_file_rejected(tmp_path=None):
    import tempfile, os
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        path = f.name
    try:
        proc = subprocess.run([sys.executable, "pdpl_gap_checker.py", path],
                              capture_output=True, text=True)
        assert proc.returncode == 1
        assert "empty" in proc.stderr
    finally:
        os.unlink(path)


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
    print("All tests passed.")


def test_negation_known_limitation():
    # Known limitation (documented in README): negation is not understood,
    # so "We do not have a DPO" still counts as DPO coverage.
    # Tracked here so a future LLM second pass can flip this expectation.
    try:
        import pytest
    except ImportError:
        return  # plain-python runner: limitation documented, nothing to assert
    pytest.xfail("Known limitation: negation not understood (see README)")
