# Licensed under a 3-clause BSD style license - see LICENSE.rst

import copy
import warnings
from collections.abc import Mapping

import astropy.units as u
import numpy as np
from asdf.tags.core import ndarray
from astropy.coordinates import Angle, Latitude, Longitude
from astropy.io import fits
from astropy.table import Column, QTable, Table
from astropy.table.column import BaseColumn
from astropy.utils.masked import Masked

from . import schema as mschema
from . import util, validate

__all__ = ["ListNode", "ObjectNode"]


def _cast(val, schema):
    val = _unmake_node(val)
    if val is None:
        return None

    if "datatype" in schema:
        # Handle lazy array
        if isinstance(val, ndarray.NDArrayType):
            val = val._make_array()

        dtype = ndarray.asdf_datatype_to_numpy_dtype(schema["datatype"])
        if dtype.names is not None:
            # Check if this is a structured array by seeing if the dtype has named fields
            val = _as_table(val, schema)
        else:
            val = util.gentle_asarray(val, dtype)

    if "ndim" in schema or "max_ndim" in schema:
        ndim = 1 if isinstance(val, Table) else len(val.shape)
        if "ndim" in schema and ndim != schema["ndim"]:
            raise ValueError(
                "Array has wrong number of dimensions.  Expected {}, got {}".format(
                    schema["ndim"], ndim
                )
            )
        if "max_ndim" in schema and ndim > schema["max_ndim"]:
            raise ValueError(
                "Array has wrong number of dimensions.  Expected <= {}, got {}".format(
                    schema["max_ndim"], ndim
                )
            )

    if isinstance(val, np.generic) and np.isscalar(val):
        val = val.item()

    return val


