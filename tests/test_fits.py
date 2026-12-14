import re

import asdf.schema
import numpy as np
import pytest
from asdf.exceptions import ValidationError
from astropy.io import fits
from astropy.table import Table
from numpy.testing import assert_allclose, assert_array_equal

from stdatamodels import DataModel, fits_support

from .models import FitsModel, PureFitsModel, TableModel


def records_equal(a, b):
    a = a.item()
    b = b.item()
    a_size = len(a)
    b_size = len(b)
    equal = a_size == b_size
    for i in range(a_size):
        if not equal:
            break
        equal = a[i] == b[i]
    return equal


def test_from_new_hdulist():
    with pytest.raises(AttributeError):
        hdulist = fits.HDUList()
        with FitsModel(hdulist) as dm:
            dm.foo  # noqa: B018


def test_from_new_hdulist2():
    hdulist = fits.HDUList()
    data = np.empty((50, 50), dtype=np.float32)
    primary = fits.PrimaryHDU()
    hdulist.append(primary)
    science = fits.ImageHDU(data=data, name="SCI")
    hdulist.append(science)
    with FitsModel(hdulist) as dm:
        dm.dq = dm.get_default("dq")
        dq = dm.dq
        assert dq is not None


def test_setting_arrays_on_fits():
    hdulist = fits.HDUList()
    data = np.empty((50, 50), dtype=np.float32)
    primary = fits.PrimaryHDU()
    hdulist.append(primary)
    science = fits.ImageHDU(data=data, name="SCI")
    hdulist.append(science)
    with FitsModel(hdulist) as dm:
        dm.data = np.empty((50, 50), dtype=np.float32)
        dm.dq = np.empty((10,), dtype=np.uint32)


def test_from_scratch(tmp_path):
    file_path = tmp_path / "test.fits"

    with FitsModel((50, 50)) as dm:
        rng = np.random.default_rng(42)
        data = np.asarray(rng.random((50, 50)), np.float32)
        dm.data[...] = data

        dm.meta.telescope = "EYEGLASSES"

        dm.to_fits(file_path)

        with FitsModel(file_path) as dm2:
            dm2.dq = dm2.get_default("dq")
            assert dm2.shape == (50, 50)
            assert dm2.meta.telescope == "EYEGLASSES"
            assert dm2.dq.dtype.name == "uint32"
            assert np.all(dm2.data == data)


def test_extra_fits(tmp_path):
    file_path = tmp_path / "test.fits"

    with FitsModel() as dm:
        dm.save(file_path)

    file_path2 = tmp_path / "test2.fits"

    with fits.open(file_path) as hdul:
        hdul[0].header["FOO"] = "BAR"
        hdul.writeto(file_path2, overwrite=True)

    with DataModel(file_path2) as dm:
        assert any(h for h in dm.extra_fits.PRIMARY.header if h == ["FOO", "BAR", ""])


def test_extra_fits_unsigned_table_roundtrip(tmp_path):
    """Test that unsigned int tables are preserved properly in extra_fits."""
    original = tmp_path / "original.fits"
    resaved = tmp_path / "resaved.fits"
    values = np.array([0, 1, 2**31, 2**32 - 1], dtype=np.uint32)
    table = np.empty(len(values), dtype=[("VALUE", np.uint32)])
    table["VALUE"] = values

    with fits.HDUList([fits.PrimaryHDU(), fits.BinTableHDU(table, name="EXTRA")]) as hdulist:
        hdulist.writeto(original)

    with fits.open(original) as hdulist:
        assert_array_equal(hdulist["EXTRA"].data["VALUE"], values)

    with DataModel(original) as model:
        assert_array_equal(model.instance["extra_fits"]["EXTRA"]["data"]["VALUE"], values)
        model.save(resaved)

    with fits.open(resaved) as hdulist:
        assert_array_equal(hdulist["EXTRA"].data["VALUE"], values)


