try:
    from typing import OrderedDict
except ImportError:
    from collections import OrderedDict
from bionetgen.core.utils.logging import BNGLogger
from bionetgen.core.utils.safe_expr import fold_numeric
from .structs import Parameter, Compartment, Observable
from .structs import MoleculeType, Species, Function
from .structs import Rule, Action
from .structs import EnergyPattern, PopulationMap
from bionetgen.core.utils.utils import ActionList
import keyword

# this import fails on some python versions
try:
    from typing import OrderedDict
except ImportError:
    from collections import OrderedDict

logger = BNGLogger()


###### BLOCK OBJECTS ######
class ModelBlock:
    """
    Base block object that will be used for each block in the model.

    These objects will implement the following python internal functions
    to make them feel more natural in a python environment:
        __str__, __repr__, __len__, __getitem__, __setitem__,
        __delitem__, __iter__, __contains__

    Attributes
    ----------
    name : str
        Name of the block which will be used to write the BNGL text
    comment : (str, str)
        comment at the begin {block} or end {block} statements, tuple
    items : OrderedDict
        all the model objects in the block
    _changes : OrderedDict
        a dictionary to keep track of all the changes done in a block
        after it is originally created
    _recompile : bool
        computed property indicating whether the block or any of its items
        have pending changes requiring recompilation.

    Methods
    -------
    reset_compilation_tags()
        resets _recompile and _changes tags for the block
    add_item((name,value))
        sets self.item[name] = value to add a particular model object
        into a block
    add_items(item_list)
        loops over every element in the list and uses add_item on it
    gen_string()
        for every block this method generates the BNGL string of the
        block. it has to be overwritten for each block.
    """

    def __init__(self) -> None:
        self.name = "ModelBlock"
        self.comment = (None, None)
        self._changes_dict = OrderedDict()
        self._recompile_val = False
        self.items = OrderedDict()

    @property
    def _changes(self):
        c = OrderedDict()
        if hasattr(self, "_changes_dict"):
            c.update(self._changes_dict)
        iterator = self.items.values() if isinstance(self.items, dict) else self.items
        for item in iterator:
            if hasattr(item, "_changes") and item._changes:
                name = getattr(item, "name", getattr(item, "type", str(item)))
                c[name] = item._changes
        return c

    @property
    def _recompile(self):
        if bool(self._changes):
            return True
        if hasattr(self, "_recompile_val") and self._recompile_val:
            return True
        iterator = self.items.values() if isinstance(self.items, dict) else self.items
        for item in iterator:
            if hasattr(item, "_recompile") and item._recompile:
                return True
        return False

    def __str__(self) -> str:
        return self.gen_string()

    def __len__(self) -> int:
        return len(self.items)

    def __repr__(self) -> str:
        # overwrites what the class representation
        # shows the items in the model block in
        # say ipython
        repr_str = "{} block with {} item(s): {}".format(
            self.name, len(self.items), list([i.name for i in self.items.values()])
        )
        return repr_str

    def __getitem__(self, key):
        if isinstance(key, int):
            # get the item in order
            return list(self.items)[key]
        return self.items[key]

    def __setitem__(self, key, value) -> None:
        self.items[key] = value

    def __delitem__(self, key) -> None:
        self.items.pop(key)

    def __iter__(self):
        return iter(self.items)

    def __contains__(self, key) -> bool:
        return key in self.items

    def _set_item_attribute(
        self,
        name,
        value,
        *,
        item_cls,
        str_field,
        label,
        float_field=None,
        set_write_expr=False,
        existing_label=None,
    ) -> None:
        """Shared attribute-setter for named items in ModelBlock subclasses."""
        if not (hasattr(self, "items") and name in self.items):
            self.__dict__[name] = value
            return

        changed = False
        item = self.items[name]
        if isinstance(value, item_cls):
            changed = True
            self.items[name] = value
        elif isinstance(value, str):
            if item[str_field] != value:
                changed = True
                item[str_field] = value
                if set_write_expr:
                    item.write_expr = True
        elif float_field is not None:
            try:
                new_value = float(value)
            except (TypeError, ValueError):
                logger.warning(
                    "Unable to set {} {!r} to {!r}; keeping existing {} {!r}".format(
                        label,
                        item["name"],
                        value,
                        existing_label or float_field,
                        item[float_field],
                    ),
                    loc=f"{__file__} : {type(self).__name__}.__setattr__()",
                )
            else:
                if item[float_field] != new_value:
                    changed = True
                    item[float_field] = new_value
                    if set_write_expr:
                        item.write_expr = False
                    value = new_value
        else:
            logger.warning(
                "Unable to set {} {!r} to {!r}; keeping existing {} {!r}".format(
                    label,
                    item["name"],
                    value,
                    existing_label or label,
                    item["name"],
                ),
                loc=f"{__file__} : {type(self).__name__}.__setattr__()",
            )

        if changed:
            self._changes_dict[name] = value
            self.__dict__[name] = value

    def __setattr__(self, name, value) -> None:
        changed = False
        if hasattr(self, "items"):
            if name in self.items:
                try:
                    new_value = float(value)
                except (TypeError, ValueError):
                    self.items[name] = value
                else:
                    changed = True
                    self.items[name] = new_value
                if changed:
                    self._changes_dict[name] = new_value
                    self.__dict__[name] = new_value
        else:
            self.__dict__[name] = value

    def gen_string(self) -> str:
        """
        Generates the string for the block from the object.
        """
        # each block can have a comment at the start
        if self.comment[0] is not None:
            block_lines = ["\nbegin {} #{}".format(self.name, self.comment[0])]
        else:
            block_lines = ["\nbegin {}".format(self.name)]
        # now we just loop over lines
        for item in self.items.values():
            block_lines.append(item.print_line())
        # each block can have a comment at the start
        if self.comment[1] is not None:
            block_lines.append("end {} #{}\n".format(self.name, self.comment[1]))
        else:
            block_lines.append("end {}\n".format(self.name))
        # join everything with new lines
        return "\n".join(block_lines)

    def reset_compilation_tags(self) -> None:
        """
        Resets the change history for this block.
        """
        iterator = self.items.values() if isinstance(self.items, dict) else self.items
        for item in iterator:
            if hasattr(item, "_recompile"):
                item._recompile = False
            if hasattr(item, "_changes"):
                item._changes = OrderedDict()
        self._changes_dict = OrderedDict()
        self._recompile_val = False

    def add_item(self, item_tpl) -> None:
        """
        Adds an item to the block from the item tuple given.
        Exact mechanism is slightly different for each block.
        """
        try:
            name, value = item_tpl
        except ValueError:
            raise ValueError(f"Item must be a 2-tuple (name, value), got {item_tpl}")
        except TypeError:
            raise TypeError(
                f"Item must be an iterable of length 2 (name, value), got {type(item_tpl)}"
            )

        if hasattr(value, "value") and isinstance(value.value, str):
            value.value = fold_numeric(value.value)
        # allow for empty addition, uses index
        if name is None:
            name = len(self.items)
        # set the line
        self.items[name] = value
        # if the name is a string, try adding as an attribute
        set_attr = False
        if (
            isinstance(name, str)
            and name.isidentifier()
            and not keyword.iskeyword(name)
        ):
            if not hasattr(self.__class__, name) and name not in [
                "name",
                "items",
                "comment",
                "_changes",
                "_recompile",
            ]:
                set_attr = True

        if set_attr:
            try:
                setattr(self, name, value)
            except Exception as exc:
                logger.warning(
                    f"Unable to bind attribute {name!r} for the {self.name} block;"
                    " the item remains available via block.items. "
                    f"Original error: {exc}",
                    loc=f"{__file__} : ModelBlock.add_item()",
                )
        # we just added an item to a block, let's assume we need
        # to recompile if we have a compiled simulator
        self._recompile_val = True

    def add_items(self, item_list) -> None:
        """
        Calls `add_item` for each tuple for a list of tuples.
        """
        for item in item_list:
            self.add_item(item)


