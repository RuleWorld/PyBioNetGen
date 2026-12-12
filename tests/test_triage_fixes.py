"""Regression tests for triaged PyBioNetGen issues (#6, #21, #55, #57, #71, #73, #74, #103, #106, #113, #121)."""

import json
import os
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from bionetgen.core.defaults import BNGDefaults, get_nfsim_version
from bionetgen.core.exc import BNGParseError
from bionetgen.core.tools.info import BNGInfo
from bionetgen.core.tools.result import BNGResult
from bionetgen.core.utils.utils import ActionList
from bionetgen.modelapi.blocks import (
    ActionBlock,
    EnergyPatternBlock,
    FunctionBlock,
    MoleculeTypeBlock,
    ParameterBlock,
    PopulationMapBlock,
    RuleBlock,
)
from bionetgen.modelapi.bngparser import BNGParser
from bionetgen.modelapi.pattern import Component, Molecule, Pattern
from bionetgen.modelapi.xmlparsers import RuleBlockXML
from bionetgen.network.blocks import (
    NetworkEnergyPatternBlock,
    NetworkFunctionBlock,
    NetworkPopulationMapBlock,
    NetworkReactionBlock,
)

# --- Issue #21: Raise exceptions on ill-formatted actions ---


def test_issue_21_ill_formatted_action_raises_bng_parse_error():
    parser = object.__new__(BNGParser)
    parser.alist = ActionList()
    parser.alist.define_parser()
    parser.bngfile = MagicMock(path="bad_action.bngl")
    ablock = ActionBlock()

    with pytest.raises(BNGParseError):
        parser._parse_action_line(
            "simulate_ssa({t_start=>0,t_end=>1000000,n_steps=>1000,seed=>2);",
            ablock,
        )


# --- Issue #55: Multiple rule modifiers preserved ---


def test_issue_55_multiple_rule_modifiers_preserved():
    rule_xml = {
        "@name": "R_multi",
        "ListOfOperations": {
            "Delete": [
                {"@id": "R1_D1", "@DeleteMolecules": "1"},
                {"@id": "R1_D2", "@DeleteMolecules": "1"},
            ],
            "ChangeCompartment": {
                "@id": "R1_CC1",
                "@source": "EC",
                "@destination": "CP",
                "@moveConnected": "1",
                "@flipOrientation": "0",
            },
        },
        "RateLaw": {
            "@id": "R1_RateLaw",
            "@type": "Ele",
            "@constant": "k1",
            "@totalrate": "1",
        },
    }
    parser = object.__new__(RuleBlockXML)
    mod = parser.get_rule_mod(rule_xml)

    assert "DeleteMolecules" in mod.modifiers
    assert "MoveConnected" in mod.modifiers
    assert "TotalRate" in mod.modifiers
    assert str(mod) == "DeleteMolecules MoveConnected TotalRate"


# --- Issue #71: Empty [] and {} action argument literals ---


def test_issue_71_empty_list_and_curly_action_literals():
    parser = object.__new__(BNGParser)
    parser.alist = ActionList()
    parser.alist.define_parser()
    parser.bngfile = MagicMock(path="empty_literals.bngl")
    ablock = ActionBlock()

    parser._parse_action_line("generate_network({max_stoich=>{}});", ablock)
    parser._parse_action_line('simulate({method=>"ode",sample_times=>[]});', ablock)

    assert len(ablock.items) == 2
    assert ablock.items[0].args["max_stoich"] == "{}"
    assert ablock.items[1].args["sample_times"] == "[]"


# --- Issue #73: Pattern equality normalizes bond labels; Component is label-sensitive ---


def test_issue_73_pattern_equality_normalizes_bond_labels():
    def _make_complex(bond_label):
        c1 = Component()
        c1.name = "b"
        c1._bonds = [bond_label]
        m1 = Molecule(name="A", components=[c1])

        c2 = Component()
        c2.name = "a"
        c2._bonds = [bond_label]
        m2 = Molecule(name="B", components=[c2])

        return Pattern(molecules=[m1, m2])

    p1 = _make_complex("1")
    p2 = _make_complex("2")
    assert p1 == p2

    # Standalone Component.__eq__ is label-sensitive by design (documented)
    assert p1.molecules[0].components[0] != p2.molecules[0].components[0]


# --- Issue #74: _recompile derived from _changes ---


def test_issue_74_recompile_derived_from_changes():
    block = ParameterBlock()
    block.add_parameter("k1", 1.0)
    block.reset_compilation_tags()
    assert block._recompile is False

    # Mutating via __setattr__ populates _changes_dict and makes _recompile True
    block.k1 = 2.5
    assert block._recompile is True

    # Even if _recompile_val is explicitly False, non-empty _changes keeps _recompile True
    block._recompile_val = False
    assert block._recompile is True

    block.reset_compilation_tags()
    assert block._recompile is False


# --- Issue #103: Ragged .cdat files emitted by SSA ---


def test_issue_103_ragged_cdat_loads_with_zero_padding(tmp_path):
    cdat = tmp_path / "ssa_model.cdat"
    cdat.write_text(
        "# time    S1    S2\n"
        "  0.0     10    0\n"
        "  0.5     8     2     5\n"
        "  1.0     6     1     4     3\n"
    )
    res = BNGResult(path=str(tmp_path))
    arr = res.cdats["ssa_model"]

    assert arr.dtype.names == ("time", "S1", "S2", "S3", "S4")
    assert len(arr) == 3
    np.testing.assert_allclose(arr["time"], [0.0, 0.5, 1.0])
    np.testing.assert_allclose(arr["S3"], [0.0, 5.0, 4.0])
    np.testing.assert_allclose(arr["S4"], [0.0, 0.0, 3.0])


