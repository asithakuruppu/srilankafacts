from __future__ import annotations

from slf import label_approvals as la
from slf import profile, spaces
from slf.spatial import space as landscape

TYPE_1 = "Higher share aged 60-64 and share aged 65+; lower share aged 15-59"


def test_approved_text_is_human_approved_and_anything_else_is_a_draft():
    assert la.status("typology", "1.0", "ds", 1, TYPE_1) == la.APPROVED
    assert la.status("typology", "1.0", "ds", 1, TYPE_1 + " ") == la.DRAFT  # text changed
    assert la.status("typology", "1.1", "ds", 1, TYPE_1) == la.DRAFT  # new version
    assert la.status("typology", "1.0", "ds", 2, TYPE_1) == la.DRAFT  # other type
    assert la.status("profile", "0.3", "gn", 1, None) is None


def test_every_approved_row_names_a_known_space_version():
    versions = {
        "typology": spaces.TYPOLOGY_VERSION,
        "profile": profile.SPACE_VERSION,
        "landscape": landscape.SPACE_VERSION,
    }
    rows = la._approved()
    assert len(rows) == 22
    for space_id, version, level, key, text in rows:
        assert versions[space_id] == version
        assert level in {"gn", "ds"} and key >= 1 and text


def test_no_approved_label_names_an_ethnic_group_or_religion():
    words = [profile.INPUT_LABELS[c] for c in profile.IDENTITY]
    for *_, text in la._approved():
        assert not any(w in text for w in words), text


def test_profile_ds_axis_4_is_approved_in_its_d054_wording():
    text = "higher share aged 0-14; also ethnic group and religion shares (not named, D-054)"
    assert la.status("profile", "0.3", "ds", 4, text) == la.APPROVED
    old = (
        "higher share aged 0-14; lower share Other Christian (religion) "
        "and share Sri Lanka Tamil (ethnic group)"
    )
    assert la.status("profile", "0.3", "ds", 4, old) == la.DRAFT