def _as_table(val, schema):
    """
    Convert val to an astropy Table matching the schema's structured datatype.

    Columns are matched and coerced to the schema even when val is already a Table.
    Column units on FITS records are preserved when present.
    QTable, Quantity, and angle columns are converted with a warning.
    Other mixin columns are unsupported.
    Masks are discarded with a warning; the underlying values are retained.

    Parameters
    ----------
    val : array-like
        Input data: numpy structured array, list of tuples, or existing astropy Table.
    schema : dict
        The schema describing the table structure.

    Returns
    -------
    `~astropy.table.Table`
        The data as a Table with columns matching the schema.
    """
    allow_extra_columns = schema.get("allow_extra_columns", False)
    schema_datatypes = schema["datatype"]

    fits_columns = None
    if isinstance(val, Table):
        from_qtable = isinstance(val, QTable)
        for column in val.itercols():
            if isinstance(column, BaseColumn):
                continue
            unmasked = column.unmasked if isinstance(column, Masked) else column
            if type(unmasked) not in (u.Quantity, Angle, Longitude, Latitude):
                # check for columns that can't be supported by basic Table conversion
                raise TypeError(
                    f"Unsupported table mixin column {column.info.name!r} "
                    f"of type {type(column).__name__}"
                )
            from_qtable = True
        if from_qtable:
            warnings.warn(
                "QTable and quantity or angle columns are converted to ordinary Table "
                "and Column objects; specialized behavior is not preserved.",
                category=UserWarning,
                stacklevel=2,
            )
    if isinstance(val, fits.FITS_rec):
        warnings.warn(
            "Attempting to coerce FITS_rec to astropy Table. FITS_rec is not intended "
            "to be a public-facing class, and conversions like this can sometimes expose "
            "bugs, including silent data corruption.",
            category=UserWarning,
            stacklevel=2,
        )
        fits_columns = val.columns
    # Lists have no column names or dtypes; infer their shapes before constructing a
    # schema-typed Table below, rather than letting Table infer types from the rows.
    if not isinstance(val, list):
        val = Table(val)
        if fits_columns is not None:
            for fits_column, column in zip(fits_columns, val.itercols(), strict=True):
                if fits_column.unit is not None:
                    column.unit = u.Unit(fits_column.unit, parse_strict="silent")
        if any(np.ma.isMaskedArray(column) for column in val.itercols()):
            warnings.warn(
                "Masked arrays are not supported; masks will be discarded.",
                category=UserWarning,
                stacklevel=2,
            )
            columns = [
                Column(np.ma.getdata(column)) if np.ma.isMaskedArray(column) else column
                for column in val.itercols()
            ]
            val = Table(columns, meta=val.meta, copy=False)

    if isinstance(val, Table):
        # match input column names to schema column names ignoring case
        input_names = val.colnames
        schema_names = ndarray.asdf_datatype_to_numpy_dtype(schema_datatypes).names
        input_lower = [name.lower() for name in input_names]
        schema_lower = [name.lower() for name in schema_names]
        missing = set(schema_lower) - set(input_lower)
        extra = set(input_lower) - set(schema_lower)
        if missing or (extra and not allow_extra_columns):
            raise ValueError(
                f"Column names don't match schema. Schema has {missing}. Data has {extra}"
            )
        if len(set(input_lower)) != len(input_lower):
            raise ValueError("Column names must be unique ignoring case")
        input_by_name = dict(zip(input_lower, input_names, strict=True))

    # Infer unspecified column shapes from the input.
    if len(val):
        schema_datatypes = copy.deepcopy(schema_datatypes)
        if isinstance(val, Table):
            columns = (val[input_by_name[name]] for name in schema_lower)
            # Object columns can contain arrays whose shape differs from the column shape.
            shapes = (
                np.shape(column[0]) if column.dtype.kind == "O" else column.shape[1:]
                for column in columns
            )
        else:
            shapes = (np.shape(value) for value in val[0])
        for t, shape in zip(schema_datatypes, shapes, strict=False):
            if not isinstance(t, Mapping):
                continue
            val_ndim = len(shape)
            if "ndim" in t and val_ndim != t["ndim"]:
                raise ValueError(
                    "Array has wrong number of dimensions. Expected {}, got {}".format(
                        t["ndim"], val_ndim
                    )
                )
            if "max_ndim" in t and val_ndim > t["max_ndim"]:
                raise ValueError(
                    "Array has wrong number of dimensions. Expected <= {}, got {}".format(
                        t["max_ndim"], val_ndim
                    )
                )
            if "shape" not in t:
                t["shape"] = shape

    dtype = ndarray.asdf_datatype_to_numpy_dtype(schema_datatypes)

    if isinstance(val, list):
        # Explicit columns also support empty lists and enforce schema shapes on assignment.
        table = Table(
            [
                Column(name=name, dtype=dtype[name].base, shape=dtype[name].shape, length=len(val))
                for name in dtype.names
            ]
        )
        for index, row in enumerate(val):
            table[index] = row
        return table

    for name in dtype.names:
        # Make the column match the schema's expected shape and dtype
        original_name = input_by_name[name.lower()]
        column = val[original_name]
        field_dtype = dtype[name]
        if column.shape[1:] != field_dtype.shape:
            # Match NumPy structured casting when a schema specifies a different shape.
            source_dtype = np.dtype([("value", column.dtype, column.shape[1:])])
            target_dtype = np.dtype([("value", field_dtype)])
            source = np.empty(len(column), dtype=source_dtype)
            source["value"] = column
            data = source.astype(target_dtype)["value"]
            column = column.copy(data=data)
        elif column.dtype != field_dtype.base:
            column = column.astype(field_dtype.base)
        if column is not val[original_name]:
            val.replace_column(original_name, column)
        if original_name != name:
            # Match the case of the schema column name
            val.rename_column(original_name, name)

    extra_names = [name for name in input_names if name.lower() not in schema_lower]
    return val[list(dtype.names) + extra_names]


def _get_schema_type(schema):
    """
    Find the type or types used by a schema.

    Create a list of types used by a schema and its subschemas when
    the subschemas are joined by combiners. Then return a type string
    if all the types are the same or 'mixed' if they differ.

    Parameters
    ----------
    schema : dict
        The schema to analyze.

    Returns
    -------
    str
        The type used by a schema, or 'mixed' if the schema has multiple types.
    """

    def callback(subschema, path, combiner, types, recurse):
        if "type" in subschema:
            types.append(subschema["type"])

        has_combiner = "anyOf" in subschema.keys() or "allOf" in subschema.keys()
        return not has_combiner

    types = []
    mschema.walk_schema(schema, callback, types)

    schema_type = None
    for a_type in types:
        if schema_type is None:
            schema_type = a_type
        elif schema_type != a_type:
            schema_type = "mixed"
            break

    return schema_type


