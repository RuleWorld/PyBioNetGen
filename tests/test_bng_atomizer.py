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


POC_SBML_REACTION = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/sbml/level2/version4" level="2" version="4">
 <model id="decay">
  <listOfCompartments><compartment id="c" size="1"/></listOfCompartments>
  <listOfSpecies>
   <species id="A" compartment="c" initialAmount="10"/>
   <species id="B" compartment="c" initialAmount="0"/>
  </listOfSpecies>
  <listOfParameters>
   <parameter id="k" value="0.1"/>
   <parameter id="k2" value="1"/>
  </listOfParameters>
  <listOfReactions>
   <reaction id="r1" reversible="false">
    <listOfReactants><speciesReference species="A"/></listOfReactants>
    <listOfProducts><speciesReference species="B"/></listOfProducts>
    <kineticLaw>
     <math xmlns="http://www.w3.org/1998/Math/MathML">
      <apply><times/><ci> k </ci><ci> A </ci><ci> {ci_text} </ci></apply>
     </math>
    </kineticLaw>
   </reaction>
  </listOfReactions>
 </model>
</sbml>
"""

POC_SBML_RULE = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/sbml/level2/version4" level="2" version="4">
 <model id="rule_test">
  <listOfCompartments><compartment id="c" size="1"/></listOfCompartments>
  <listOfSpecies>
   <species id="A" compartment="c" initialAmount="10"/>
  </listOfSpecies>
  <listOfParameters>
   <parameter id="p" value="1" constant="false"/>
  </listOfParameters>
  <listOfRules>
   <assignmentRule variable="p">
    <math xmlns="http://www.w3.org/1998/Math/MathML">
     <apply><times/><ci> A </ci><ci> {ci_text} </ci></apply>
    </math>
   </assignmentRule>
  </listOfRules>
 </model>
</sbml>
"""


def test_atomize_malicious_kinetic_law_ci_is_not_executed(tmp_path):
    """Issue #124: malicious Python code in SBML <ci> must not execute."""
    from sympy.core.sympify import SympifyError
    from bionetgen.atomizer.utils.util import TranslationException

    marker = tmp_path / "poc_marker.txt"
    payload = "open(&apos;{}&apos;, &apos;w&apos;).write(&apos;x&apos;)".format(
        marker.as_posix()
    )
    sbml_file = tmp_path / "evil.xml"
    out_file = tmp_path / "out.bngl"
    sbml_file.write_text(POC_SBML_REACTION.format(ci_text=payload))

    with raises((TranslationException, SympifyError)):
        with BioNetGenTest(
            argv=["atomize", "-i", str(sbml_file), "-o", str(out_file)]
        ) as app:
            app.run()

    assert not marker.exists()


def test_atomize_malicious_assignment_rule_ci_is_not_executed(tmp_path):
    """Issue #124: malicious Python code in assignment-rule <ci> must not execute."""
    from sympy.core.sympify import SympifyError
    from bionetgen.atomizer.utils.util import TranslationException

    marker = tmp_path / "poc_rule_marker.txt"
    payload = "__import__(&apos;os&apos;).system(&apos;touch {}&apos;)".format(
        marker.as_posix()
    )
    sbml_file = tmp_path / "evil_rule.xml"
    out_file = tmp_path / "out_rule.bngl"
    sbml_file.write_text(POC_SBML_RULE.format(ci_text=payload))

    with raises((TranslationException, SympifyError)):
        with BioNetGenTest(
            argv=["atomize", "-i", str(sbml_file), "-o", str(out_file)]
        ) as app:
            app.run()

    assert not marker.exists()


def test_atomize_benign_kinetic_law_control(tmp_path):
    """Control for issue #124: valid SBML <ci> identifiers still translate."""
    sbml_file = tmp_path / "control.xml"
    out_file = tmp_path / "control.bngl"
    sbml_file.write_text(POC_SBML_REACTION.format(ci_text="k2"))

    with BioNetGenTest(
        argv=["atomize", "-i", str(sbml_file), "-o", str(out_file)]
    ) as app:
        app.run()
        assert app.exit_code == 0

    assert out_file.exists()