@pytest.mark.parametrize("extension", ["fits", "asdf"])
@pytest.mark.parametrize(
    ("unit", "assigned_unit", "asdf_unit"),
    [
        (None, None, None),
        ("um", "um", "um"),
        ("Celsius", "deg_C", "deg_C"),
        ("micron", "micron", "um"),
        ("m / s", "m / s", "m / s"),
        ("DN / s", "DN / s", "DN / s"),
        ("pixels", "pixels", "pixels"),
        ("MJy^2/sr^2", "MJy2 / sr2", "MJy2 / sr2"),
    ],
)
def test_assign_fits_rec_with_unsigned_column(tmp_path, extension, unit, assigned_unit, asdf_unit):
    """
    Preserve unsigned values and units when assigning a FITS_rec directly.

    A previous version would naively convert FITS_rec to np array,
    which exposes the unsigned int bug.
    """
    original = tmp_path / "original.fits"
    output = tmp_path / f"assigned.{extension}"
    values = np.array([0, 1, 2**15, 2**16 - 1], dtype=np.uint16)

    with TableModel((len(values),)) as model:
        model.table["uint16_column"][:] = values
        model.save(original)

    with fits.open(original, mode="update") as hdulist:
        column_index = hdulist["TABLE"].columns.names.index("uint16_column") + 1
        if unit is not None:
            hdulist["TABLE"].header[f"TUNIT{column_index}"] = unit

    with fits.open(original) as hdulist, TableModel() as model:
        record = hdulist["TABLE"].data
        assert_array_equal(record["uint16_column"], values)
        assert record.columns["uint16_column"].unit == unit
        with pytest.warns(UserWarning, match="Attempting to coerce FITS_rec to astropy Table"):
            model.table = record
        assert isinstance(model.table, Table)
        assert_array_equal(model.table["uint16_column"], values)
        actual_unit = model.table["uint16_column"].unit
        assert (str(actual_unit) if actual_unit is not None else None) == assigned_unit
        assert model.table["int16_column"].unit is None
        model.save(output)

    with TableModel(output) as model:
        assert_array_equal(model.table["uint16_column"], values)
        actual_unit = model.table["uint16_column"].unit
        loaded_unit = assigned_unit if extension == "fits" else asdf_unit
        assert (str(actual_unit) if actual_unit is not None else None) == loaded_unit

    if extension == "fits":
        with fits.open(output) as hdulist:
            assert hdulist["TABLE"].header.get(f"TUNIT{column_index}") == assigned_unit


def test_assign_fits_rec_units_with_reordered_and_extra_columns(tmp_path):
    """FITS record units follow their columns through reordering and casting."""
    schema = {
        "type": "object",
        "properties": {
            "table": {
                "allow_extra_columns": True,
                "datatype": [
                    {"name": "value", "datatype": "uint32"},
                    {"name": "wavelength", "datatype": "float32"},
                ],
            }
        },
    }
    data = np.array(
        [(1.5, 65535, 3.0)],
        dtype=[("Wavelength", "f8"), ("VALUE", "u2"), ("EXTRA", "f4")],
    )
    hdu = fits.BinTableHDU(data, name="TABLE")
    for index, unit in enumerate(("micron", "pixels", "DN / s"), start=1):
        hdu.header[f"TUNIT{index}"] = unit
    path = tmp_path / "input.fits"
    fits.HDUList([fits.PrimaryHDU(), hdu]).writeto(path)

    with fits.open(path) as hdulist, DataModel(schema=schema) as model:
        with pytest.warns(UserWarning, match="Attempting to coerce FITS_rec to astropy Table"):
            model.table = hdulist["TABLE"].data
        assert model.table.colnames == ["value", "wavelength", "EXTRA"]
        assert_array_equal(model.table["value"], [65535])
        assert str(model.table["value"].unit) == "pixels"
        assert str(model.table["wavelength"].unit) == "micron"
        assert str(model.table["EXTRA"].unit) == "DN / s"


def test_assign_fits_rec_without_column_definitions():
    """A FITS record without column definitions can be assigned without units."""
    schema = {
        "type": "object",
        "properties": {"table": {"datatype": [{"name": "value", "datatype": "int32"}]}},
    }
    record = fits.FITS_rec(np.array([(1,), (2,)], dtype=[("value", "i4")]))
    assert record.columns is None

    with DataModel(schema=schema) as model:
        with pytest.warns(UserWarning, match="Attempting to coerce FITS_rec to astropy Table"):
            model.table = record
        assert_array_equal(model.table["value"], [1, 2])
        assert model.table["value"].unit is None


