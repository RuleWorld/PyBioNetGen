import platform, os, shutil, subprocess
from cement import init_defaults
from cement.utils.version import get_version_banner
from .version import get_version


def get_nfsim_version(bngpath=None):
    """Return the version string reported by the bundled or PATH NFsim binary."""
    candidates = []
    if bngpath:
        candidates.extend(
            [
                os.path.join(bngpath, "bin", "NFsim"),
                os.path.join(bngpath, "bin", "NFsim.exe"),
                os.path.join(bngpath, "NFsim"),
                os.path.join(bngpath, "NFsim.exe"),
            ]
        )
    on_path = shutil.which("NFsim")
    if on_path:
        candidates.append(on_path)

    nfsim_bin = next((p for p in candidates if p and os.path.isfile(p)), None)
    if nfsim_bin is None:
        return "not found"

    try:
        proc = subprocess.run(
            [nfsim_bin, "-v"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=5,
        )
        for line in (proc.stdout or "").splitlines():
            stripped = line.strip()
            if stripped:
                return stripped
    except Exception:
        pass
    return "UNKNOWN"


def get_latest_bng_version():
    """
    Pulls the currently used BNG version from assets/BNGVERSION file
    """
    # get the version tag for the BNG version used
    libpath = os.path.abspath(__file__)
    libpath = libpath.split(os.path.sep)
    verpath = os.path.sep.join(libpath[:-2] + ["assets", "BNGVERSION"])
    if os.path.isfile(verpath):
        with open(verpath) as f:
            tag = f.read()
        return tag
    else:
        return "UNKNOWN"


class BNGDefaults:
    """
    A class to define the default configuration for cement apps

    Attributes
    ----------
    system : str
        the name of the OS that's running the app
    bng_name : str
        OS appropriate name of the BNG folder
    bng_path : str
        full absolute path to the BNG folder
    lib_path : str
        path to CLI library
    stdout : str
        the name of the subprocess attribute to pass stdout to
    stderr : str
        the name of the subprocess attribute to pass stderr to
    config : dict
        dictionary containing the application defaults
    banner : str
        app banner that gets printed when ran with -v
    """

    def __init__(self):
        # determine what bng we are using
        system = platform.system()
        if system == "Linux":
            bng_name = "bng-linux"
        elif system == "Windows":
            bng_name = "bng-win"
        elif system == "Darwin":
            bng_name = "bng-mac"
        # set attributes
        self.system = system
        self.bng_name = bng_name
        # configuration defaults
        CONFIG = init_defaults("bionetgen")
        lib_path = os.path.dirname(__file__)
        lib_path = os.path.split(lib_path)[0]
        CONFIG["bionetgen"]["bngpath"] = os.path.join(lib_path, bng_name)
        # notebook
        CONFIG["bionetgen"]["notebook"] = {}
        CONFIG["bionetgen"]["notebook"]["path"] = os.path.join(
            lib_path, "assets", "bionetgen.ipynb"
        )
        CONFIG["bionetgen"]["notebook"]["template"] = os.path.join(
            lib_path, "assets", "bionetgen-temp.ipynb"
        )
        CONFIG["bionetgen"]["notebook"]["name"] = "bng-notebook.ipynb"
        # cvode paths
        CONFIG["bionetgen"]["cvode_lib"] = None
        CONFIG["bionetgen"]["cvode_include"] = None
        # set attributes
        self.bng_path = os.path.join(lib_path, bng_name)
        self.lib_path = lib_path
        # version banner
        VERSION_BANNER = """BioNetGen simple command line interface {}\nBioNetGen version: {}\nNFsim version: {}\n{}
        """.format(
            get_version(),
            get_latest_bng_version(),
            get_nfsim_version(self.bng_path),
            get_version_banner(),
        )
        # set attributes
        self.banner = VERSION_BANNER
        # stdout
        CONFIG["bionetgen"]["stdout"] = "PIPE"
        CONFIG["bionetgen"]["stderr"] = "STDOUT"
        self.stdout = subprocess.PIPE
        self.stderr = subprocess.PIPE
        self.config = CONFIG


defaults = BNGDefaults()
