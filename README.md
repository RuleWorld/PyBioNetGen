<img src="docs/source/assets/pybionetgen-readme-card.png" alt="PyBioNetGen" width="480">

# A simple CLI for BioNetGen 

> [!NOTE]
> **Maintenance mode (bug fixes only):** Active feature development has moved to [BioNetGen 3 (`RuleWorld/BNG3`)](https://github.com/RuleWorld/BNG3). This repository accepts **bug reports and bug-fix pull requests only**; please submit feature requests and new development proposals in [RuleWorld/BNG3](https://github.com/RuleWorld/BNG3/issues).

[![BNG CLI build status](https://github.com/RuleWorld/PyBioNetGen/actions/workflows/ci.yml/badge.svg)](https://github.com/RuleWorld/PyBioNetGen/actions/workflows/ci.yml)
[![Open in Remote - Containers](https://img.shields.io/static/v1?label=Remote%20-%20Containers&message=Open&color=blue&logo=visualstudiocode)](https://vscode.dev/redirect?url=vscode://ms-vscode-remote.remote-containers/cloneInVolume?url=https://github.com/RuleWorld/PyBioNetGen)
[![Documentation Status](https://readthedocs.org/projects/pybionetgen/badge/?version=latest)](https://pybionetgen.readthedocs.io/en/latest/?badge=latest)
[![Downloads](https://static.pepy.tech/badge/bionetgen)](https://pepy.tech/project/bionetgen)
[![Downloads](https://static.pepy.tech/badge/bionetgen/week)](https://pepy.tech/project/bionetgen)

This is a simple CLI and a library for [BioNetGen modeling language](http://bionetgen.org/). PyBioNetGen also includes a heavily updated version of [Atomizer](https://github.com/RuleWorld/atomizer) which allows for conversion of models written in [Systems Biology Markup Language (SBML)](https://synonym.caltech.edu/) into BioNetGen language (BNGL) format. 

Please see the [documentation](https://pybionetgen.readthedocs.io/en/latest/) to learn how to use PyBioNetGen. 

## Installation

You will need both python (3.7 and above) and perl installed. Once both are available you can use the following pip command to install the package

```
$ pip install bionetgen
```

### Optional: in-process simulation with BNGsim

PyBioNetGen can optionally use [BNGsim](https://github.com/RuleWorld/bngsim) as an in-process simulation engine (ODE/SSA/NFsim, multi-format input). This is fully opt-in: if BNGsim is not installed, every simulation uses the existing subprocess `BNG2.pl` path and behavior is unchanged. BNGsim is never a required dependency.

BNGsim is a compiled extension and is not on PyPI yet, so `pip install bionetgen[bngsim]` will not resolve until it is published. To try it now, install a prebuilt wheel from the [release assets](https://github.com/wshlavacek/PyBioNetGen/releases/tag/bngsim-wheels-0.9.10) (macOS / Python 3.12; build from source on other platforms). PyBioNetGen requires BNGsim `0.9.10` or newer. Set `BIONETGEN_NO_BNGSIM=1` to force the legacy subprocess path even when BNGsim is installed. See the [BNGsim documentation page](https://pybionetgen.readthedocs.io/en/latest/bngsim.html) for details.

### Features 

PyBioNetGen comes with a command line interface (CLI), based on [cement framework](https://builtoncement.com/), as well as a functional library that can be imported. The CLI can be used to run BNGL models, generate Jupyter notebooks and do rudimentary plotting. 

The library side provides a simple BNGL model runner as well as a model object that can be manipulated and used to get libRoadRunner simulators for the model. 

PyBioNetGen also includes a heavily updated version of [Atomizer](https://github.com/RuleWorld/atomizer) which allows for conversion of SBML models into BNGL format. Atomizer can also be used to automatically try to infer the internal structure of SBML species during the conversion, see [here](https://pybionetgen.readthedocs.io/en/latest/atomizer.html) for more information. Please note that this version of Atomizer is the main supported version and the version distributed with BioNetGen will eventually be deprecated. 

The model object requires a system call to BioNetGen so the initialization can be relatively costly, in case you would like to use it for parallel applications, use the [libRoadRunner](http://libroadrunner.org/) simulator instead, unless you are doing NFSim simulations.

### Usage 

Sample CLI usage

```
$ bionetgen -h # help on every subcommand
$ bionetgen run -h # help on run subcommand
$ bionetgen run -i mymodel.bngl -o output_folder # this runs the model in output_folder
```

Sample library usage

```
import bionetgen 

ret = bionetgen.run("/path/to/mymodel.bngl", out="/path/to/output/folder")
# out keyword is optional, if not given, 
# generated files will be deleted after running
res = ret.results['mymodel']
# res will be a numpy record array of your gdat results

model = bionetgen.bngmodel("/path/to/mymodel.bngl")
# model will be a python object that contains all model information
print(model.parameters) # this will print only the parameter block in BNGL format
print(model) # this will print the entire BNGL
model.parameters.k = 1 # setting parameter k to 1
with open("new_model.bngl", "w") as f:
    f.write(str(model)) # writes the changed model to new_model file

# this will give you a libRoadRunner instance of the model
librr_sim = model.setup_simulator()
```

You can find more tutorials [here](https://pybionetgen.readthedocs.io/en/latest/tutorials.html).

### Online Tools (runBioSimulations)

You can also validate, introspect, and execute BNGL models online via [runBioSimulations](https://run.biosimulations.org/), which builds on PyBioNetGen:

- [Validate a BNGL model](https://run.biosimulations.org/utils/validate-model)
- [Create a simulation project](https://run.biosimulations.org/create)
- [Run a simulation online](https://run.biosimulations.org/run)

### Environment Setup

The following demonstrates setting up and working with a development environment:

```
### create a virtualenv for development

$ make virtualenv

$ source env/bin/activate


### run bionetgen cli application

$ bionetgen --help


### run pytest / coverage

$ make test
```

### Docker

Included is a basic `Dockerfile` for building and distributing `BioNetGen CLI`,
and can be built with the included `make` helper:

```
$ make docker

$ docker run -it bionetgen --help
```

### Publishing to PyPI

You can use `make dist` command to make the distribution and push to PyPI with

```
python -m twine upload dist/*
```

You'll need to have a PyPI API token created, see [here](https://packaging.python.org/tutorials/packaging-projects/) for more information. 