def test_asdf_extension_data_is_view(tmp_path):
    """
    Ensure that array-like data are not duplicated in the asdf extension.

    The asdf extension should contain a view of the data, not the data itself.
    This should be the same for both schema-defined data and extra_fits data.
    """
    file_path = tmp_path / "test.fits"

    # Make a fits hdulist, add a SCI extension and an extra_fits extension
    # both with array-like data
    hdul = fits.HDUList()
    hdul.append(fits.PrimaryHDU())
    hdul.append(fits.ImageHDU(data=np.zeros((100, 100), dtype=np.float32), name="SCI"))
    extra_data = np.ones((100, 100), dtype=np.float32)
    hdul.append(fits.ImageHDU(data=extra_data, name="EXTRA"))
    hdul.writeto(file_path, overwrite=True)

    # cycle through save/load to get the ASDF extension updated with extra fits
    with FitsModel(file_path) as dm:
        dm.save(file_path)

    # check that the ASDF extension does NOT contain any of the large data arrays
    with fits.open(file_path) as hdul:
        asdf_bytes = hdul["ASDF"].data[0][0]
        asdf_bytesize = asdf_bytes.size * asdf_bytes.itemsize
        extra_bytesize = extra_data.size * extra_data.itemsize
        assert asdf_bytesize < extra_bytesize

    # check that the ASDF extension contains a view of the extra_fits data
    with FitsModel(file_path) as dm2:
        assert_allclose(dm2._asdf.tree["extra_fits"]["EXTRA"]["data"], extra_data)


def test_hdu_order(tmp_path):
    file_path = tmp_path / "test.fits"

    with FitsModel(data=np.array([[0.0]]), dq=np.array([[0.0]]), err=np.array([[0.0]])) as dm:
        dm.save(file_path)

    with fits.open(file_path, memmap=False) as hdulist:
        assert hdulist[1].header["EXTNAME"] == "SCI"
        assert hdulist[2].header["EXTNAME"] == "DQ"
        assert hdulist[3].header["EXTNAME"] == "ERR"


def test_fits_comments(tmp_path):
    file_path = tmp_path / "test.fits"

    with FitsModel() as dm:
        dm.meta.origin = "STScI"
        dm.meta.table_key = "foo"
        dm.table = dm.get_default("table")
        dm.save(file_path)

    with fits.open(file_path, memmap=False) as hdulist:
        assert any(
            c
            for c in hdulist[0].header.cards
            if c.comment == "Organization responsible for creating file"
        )
        assert any(c for c in hdulist["TABLE"].header.cards if c.comment == "Table comment")


def test_table_extension_comments_roundtrip(tmp_path):
    """Reloaded table metadata does not erase default extension-card comments."""
    original = tmp_path / "original.fits"
    output = tmp_path / "resaved.fits"
    with TableModel((1,)) as model:
        model.save(original)

    with TableModel(original) as model:
        table = model.table
        assert table.meta["EXTNAME"] == "TABLE"
        assert table.meta["EXTVER"] == 1
        model.save(output)
        assert table.meta["EXTNAME"] == "TABLE"
        assert table.meta["EXTVER"] == 1

    with fits.open(original) as before, fits.open(output) as after:
        for keyword in ("EXTNAME", "EXTVER"):
            assert before["TABLE"].header.comments[keyword]
            assert after["TABLE"].header[keyword] == before["TABLE"].header[keyword]
            assert (
                after["TABLE"].header.comments[keyword] == before["TABLE"].header.comments[keyword]
            )


@pytest.mark.parametrize("cached", [False, True])
@pytest.mark.parametrize("existing_type", [fits.ImageHDU, fits.BinTableHDU])
def test_replace_hdu_with_table(cached, existing_type):
    """Table replacement preserves header cards and units with or without a cache."""
    existing = existing_type(name="TABLE")
    existing.header["OBSERVER"] = ("Jane", "Observer name")
    existing.header.append(("COMMENT", "first"))
    existing.header.append(("COMMENT", "second"))
    table = Table({"value": np.array([1.0], dtype="f4")})
    table["value"].unit = "micron"
    cache = {("TABLE", 1): existing} if cached else None

    with fits.HDUList([fits.PrimaryHDU(), existing]) as hdulist:
        result = fits_support._get_or_make_hdu(
            hdulist, "TABLE", index=0, hdu_type=fits.BinTableHDU, value=table, _cache=cache
        )
        assert hdulist["TABLE"] is result
        assert len(hdulist) == 2
        assert result.header["OBSERVER"] == "Jane"
        assert result.header.comments["OBSERVER"] == "Observer name"
        assert list(result.header["COMMENT"]) == ["first", "second"]
        assert result.header["TUNIT1"] == "micron"
        assert str(table["value"].unit) == "micron"
        assert_array_equal(result.data["value"], [1.0])
        if cached:
            assert cache[("TABLE", 1)] is result


