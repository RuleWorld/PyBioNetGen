import os
import shutil
import subprocess

from bionetgen.core.exc import BNGParseError, BNGPerlError
from bionetgen.core.utils.logging import BNGLogger


class ActionList:
    """
    Class to store everything related to BioNetGen actions.
    This class stores information about the list of BNG actions, their
    arguments as well as their syntax information. The class also provides
    an argument parser using pyparsing.

    Usage: ActionList()

    Attributes
    ----------
    normal_types : list

    no_setter_syntax : list
        actions without => syntax
    square_braces : list
        actions that use [] syntax in them
    before_model : list
        actions that are supposed to come before the model
    possible_types : list
        the list of all possible actions
    arg_dict : dict
        dictionary that contains every argument of every action
    irregular_args : dict
        actions that have arguments that aren't simply arg=>val

    Methods
    ---------
    is_before_model : bool
        checks if a given action is supposed to come before `begin model`
    define_parser : None
        sets ActionList.action_parser to a pyparsing parser that's capable of
        splitting up any BNG action into parts
    """

    def __init__(self):
        self._init_action_types()
        self._init_arg_dict()
        self._init_irregular_args()
        self._init_positional_arity()

    def _init_action_types(self):
        # these are all the action types, categorized
        # by their argument syntax
        self.normal_types = [
            "generate_network",
            "generate_hybrid_model",
            "simulate",
            "simulate_ode",
            "simulate_ssa",
            "simulate_pla",
            "simulate_nf",
            "simulate_psa",
            "parameter_scan",
            "bifurcate",
            "readFile",
            "writeFile",
            "writeModel",
            "writeNetwork",
            "writeXML",
            "writeSBML",
            "writeMfile",
            "writeCPYfile",
            "writeMexfile",
            "writeMDL",
            "visualize",
        ]
        self.no_setter_syntax = [
            "setConcentration",
            "addConcentration",
            "setParameter",
            "quit",
            "setModelName",
            "substanceUnits",
            "version",
            "setOption",
        ]
        self.square_braces = [
            "saveConcentrations",
            "resetConcentrations",
            "resetParameters",
            "saveParameters",
        ]
        # remember what's written before models
        self.before_model = [
            "setModelName",
            "substanceUnits",
            "version",
            "setOption",
        ]
        self.possible_types = (
            self.normal_types + self.no_setter_syntax + self.square_braces
        )

    def _init_arg_dict(self):
        # Use dictionary to keep track of all possible args (and types?) for each action
        self.arg_dict = {}
        # arg_dict["action"] = ["arg1", "arg2", "etc."]
        # normal_types
        self.arg_dict["generate_network"] = [
            "prefix",
            "suffix",
            "verbose",
            "overwrite",
            "print_iter",
            "max_agg",
            "max_iter",
            "max_stoich",
            "check_iso",
            "TextReaction",
            "TextSpecies",
        ]
        self.arg_dict["generate_hybrid_model"] = [
            "prefix",
            "suffix",
            "verbose",
            "overwrite",
            "actions",
            "execute",
            "safe",
        ]
        self.arg_dict["simulate"] = [
            "prefix",
            "suffix",
            "verbose",
            "method",
            "argfile",
            "continue",
            "t_start",
            "t_end",
            "n_steps",
            "n_output_steps",
            "sample_times",
            "output_step_interval",
            "max_sim_steps",
            "stop_if",
            "print_on_stop",
            "print_end",
            "print_net",
            "save_progress",
            "print_CDAT",
            "print_functions",
            "netfile",
            "seed",
        ]
        self.arg_dict["simulate_ode"] = [
            "prefix",
            "suffix",
            "verbose",
            "argfile",
            "continue",
            "t_start",
            "t_end",
            "n_steps",
            "n_output_steps",
            "sample_times",
            "output_step_interval",
            "max_sim_steps",
            "stop_if",
            "print_on_stop",
            "print_end",
            "print_net",
            "save_progress",
            "print_CDAT",
            "print_functions",
            "netfile",
            "seed",
            "atol",
            "rtol",
            "sparse",
            "steady_state",
        ]
        self.arg_dict["simulate_ssa"] = [
            "prefix",
            "suffix",
            "verbose",
            "argfile",
            "continue",
            "t_start",
            "t_end",
            "n_steps",
            "n_output_steps",
            "sample_times",
            "output_step_interval",
            "max_sim_steps",
            "stop_if",
            "print_on_stop",
            "print_end",
            "print_net",
            "save_progress",
            "print_CDAT",
            "print_functions",
            "netfile",
            "seed",
        ]
        self.arg_dict["simulate_pla"] = [
            "prefix",
            "suffix",
            "verbose",
            "argfile",
            "continue",
            "t_start",
            "t_end",
            "n_steps",
            "n_output_steps",
            "sample_times",
            "output_step_interval",
            "max_sim_steps",
            "stop_if",
            "print_on_stop",
            "print_end",
            "print_net",
            "save_progress",
            "print_CDAT",
            "print_functions",
            "netfile",
            "seed",
            "pla_config",
            "pla_output",
        ]
        self.arg_dict["simulate_nf"] = [
            "prefix",
            "suffix",
            "verbose",
            "argfile",
            "continue",
            "t_start",
            "t_end",
            "n_steps",
            "n_output_steps",
            "sample_times",
            "output_step_interval",
            "max_sim_steps",
            "stop_if",
            "print_on_stop",
            "print_end",
            "print_net",
            "save_progress",
            "print_CDAT",
            "print_functions",
            "netfile",
            "seed",
            "complex",
            "nocslf",
            "notf",
            "binary_output",
            "gml",
            "equil",
            "get_final_state",
            "utl",
            "param",
        ]
        self.arg_dict["simulate_psa"] = [
            "prefix",
            "suffix",
            "verbose",
            "argfile",
            "continue",
            "t_start",
            "t_end",
            "n_steps",
            "n_output_steps",
            "sample_times",
            "output_step_interval",
            "max_sim_steps",
            "stop_if",
            "print_on_stop",
            "print_end",
            "print_net",
            "save_progress",
            "print_CDAT",
            "print_functions",
            "netfile",
            "seed",
            # Note: `poplevel` and `check_product_scale` are arguments for the `psa`
            # method which is not documented in the Google Spreadsheet specification
            # https://docs.google.com/spreadsheets/d/1Co0bPgMmOyAFxbYnGCmwKzoEsY2aUCMtJXQNpQCEUag/
            "poplevel",
            "check_product_scale",
        ]
        self.arg_dict["simulate"] = list(
            set(
                self.arg_dict["simulate"]
                + self.arg_dict["simulate_ode"]
                + self.arg_dict["simulate_ssa"]
                + self.arg_dict["simulate_pla"]
                + self.arg_dict["simulate_nf"]
                + self.arg_dict["simulate_psa"]
            )
        )
        self.arg_dict["parameter_scan"] = [
            "prefix",
            "suffix",
            "verbose",
            "method",
            "argfile",
            "continue",
            "t_start",
            "t_end",
            "n_steps",
            "n_output_steps",
            "sample_times",
            "output_step_interval",
            "max_sim_steps",
            "stop_if",
            "print_on_stop",
            "print_end",
            "print_net",
            "save_progress",
            "print_CDAT",
            "print_functions",
            "netfile",
            "seed",
            "parameter",
            "par_min",
            "par_max",
            "n_scan_pts",
            "log_scale",
            "par_scan_vals",
            "reset_conc",
        ]
        self.arg_dict["parameter_scan"] = list(
            set(self.arg_dict["parameter_scan"] + self.arg_dict["simulate"])
        )
        self.arg_dict["bifurcate"] = [
            "prefix",
            "suffix",
            "verbose",
            "method",
            "argfile",
            "continue",
            "t_start",
            "t_end",
            "n_steps",
            "n_output_steps",
            "sample_times",
            "output_step_interval",
            "max_sim_steps",
            "stop_if",
            "print_on_stop",
            "print_end",
            "print_net",
            "save_progress",
            "print_CDAT",
            "print_functions",
            "netfile",
            "seed",
            "parameter",
            "par_min",
            "par_max",
            "n_scan_pts",
            "log_scale",
            "par_scan_vals",
        ]
        self.arg_dict["bifurcate"] = list(
            set(self.arg_dict["bifurcate"] + self.arg_dict["parameter_scan"])
        )
        self.arg_dict["bifurcate"].remove("reset_conc")
        self.arg_dict["readFile"] = ["file", "blocks", "atomize", "skip_actions"]
        self.arg_dict["writeFile"] = [
            "format",
            "prefix",
            "suffix",
            "evaluate_expressions",
            "include_model",
            "include_network",
            "overwrite",
            "pretty_formatting",
            "TextReaction",
            "TextSpecies",
        ]
        self.arg_dict["writeModel"] = [
            "format",
            "prefix",
            "suffix",
            "evaluate_expressions",
            "include_model",
            "include_network",
            "overwrite",
            "pretty_formatting",
            "TextReaction",
            "TextSpecies",
        ]
        self.arg_dict["writeNetwork"] = [
            "format",
            "prefix",
            "suffix",
            "evaluate_expressions",
            "include_model",
            "include_network",
            "overwrite",
            "pretty_formatting",
            "TextReaction",
            "TextSpecies",
        ]
        self.arg_dict["writeXML"] = [
            "format",
            "prefix",
            "suffix",
            "evaluate_expressions",
            "include_model",
            "include_network",
            "overwrite",
            "pretty_formatting",
            "TextReaction",
            "TextSpecies",
        ]
        self.arg_dict["writeSBML"] = ["prefix", "suffix"]
        self.arg_dict["writeMfile"] = [
            "prefix",
            "suffix",
            "t_start",
            "t_end",
            "n_steps",
            "atol",
            "rtol",
            "max_step",
            "bdf",
            "maxOrder",
            "stats",
        ]
        self.arg_dict["writeCPYfile"] = [
            "prefix",
            "suffix",
            "t_start",
            "t_end",
            "n_steps",
            "atol",
            "rtol",
            "max_step",
            "bdf",
            "maxOrder",
            "stats",
        ]
        self.arg_dict["writeMexfile"] = [
            "prefix",
            "suffix",
            "t_start",
            "t_end",
            "n_steps",
            "atol",
            "rtol",
            "max_step",
            "max_num_steps",
            "max_err_test_fails",
            "max_conv_fails",
            "stiff",
            "sparse",
        ]
        self.arg_dict["writeMDL"] = ["prefix", "suffix"]
        self.arg_dict["visualize"] = [
            "type",
            "help",
            "suffix",
            "each",
            "background",
            "groups",
            "collapse",
            "filter",
            "level",
            "textonly",
            "opts",
            "ruleNames",
        ]
        # no_setter_syntax
        self.arg_dict["setConcentration"] = []
        self.arg_dict["addConcentration"] = []
        self.arg_dict["setParameter"] = []
        self.arg_dict["saveParameters"] = []
        self.arg_dict["quit"] = None
        self.arg_dict["setModelName"] = []
        self.arg_dict["substanceUnits"] = []
        self.arg_dict["version"] = []
        self.arg_dict["setOption"] = []
        # square_braces
        self.arg_dict["saveConcentrations"] = []
        self.arg_dict["resetConcentrations"] = []
        self.arg_dict["resetParameters"] = []

    def _init_irregular_args(self):
        # irregular arg types
        self.irregular_args = {}
        self.irregular_args["max_stoich"] = "dict"
        self.irregular_args["actions"] = "list"
        self.irregular_args["sample_times"] = "list"
        self.irregular_args["par_scan_vals"] = "list"
        self.irregular_args["blocks"] = "list"
        self.irregular_args["opts"] = "list"

    def _init_positional_arity(self):
        # Expected positional arity (min, max) for actions whose arguments
        # are positional rather than `name=>value` keyword pairs. `max=None`
        # means unbounded. Actions absent from this table are treated as
        # variable-arity (`(0, None)`).
        self.positional_arity = {
            # no_setter_syntax
            "quit": (0, 0),
            "setModelName": (1, 1),
            "substanceUnits": (0, 1),
            "version": (0, 1),
            "setOption": (2, 2),
            "setConcentration": (2, 2),
            "addConcentration": (2, 2),
            "setParameter": (2, 2),
            # square_braces — list of zero or more entries
            "saveConcentrations": (0, None),
            "resetConcentrations": (0, None),
            "saveParameters": (0, None),
            "resetParameters": (0, None),
        }

    def is_before_model(self, action_name):
        if action_name in self.before_model:
            return True
        return False

    def validate_action(self, action_type, action_args):
        """
        Centralized schema check shared by parse-time construction
        (BNGParser) and direct construction (Action.__init__). Raises
        BNGParseError on any inconsistency.

        Positional actions (no_setter_syntax / square_braces) store their
        arguments as a dict whose keys are the literal positional values
        and whose values are None — this canonical shape matches what the
        parser emits and is what gen_string serializes back out.
        """
        if action_type not in self.possible_types:
            raise BNGParseError(message=f"Action type {action_type} not recognized!")

        if not isinstance(action_args, dict):
            raise BNGParseError(
                message=(
                    f"Action {action_type} arguments must be a dict, "
                    f"got {type(action_args).__name__}"
                )
            )

        if action_type in self.normal_types:
            valid = self.arg_dict.get(action_type)
            if valid is None:
                if len(action_args) > 0:
                    raise BNGParseError(
                        message=(f"Action {action_type} does not take arguments")
                    )
                return
            if len(valid) > 0:
                for arg_name in action_args:
                    if arg_name not in valid:
                        raise BNGParseError(
                            message=(
                                f"Action argument {arg_name} not recognized "
                                f"for action {action_type}!"
                            )
                        )
            return

        # Positional path covers no_setter_syntax and square_braces.
        for arg_name, arg_value in action_args.items():
            if arg_value is not None:
                raise BNGParseError(
                    message=(
                        f"Action {action_type} is positional; pass each "
                        f"value as a dict key mapped to None (got "
                        f"{arg_name!r}={arg_value!r}). For example: "
                        f"{{'\"A()\"': None, '100': None}}."
                    )
                )

        mn, mx = self.positional_arity.get(action_type, (0, None))
        n = len(action_args)
        if n < mn or (mx is not None and n > mx):
            if mn == mx:
                expected = f"exactly {mn}"
            elif mx is None:
                expected = f"at least {mn}"
            else:
                expected = f"between {mn} and {mx}"
            raise BNGParseError(
                message=(
                    f"Action {action_type} expects {expected} positional "
                    f"argument(s); got {n}."
                )
            )

    def define_parser(self):
        ## Define action grammar
        import pyparsing as pp

        #
        base_name = pp.Word(pp.alphas, pp.alphanums + "_")
        action_name = base_name
        #
        dquote_word = pp.dblQuotedString
        squote_word = pp.sglQuotedString
        quote_word = dquote_word ^ squote_word
        # all action argument types
        list_arg = "[" + pp.Optional(pp.delimitedList(quote_word)) + "]"
        #
        arg_type_bool = pp.Word("0") ^ pp.Word("1")
        arg_type_int = pp.Word(pp.nums)
        arg_type_float = pp.Word(pp.nums + ".")
        arg_type_expr = pp.Word(
            pp.nums + "." + "+" + "-" + "e" + "E" + "(" + ")" + "/" + "*" + "^"
        )
        # Match BNG2.pl/Perl list syntax: elements may be quoted strings or
        # numeric expressions including scientific notation (arg_type_expr
        # covers e/E and +/-), an empty list `[]` is allowed, and a single
        # trailing comma `[1,2,]` is tolerated. arg_type_float only spans
        # digits and '.', so it rejected `2.3e-10`; delimitedList rejected the
        # trailing comma — both are valid Perl that BNG2.pl runs (issue #110).
        arg_type_list = (
            "["
            + pp.Optional(pp.delimitedList(quote_word ^ arg_type_expr))
            + pp.Optional(",")
            + "]"
        )
        arg_type_string = quote_word
        #
        # BNGL/Perl `=>` auto-quotes its left operand, so dict keys
        # may be either bareword (max_stoich=>{R=>6}) or quoted
        # (max_stoich=>{"R"=>6}). Accept both.
        curly_arg_token = (
            (base_name ^ quote_word ^ pp.Literal("0")) + "=>" + arg_type_int
        )
        arg_type_curly = "{" + pp.Optional(pp.delimitedList(curly_arg_token)) + "}"
        arg_types = (
            arg_type_bool
            ^ arg_type_int
            ^ arg_type_float
            ^ arg_type_list
            ^ arg_type_string
            ^ arg_type_curly
            ^ arg_type_expr
        )
        #
        one_arg = quote_word
        two_arg = quote_word + "," + (arg_type_expr ^ quote_word)
        #
        single_arg = base_name + "=>" + arg_types
        #
        reg_arg_full = "{" + pp.Optional(pp.delimitedList(single_arg)) + "}"
        #
        reg_action_tk = (
            action_name + "(" + reg_arg_full + ")" + pp.Optional(";") + pp.stringEnd
        )
        two_arg_action_tk = (
            action_name
            + "("
            + quote_word
            + ","
            + pp.SkipTo(")" + pp.Optional(";") + pp.stringEnd)
            + ")"
            + pp.Optional(";")
            + pp.stringEnd
        )
        one_arg_action_tk = (
            action_name
            + "("
            + pp.Optional(one_arg)
            + ")"
            + pp.Optional(";")
            + pp.stringEnd
        )
        list_arg_action_tk = (
            action_name + "(" + list_arg + ")" + pp.Optional(";") + pp.stringEnd
        )
        full_action_tk = (
            reg_action_tk ^ list_arg_action_tk ^ two_arg_action_tk ^ one_arg_action_tk
        )
        ## Action grammar done
        self.action_parser = full_action_tk


