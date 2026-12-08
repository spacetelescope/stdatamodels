"""Various utility functions and data types."""

import os

import asdf
import numpy as np
from asdf import treeutil
from asdf.treeutil import RemoveNode
from astropy.io import fits
from numpy.lib.recfunctions import merge_arrays


def gentle_asarray(a, dtype):
    """
    Convert to dtype ignoring case differences in column names for structured arrays (tables).

    When name conflicts occur (the cases differ) the name from ``dtype`` will be used.

    Parameters
    ----------
    a : np.ndarray
        Array which will be converted to the new dtype.
    dtype : np.dtype
        The dtype of the new array.

    Returns
    -------
    new_array : np.ndarray
        Array converted to the new dtype.
    """
    out_dtype = np.dtype(dtype)

    if not isinstance(a, np.ndarray):
        try:
            a = np.asarray(a, dtype=out_dtype)
        except Exception as err:
            raise ValueError(f"Can't convert {type(a)!s} to ndarray") from err
        return a
    in_dtype = a.dtype

    if in_dtype.fields is None or out_dtype.fields is None:
        if (
            in_dtype.fields is None
            and out_dtype.fields is None
            and np.can_cast(in_dtype, out_dtype, "equiv")
        ):
            return a
        return np.asanyarray(a, out_dtype)

    # this function should not handle nested structured dtypes
    # as they aren't handled well by merge_arrays (which currently flattens the dtype)
    for dt in (in_dtype, out_dtype):
        for n in dt.names:
            if dt[n].names is not None:
                msg = f"gentle_asarray does not support nested structured dtypes: {dt}"
                raise ValueError(msg)

    if in_dtype == out_dtype:
        return a

    # check if names match (ignoring case)
    in_lower_names = [n.lower() for n in in_dtype.names]
    out_lower_names = [n.lower() for n in out_dtype.names]
    if set(out_lower_names) != set(in_lower_names):
        raise ValueError(
            "Column names don't match schema. Schema has "
            f"{str(set(out_lower_names).difference(set(in_lower_names)))}. "
            f"Data has {str(set(in_lower_names).difference(set(out_lower_names)))}"
        )

    if in_lower_names != out_lower_names:
        reordered_names = sorted(in_dtype.names, key=lambda n: out_lower_names.index(n.lower()))
        a = merge_arrays([a[n] for n in reordered_names], flatten=True)
        in_dtype = a.dtype

    in_subdtypes = [in_dtype[n] for n in in_dtype.names]
    out_subdtypes = [out_dtype[n] for n in out_dtype.names]
    if in_subdtypes == out_subdtypes:
        return a.view(dtype=out_dtype)
    return np.asanyarray(a, out_dtype)


def create_history_entry(description, software=None):
    """
    Create a HistoryEntry object.

    Parameters
    ----------
    description : str
        Description of the change.
    software : dict or list of dict
        A description of the software used.  It should not include
        asdf itself, as that is automatically notated in the
        `asdf_library` entry.

        Each dict must have the following keys:

        ``name``: The name of the software
        ``author``: The author or institution that produced the software
        ``homepage``: A URI to the homepage of the software
        ``version``: The version of the software

    Returns
    -------
    asdf.tags.core.HistoryEntry
        The history entry object

    Examples
    --------
    >>> soft = {'name': 'jwreftools', 'author': 'STSCI', \
                'homepage': 'https://github.com/spacetelescope/jwreftools', 'version': "0.7"}
    >>> entry = create_history_entry(description="HISTORY of this file", software=soft)
    """
    from datetime import UTC, datetime

    from asdf.tags.core import HistoryEntry, Software

    if isinstance(software, list):
        software = [Software(x) for x in software]
    elif software is not None:
        software = Software(software)

    dt = datetime.now(UTC).replace(tzinfo=None)
    entry = HistoryEntry({"description": description, "time": dt})

    if software is not None:
        entry["software"] = software
    return entry


def get_envar_as_boolean(name, default=False):
    """
    Interpret an environmental as a boolean flag.

    Truth is any numeric value that is not 0 or
    any of the following case-insensitive strings:

    ('true', 't', 'yes', 'y')

    Parameters
    ----------
    name : str
        The name of the environmental variable to retrieve
    default : bool
        If the environmental variable cannot be accessed, use as the default.

    Returns
    -------
    bool
        The value of the environmental variable interpreted as a boolean
    """
    truths = ("true", "t", "yes", "y")
    falses = ("false", "f", "no", "n")
    if name in os.environ:
        value = os.environ[name]
        try:
            value = bool(int(value))
        except ValueError as err:
            value_lowcase = value.lower()
            if value_lowcase not in truths + falses:
                raise ValueError(
                    f'Cannot convert value "{value}" to boolean unambiguously.'
                ) from err
            return value_lowcase in truths
        return value

    return default


def get_model_type(init):
    """
    Fetch the model type string from the underlying file object.

    Parameters
    ----------
    init : asdf.AsdfFile or astropy.io.fits.HDUList
        The object to extract the model type from.

    Returns
    -------
    str or None
        The model type
    """
    if isinstance(init, asdf.AsdfFile):
        if "meta" in init:
            return init["meta"].get("model_type")
        else:
            return None
    elif isinstance(init, fits.HDUList):
        return init[0].header.get("DATAMODL")
    else:
        raise TypeError(f"Unhandled init type: {init.__class__.__name__}")


def remove_none_from_tree(tree):
    """
    Remove None values from a tree.

    Both dictionary keys
    and list indices with None values will be removed.

    Parameters
    ----------
    tree : dict
        The root node of the tree.

    Returns
    -------
    dict
        Modified tree.
    """

    def _remove_none(node):
        if node is None:
            return RemoveNode
        else:
            return node

    return treeutil.walk_and_modify(tree, _remove_none)