class ParameterBlock(ModelBlock):
    """
    Parameter block object, subclass of ModelBlock.

    Methods
    -------
    add_parameter(name, value, expr=None)
        adds a parameter by making a new Parameter object and passing
        the args/kwargs to its initialization.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "parameters"

    def add_item(self, item_tpl) -> None:
        try:
            name, value = item_tpl
        except (ValueError, TypeError):
            pass
        else:
            if hasattr(value, "value") and isinstance(value.value, str):
                value.value = fold_numeric(value.value)
        super().add_item(item_tpl)

    def __setattr__(self, name, value) -> None:
        self._set_item_attribute(
            name,
            value,
            item_cls=Parameter,
            str_field="value",
            label="parameter",
            float_field="value",
            set_write_expr=True,
        )

    def add_parameter(self, *args, **kwargs) -> None:
        p = Parameter(*args, **kwargs)
        self.add_item((p.name, p))


class CompartmentBlock(ModelBlock):
    """
    Compartment block object, subclass of ModelBlock.

    Methods
    -------
    add_compartment(name, dim, size, outside=None)
        adds a compartment by making a new Compartment object and passing
        the args/kwargs to its initialization.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "compartments"

    def __setattr__(self, name, value) -> None:
        self._set_item_attribute(
            name,
            value,
            item_cls=Compartment,
            str_field="name",
            label="compartment",
            float_field="size",
        )

    def add_compartment(self, *args, **kwargs) -> None:
        c = Compartment(*args, **kwargs)
        self.add_item((c.name, c))