def test_cached_hdu_type_replacement():
    """Replacing a cached HDU updates the cache for subsequent lookups."""
    existing = fits.ImageHDU(name="TABLE")
    cache = {("TABLE", 1): existing}
    with fits.HDUList([fits.PrimaryHDU(), existing]) as hdulist:
        result = fits_support._get_or_make_hdu(
            hdulist, "TABLE", index=0, hdu_type=fits.BinTableHDU, _cache=cache
        )
        assert (
            fits_support._get_or_make_hdu(
                hdulist, "TABLE", index=0, hdu_type=fits.BinTableHDU, _cache=cache
            )
            is result
        )
        assert hdulist["TABLE"] is result


def test_table_replaces_preexisting_hdu():
    """The FITS writer finds a pre-existing HDU when initializing its cache."""
    existing = fits.ImageHDU(name="TABLE")
    existing.header["OBSERVER"] = "Jane"
    table = Table({"value": np.array([1.0], dtype="f4")})
    schema = {
        "type": "object",
        "properties": {
            "table": {
                "fits_hdu": "TABLE",
                "datatype": [{"name": "value", "datatype": "float32"}],
                "ndim": 1,
            }
        },
    }

    with fits.HDUList([fits.PrimaryHDU(), existing]) as hdulist:
        fits_support.to_fits({"table": table}, schema, hdulist=hdulist)
        assert len([hdu for hdu in hdulist if hdu.name == "TABLE"]) == 1
        assert isinstance(hdulist["TABLE"], fits.BinTableHDU)
        assert hdulist["TABLE"].header["OBSERVER"] == "Jane"
        assert_array_equal(hdulist["TABLE"].data["value"], [1.0])


def test_metadata_doesnt_override(tmp_path):
    file_path = tmp_path / "test.fits"

    with FitsModel() as dm:
        dm.save(file_path)

    with fits.open(file_path, mode="update", memmap=False) as hdulist:
        hdulist[0].header["ORIGIN"] = "UNDER THE COUCH"

    with FitsModel(file_path) as dm:
        assert dm.meta.origin == "UNDER THE COUCH"


def test_non_contiguous_array(tmp_path):
    file_path = tmp_path / "test.fits"

    data = np.arange(60, dtype=np.float32).reshape(5, 12)
    err = data[::-1, ::2]

    with FitsModel() as dm:
        dm.data = data
        dm.err = err
        dm.save(file_path)

    with FitsModel(file_path) as dm:
        assert_array_equal(dm.data, data)
        assert_array_equal(dm.err, err)


def test_table_with_metadata(tmp_path):
    file_path = tmp_path / "test.fits"

    schema = {
        "allOf": [
            asdf.schema.load_schema(
                "http://example.com/schemas/core_metadata", resolve_references=True
            ),
            {
                "type": "object",
                "properties": {
                    "flux_table": {
                        "title": "Photometric flux conversion table",
                        "fits_hdu": "FLUX",
                        "datatype": [
                            {"name": "parameter", "datatype": ["ascii", 7]},
                            {"name": "factor", "datatype": "float64"},
                            {"name": "uncertainty", "datatype": "float64"},
                        ],
                    },
                    "meta": {
                        "type": "object",
                        "properties": {
                            "fluxinfo": {
                                "title": "Information about the flux conversion",
                                "type": "object",
                                "properties": {
                                    "exposure": {
                                        "title": "Description of exposure analyzed",
                                        "type": "string",
                                        "fits_hdu": "FLUX",
                                        "fits_keyword": "FLUXEXP",
                                    }
                                },
                            }
                        },
                    },
                },
            },
        ]
    }

    class FluxModel(DataModel):
        def __init__(self, init=None, flux_table=None, **kwargs):
            super().__init__(init=init, schema=schema, **kwargs)

            if flux_table is not None:
                self.flux_table = flux_table

    flux_im = [
        ("F560W", 1.0e-5, 1.0e-7),
        ("F770W", 1.1e-5, 1.6e-7),
    ]
    with FluxModel(flux_table=flux_im) as datamodel:
        datamodel.meta.fluxinfo.exposure = "Exposure info"
        datamodel.save(file_path, overwrite=True)
        del datamodel

    with fits.open(file_path, memmap=False) as hdulist:
        assert len(hdulist) == 3
        assert isinstance(hdulist[1], fits.BinTableHDU)
        assert hdulist[1].name == "FLUX"
        assert hdulist[2].name == "ASDF"


