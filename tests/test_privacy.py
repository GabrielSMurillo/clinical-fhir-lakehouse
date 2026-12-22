"""Synthetic or not, direct identifiers must not leave bronze."""


def test_silver_and_gold_have_no_identifier_columns(lakehouse):
    columns = lakehouse.execute(
        "select table_schema, table_name, column_name from information_schema.columns "
        "where table_schema in ('silver', 'gold')"
    ).fetchall()
    assert columns
    banned = {"name", "patient_name", "ssn", "address", "phone", "telecom", "raw"}
    assert not [column for column in columns if column[2] in banned]


def test_search_text_never_contains_a_patient_name(lakehouse):
    leaks = lakehouse.execute(
        """
        select count(*)
        from gold.gold_encounter_summary as summary
        join bronze.bronze_patient as patient on patient.resource_id = summary.patient_id
        where contains(summary.summary_text, patient.raw ->> '$.name[0].family')
        """
    ).fetchone()[0]
    assert leaks == 0
