from setuptools import setup, find_packages
import sys, os, json, urllib, subprocess
import shutil, tarfile, zipfile


# Utility function for Mac idiosyncracy
def get_folder(arch):
    for fname in arch.getnames():
        if fname.startswith("._"):
            continue
        else:
            break
    print(fname)
    return fname


def is_within_directory(directory, target):
    abs_directory = os.path.abspath(directory)
    abs_target = os.path.abspath(target)
    prefix = os.path.commonpath([abs_directory, abs_target])
    return prefix == abs_directory


def safe_extract(tar, path=".", members=None, *, numeric_owner=False):
    for member in tar.getmembers():
        member_path = os.path.join(path, member.name)
        if not is_within_directory(path, member_path):
            raise Exception("Attempted Path Traversal in Tar File")
    if sys.version_info >= (3, 12):
        tar.extractall(path, members, numeric_owner=numeric_owner, filter="data")
    else:
        tar.extractall(path, members, numeric_owner=numeric_owner)


subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy"])
import urllib.request
import itertools as itt

with open(os.path.join(*["bionetgen", "assets", "VERSION"]), "r") as f:
    vfile = f.read()
VERSION = ".".join(vfile.split()[:3])

#### BNG DOWNLOAD START ####
# Handle BNG download and inclusion

# get re-downloaded json to avoid GH rate exceeded issues
# with testing and/or multiple people installing
# within the same hour
ghapi_plist = ["bionetgen", "assets", "ghapi.json"]
with open(os.path.join(*ghapi_plist), "r") as f:
    rls_json = json.load(f)
# write BNG version tag to use later in banner
bng_version_tag = rls_json["tag_name"]
with open("bionetgen/assets/BNGVERSION", "w") as f:
    f.write(bng_version_tag)
# get assets
assets = rls_json["assets"]
for asset in assets:
    browser_url = asset["browser_download_url"]
    if "linux" in browser_url:
        linux_url = browser_url
    elif "mac" in browser_url:
        mac_url = browser_url
    elif (
        ("win" in browser_url and "tgz" in browser_url)
        or ("win" in browser_url and "tar.gz" in browser_url)
        or ("win" in browser_url and "zip" in browser_url)
    ):
        windows_url = browser_url

# next download and place the appropriate files

bng_downloaded = False
for iurl, bng_url in enumerate([linux_url, mac_url, windows_url]):
    # this lists the stuff in bng distribution
    # to move in our python package
    if iurl < 2:
        to_move = [
            ["BNG2.pl"],
            ["bin", "NFsim"],
            ["bin", "run_network"],
            # JRF: not needed?
            ["bin", "sundials-config"],
            ["Perl2"],
            ["VERSION"],
        ]
    elif iurl == 2:
        to_move = [
            ["BNG2.pl"],
            ["bin", "NFsim.exe"],
            ["bin", "run_network.exe"],
            # JRF: not needed?
            ["bin", "sundials-config"],
            ["Perl2"],
            ["VERSION"],
        ]
    # import file and download libraries
    ext = bng_url.split(".")[-1]
    fname = "bng.{}".format(ext)
    # download bng distro
    print(bng_url, fname)
    urllib.request.urlretrieve(bng_url, fname)
    # file extension dependent actions, tar for
    # mac and linux, zip for windows
    if iurl < 2:
        # if "tgz" == ext or "gz" == etx:
        bng_arch = tarfile.open(fname)
        # Find containing folder of the archive.
        # On macs may need to skip first item because
        # filesystem makes shadow files with `._` prepended.
        fold_name = get_folder(bng_arch)
        safe_extract(bng_arch)
        # make sure bionetgen/bng exists
        if iurl == 0:
            bng_path_to_move = "bionetgen/bng-linux"
        elif iurl == 1:
            bng_path_to_move = "bionetgen/bng-mac"

        if os.path.isdir(bng_path_to_move):
            shutil.rmtree(bng_path_to_move)
        os.mkdir(bng_path_to_move)
        os.mkdir(os.path.join(bng_path_to_move, "bin"))
        # move items in
        for item in to_move:
            item_list = [fold_name] + item
            item_path = list(
                itt.accumulate(item_list, lambda x, y: os.path.join(x, y))
            )[-1]
            to_move_item = [bng_path_to_move] + item
            to_move_path = list(
                itt.accumulate(to_move_item, lambda x, y: os.path.join(x, y))
            )[-1]
            shutil.move(item_path, to_move_path)
        # we got bionetgen in
        bng_downloaded = True
        # Done unpacking, remove useless files
        bng_arch.close()
        os.remove(fname)
        shutil.rmtree(fold_name)
    if iurl == 2:
        if fname.endswith(".zip"):
            bng_arch = zipfile.ZipFile(fname)
            fold_name = bng_arch.namelist()[0].split("/")[0]
            bng_arch.extractall()
        else:
            bng_arch = tarfile.open(fname)
            fold_name = get_folder(bng_arch)
            safe_extract(bng_arch)
        # bng folder
        if iurl == 2:
            bng_path_to_move = "bionetgen/bng-win"

        if os.path.isdir(bng_path_to_move):
            shutil.rmtree(bng_path_to_move)
        os.mkdir(bng_path_to_move)
        os.mkdir(os.path.join(bng_path_to_move, "bin"))
        # move items in
        for item in to_move:
            item_list = [fold_name] + item
            item_path = list(
                itt.accumulate(item_list, lambda x, y: os.path.join(x, y))
            )[-1]
            to_move_item = [bng_path_to_move] + item[:-1]
            to_move_path = list(
                itt.accumulate(to_move_item, lambda x, y: os.path.join(x, y))
            )[-1]
            shutil.move(item_path, to_move_path)
        # Copy all bundled runtime DLLs (e.g. cygwin1.dll, cygstdc++-6.dll,
        # cyggcc_s-seh-1.dll, cygiconv-2.dll, cygintl-8.dll, cygz*.dll).
        src_bin = os.path.join(fold_name, "bin")
        for dll_name in sorted(os.listdir(src_bin)):
            if dll_name.lower().endswith(".dll"):
                shutil.move(
                    os.path.join(src_bin, dll_name),
                    os.path.join(bng_path_to_move, "bin", dll_name),
                )
        # we got bionetgen in
        bng_downloaded = True
        # Done unpacking, remove useless files
        bng_arch.close()
        os.remove(fname)
        shutil.rmtree(fold_name)