def test_replace_table(tmp_path):
    file_path = tmp_path / "test.fits"
    file_path2 = tmp_path / "test2.fits"

    schema_narrow = {
        "allOf": [
            asdf.schema.load_schema(
                "http://example.com/schemas/core_metadata", resolve_references=True
            ),
            {
                "type": "object",
                "properties": {
                    "data": {
                        "title": "relative sensitivity table",
                        "fits_hdu": "RELSENS",
                        "datatype": [
                            {"name": "TYPE", "datatype": ["ascii", 16]},
                            {"name": "T_OFFSET", "datatype": "float32"},
                            {"name": "DECAY_PEAK", "datatype": "float32"},
                            {"name": "DECAY_FREQ", "datatype": "float32"},
                            {"name": "TAU", "datatype": "float32"},
                        ],
                    }
                },
            },
        ]
    }

    schema_wide = {
        "allOf": [
            asdf.schema.load_schema(
                "http://example.com/schemas/core_metadata", resolve_references=True
            ),
            {
                "type": "object",
                "properties": {
                    "data": {
                        "title": "relative sensitivity table",
                        "fits_hdu": "RELSENS",
                        "datatype": [
                            {"name": "TYPE", "datatype": ["ascii", 16]},
                            {"name": "T_OFFSET", "datatype": "float64"},
                            {"name": "DECAY_PEAK", "datatype": "float64"},
                            {"name": "DECAY_FREQ", "datatype": "float64"},
                            {"name": "TAU", "datatype": "float64"},
                        ],
                    }
                },
            },
        ]
    }

    x = np.array(
        [("string", 1.0, 2.0, 3.0, 4.0)],
        dtype=[
            ("TYPE", "S16"),
            ("T_OFFSET", np.float32),
            ("DECAY_PEAK", np.float32),
            ("DECAY_FREQ", np.float32),
            ("TAU", np.float32),
        ],
    )

    m = DataModel(schema=schema_narrow)
    m.data = x
    m.to_fits(file_path, overwrite=True)

    with fits.open(file_path, memmap=False) as hdulist:
        assert records_equal(x, np.asarray(hdulist[1].data))
        assert hdulist[1].data.dtype[1].str == ">f4"
        assert hdulist[1].header["TFORM2"] == "E"

    with DataModel(file_path, schema=schema_wide) as m:
        m.to_fits(file_path2, overwrite=True)

    with fits.open(file_path2, memmap=False) as hdulist:
        assert records_equal(x, np.asarray(hdulist[1].data))
        assert hdulist[1].data.dtype[1].str == ">f8"
        assert hdulist[1].header["TFORM2"] == "D"


@pytest.mark.parametrize("initialization", ["dict", "instance"])
@pytest.mark.parametrize(
    ("keyword", "limit", "message"),
    [("ndim", 2, "Expected 2, got 1"), ("max_ndim", 0, "Expected max of 0, got 1")],
)
def test_table_fits_save_rejects_invalid_table_dimensions(
    tmp_path, initialization, keyword, limit, message
):
    """FITS saving rejects invalid table dimensions when assignment is bypassed."""
    schema = {
        "type": "object",
        "properties": {
            "meta": {"type": "object", "properties": {}},
            "table": {
                "fits_hdu": "TABLE",
                "datatype": [{"name": "vector", "datatype": "float32", "shape": [2]}],
                keyword: limit,
            },
        },
    }
    table = Table({"vector": np.array([[1.0, 2.0]], dtype="f4")})
    initial = {"meta": {}, "table": table} if initialization == "dict" else None
    with DataModel(initial, schema=schema, validate_arrays=False) as model:
        if initialization == "instance":
            model.instance["table"] = table
        with pytest.raises(ValidationError, match=message):
            model.save(tmp_path / "invalid.fits")


