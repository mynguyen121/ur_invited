import pytest

from ur_invited_etl import pipeline
from ur_invited_etl.cli import main
from ur_invited_etl.csvio import read_table
from ur_invited_etl.schema import TABLE_BY_NAME, TABLES


def test_prepare_and_write_processed(cfg):
    clean, rejected, issues = pipeline.prepare(cfg)
    pipeline.write_processed(cfg, clean)
    assert not rejected and not issues.has_errors()
    for t in TABLES:
        assert (cfg.paths.processed_dir / f"{t.name}.csv").is_file()
    ev = read_table(cfg.paths.processed_dir / "event.csv", TABLE_BY_NAME["event"])
    assert list(ev["event_date"]) == ["2026-08-27", "2026-08-28", "2026-09-02", "2026-09-03"]
    assert ev.at[3, "building_id"] is None


def test_strict_failure_raises_and_lenient_writes_rejects(cfg, edit_csv):
    edit_csv("hosts", lambda t: t + "99,1\n")
    with pytest.raises(pipeline.ValidationFailed):
        pipeline.prepare(cfg)
    cfg.validation.strict = False
    clean, rejected, _ = pipeline.prepare(cfg)
    assert len(rejected["hosts"]) == 1 and len(clean["hosts"]) == 4
    reject_file = (cfg.paths.rejects_dir / "hosts.csv").read_text(encoding="utf-8")
    assert "reject_reason" in reject_file and "foreign_key" in reject_file


def test_report_contents(cfg):
    clean, rejected, issues = pipeline.prepare(cfg)
    report = pipeline.build_report(clean, rejected, issues, started=0, database=None)
    assert report["rows"]["event"] == 4 and report["errors"] == 0 and report["warnings"] >= 1


def test_cli_exit_codes(cfg, monkeypatch, tmp_path, edit_csv):
    monkeypatch.setattr("ur_invited_etl.cli.load_config", lambda path=None: cfg)
    assert main(["validate"]) == 0
    assert main(["transform"]) == 0
    edit_csv("hosts", lambda t: t + "99,1\n")
    assert main(["validate"]) == 2
    assert main(["validate", "--lenient"]) == 0
    (cfg.paths.raw_dir / "guest.csv").unlink()
    assert main(["validate"]) == 3