def _make_default_array(attr, schema, ctx):
    dtype = schema.get("datatype")
    if dtype is not None:
        # asdf_datatype_to_numpy_dtype does not handle "ndim" or "max_ndim",
        # so we need to convert to shape
        if isinstance(dtype, list):
            for dt in dtype:
                if not isinstance(dt, Mapping):
                    continue
                ndim = dt.get("ndim", dt.get("max_ndim"))
                if ndim is not None and "shape" not in dt:
                    dt["shape"] = tuple([0] * ndim)
        dtype = ndarray.asdf_datatype_to_numpy_dtype(dtype)
    ndim = schema.get("ndim", schema.get("max_ndim"))
    default = schema.get("default", None)
    primary_array_name = ctx.get_primary_array_name()

    if attr == primary_array_name:
        if getattr(ctx, "_init_shape", None) is not None:
            # _init_shape only exists during datamodel init to set primary array
            # for the first time
            shape = ctx._init_shape
            _validate_primary_shape(schema, shape)
        elif ctx.shape is not None:
            # primary array already exists
            shape = ctx.shape
            _validate_primary_shape(schema, shape)

        elif ndim is not None:
            shape = tuple([0] * ndim)
        else:
            shape = (0,)
    else:
        if dtype.names is not None:
            if ndim is None:
                shape = (0,)
            else:
                shape = tuple([0] * ndim)
            default = None
        else:
            has_primary_array_shape = False
            if primary_array_name is not None:
                primary_array = getattr(ctx, primary_array_name, None)
                has_primary_array_shape = primary_array is not None

            if has_primary_array_shape:
                if ndim is None:
                    shape = primary_array.shape
                else:
                    shape = primary_array.shape[-ndim:]
            elif ndim is None:
                shape = (0,)
            else:
                shape = tuple([0] * ndim)

    array = np.empty(shape, dtype=dtype)
    if default is not None:
        if isinstance(default, list):
            # support multi-valued defaults for input recarray or Table
            try:
                default = np.array(tuple(default), dtype=dtype)
            except ValueError:
                msg = f"Invalid default value {default} for table dtype {dtype}"
                raise ValueError(msg) from None
        array[...] = default

    if dtype.names is not None:
        return Table(array)
    return array


def _validate_primary_shape(schema, shape):
    """
    Ensure requested shape is allowed by schema.

    Parameters
    ----------
    schema : dict
        The schema for the primary array.
    shape : tuple
        The requested shape of the default array.

    Raises
    ------
    ValueError
        If the requested has dimensions different from the schema's ndim,
        or larger than the schema's max_ndim.
    """
    ndim_requested = len(shape)
    max_ndim = schema.get("max_ndim", None)
    ndim = schema.get("ndim", None)
    if (ndim is not None) and (ndim_requested != ndim):
        msg = f"Array has wrong number of dimensions. Expected {ndim}, got {ndim_requested}"
        raise ValueError(msg)
    if (max_ndim is not None) and (ndim_requested > max_ndim):
        msg = f"Array has wrong number of dimensions. Expected <= {max_ndim}, got {ndim_requested}"
        raise ValueError(msg)


def _make_default(attr, schema, ctx):
    if "max_ndim" in schema or "ndim" in schema or "datatype" in schema:
        return _make_default_array(attr, schema, ctx)
    elif "default" in schema:
        return schema["default"]
    else:
        schema_type = _get_schema_type(schema)
        if schema_type == "object":
            return {}
        elif schema_type == "array":
            return []
        else:
            return None


def _make_node(attr, instance, schema, ctx, parent):
    if isinstance(instance, dict):
        return ObjectNode(attr, instance, schema, ctx, parent)
    elif isinstance(instance, list):
        return ListNode(attr, instance, schema, ctx, parent)
    else:
        return instance


def _unmake_node(obj):
    if isinstance(obj, Node):
        return obj.instance
    return obj


def _get_schema_for_property(schema, attr):
    subschema = schema.get("properties", {}).get(attr, None)
    if subschema is not None:
        return subschema
    for combiner in ["allOf", "anyOf"]:
        for subschema in schema.get(combiner, []):
            subsubschema = _get_schema_for_property(subschema, attr)
            if subsubschema != {}:
                return subsubschema
    return {}


def _get_schema_for_index(schema, i):
    items = schema.get("items", {})
    if isinstance(items, list):
        if i >= len(items):
            return {}
        else:
            return items[i]
    else:
        return items


def _find_property(schema, attr):
    subschema = _get_schema_for_property(schema, attr)
    if subschema == {}:
        find = False
    else:
        find = "default" in subschema
    return find


class Node:
    """An object that supports validation against a schema."""

    def __init__(self, attr, instance, schema, ctx, parent):
        self._name = attr
        self._instance = instance
        self._schema = schema
        self._ctx = ctx
        self._parent = parent

    def __eq__(self, other):
        if isinstance(other, Node):
            try:
                # Try a simple equality check first.  This will pass if
                # any internal numpy arrays reference the same object.
                return self._instance == other._instance
            except ValueError:
                # If it fails (e.g. internal numpy arrays are copies), then
                # return False.  Copies are not considered equal.
                return False
        else:
            # For non-node comparisons, allow equality checks to fail
            # in complex cases
            return self._instance == other

    def _validate(self):
        return validate.value_change(self._name, self._instance, self._schema, self._ctx)

    @property
    def instance(self):
        return self._instance