@pytest.mark.parametrize("ext", ["fits", "asdf"])
def test_table_with_unsigned_int(tmp_path, ext):
    file_path = tmp_path / f"test.{ext}"

    schema = {
        "title": "Test data model",
        "$schema": "http://stsci.edu/schemas/asdf/asdf-schema-1.1.0",
        "type": "object",
        "properties": {
            "meta": {"type": "object", "properties": {}},
            "test_table": {
                "title": "Test table",
                "fits_hdu": "TESTTABL",
                "datatype": [
                    {"name": "FLOAT64_COL", "datatype": "float64"},
                    {"name": "UINT32_COL", "datatype": "uint32"},
                ],
            },
        },
    }

    with DataModel(schema=schema) as dm:
        float64_info = np.finfo(np.float64)
        rng = np.random.default_rng(42)
        float64_arr = rng.uniform(size=(10,))
        float64_arr[0] = float64_info.min
        float64_arr[-1] = float64_info.max

        uint32_info = np.iinfo(np.uint32)
        uint32_arr = rng.integers(uint32_info.min, uint32_info.max + 1, size=(10,), dtype=np.uint32)
        uint32_arr[0] = uint32_info.min
        uint32_arr[-1] = uint32_info.max

        test_table = np.array(
            list(zip(float64_arr, uint32_arr, strict=False)), dtype=dm.get_dtype("test_table")
        )

        def assert_table_correct(model):
            for col_name, col_data in [("FLOAT64_COL", float64_arr), ("UINT32_COL", uint32_arr)]:
                assert np.can_cast(model.test_table[col_name].dtype, col_data.dtype, "equiv")
                assert np.array_equal(model.test_table[col_name], col_data)

        # The datamodel casts our array to astropy Table on assignment, so here we're
        # checking that the data survived the casting.
        dm.test_table = test_table
        assert_table_correct(dm)

        # Confirm that saving the table (and converting the uint32 values to signed int w/TZEROn)
        # doesn't mangle the data.
        dm.save(file_path)
        assert_table_correct(dm)

    # Confirm that the data loads from the file intact (converting the signed ints back to
    # the appropriate uint32 values).
    with DataModel(file_path, schema=schema) as dm2:
        assert_table_correct(dm2)


def test_table_invalid_values_roundtrip_without_masking(tmp_path):
    """Astropy Table default is to turn any array with NaNs into MaskedColumn, but we don't want that."""
    file_path = tmp_path / "invalid_values.fits"
    values = np.array([1.0, np.nan, np.inf, -np.inf])

    with TableModel((len(values),)) as model:
        model.table["float32_column"][:] = values
        model.save(file_path)

    with TableModel(file_path) as model:
        assert not np.ma.isMaskedArray(model.table["float32_column"])
        assert_array_equal(model.table["float32_column"], values)


def test_metadata_from_fits(tmp_path):
    file_path = tmp_path / "test.fits"
    file_path2 = tmp_path / "test2.fits"

    mask = np.array([[0, 1], [2, 3]])
    fits.ImageHDU(data=mask, name="DQ").writeto(file_path)
    with FitsModel(file_path) as dm:
        dm.save(file_path2)

    with fits.open(file_path2, memmap=False) as hdulist:
        assert hdulist[2].name == "ASDF"


def test_get_short_doc():
    assert fits_support._get_short_doc({}) == ""
    assert fits_support._get_short_doc({"title": "Some schema title."}) == "Some schema title."
    assert (
        fits_support._get_short_doc({"title": "Some schema title.\nWhoops, another line."})
        == "Some schema title."
    )
    assert (
        fits_support._get_short_doc(
            {
                "title": "Some schema title.",
                "description": "Some schema description.",
            }
        )
        == "Some schema title."
    )
    assert (
        fits_support._get_short_doc(
            {
                "description": "Some schema description.",
            }
        )
        == "Some schema description."
    )
    assert (
        fits_support._get_short_doc(
            {
                "description": "Some schema description.\nWhoops, another line.",
            }
        )
        == "Some schema description."
    )


def test_from_hdulist(tmp_path):
    file_path = tmp_path / "test.fits"

    with FitsModel((10, 10)) as dm:
        dm.save(file_path)

    with fits.open(file_path, memmap=False) as hdulist:
        with FitsModel(hdulist) as dm:
            dm.data  # noqa: B018
        assert not hdulist.fileinfo(0)["file"].closed


@pytest.mark.parametrize(
    "keyword,result",
    [
        ("BZERO", True),
        ("TFORM53", True),
        ("SIMPLE", True),
        ("EXTEND", True),
        ("INSTRUME", False),
    ],
)
def test_is_builtin_fits_keyword(keyword, result):
    assert fits_support.is_builtin_fits_keyword(keyword) is result


def test_no_asdf_extension(tmp_path):
    """Verify an ASDF extension is not written out"""
    path = tmp_path / "no_asdf.fits"

    with PureFitsModel((5, 5)) as m:
        m.save(path)

    with fits.open(path, memmap=False) as hdulist:
        assert "ASDF" not in hdulist


