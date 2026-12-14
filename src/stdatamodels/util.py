"""Various utility functions and data types."""

import os

import asdf
import numpy as np
from asdf import treeutil
from asdf.treeutil import RemoveNode
from astropy.io import fits


def gentle_asarray(a, dtype):
    """
    Convert an array to a non-structured dtype, preserving equivalent byte orders.

    Parameters
    ----------
    a : array-like
        Array which will be converted to the new dtype.
    dtype : np.dtype
        The dtype of the new array.

    Returns
    -------
    new_array : np.ndarray
        Array converted to the new dtype.

    Raises
    ------
    ValueError
        If the requested dtype is structured.
    """
    out_dtype = np.dtype(dtype)
    if out_dtype.fields is not None:
        raise ValueError("gentle_asarray does not support structured datatypes")

    if not isinstance(a, np.ndarray):
        try:
            a = np.asarray(a, dtype=out_dtype)
        except Exception as err:
            raise ValueError(f"Can't convert {type(a)!s} to ndarray") from err
        return a
    if a.dtype.fields is None and np.can_cast(a.dtype, out_dtype, "equiv"):
        return a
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