def find_BNG_path(BNGPATH=None):
    """
    A simple function finds the path to BNG2.pl from
    * Environment variable
    * Assuming it's under PATH
    * Given optional path as argument

    Usage: test_bngexec(path)
           test_bngexec()

    Arguments
    ---------
    BNGPATH : str
        (optional) path to the folder that contains BNG2.pl
    """

    def _try_path(candidate_path):
        if candidate_path is None:
            return None
        # candidate can be either a directory or a direct path to BNG2.pl
        if os.path.basename(candidate_path).lower() == "bng2.pl":
            candidate_dir = os.path.dirname(candidate_path)
            candidate_exec = candidate_path
        else:
            candidate_dir = candidate_path
            candidate_exec = os.path.join(candidate_path, "BNG2.pl")
        if test_bngexec(candidate_exec):
            return candidate_dir, candidate_exec
        return None

    # 1) Prefer explicit argument
    tried = []
    if BNGPATH is not None:
        tried.append(BNGPATH)
        hit = _try_path(BNGPATH)
        if hit is not None:
            return hit

    # 2) Environment variable
    env_path = os.environ.get("BNGPATH")
    if env_path:
        tried.append(env_path)
        hit = _try_path(env_path)
        if hit is not None:
            return hit

    # 3) On PATH
    bng_on_path = shutil.which("BNG2.pl")
    if bng_on_path:
        tried.append(bng_on_path)
        hit = _try_path(bng_on_path)
        if hit is not None:
            os.environ["BNGPATH"] = hit[0]
            return hit

    # If we get here, BNG2.pl is not available. Some users may only need
    # basic BNGL parsing behavior and may not have BioNetGen installed.
    # Return (None, None) so callers can either raise a clearer error or
    # fall back to a minimal in-Python parse.
    return None, None