def test_no_asdf_extension_extra_fits(tmp_path):
    path = tmp_path / "no_asdf.fits"

    extra_fits = {
        "ASDF": {
            "header": [
                ["CHECKSUM", "9kbGAkbF9kbFAkbF", "HDU checksum updated 2018-03-07T08:48:27"],
                ["DATASUM", "136453353", "data unit checksum updated 2018-03-07T08:48:27"],
            ]
        }
    }

    with PureFitsModel((5, 5)) as m:
        m.extra_fits = {}
        m.extra_fits.instance.update(extra_fits)
        assert "ASDF" in m.extra_fits.instance
        assert "CHECKSUM" in m.extra_fits.ASDF.header[0]
        assert "DATASUM" in m.extra_fits.ASDF.header[1]
        m.save(path)

    with fits.open(path, memmap=False) as hdulist:
        assert "ASDF" not in hdulist

    with PureFitsModel(path) as m:
        with pytest.raises(AttributeError):
            m.extra_fits  # noqa: B018


def test_ndarray_validation(tmp_path):
    file_path = tmp_path / "test.fits"

    # Wrong dtype
    hdu = fits.ImageHDU(data=np.ones((4, 4), dtype=np.float64), name="SCI")
    hdul = fits.HDUList([fits.PrimaryHDU(), hdu])
    hdul.writeto(file_path)

    # Should be able to cast
    with FitsModel(file_path, strict_validation=True, validate_arrays=True) as model:
        model.validate()

    # Wrong dimensions
    hdu = fits.ImageHDU(data=np.ones((4,), dtype=np.float64), name="SCI")
    hdul = fits.HDUList([fits.PrimaryHDU(), hdu])
    hdul.writeto(file_path, overwrite=True)

    # Can't cast this problem away
    with pytest.raises(ValueError, match="Array has wrong number of dimensions"):
        with FitsModel(file_path, strict_validation=True, validate_arrays=True) as model:
            model.validate()


def test_resave_duplication_bug(tmp_path):
    """
    An issue in asdf (https://github.com/asdf-format/asdf/issues/1232)
    resulted in duplication of data when a model was read from and then
    written to a fits file.
    """
    fn1 = tmp_path / "test1.fits"
    fn2 = tmp_path / "test2.fits"

    arr = np.zeros((1000, 100), dtype="f4")
    m = FitsModel(arr)
    m.save(fn1)

    m2 = FitsModel(fn1)
    m2.save(fn2)

    with fits.open(fn1) as ff1, fits.open(fn2) as ff2:
        assert ff1["ASDF"].size == ff2["ASDF"].size


@pytest.mark.parametrize("dimension", [None, "ndim", "max_ndim", "both"])
def test_table_linking(tmp_path, dimension):
    """Table HDUs remain linked with and without valid dimension constraints."""
    file_path = tmp_path / "test.fits"

    schema = {
        "title": "Test data model",
        "$schema": "http://stsci.edu/schemas/asdf/asdf-schema-1.1.0",
        "type": "object",
        "properties": {
            "meta": {"type": "object", "properties": {}},
            "test_table": {
                "title": "Test table",
                "fits_hdu": "TESTTABL",
                "datatype": [
                    {"name": "A_COL", "datatype": "uint8"},
                    {"name": "B_COL", "datatype": "uint8"},
                    {"name": "vector", "datatype": "float32", "shape": [2]},
                ],
            },
        },
    }
    if dimension == "both":
        schema["properties"]["test_table"].update(ndim=1, max_ndim=1)
    elif dimension is not None:
        schema["properties"]["test_table"][dimension] = 1

    with DataModel(schema=schema) as dm:
        test_array = np.array(
            [(1, 2, [1.0, 2.0]), (3, 4, [3.0, 4.0])],
            dtype=[("A_COL", "i1"), ("B_COL", "i1"), ("vector", "f4", (2,))],
        )
        dm.test_table = test_array
        assert isinstance(dm.test_table, Table)
        dm.save(file_path)
        paths = [file_path]
        if dimension == "both":
            path_from_dict = tmp_path / "from_dict.fits"
            with DataModel(
                {"meta": {}, "test_table": dm.test_table}, schema=schema, validate_arrays=False
            ) as model:
                model.save(path_from_dict)
            paths.append(path_from_dict)

    for path in paths:
        with fits.open(path) as ff:
            assert len([hdu for hdu in ff if hdu.name == "TESTTABL"]) == 1
            assert_array_equal(ff["TESTTABL"].data["A_COL"], [1, 3])
            assert_array_equal(ff["TESTTABL"].data["B_COL"], [2, 4])
            assert_array_equal(ff["TESTTABL"].data["vector"], [[1.0, 2.0], [3.0, 4.0]])
            asdf_bytes = ff["ASDF"].data.tobytes()
            tree_string = asdf_bytes.split(b"...")[0].decode("ascii")
            unlinked_arrays = re.findall(r"source:\s+[^f]", tree_string)
            assert not len(unlinked_arrays), unlinked_arrays