class ObjectNode(Node):
    """A dictionary-like object that supports validation against a schema."""

    def __dir__(self):
        added = set(self._schema.get("properties", {}).keys())
        return sorted(set(super().__dir__()) | added)

    def __getattr__(self, attr):
        if attr.startswith("_"):
            raise AttributeError(f"No attribute {attr}")

        schema = _get_schema_for_property(self._schema, attr)
        try:
            val = self._instance[attr]
        except KeyError as err:
            if schema == {}:
                raise AttributeError(f"No attribute '{attr}'") from err

            if "max_ndim" in schema or "ndim" in schema or "datatype" in schema:
                # data-like attributes should return None if not set
                # not AttributeError, because we want hasattr(model, 'data') to be True
                # but also don't want to set the array in getattr
                return None

            # Use _make_default to see if requested attribute is dict or list.
            # If so it's assumed to be a node, and must be created to allow nested attribute access.
            # Otherwise, return None and don't set anything
            val = _make_default(attr, schema, self._ctx)
            if not isinstance(val, (dict, list)):
                return None
            if val is not None:
                self._instance[attr] = val

        if isinstance(val, dict):
            node = ObjectNode(attr, val, schema, self._ctx, self)
        elif isinstance(val, list):
            node = ListNode(attr, val, schema, self._ctx, self)
        else:
            node = val

        return node

    def __setattr__(self, attr, val):
        if attr == "instance":
            raise AttributeError("Attribute instance is read-only.")
        if attr.startswith("_"):
            self.__dict__[attr] = val
        else:
            schema = _get_schema_for_property(self._schema, attr)
            val = _cast(val, schema)

            node = ObjectNode(attr, val, schema, self._ctx, self)
            if self._ctx._validate_on_assignment:
                if node._validate():
                    self._instance[attr] = val
            else:
                self._instance[attr] = val

    def __delattr__(self, attr):
        if attr.startswith("_"):
            del self.__dict__[attr]
        else:
            schema = _get_schema_for_property(self._schema, attr)
            if (
                validate.value_change(attr, None, schema, self._ctx)
                or self._ctx._pass_invalid_values
            ):
                try:
                    del self._instance[attr]
                except KeyError as err:
                    raise AttributeError(f"Attribute '{attr}' missing") from err

    def __iter__(self):
        return NodeIterator(self)

    def hasattr(self, attr):
        """
        Check if the node has an attribute in its instance.

        Parameters
        ----------
        attr : str
            The name of the attribute to check for.

        Returns
        -------
        bool
            True if the attribute is in the instance, False otherwise.
        """
        return attr in self._instance

    def items(self):  # noqa: D102
        # Return a (key, value) tuple for the node
        for key in self:
            val = self
            for field in key.split("."):
                val = getattr(val, field)
            yield (key, val)

    def get_default(self, attr):
        """
        Retrieve the schema-defined default value of an attribute.

        Parameters
        ----------
        attr : str
            Attribute to set to its default value.

        Returns
        -------
        object or None
            The default value for the given attribute. If the attribute is schema-defined
            but has no default value in the schema, this will return None.

        Raises
        ------
        AttributeError
            If the given attribute is not defined in the schema.
        """
        subschema = _get_schema_for_property(self._schema, attr)
        if not subschema:
            raise AttributeError(f'{self} has no attribute "{attr}"')
        return _make_default(attr, subschema, self._ctx)

    def get_dtype(self, attr):
        """
        Retrieve the numpy dtype for an attribute, if defined.

        Parameters
        ----------
        attr : str
            The attribute to retrieve the dtype for.

        Returns
        -------
        numpy.dtype
            The :ref:`numpy dtype <numpy:arrays.dtypes>` for the attribute.

        Raises
        ------
        AttributeError
            If the given attribute is not defined in the schema.
        ValueError
            If the given attribute is defined in the schema but has no datatype.
        """
        schema = _get_schema_for_property(self._schema, attr)
        if not schema:
            raise AttributeError(f'{self} has no attribute "{attr}"')
        if "datatype" not in schema:
            raise ValueError(f'Attribute "{attr}" has no datatype defined in the schema.')
        return ndarray.asdf_datatype_to_numpy_dtype(schema["datatype"])