class ObservableBlock(ModelBlock):
    """
    Observable block object, subclass of ModelBlock.

    Methods
    -------
    add_observable(name, otype, patterns=[])
        adds an observable by making a new Observable object and passing
        the args/kwargs to its initialization.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "observables"

    def __setattr__(self, name, value) -> None:
        self._set_item_attribute(
            name,
            value,
            item_cls=Observable,
            str_field="name",
            label="observable",
        )

    def add_observable(self, *args, **kwargs) -> None:
        o = Observable(*args, **kwargs)
        self.add_item((o.name, o))


class SpeciesBlock(ModelBlock):
    """
    Species block object, subclass of ModelBlock.

    Methods
    -------
    add_species(name, pattern=Pattern(), count=0)
        adds a species by making a new Species object and passing
        the args/kwargs to its initialization.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "species"

    def __setattr__(self, name, value) -> None:
        self._set_item_attribute(
            name,
            value,
            item_cls=Species,
            str_field="name",
            label="species",
        )

    def __getitem__(self, key):
        return self.items[key]

    def __setitem__(self, key, value) -> None:
        self.items[key] = value

    def add_species(self, *args, **kwargs) -> None:
        s = Species(*args, **kwargs)
        ctr = len(self.items)
        self.add_item((ctr, s))


class MoleculeTypeBlock(ModelBlock):
    """
    Molecule type block, subclass of ModelBlock.

    Methods
    -------
    add_molecule_type(name, name, components)
        adds a molecule type by making a new MoleculeType object and passing
        the args/kwargs to its initialization.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "molecule types"

    def __setattr__(self, name, value) -> None:
        self._set_item_attribute(
            name,
            value,
            item_cls=MoleculeType,
            str_field="name",
            label="molecule type",
        )

    def add_molecule_type(self, name, components) -> None:
        mt = MoleculeType(name=name, components=components)
        self.add_item((name, mt))


class FunctionBlock(ModelBlock):
    """
    Function block object, subclass of ModelBlock.

    Methods
    -------
    add_function(name, name, expr, args=None)
        adds a function by making a new Function object and passing
        the args/kwargs to its initialization.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "functions"

    def __setattr__(self, name, value) -> None:
        self._set_item_attribute(
            name,
            value,
            item_cls=Function,
            str_field="expr",
            label="function",
        )

    def add_function(self, *args, **kwargs) -> None:
        f = Function(*args, **kwargs)
        self.add_item((f.name, f))


