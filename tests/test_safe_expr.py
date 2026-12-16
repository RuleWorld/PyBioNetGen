"""Parameter expressions from model files must not be evaluated as Python (issue #118)."""

import pytest
import sympy
from sympy.core.sympify import SympifyError

import bionetgen
from bionetgen.core.utils.safe_expr import (
    fold_numeric,
    is_safe_expression,
    is_valid_sbml_sid,
    safe_sympify,
)

POC_XML = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/sbml/level3" level="3" version="1">
  <model id="toy">
    <ListOfParameters>
      <Parameter id="k1" type="Constant" value="1"
                 expr="{expr}"/>
    </ListOfParameters>
  </model>
</sbml>
"""


def _payload(marker):
    # open(...).write(...) creates the marker file if the expression is ever evaluated.
    return "open(&apos;{}&apos;, &apos;w&apos;).write(&apos;x&apos;) or 1".format(
        marker
    )


def test_xml_parameter_expression_is_not_executed(tmp_path):
    marker = tmp_path / "executed.txt"
    model_file = tmp_path / "evil_model.xml"
    model_file.write_text(POC_XML.format(expr=_payload(marker)))

    model = bionetgen.bngmodel(str(model_file))

    assert not marker.exists()
    assert model.model_name == "toy"


def test_import_payload_is_not_executed(tmp_path):
    marker = tmp_path / "executed.txt"
    expr = "__import__('os').system('touch {}') or 1".format(marker)
    assert fold_numeric(expr) == expr
    assert not marker.exists()


def test_xml_constant_expression_still_folds(tmp_path):
    model_file = tmp_path / "ok_model.xml"
    model_file.write_text(POC_XML.format(expr="2*3"))
    model = bionetgen.bngmodel(str(model_file))
    assert float(model.parameters.k1.value) == 6.0


@pytest.mark.parametrize(
    "text, expected",
    [
        ("2*3", "6.0"),
        ("2^3", "8.0"),
        ("1e-3", "0.001"),
        ("-(4+2)/3", "-2.0"),
        ("exp(0)", "1.0"),
        ("sqrt(16)", "4.0"),
        ("k1*2", "k1*2"),
        ("NA*V", "NA*V"),
    ],
)
def test_fold_numeric_arithmetic(text, expected):
    assert fold_numeric(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "__import__('os').system('id')",
        "open('x', 'w')",
        "().__class__.__bases__",
        "exp.__globals__",
        "[1, 2]",
        "lambda: 1",
        "_hidden + 1",
        "exp(x=1)",
        "'a string'",
        "1" * 2000,
    ],
)
def test_unsafe_or_non_arithmetic_is_left_as_text(text):
    assert not is_safe_expression(text)
    assert fold_numeric(text) == text


def test_fold_numeric_power_precedence():
    assert fold_numeric("1 + 2^3") == "9.0"
    assert fold_numeric("2 * 3^2") == "18.0"


def test_safe_sympify_valid_expressions():
    from sympy.abc import _clash
    from bionetgen.atomizer.utils.sbml_math import sympyGT, sympyPiece

    x, y = sympy.symbols("x y")
    loc = {
        **_clash,
        "x": x,
        "y": y,
        "pow": pow,
        "sympyPiece": sympyPiece,
        "sympyGT": sympyGT,
        "__epsilon__": sympy.Symbol("__epsilon__"),
    }
    assert safe_sympify("2*x^3 + 1", locals=loc) == 2 * x**3 + 1
    assert safe_sympify("pow(x, 2)", locals=loc) == x**2
    assert safe_sympify("exp(x) + ln(y)", locals=loc) == sympy.exp(x) + sympy.log(y)
    assert safe_sympify("sympyPiece(x, sympyGT(x, 0), y)", locals=loc) == sympyPiece(
        x, sympyGT(x, 0), y
    )
    assert safe_sympify("E * S", locals=loc) == sympy.Symbol("E") * sympy.Symbol("S")
    assert safe_sympify("x + __epsilon__", locals=loc) == x + loc["__epsilon__"]
    assert str(safe_sympify("time()", locals=loc)) == "time()"


@pytest.mark.parametrize(
    "payload",
    [
        "__import__('os').system('id')",
        "open('x', 'w').write('y')",
        "().__class__.__bases__[0].__subclasses__()",
        "(lambda: 1)()",
        "__builtins__",
        "eval('1+1')",
        "exp(x=1)",
        "[1, 2]",
        "x.y",
        "(" * 250 + "1" + ")" * 250,
    ],
)
def test_safe_sympify_rejects_malicious_payloads(payload):
    with pytest.raises(SympifyError):
        safe_sympify(payload, allow_unknown_functions=False)


def test_safe_sympify_never_calls_arbitrary_locals_callable():
    called = []

    def evil(*args):
        called.append(args)
        return 42

    expr = safe_sympify("evil(1)", locals={"evil": evil})
    assert not called
    assert isinstance(expr, sympy.Basic)


@pytest.mark.parametrize(
    "name, valid",
    [
        ("k1", True),
        ("_rateLaw1", True),
        ("A_B_2", True),
        ("__import__('os').system('id')", False),
        ("a + b", False),
        ("1abc", False),
        ("", False),
    ],
)
def test_is_valid_sbml_sid(name, valid):
    assert is_valid_sbml_sid(name) is valid
