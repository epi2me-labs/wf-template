"""Tests for the parsers in the wf-npreadqc report."""
from workflow_glue.report import (
    as_number, fmt_bases, fmt_pct, parse_chopper_log, parse_porechop_log,
    read_nanostats, summary_row)

NANOSTATS = """Metrics\tdataset
number_of_reads\t1000
number_of_bases\t497251.0
median_read_length\t492.0
mean_read_length\t497.3
n50\t493.0
mean_qual\t13.2
median_qual\t13.5
longest_read_(with_Q):1\t698 (13.0)
Reads >Q10:\t984 (98.4%) 0.5Mb
"""

# excerpt of a real Porechop_ABI log, including its terminal colour codes
PORECHOP_LOG = (
    "\x1b[1m\x1b[4mTrimming adapters from read ends\x1b[0m\n"
    "            SQK-NSK007_Y_Top: \x1b[31mAATGTACTTCGTTCAGTTACGTATTGCT\x1b[0m\n"
    "  Consensus_1_start_(100.0%): \x1b[31mCATTGTACTTCG\n\x1b[0m\n"
    "0 / 1,000 (0.0%)1,000 / 1,000 (100.0%)\n"
    "1,000 / 1,000 reads had adapters trimmed from their start "
    "(70,429 bp removed)\n"
    "  999 / 1,000 reads had adapters trimmed from their end (40,496 bp removed)\n"
    "2 / 1,000 reads were discarded based on middle adapters\n")


def test_read_nanostats(tmp_path):
    """Keys in a NanoStats file are read without trailing colons."""
    path = tmp_path / "s_raw_NanoStats.txt"
    path.write_text(NANOSTATS)
    stats = read_nanostats(path)
    assert stats["number_of_reads"] == "1000"
    assert stats["Reads >Q10"] == "984 (98.4%) 0.5Mb"


def test_summary_row(tmp_path):
    """The results table row is formatted from NanoStats values."""
    path = tmp_path / "s_raw_NanoStats.txt"
    path.write_text(NANOSTATS)
    row = summary_row("s", read_nanostats(path))
    assert row["Reads"] == "1,000"
    assert row["Total bases"] == "497.25 kb"
    assert row["Longest read"] == "698"
    assert row["Mean Q"] == "13.2"
    assert row["Reads >Q10"] == "984 (98.4%)"


def test_summary_row_empty_sample():
    """A sample without reads gives dashes, not errors."""
    row = summary_row("s", {"number_of_reads": "0"})
    assert row["Reads"] == "0"
    assert row["Read N50"] == "-"


def test_parse_porechop_log(tmp_path):
    """Read counts and adapter sequences are extracted from the log."""
    path = tmp_path / "s_porechop_abi.log"
    path.write_text(PORECHOP_LOG)
    result = parse_porechop_log(path)
    assert result["trimmed_start"] == [1000, 1000, 70429]
    assert result["trimmed_end"] == [999, 1000, 40496]
    assert result["discarded_middle"] == [2, 1000]
    assert not result["abi_failed"]
    assert result["adapters"] == [
        ("SQK-NSK007_Y_Top", "AATGTACTTCGTTCAGTTACGTATTGCT"),
        ("Consensus_1_start_(100.0%)", "CATTGTACTTCG"),
    ]


def test_parse_logs_missing(tmp_path):
    """Missing logs (filtration switched off) give `None`."""
    assert parse_porechop_log(tmp_path / "missing.log") is None
    assert parse_chopper_log(tmp_path / "missing.log") is None


def test_parse_chopper_log(tmp_path):
    """The kept and total read counts are read from chopper's stderr."""
    path = tmp_path / "s_chopper.log"
    path.write_text("Kept 983 reads out of 998 reads\n")
    assert parse_chopper_log(path) == (983, 998)


def test_formatting():
    """Numbers are formatted for display."""
    assert as_number("698 (13.0)") == 698
    assert as_number(None) is None
    assert fmt_bases(2.5e9) == "2.50 Gb"
    assert fmt_bases(None) == "-"
    assert fmt_pct(1, 0) == "-"
    assert fmt_pct(983, 1000) == "98.3%"


def test_parse_porechop_log_fallback(tmp_path):
    """A failed adapter inference followed by the fallback run is detected."""
    path = tmp_path / "s_porechop_abi.log"
    path.write_text(
        "ERROR  -  Unable to build graph\n"
        "WARNING: ab initio adapter inference failed; trimming with the "
        "built-in adapter list instead.\n" + PORECHOP_LOG)
    result = parse_porechop_log(path)
    assert result["abi_failed"]
    assert result["trimmed_end"] == [999, 1000, 40496]


def test_parse_porechop_log_split(tmp_path):
    """Reads split at middle adapters (Porechop's default) are counted."""
    path = tmp_path / "s_porechop_abi.log"
    path.write_text(
        PORECHOP_LOG.replace("were discarded", "were split"))
    result = parse_porechop_log(path)
    assert result["split_middle"] == [2, 1000]
    assert "discarded_middle" not in result