def test_table_for_non_schema_data(tmp_path):
    """A structured array absent from the schema can be saved to FITS."""
    # make a file where some non-schema data is in the tree (not in the schema).
    # This simulates an old file where this condition might occur (perhaps after a schema
    # update).
    m = DataModel()
    m._instance["sneaky_table"] = np.array(
        [
            ("a", 1),
        ],
        dtype=[("foo", "S3"), ("bar", "f4")],
    )
    fn = tmp_path / "test.fits"
    m.save(fn)


def test_legacy_fits_linked_table_roundtrip(tmp_path):
    """Legacy linked tables preserve unsigned values in the tree and extra_fits."""
    original = tmp_path / "original.fits"
    resaved = tmp_path / "resaved.fits"
    values = np.array([0, 1, 2**15, 2**16 - 1], dtype=np.uint16)

    # create table with uint values, save it somewhere schema-defined for this model
    with TableModel((len(values),)) as model:
        model.table["uint16_column"][:] = values
        model.save(original)

    # model type is coerced to something where `table` isn't defined, even though
    # it's already in the asdf tree. This leads to a different load path,
    # where `fits_support._normalize_arrays` can be called directly on FITS_rec
    with DataModel(original) as model:
        assert isinstance(model.instance["table"], fits.FITS_rec)
        assert_array_equal(model.instance["table"]["uint16_column"], values)
        model.save(resaved)

    with DataModel(resaved) as model:
        assert_array_equal(model.instance["table"]["uint16_column"], values)
        assert_array_equal(model.instance["extra_fits"]["TABLE"]["data"]["uint16_column"], values)


def test_simple_array(tmp_path):
    """Test that list-type metadata does not generate empty output HDUs."""
    file_path = tmp_path / "test.fits"
    data_array_schema = {
        "allOf": [
            asdf.schema.load_schema(
                "http://example.com/schemas/core_metadata", resolve_references=True
            ),
            {
                "type": "object",
                "properties": {
                    "meta": {
                        "type": "object",
                        "properties": {
                            # store a simple array in metadata
                            "simple_array": {
                                "type": "array",
                                "items": {"type": "array", "items": {"type": "number"}},
                            },
                            # add more metadata after the list
                            "other_metadata": {"type": "string", "fits_keyword": "TEST"},
                        },
                    },
                    "data_array": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "data": {
                                    "fits_hdu": "SCI",
                                    "default": 0.0,
                                    "ndim": 2,
                                    "datatype": "float64",
                                },
                            },
                        },
                    },
                },
            },
        ]
    }

    # Make a model with 3 data arrays, a simple array of metadata values, and one
    # other metadata item that comes after the simple array in the schema.
    rng = np.random.default_rng(42)
    array1 = rng.random((5, 5))
    array2 = rng.random((5, 5))
    array3 = rng.random((5, 5))
    list_items = [[1, 2], [3, 4], [5, 6], [7, 8], [9, 10], [11, 12, 13]]
    with DataModel(schema=data_array_schema) as x:
        x.meta.other_metadata = "VALUE"
        for array_item in [array1, array2, array3]:
            x.data_array.append(x.data_array.item(data=array_item))
        assert len(x.data_array) == 3

        x.meta.simple_array = list_items
        assert len(x.meta.simple_array) == len(list_items)

        x.validate()
        x.to_fits(file_path)

    # FITS file has new extensions for the data arrays, but no extra extensions
    # for the simple array
    with fits.open(file_path) as hdulist:
        # one primary, 3 SCI extensions, 1 ASDF
        assert len(hdulist) == 5
        assert hdulist[0].header["TEST"] == "VALUE"
        for i, array_item in enumerate([array1, array2, array3]):
            hdu = hdulist[i + 1]
            assert hdu.name == "SCI"
            assert hdu.header["EXTVER"] == i + 1
            assert np.allclose(hdu.data, array_item)

    # All data and metadata roundtrip from the FITS file
    with DataModel(file_path, schema=data_array_schema) as x:
        assert len(x.data_array) == 3
        assert len(x.meta.simple_array) == len(list_items)
        assert x.meta.simple_array == list_items
        assert x.meta.other_metadata == "VALUE"