# --- Issue #113: Independent arrays & primary ordering in shared output dir ---


def test_issue_113_bngresult_arrays_independent_and_primary_first(tmp_path):
    (tmp_path / "test_A_1.gdat").write_text("# time Ras_act\n0.0 100.0\n1.0 123.0\n")
    r1 = BNGResult(path=str(tmp_path), primary="test_A_1")
    arr1 = r1[0]

    (tmp_path / "test_A_4.gdat").write_text("# time Ras_act\n0.0 400.0\n1.0 456.0\n")
    r2 = BNGResult(path=str(tmp_path), primary="test_A_4")
    arr2 = r2[0]

    assert arr1["Ras_act"][-1] == 123.0
    assert arr2["Ras_act"][-1] == 456.0
    assert arr1.ctypes.data != arr2.ctypes.data

    # Mutating arr2 must not affect arr1
    arr2["Ras_act"][-1] = -1.0
    assert arr1["Ras_act"][-1] == 123.0


# --- Issue #106: Deduplicated __setattr__ logging via BNGLogger (no print) ---


@pytest.mark.parametrize(
    "block_cls,add_method,add_args,attr_name",
    [
        (MoleculeTypeBlock, "add_molecule_type", ("A", []), "A"),
        (FunctionBlock, "add_function", ("f1", "1+1"), "f1"),
        (RuleBlock, "add_rule", ("r1", [], [], ("k1",)), "r1"),
        (EnergyPatternBlock, "add_energy_pattern", ("ep1", "A()", "1"), "ep1"),
        (PopulationMapBlock, "add_population_map", ("pm1", "A()", "B()", "1"), "pm1"),
    ],
)
def test_issue_106_model_block_invalid_assignment_logs_not_prints(
    block_cls, add_method, add_args, attr_name, capsys
):
    block = block_cls()
    getattr(block, add_method)(*add_args)
    block.reset_compilation_tags()

    with patch("bionetgen.modelapi.blocks.logger.warning") as mock_warn:
        setattr(block, attr_name, 12345)

    captured = capsys.readouterr()
    assert captured.out == ""
    assert mock_warn.called
    assert len(block._changes) == 0


@pytest.mark.parametrize(
    "block_cls,add_method,add_args,attr_name",
    [
        (NetworkFunctionBlock, "add_function", ("f1", "1+1"), "f1"),
        (NetworkReactionBlock, "add_reaction", ("r1",), "r1"),
        (NetworkEnergyPatternBlock, "add_energy_pattern", ("ep1", "A()", "1"), "ep1"),
        (
            NetworkPopulationMapBlock,
            "add_population_map",
            ("pm1", "A()", "B()", "1"),
            "pm1",
        ),
    ],
)
def test_issue_106_network_block_invalid_assignment_logs_not_prints(
    block_cls, add_method, add_args, attr_name, capsys
):
    block = block_cls()
    getattr(block, add_method)(*add_args)
    block._changes.clear()

    with patch("bionetgen.network.blocks.logger.warning") as mock_warn:
        setattr(block, attr_name, 12345)

    captured = capsys.readouterr()
    assert captured.out == ""
    assert mock_warn.called
    assert len(block._changes) == 0


# --- Issue #57: NFsim version in --version banner and info ---


def test_issue_57_nfsim_version_helper_and_banner(tmp_path):
    fake_bin = tmp_path / "bin" / "NFsim"
    fake_bin.parent.mkdir(parents=True)
    fake_bin.write_text("")

    mock_proc = MagicMock(stdout="NFsim 2.0.1\n")
    with patch("bionetgen.core.defaults.subprocess.run", return_value=mock_proc):
        assert get_nfsim_version(str(tmp_path)) == "NFsim 2.0.1"

    assert "NFsim version:" in BNGDefaults().banner


def test_issue_57_bnginfo_includes_nfsim_version(tmp_path):
    config = MagicMock()
    config.get.return_value = str(tmp_path)
    info = BNGInfo(config=config)
    with patch("bionetgen.core.defaults.get_nfsim_version", return_value="NFsim 2.0.1"):
        data = info.gatherInfo()
    assert data["NFsim version"] == "NFsim 2.0.1"


# --- Issue #6: Content-based model format detection (no strict extension required) ---


def test_issue_6_detect_model_file_kind_without_extension(tmp_path):
    bngl_no_ext = tmp_path / "mymodel"
    bngl_no_ext.write_text(
        "begin model\nbegin parameters\nk 1\nend parameters\nend model\n"
    )

    xml_txt = tmp_path / "mymodel.txt"
    xml_txt.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<sbml></sbml>\n')

    assert BNGParser._detect_model_file_kind(str(bngl_no_ext)) == "bngl"
    assert BNGParser._detect_model_file_kind(str(xml_txt)) == "xml"


# --- Issue #121: BioNetGen 2.9.5 release bundle metadata ---


def test_issue_121_bundled_bionetgen_version_is_2_9_5():
    repo_root = os.path.dirname(os.path.dirname(__file__))
    ghapi_path = os.path.join(repo_root, "bionetgen", "assets", "ghapi.json")
    ver_path = os.path.join(repo_root, "bionetgen", "assets", "BNGVERSION")
    dup_path = os.path.join(repo_root, "bionetgen", "ghapi.json")

    with open(ghapi_path) as f:
        data = json.load(f)
    assert data["tag_name"] == "BioNetGen-2.9.5"
    with open(ver_path) as f:
        assert f.read().strip() == "BioNetGen-2.9.5"
    assert not os.path.exists(dup_path)
