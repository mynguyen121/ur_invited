import pandas as pd

from ur_invited_etl.csvio import read_table, write_table
from ur_invited_etl.schema import TABLE_BY_NAME


def test_round_trip_preserves_special_values(tmp_path):
    table = TABLE_BY_NAME["event"]
    row = {c: None for c in table.column_names}
    row.update(
        event_id=1,
        event_name='Quote " and, comma',
        description="line1\nline2 \\ backslash — unicode é",
        event_date="2026-08-27",
        max_capacity=5,
        rsvp_required=True,
        poster=bytes.fromhex("89504e47"),
    )
    df = pd.DataFrame([row], dtype=object)
    path = tmp_path / "event.csv"
    write_table(df, path, table)
    back = read_table(path, table)
    assert back.at[0, "event_name"] == 'Quote " and, comma'
    assert back.at[0, "description"] == "line1\nline2 \\ backslash — unicode é"
    assert back.at[0, "building_id"] is None
    assert back.at[0, "poster"] == "89504e47"
    assert "\\N" in path.read_text(encoding="utf-8")


def test_header_order_does_not_matter_but_missing_columns_fail(tmp_path):
    import pytest

    from ur_invited_etl.csvio import ExtractError

    table = TABLE_BY_NAME["club"]
    (tmp_path / "club.csv").write_text("contact_email,club_id,club_name\na@b.co,1,X\n")
    assert read_table(tmp_path / "club.csv", table).at[0, "club_name"] == "X"
    (tmp_path / "club.csv").write_text("club_id,club_name\n1,X\n")
    with pytest.raises(ExtractError, match="missing columns"):
        read_table(tmp_path / "club.csv", table)


def test_ragged_row_is_rejected(tmp_path):
    import pytest

    from ur_invited_etl.csvio import ExtractError

    (tmp_path / "club.csv").write_text("club_id,club_name,contact_email\n1,X\n")
    with pytest.raises(ExtractError, match="fields"):
        read_table(tmp_path / "club.csv", TABLE_BY_NAME["club"])
