from datetime import datetime

import numpy as np
import pytest
from astropy import units as u

from stdatamodels.exceptions import ValidationWarning
from stdatamodels.jwst import datamodels


def test_miri_wfss_photom():
    """Test the MIRI WFSS photom data is of the correct form."""

    phot_model = datamodels.MirWfssPhotomModel()

    wfss_photmjsr = 5.53750e-01 * u.MJy * (1 / u.steradian) * (1 / u.DN) * (u.second)
    nelem = 380
    wfss_photmjsr_error = 2.608179e-01
    subarray = "FULL"
    wavelength = np.linspace(5.0, 14.0, nelem)
    relresponse = np.linspace(0.001, 0.01, nelem)
    reluncertainty = np.linspace(0.001, 0.01, nelem)

    new_dtype = np.dtype(
        [
            ("filter", "S12"),
            ("subarray", "S15"),
            ("photmjsr", "f4"),
            ("uncertainty", "f4"),
            ("nelem", "i2"),  # int16 per schema
            ("wavelength", "f4", nelem),
            ("relresponse", "f4", nelem),
            ("reluncertainty", "f4", nelem),
        ]
    )

    phot_table = np.array(
        [
            (
                "P750L",
                "FULL",
                float(wfss_photmjsr.value),
                wfss_photmjsr_error,
                nelem,
                wavelength,
                relresponse,
                reluncertainty,
            )
        ],
        dtype=new_dtype,
    )

    p_unit_str = str(wfss_photmjsr.unit)
    w_unit_str = str(u.micron)

    # Now the model will recognize the columns
    phot_model.phot_table = phot_table
    phot_model.meta.filename = "MIR_WFSS_PHOTOM.FITS"
    phot_model.meta.author = "A. Petric"
    phot_model.meta.origin = "STScI"
    phot_model.meta.instrument.name = "MIRI"  # Ensure instrument is set
    phot_model.meta.exposure.type = "MIR_WFSS"
    phot_model.meta.description = "MIRI WFSS PHOTOM reference file."
    phot_model.meta.pedigree = "INFLIGHT 2022-07-08 2024-05-09"
    phot_model.meta.useafter = "2022-04-01T00:00:00"
    phot_model.meta.reftype = "photom"
    phot_model.meta.instrument.detector = "MIRIMAGE"

    # Use datetime.now(timezone.utc) as utcnow() is deprecated in newer Python
    phot_model.meta.date = datetime.now().isoformat()

    with pytest.warns(ValidationWarning, match="'phot_unit' is a required property"):
        # Cover an issue where ref files were delivered with phot_unit missing
        phot_model.validate()

    phot_model.phot_unit = p_unit_str
    phot_model.wave_unit = w_unit_str
    phot_model.validate()

    assert phot_model.meta.instrument.name == "MIRI"
    assert phot_model.meta.instrument.detector == "MIRIMAGE"
    assert phot_model.meta.reftype == "photom"
    assert phot_model.meta.exposure.type == "MIR_WFSS"
    assert phot_model.phot_unit == p_unit_str
    assert phot_model.wave_unit == w_unit_str
    assert phot_model.phot_table["filter"][0] == "P750L"
    assert phot_model.phot_table["photmjsr"][0] == pytest.approx(float(wfss_photmjsr.value))
    assert phot_model.phot_table["uncertainty"][0] == pytest.approx(float(wfss_photmjsr_error))
    np.testing.assert_allclose(phot_model.phot_table["wavelength"][0], wavelength, atol=1e-7)
    np.testing.assert_allclose(phot_model.phot_table["relresponse"][0], relresponse, atol=1e-7)
    np.testing.assert_allclose(
        phot_model.phot_table["reluncertainty"][0], reluncertainty, atol=1e-7
    )