if bng_downloaded:
    # only add if not there
    manifest_path = "MANIFEST.in"
    manifest_lines = []
    if os.path.isfile(manifest_path):
        with open(manifest_path, "r") as f:
            manifest_lines = f.readlines()

    with open(manifest_path, "a") as f:
        for line in [
            "recursive-include bionetgen/bng-linux *\n",
            "recursive-include bionetgen/bng-mac *\n",
            "recursive-include bionetgen/bng-win *\n",
        ]:
            if line not in manifest_lines:
                f.write(line)
#### BNG DOWNLOAD DONE ####

with open("README.md", "r") as f:
    LONG_DESCRIPTION = f.read()

setup(
    name="bionetgen",
    version=VERSION,
    description="A simple CLI and library for the BioNetGen modeling language",
    long_description=LONG_DESCRIPTION,
    long_description_content_type="text/markdown",
    author="Ali Sinan Saglam, Alex DiBiasi, and James R. Faeder",
    author_email="bionetgen.main@gmail.com",
    url="https://github.com/RuleWorld/PyBioNetGen",
    license="MIT",
    packages=find_packages(exclude=["ez_setup", "tests*"]),
    package_data={"bionetgen": ["bng*/*", "assets/*"]},
    zip_safe=False,
    include_package_data=True,
    entry_points="""
        [console_scripts]
        bionetgen = bionetgen.main:main
    """,
    install_requires=[
        "cement",
        "nbopen",
        "numpy",
        "pyyaml",
        "colorlog",
        "xmltodict",
        "seaborn",
        "libroadrunner",
        "sympy",
        "lxml",
        "networkx",
        "python-libsbml",
        "pylru",
        "pyparsing",
        "packaging",
        "defusedxml",
    ],
    # bngsim is an OPTIONAL in-process simulation engine. It is never a hard
    # dependency: absent it, the bridge transparently falls back to the
    # subprocess BNG2.pl path (see core/tools/bngsim_bridge.py). The extra is
    # provided for discoverability and pins the version floor that matches
    # MINIMUM_BNGSIM_VERSION in the bridge. (bngsim is not yet on PyPI, so
    # `pip install bionetgen[bngsim]` will not resolve until it is published.)
    extras_require={
        "bngsim": ["bngsim>=0.9.10"],
    },
)