class RuleBlock(ModelBlock):
    """
    Rule block object, subclass of ModelBlock.

    Methods
    -------
    add_rule(name, name, reactants=[], products=[], rate_constants=())
        adds a rule by making a new Rule object and passing
        the args/kwargs to its initialization.
    consolidate_rules : None
        XML loading makes it so that reversible rules are split
        into two unidirectional rules. This find them and combines
        them into a single rule to correctly represent the original
        model rule.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "reaction rules"

    def __setattr__(self, name, value) -> None:
        self._set_item_attribute(
            name,
            value,
            item_cls=Rule,
            str_field="name",
            label="rule",
        )

    def add_rule(self, *args, **kwargs) -> None:
        r = Rule(*args, **kwargs)
        self.add_item((r.name, r))

    def consolidate_rules(self) -> None:
        """
        Generated XML only has unidirectional rules
        and uses "_reverse_" tag to make bidirectional
        rules for NFSim. Take all the "_reverse_" tagged
        rules and convert them to bidirectional rules
        """
        delete_list = []
        for item_key in self.items:
            rxn_obj = self.items[item_key]
            if item_key.startswith("_reverse_"):
                # this is the reverse of another reaction
                reverse_of = item_key.replace("_reverse_", "")
                # ensure we have the original
                if reverse_of in self.items:
                    # make bidirectional and add rate law
                    r1 = self.items[reverse_of].rate_constants[0]
                    r2 = rxn_obj.rate_constants[0]
                    if r1.startswith("Arrhenius"):
                        self.items[reverse_of].set_rate_constants([r1])
                    else:
                        self.items[reverse_of].set_rate_constants((r1, r2))
                    # mark reverse for deletion
                    delete_list.append(item_key)
        # delete items marked for deletion
        for del_item in delete_list:
            self.items.pop(del_item)


class ActionBlock(ModelBlock):
    """
    Action block object, subclass of ModelBlock.This is the one object
    that doesn't need a begin/end block tag to be in the model.

    Attributes
    ----------
    _action_list : list[str]
        list of supported action names

    Methods
    -------
    add_action(name, action_type=None, action_args={})
        adds an action by making a new Action object and passing
        the args/kwargs to its initialization.
    clear_actions()
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "actions"
        self.AList = ActionList()
        self._action_list = self.AList.possible_types
        self.items = []
        self.before_model = []

    def __setattr__(self, name, value) -> None:
        self.__dict__[name] = value

    def add_item(self, item_tpl) -> None:
        name, value = item_tpl
        # check to see if it's a before model action
        if self.AList.is_before_model(name):
            self.before_model.append(value)
        else:
            # set the line
            self.items.append(value)

    def __repr__(self) -> str:
        # overwrites what the class representation
        # shows the items in the model block in
        # say ipython
        repr_str = "{} block with {} item(s): {}".format(
            self.name, len(self.items), self.items
        )
        return repr_str

    def __getitem__(self, key):
        return self.items[key]

    def __setitem__(self, key, value) -> None:
        self.items[key] = value

    def __delitem__(self, key) -> None:
        return self.items.pop(key)

    def __iter__(self):
        return range(len(self.items)).__iter__()

    def __contains__(self, key) -> bool:
        return (key in self.items) or (key in [x.name for x in self.items])

    def add_action(self, action_type, action_args) -> None:
        """
        adds action, needs type as string and args as list of tuples
        (which preserve order) of (argument, value) pairs
        """
        a = Action(action_type=action_type, action_args=action_args)
        self.add_item((action_type, a))

    def clear_actions(self) -> None:
        self.items.clear()

    def gen_string(self) -> str:
        block_lines = []
        # we just loop over lines for actions
        for item in self.items:
            block_lines.append(item.print_line())
        # join everything with new lines
        return "\n".join(block_lines)


class ProtocolBlock(ActionBlock):
    """
    Protocol block object, subclass of ActionBlock.

    Protocol lines live inside ``begin model``/``end model`` and must
    retain their own begin/end block wrapper rather than being rendered
    as top-level actions.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "protocol"

    def add_item(self, item_tpl) -> None:
        _, value = item_tpl
        self.items.append(value)

    def gen_string(self) -> str:
        block_lines = ["\nbegin protocol"]
        block_lines.extend(item.print_line() for item in self.items)
        block_lines.append("end protocol\n")
        return "\n".join(block_lines)


class EnergyPatternBlock(ModelBlock):
    """
    Energy pattern block object, subclass of ModelBlock.

    Methods
    -------
    add_energy_pattern(id, pattern, expression)
        adds an energy pattern by making a new EnergyPattern object
        and passing the args/kwargs to its initialization.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "energy patterns"

    def __setattr__(self, name, value) -> None:
        self._set_item_attribute(
            name,
            value,
            item_cls=EnergyPattern,
            str_field="name",
            label="energy pattern",
        )

    def add_energy_pattern(self, *args, **kwargs) -> None:
        ep = EnergyPattern(*args, **kwargs)
        self.add_item((ep.name, ep))


class PopulationMapBlock(ModelBlock):
    """
    Population map block object, subclass of ModelBlock.

    Methods
    -------
    add_population_map(id, struct_species, pop_species, rate)
        adds a population map by making a new PopulationMap object
        and passing the args/kwargs to its initialization
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "population maps"

    def __setattr__(self, name, value) -> None:
        self._set_item_attribute(
            name,
            value,
            item_cls=PopulationMap,
            str_field="name",
            label="population map",
        )

    def add_population_map(self, *args, **kwargs) -> None:
        pm = PopulationMap(*args, **kwargs)
        self.add_item((pm.name, pm))
