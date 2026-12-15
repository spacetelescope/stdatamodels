"""Tests for the validate() overrides of reference models."""

import re

import numpy as np
import pytest
from asdf.exceptions import ValidationError
from astropy.table import Table

import stdatamodels.jwst.datamodels as dm
from stdatamodels.exceptions import ValidationWarning


def _fill_reference_meta(model, instrument="MIRI"):
    """Set the reference file keywords checked by ReferenceFileModel.validate."""
    model.meta.description = "test"
    model.meta.reftype = getattr(model, "reftype", "test")
    model.meta.author = "test"
    model.meta.pedigree = "GROUND"
    model.meta.useafter = "2020-01-01T00:00:00"
    model.meta.instrument.name = instrument
    return model


def _check_failure(model, strict, error=AssertionError, match=None, strict_match=None):
    """
    Check that a failing model warns in default mode and raises in strict mode.

    ``match`` is searched for in the warning text and ``strict_match`` (defaulting
    to ``match``) in the exception text. Pass ``strict_match=None`` explicitly
    only where the message is empty.
    """
    if strict:
        with pytest.raises(error, match=strict_match or match):
            model.validate()
    else:
        with pytest.warns(ValidationWarning, match=match) as record:
            model.validate()
        assert len(record) == 1


# TsoPhotModel


def _tsophot(strict=False, instrument="MIRI", exp_type="MIR_IMAGE", radii=True):
    model = dm.TsoPhotModel(strict_validation=strict)
    _fill_reference_meta(model, instrument)
    model.meta.exposure.type = exp_type
    if radii:
        model.radii = [{"pupil": "ANY", "radius": 3.0, "radius_inner": 4.0, "radius_outer": 5.0}]
    return model


@pytest.mark.parametrize(
    ("instrument", "exp_type"), [("MIRI", "MIR_IMAGE"), ("NIRCAM", "NRC_TSIMAGE")]
)
@pytest.mark.parametrize("strict", [True, False])
def test_tsophot_valid(strict, instrument, exp_type):
    _tsophot(strict, instrument, exp_type).validate()


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        ({"radii": False}, "len(self.radii) > 0"),
        ({"instrument": "NIRSPEC"}, "self.meta.instrument.name in"),
        ({"exp_type": "MIR_LRS-FIXEDSLIT"}, "self.meta.exposure.type in"),
    ],
    ids=["no_radii", "bad_instrument", "bad_exp_type"],
)
@pytest.mark.parametrize("strict", [True, False])
def test_tsophot_invalid(strict, kwargs, expected):
    # a bare assert has no message, so only the warning text can be matched
    _check_failure(
        _tsophot(strict, **kwargs), strict, match=None if strict else re.escape(expected)
    )


# SIRSKernelModel


def _sirs_kernel(strict=False, **detector):
    model = dm.SIRSKernelModel(strict_validation=strict)
    _fill_reference_meta(model, "NIRCAM")
    model.nrca1 = detector or {"gamma": np.zeros(4), "zeta": np.zeros(4)}
    return model


@pytest.mark.parametrize("strict", [True, False])
def test_sirs_kernel_valid(strict):
    _sirs_kernel(strict).validate()


@pytest.mark.parametrize(
    ("detector", "missing"),
    [
        ({"gamma": np.zeros(4)}, "zeta"),
        ({"zeta": np.zeros(4)}, "gamma"),
    ],
    ids=["no_zeta", "no_gamma"],
)
@pytest.mark.parametrize("strict", [True, False])
def test_sirs_kernel_invalid(strict, detector, missing):
    model = _sirs_kernel(strict, **detector)
    _check_failure(model, strict, ValidationError, match=missing)


# EmiModel


def _emi(strict=False):
    model = dm.EmiModel(strict_validation=strict)
    _fill_reference_meta(model)
    model.data = {"meta": {}, "frequencies": {}, "subarray_cases": {}}
    return model