class ListNode(Node):
    """A list-like object that supports validation against a schema."""

    def __repr__(self):
        return repr(self._instance)

    def __contains__(self, item):
        return item in self._instance

    def __len__(self):
        return len(self._instance)

    def __getitem__(self, i):
        schema = _get_schema_for_index(self._schema, i)
        return _make_node(self._name, self._instance[i], schema, self._ctx, self)

    def __setitem__(self, i, val):
        schema = _get_schema_for_index(self._schema, i)
        val = _cast(val, schema)
        node = ObjectNode(self._name, val, schema, self._ctx, self)
        if self._ctx._validate_on_assignment:
            if node._validate():
                self._instance[i] = val
        else:
            self._instance[i] = val

    def __delitem__(self, i):
        del self._instance[i]
        if self._ctx._validate_on_assignment:
            self._validate()

    def append(self, item):  # noqa: D102
        schema = _get_schema_for_index(self._schema, len(self._instance))
        item = _cast(item, schema)
        node = ObjectNode(self._name, item, schema, self._ctx, self)
        if self._ctx._validate_on_assignment:
            if node._validate():
                self._instance.append(item)
        else:
            self._instance.append(item)

    def insert(self, i, item):  # noqa: D102
        schema = _get_schema_for_index(self._schema, i)
        item = _cast(item, schema)
        node = ObjectNode(self._name, item, schema, self._ctx, self)
        if self._ctx._validate_on_assignment:
            if node._validate():
                self._instance.insert(i, item)
        else:
            self._instance.insert(i, item)

    def pop(self, i=-1):  # noqa: D102
        schema = _get_schema_for_index(self._schema, 0)
        x = self._instance.pop(i)
        return _make_node(self._name, x, schema, self._ctx, self)

    def remove(self, item):  # noqa: D102
        self._instance.remove(item)

    def count(self, item):  # noqa: D102
        return self._instance.count(item)

    def index(self, item):  # noqa: D102
        return self._instance.index(item)

    def reverse(self):  # noqa: D102
        self._instance.reverse()

    def sort(self, *args, **kwargs):  # noqa: D102
        self._instance.sort(*args, **kwargs)

    def extend(self, other):  # noqa: D102
        for part in _unmake_node(other):
            self.append(part)

    def item(self, **kwargs):  # noqa: D102
        assert isinstance(self._schema["items"], dict)
        node = ObjectNode(self._name, kwargs, self._schema["items"], self._ctx, self)
        if not self._ctx._validate_on_assignment:
            return node
        if not node._validate():
            node = None
        return node


class NodeIterator:
    """An iterator for a node which flattens the hierarchical structure."""

    def __init__(self, node):
        self.key_stack = []
        self.iter_stack = [iter(node._instance.items())]

    def __iter__(self):
        return self

    def __next__(self):
        while self.iter_stack:
            try:
                key, val = next(self.iter_stack[-1])
            except StopIteration:
                self.iter_stack.pop()
                if self.iter_stack:
                    self.key_stack.pop()
                continue

            if isinstance(val, dict):
                self.key_stack.append(key)
                self.iter_stack.append(iter(val.items()))
            else:
                return ".".join(self.key_stack + [key])

        raise StopIteration


def put_value(path, value, tree):
    """
    Put a value at the given path into tree, replacing it if it is already present.

    Parameters
    ----------
    path : list of str or int
        The path to the element.
    value : any
        The value to place
    tree : dict
        The tree to place the value into.
    """
    cursor = tree
    for i in range(len(path) - 1):
        part = path[i]
        if isinstance(part, int):
            while len(cursor) <= part:
                cursor.append({})
            cursor = cursor[part]
        else:
            if isinstance(path[i + 1], int) or path[i + 1] == "items":
                cursor = cursor.setdefault(part, [])
            else:
                cursor = cursor.setdefault(part, {})

    if isinstance(path[-1], int):
        while len(cursor) <= path[-1]:
            cursor.append({})
    cursor[path[-1]] = value


def merge_tree(a, b):
    """
    Merge elements from tree `b` into tree `a`.

    Parameters
    ----------
    a : dict
        The tree to merge into.
    b : dict
        The tree to merge from.

    Returns
    -------
    a : dict
        The merged tree.
    """

    def recurse(a, b):
        if isinstance(b, dict):
            if not isinstance(a, dict):
                return copy.deepcopy(b)
            for key, val in b.items():
                a[key] = recurse(a.get(key), val)
            return a
        return copy.deepcopy(b)

    recurse(a, b)
    return a