def test_perl(app=None, perl_path=None):
    """
    Test if perl is working

    Arguments
    ---------
    perl_path : str
        (optional) path to the folder that contains perl
    """
    logger = BNGLogger(app=app)
    logger.debug("Checking if perl is installed.", loc=f"{__file__} : test_perl()")
    # find path to perl binary
    if perl_path is None:
        perl_path = shutil.which("perl")
    if perl_path is None:
        raise BNGPerlError
    # check if perl is actually working
    command = [perl_path, "-v"]
    rc, _ = run_command(command)
    if rc != 0:
        raise BNGPerlError


def test_bngexec(bngexec):
    """
    A simple function that test if BNG2.pl given runs

    Usage: test_bngexec(path)

    Arguments
    ---------
    bngexec : str
        path to BNG2.pl to test
    """
    command = ["perl", bngexec]
    rc, _ = run_command(command)
    if rc == 0:
        return True
    else:
        return False


def run_command(command, suppress=True, timeout=None, cwd=None):
    """
    A convenience function to run a given command. The command should be
    given as a list of values e.g. ['command', 'arg1', 'arg2'] etc.

    Suppress kwarg suppresses all output from the command and timeout kwarg
    allows you to set a time period in seconds after which the command will
    be killed.
    """
    if timeout is not None:
        # Always capture stdout/stderr — this lets callers (notably BNGCLI)
        # surface BNG2.pl's error tail in BNGRunError when the command
        # fails. With timeout set, subprocess.run buffers all output
        # anyway, so suppress=True vs False makes no behavioral difference
        # for the user during the run.
        rc = subprocess.run(
            command,
            timeout=timeout,
            capture_output=True,
            cwd=cwd,
        )
        return rc.returncode, rc
    else:
        if suppress:
            process = subprocess.Popen(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                bufsize=-1,
                cwd=cwd,
            )
            rc = process.wait()
            return rc, process
        else:
            process = subprocess.Popen(
                command, stdout=subprocess.PIPE, encoding="utf8", cwd=cwd
            )
            out = []
            while True:
                output = process.stdout.readline()
                if output == "" and process.poll() is not None:
                    break
                if output:
                    o = output.strip()
                    out.append(o)
                    # print(o) # Removed to avoid bottleneck in tests
            rc = process.wait()
            return rc, out
