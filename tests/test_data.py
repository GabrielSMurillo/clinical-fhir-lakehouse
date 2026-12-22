import gzip
import hashlib
import json
from pathlib import Path

import pytest

from scripts.pack_fhir import pack

DATA = Path(__file__).parents[1] / "data" / "fhir"


def test_committed_data_matches_checksums():
    entries = (DATA / "SHA256SUMS").read_text().splitlines()
    assert {line.split()[1] for line in entries} == {p.name for p in DATA.glob("*.gz")}
    for line in entries:
        digest, name = line.split()
        assert hashlib.sha256((DATA / name).read_bytes()).hexdigest() == digest, name


def test_every_patient_is_marked_as_synthea_output():
    with gzip.open(DATA / "Patient.ndjson.gz", "rt") as lines:
        patients = [json.loads(line) for line in lines]
    assert patients
    assert all("Synthea" in patient["text"]["div"] for patient in patients)


def test_pack_ignores_line_order(tmp_path):
    outputs = []
    for name, content in (("a", "2\n1\n"), ("b", "1\n2\n")):
        source = tmp_path / name
        source.mkdir()
        (source / "Patient.ndjson").write_text(content)
        pack(source, tmp_path / f"{name}-out")
        outputs.append((tmp_path / f"{name}-out" / "Patient.ndjson.gz").read_bytes())
    assert outputs[0] == outputs[1]


def test_pack_rejects_an_empty_folder(tmp_path):
    with pytest.raises(SystemExit):
        pack(tmp_path, tmp_path / "out")
