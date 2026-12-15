"""Tests for the validate() overrides of reference and OIFITS models."""

import re
import warnings

import numpy as np
import pytest
from asdf.exceptions import ValidationError
from astropy.table import Table

import stdatamodels.jwst.datamodels as dm
from stdatamodels.exceptions import ValidationWarning


def _fill_reference_meta(model, instrument="MIRI"):
    """Set the reference file keywords checked by ReferenceFileModel.validate."""
    model.meta.description = "test"
    model.meta.reftype = model.reftype if hasattr(model, "reftype") else "test"
    model.meta.author = "test"
    model.meta.pedigree = "GROUND"
    model.meta.useafter = "2020-01-01T00:00:00"
    model.meta.telescope = "JWST"
    model.meta.instrument.name = instrument
    return model


def _validation_warnings(model):
    """Validate the model and return the ValidationWarning instances emitted."""
    with warnings.catch_warnings(record=True) as record:
        warnings.simplefilter("always")
        model.validate()
    return [w for w in record if issubclass(w.category, ValidationWarning)]


def _check_failure(model, strict, error=AssertionError):
    """Check that a failing model warns in default mode and raises in strict mode."""
    if strict:
        with pytest.raises(error):
            model.validate()
    else:
        assert len(_validation_warnings(model)) == 1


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
    model = _tsophot(strict, instrument, exp_type)
    assert _validation_warnings(model) == []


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
    model = _tsophot(strict, **kwargs)
    if strict:
        with pytest.raises(AssertionError):
            model.validate()
    else:
        with pytest.warns(ValidationWarning, match=re.escape(expected)):
            model.validate()


# SIRSKernelModel


def _sirs_kernel(strict=False, **detector):
    model = dm.SIRSKernelModel(strict_validation=strict)
    _fill_reference_meta(model, "NIRCAM")
    model.nrca1 = detector or {"gamma": np.zeros(4), "zeta": np.zeros(4)}
    return model


@pytest.mark.parametrize("strict", [True, False])
def test_sirs_kernel_valid(strict):
    assert _validation_warnings(_sirs_kernel(strict)) == []


@pytest.mark.parametrize(
    "detector",
    [
        {"gamma": np.zeros(4)},
        {"zeta": np.zeros(4)},
    ],
    ids=["no_zeta", "no_gamma"],
)
@pytest.mark.parametrize("strict", [True, False])
def test_sirs_kernel_invalid(strict, detector):
    _check_failure(_sirs_kernel(strict, **detector), strict, ValidationError)


@pytest.mark.parametrize("strict", [True, False])
def test_sirs_kernel_missing_reference_meta(strict):
    """The ReferenceFileModel checks still apply."""
    model = dm.SIRSKernelModel(strict_validation=strict)
    _check_failure(model, strict, ValueError)


# EmiModel


def _emi(strict=False):
    model = dm.EmiModel(strict_validation=strict)
    _fill_reference_meta(model)
    model.data = {"meta": {}, "frequencies": {}, "subarray_cases": {}}
    return model


@pytest.mark.parametrize("strict", [True, False])
def test_emi_valid(strict):
    assert _validation_warnings(_emi(strict)) == []


@pytest.mark.parametrize("data", ["not a dict", {"meta": "not a dict"}], ids=["data", "meta"])
@pytest.mark.parametrize("strict", [True, False])
def test_emi_invalid_data(strict, data):
    """EmiModel.validate adds no checks, but schema validation of the data still applies."""
    model = _emi(strict)
    if strict:
        with pytest.raises(ValidationError):
            model.data = data
    else:
        with pytest.warns(ValidationWarning):
            model.data = data


@pytest.mark.parametrize("strict", [True, False])
def test_emi_missing_reference_meta(strict):
    """The ReferenceFileModel checks still apply."""
    _check_failure(dm.EmiModel(strict_validation=strict), strict, ValueError)


# AmiOIModel

_AMIOI_TABLES = {
    "array": [
        ("TEL_NAME", "S16"),
        ("STA_NAME", "S16"),
        ("STA_INDEX", "i2"),
        ("DIAMETER", "f4"),
        ("STAXYZ", "f8", (3,)),
        ("FOV", "f8"),
        ("FOVTYPE", "S6"),
        ("CTRS_EQT", "f8", (2,)),
    ],
    "target": [
        ("TARGET_ID", "i2"),
        ("TARGET", "S16"),
        ("RAEP0", "f8"),
        ("DECEP0", "f8"),
        ("EQUINOX", "f4"),
        ("RA_ERR", "f8"),
        ("DEC_ERR", "f8"),
        ("SYSVEL", "f8"),
        ("VELTYP", "S8"),
        ("VELDEF", "S8"),
        ("PMRA", "f8"),
        ("PMDEC", "f8"),
        ("PMRA_ERR", "f8"),
        ("PMDEC_ERR", "f8"),
        ("PARALLAX", "f4"),
        ("PARA_ERR", "f4"),
        ("SPECTYP", "S16"),
    ],
    "wavelength": [("EFF_WAVE", "f4"), ("EFF_BAND", "f4")],
    "vis2": [
        ("TARGET_ID", "i2"),
        ("TIME", "f8"),
        ("MJD", "f8"),
        ("INT_TIME", "f8"),
        ("VIS2DATA", "f8"),
        ("VIS2ERR", "f8"),
        ("UCOORD", "f8"),
        ("VCOORD", "f8"),
        ("STA_INDEX", "i2", (2,)),
        ("FLAG", "i1"),
    ],
}