@pytest.mark.parametrize("strict", [True, False])
def test_emi_valid(strict):
    _emi(strict).validate()


@pytest.mark.parametrize("data", ["not a dict", {"meta": "not a dict"}], ids=["data", "meta"])
@pytest.mark.parametrize("strict", [True, False])
def test_emi_invalid_data(strict, data):
    """EmiModel.validate adds no checks, but schema validation of the data still applies."""
    model = _emi(strict)
    # bypass the validation done on assignment so that validate() sees the bad data
    model.instance["data"] = data
    _check_failure(model, strict, ValidationError, match="is not of type 'object'")


# ABVegaOffsetModel


def _abvega(strict=False, instrument="MIRI", columns=("filter", "abvega_offset"), nrows=1):
    model = dm.ABVegaOffsetModel(strict_validation=strict)
    _fill_reference_meta(model, instrument)
    data = {name: ["F"] * nrows for name in columns}
    if "abvega_offset" in columns:
        data["abvega_offset"] = np.zeros(nrows)
    model.abvega_offset = Table(data)
    return model


@pytest.mark.parametrize(
    ("instrument", "columns"),
    [
        ("FGS", ("detector", "abvega_offset")),
        ("MIRI", ("filter", "abvega_offset")),
        ("NIRCAM", ("filter", "pupil", "abvega_offset")),
        ("NIRISS", ("filter", "pupil", "abvega_offset")),
    ],
)
@pytest.mark.parametrize("strict", [True, False])
def test_abvega_offset_valid(strict, instrument, columns):
    _abvega(strict, instrument, columns).validate()


@pytest.mark.parametrize(
    ("instrument", "columns", "nrows"),
    [
        ("MIRI", ("filter", "abvega_offset"), 0),
        ("NIRSPEC", ("filter", "abvega_offset"), 1),
        ("MIRI", ("filter",), 1),
        ("FGS", ("abvega_offset",), 1),
        ("MIRI", ("abvega_offset",), 1),
        ("NIRCAM", ("filter", "abvega_offset"), 1),
        ("NIRCAM", ("pupil", "abvega_offset"), 1),
        ("NIRISS", ("filter", "abvega_offset"), 1),
        ("NIRISS", ("pupil", "abvega_offset"), 1),
    ],
    ids=[
        "empty_table",
        "bad_instrument",
        "no_offset_column",
        "fgs_no_detector",
        "miri_no_filter",
        "nircam_no_pupil",
        "nircam_no_filter",
        "niriss_no_pupil",
        "niriss_no_filter",
    ],
)
@pytest.mark.parametrize("strict", [True, False])
def test_abvega_offset_invalid(strict, instrument, columns, nrows):
    # the failure message is empty (bare assert), so there is no text to match
    _check_failure(_abvega(strict, instrument, columns, nrows), strict)


# Checks inherited from ReferenceFileModel, run through each override's super() call


def _abvega_table_only(strict):
    model = dm.ABVegaOffsetModel(strict_validation=strict)
    model.abvega_offset = Table({"filter": ["F"], "abvega_offset": [0.0]})
    return model


@pytest.mark.parametrize(
    "make_model",
    [
        lambda strict: dm.TsoPhotModel(strict_validation=strict),
        lambda strict: dm.SIRSKernelModel(strict_validation=strict),
        lambda strict: dm.EmiModel(strict_validation=strict),
        _abvega_table_only,
    ],
    ids=["tsophot", "sirs_kernel", "emi", "abvega_offset"],
)
@pytest.mark.parametrize("strict", [True, False])
def test_missing_reference_meta(strict, make_model):
    model = make_model(strict)
    if strict:
        with pytest.raises(ValueError, match="missing values"):
            model.validate()
    else:
        # the model's own checks may also warn, so only require the inherited one
        with pytest.warns(ValidationWarning) as record:
            model.validate()
        assert any("missing values" in str(w.message) for w in record)
