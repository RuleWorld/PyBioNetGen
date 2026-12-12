import os, glob
from pytest import raises
import bionetgen as bng
from bionetgen.main import BioNetGenTest
from bionetgen.atomizer.sbml2json import factorial

tfold = os.path.dirname(__file__)


def test_factorial():
    assert factorial(5) == 120
    assert factorial(1) == 1
    assert factorial(0) == 1
    assert factorial(-1) == 1


MINIMAL_SBML = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/sbml/level2/version4" level="2" version="4">
  <model id="minimal_model" name="minimal_model">
    <listOfCompartments>
      <compartment id="cell" size="1"/>
    </listOfCompartments>
    <listOfSpecies>
      <species id="A" compartment="cell" initialConcentration="10"/>
      <species id="B" compartment="cell" initialConcentration="0"/>
    </listOfSpecies>
    <listOfParameters>
      <parameter id="k1" value="0.1"/>
    </listOfParameters>
    <listOfReactions>
      <reaction id="R1" reversible="false">
        <listOfReactants>
          <speciesReference species="A"/>
        </listOfReactants>
        <listOfProducts>
          <speciesReference species="B"/>
        </listOfProducts>
        <kineticLaw>
          <math xmlns="http://www.w3.org/1998/Math/MathML">
            <apply>
              <times/>
              <ci> k1 </ci>
              <ci> A </ci>
            </apply>
          </math>
        </kineticLaw>
      </reaction>
    </listOfReactions>
  </model>
</sbml>
"""


def test_atomize_flat(tmp_path):
    sbml_file = tmp_path / "test_sbml.xml"
    sbml_file.write_text(MINIMAL_SBML)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    out_file = out_dir / "test_sbml_flat.bngl"
    argv = [
        "atomize",
        "-i",
        str(sbml_file),
        "-o",
        str(out_file),
    ]
    to_match = ["test_sbml_flat.bngl"]
    with BioNetGenTest(argv=argv) as app:
        app.run()
        assert app.exit_code == 0
        file_list = os.listdir(out_dir)
        assert sorted(file_list) == sorted(to_match)


def test_atomize_atomized(tmp_path):
    sbml_file = tmp_path / "test_sbml.xml"
    sbml_file.write_text(MINIMAL_SBML)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    out_file = out_dir / "test_sbml_atom.bngl"
    argv = [
        "atomize",
        "-i",
        str(sbml_file),
        "-o",
        str(out_file),
        "-a",
    ]
    to_match = ["test_sbml_atom.bngl"]
    with BioNetGenTest(argv=argv) as app:
        app.run()
        assert app.exit_code == 0
        file_list = os.listdir(out_dir)
        assert sorted(file_list) == sorted(to_match)


def test_propagate_changes_error_path():
    from bionetgen.atomizer.atomizer.moleculeCreation import propagateChanges
    from unittest.mock import patch, MagicMock

    translator = MagicMock()
    dependencyGraph = {"dep": [["mol1"]]}

    with patch(
        "bionetgen.atomizer.atomizer.moleculeCreation.updateSpecies",
        side_effect=Exception("Test Exception"),
    ):
        with patch("bionetgen.atomizer.atomizer.moleculeCreation.logMess") as mock_log:
            propagateChanges(translator, dependencyGraph)
            mock_log.assert_called_with(
                "CRITICAL:Program", "Species is not being properly propagated"
            )