def _amioi(strict=False, tables=tuple(_AMIOI_TABLES)):
    model = dm.AmiOIModel(strict_validation=strict)
    model.meta.instrument.name = "NIRISS"
    model.meta.observation.date = "2022-01-01"
    model.meta.origin = "STScI"
    model.meta.telescope = "JWST"
    model.meta.program.pi_name = "Pi"
    model.meta.target.proposer_name = "Target"
    model.meta.oifits.array_name = "g7s6"
    model.meta.oifits.instrument_mode = "NRM"
    for name in tables:
        setattr(model, name, np.zeros(1, dtype=_AMIOI_TABLES[name]))
    return model


@pytest.mark.parametrize("strict", [True, False])
def test_amioi_valid(strict):
    assert _validation_warnings(_amioi(strict)) == []


def test_amioi_validate_maps_oifits_keywords():
    """Validation fills in the OIFITS keywords derived from the JWST ones."""
    model = _amioi()
    derived = model.meta.oifits.derived
    assert derived.content is None

    model.validate()

    assert derived.content == "OIFITS2"
    assert derived.observer == "Pi"
    assert derived.object == "Target"
    assert derived.t3.array_name == "g7s6"
    assert derived.vis2.instrument_name == "NIRISS"
    assert derived.q4.date_obs == "2022-01-01"
    assert derived.wavelength.revn == 2
    assert derived.array.frame == "SKY"
    assert (derived.array.x, derived.array.y, derived.array.z) == (0.0, 0.0, 0.0)


def test_amioi_validate_keeps_existing_array_values():
    model = _amioi()
    model.meta.oifits.derived.array.frame = "GEOCENTRIC"
    model.meta.oifits.derived.array.x = 1.5
    model.validate()
    assert model.meta.oifits.derived.array.frame == "GEOCENTRIC"
    assert model.meta.oifits.derived.array.x == 1.5


def test_amioi_validate_object_falls_back_to_catalog_name():
    model = _amioi()
    model.meta.target.proposer_name = ""
    model.meta.target.catalog_name = "Catalog"
    model.validate()
    assert model.meta.oifits.derived.object == "Catalog"


@pytest.mark.parametrize(
    "tables",
    [
        ("target", "wavelength", "vis2"),
        ("array", "wavelength", "vis2"),
        ("array", "target", "vis2"),
    ],
    ids=["no_array", "no_target", "no_wavelength"],
)
@pytest.mark.parametrize("strict", [True, False])
def test_amioi_missing_table(strict, tables):
    _check_failure(_amioi(strict, tables), strict, ValidationError)


@pytest.mark.parametrize("strict", [True, False])
def test_amioi_missing_observable_table(strict):
    """At least one of vis, vis2, t3 or q4 is required."""
    tables = ("array", "target", "wavelength")
    _check_failure(_amioi(strict, tables), strict, ValidationError)


@pytest.mark.parametrize("strict", [True, False])
def test_amioi_missing_required_meta(strict):
    model = _amioi(strict)
    model.meta.program.pi_name = None
    _check_failure(model, strict, ValidationError)


# ABVegaOffsetModel


def _abvega(strict=False, instrument="MIRI", columns=("filter", "abvega_offset"), nrows=1):
    model = dm.ABVegaOffsetModel(strict_validation=strict)
    _fill_reference_meta(model, instrument)
    model.abvega_offset = Table({name: np.zeros(nrows) for name in columns})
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
    assert _validation_warnings(_abvega(strict, instrument, columns)) == []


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
    model = _abvega(strict, instrument, columns, nrows)
    _check_failure(model, strict)


@pytest.mark.parametrize("strict", [True, False])
def test_abvega_offset_missing_reference_meta(strict):
    """The ReferenceFileModel checks still apply."""
    model = dm.ABVegaOffsetModel(strict_validation=strict)
    model.abvega_offset = Table({"filter": [0.0], "abvega_offset": [0.0]})
    if strict:
        with pytest.raises(ValueError, match="missing values"):
            model.validate()
    else:
        # the missing instrument name also trips the model's own check
        messages = [str(w.message) for w in _validation_warnings(model)]
        assert any("missing values" in message for message in messages)
