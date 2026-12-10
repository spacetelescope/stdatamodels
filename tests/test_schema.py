import asdf
import astropy.units as u
import numpy as np
import pytest
from asdf.exceptions import ValidationError
from asdf.tags.core import NDArrayType
from astropy.coordinates import Angle, EarthLocation, Latitude, Longitude, SkyCoord
from astropy.modeling import models
from astropy.table import Column, NdarrayMixin, QTable, Table
from astropy.time import Time, TimeDelta
from astropy.utils.masked import Masked
from numpy.testing import assert_array_equal

from stdatamodels import DataModel
from stdatamodels.schema import merge_property_trees

from .models import BasicModel, FitsModel, TableModel, TransformModel, ValidationModel


@pytest.mark.parametrize("filename", ["test.asdf", "test.fits"])
def test_ad_hoc_attributes(filename, tmp_path):
    """
    Test that attributes unrecognized by the schema
    can still be assigned and written.
    """
    file_path = tmp_path / filename
    with DataModel() as dm:
        dm.meta.foo = {"a": 42, "b": ["a", "b", "c"]}

        dm.save(file_path)

    with DataModel(file_path) as dm2:
        assert dm2.meta.foo == {"a": 42, "b": ["a", "b", "c"]}


def test_find_fits_keyword():
    with FitsModel() as x:
        assert x.find_fits_keyword("TELESCOP") == ["meta.telescope"]


def test_search_schema():
    with BasicModel() as x:
        results = x.search_schema("origin")

    assert [x[0] for x in results] == ["meta.origin"]


def test_dictionary_like():
    with ValidationModel(strict_validation=True) as x:
        x.meta.string_attribute = "FOO"
        assert x["meta.string_attribute"] == "FOO"

        with pytest.raises(ValidationError):
            x["meta.string_attribute"] = 12

        with pytest.raises(KeyError):
            x["meta.FOO.BAR.BAZ"]


def test_to_flat_dict():
    array = np.arange(1024)

    with DataModel() as x:
        x.meta.origin = "FOO"
        x.data = array
        assert x["meta.origin"] == "FOO"

        d = x.to_flat_dict()

        assert d["meta.origin"] == "FOO"
        assert_array_equal(d["data"], array)

        d = x.to_flat_dict(include_arrays=False)
        assert "data" not in d


def test_to_flat_dict_table():
    """Table data is included by default and excluded when arrays are omitted."""
    with TableModel((1,)) as model:
        model.meta.origin = "FOO"
        model.table["int16_column"][:] = 42

        flat = model.to_flat_dict()
        assert_array_equal(flat["table"]["int16_column"], [42])

        flat = model.to_flat_dict(include_arrays=False)
        assert flat["meta.origin"] == "FOO"
        assert "table" not in flat


def test_to_flat_dict_ndarraytype(tmp_path):
    file_path = tmp_path / "test.asdf"

    array = np.arange(1024)
    with asdf.AsdfFile() as af:
        af["data"] = array
        af.write_to(file_path)

    with DataModel(file_path) as dm:
        d = dm.to_flat_dict()
        assert_array_equal(d["data"], array)
        assert isinstance(d["data"], NDArrayType)

        d = dm.to_flat_dict(include_arrays=False)
        assert "data" not in d


@pytest.mark.parametrize(
    "datatype",
    [
        ["int16", "float32"],
        [{"datatype": "int16"}, {"datatype": "float32"}],
    ],
)
@pytest.mark.parametrize("as_table", [False, True])
@pytest.mark.parametrize("allow_extra", [False, True])
def test_unnamed_structured_array_assignment(datatype, as_table, allow_extra):
    """Unnamed fields become Table columns and enforce extra-column rules."""
    schema = {
        "type": "object",
        "properties": {"array": {"datatype": datatype, "allow_extra_columns": allow_extra}},
    }
    array = np.array([(1.5, 7, 42)], dtype=[("F1", "f8"), ("F0", "i4"), ("extra", "i4")])
    value = Table(array) if as_table else array
    with DataModel(schema=schema) as model:
        if not allow_extra:
            with pytest.raises(ValueError, match="Column names don't match schema"):
                model.array = value
            assert model.array is None
            return
        model.array = value
        assert isinstance(model.array, Table)
        assert model.array.colnames == ["f0", "f1", "extra"]
        assert_array_equal(model.array["f0"], [7])
        assert_array_equal(model.array["f1"], [1.5])
        assert_array_equal(model.array["extra"], [42])
    assert value.dtype.names == ("F1", "F0", "extra")


@pytest.mark.parametrize("rows", [[], [(7, 1.5)]])
def test_unnamed_structured_array_from_rows(rows):
    """Empty and populated row lists use generated column names and schema types."""
    schema = {"type": "object", "properties": {"table": {"datatype": ["int16", "float32"]}}}
    with DataModel(schema=schema) as model:
        model.table = rows
        assert isinstance(model.table, Table)
        assert model.table.colnames == ["f0", "f1"]
        assert len(model.table) == len(rows)
        if rows:
            assert_array_equal(model.table["f0"], [7])
            assert_array_equal(model.table["f1"], [1.5])


@pytest.mark.parametrize("extension", ["asdf", "fits"])
@pytest.mark.parametrize("validate_arrays", [False, True])
def test_unnamed_structured_table_roundtrip(tmp_path, extension, validate_arrays):
    """Generated names, extra columns, and units survive FITS and ASDF round-trips."""
    schema = {
        "type": "object",
        "properties": {
            "meta": {"type": "object", "properties": {}},
            "table": {
                "fits_hdu": "TABLE",
                "datatype": ["uint16", "float32"],
                "allow_extra_columns": True,
            },
        },
    }
    values = np.array([0, 2**15, 2**16 - 1], dtype="u2")
    value = Table({"f0": values, "f1": np.array([1.5, 2.5, 3.5], dtype="f4"), "extra": [3, 4, 5]})
    value["f1"].unit = u.m
    path = tmp_path / f"table.{extension}"
    with DataModel(schema=schema, validate_arrays=validate_arrays, strict_validation=True) as model:
        model.table = value
        model.save(path)
    with DataModel(
        path, schema=schema, validate_arrays=validate_arrays, strict_validation=True
    ) as model:
        assert isinstance(model.table, Table)
        assert model.table.colnames == ["f0", "f1", "extra"]
        assert model.table["f1"].unit == u.m
        assert_array_equal(model.table["f0"], values)
        assert_array_equal(model.table["f1"], [1.5, 2.5, 3.5])
        assert_array_equal(model.table["extra"], [3, 4, 5])


@pytest.mark.parametrize(
    "datatype",
    [
        ["int16", "float32"],
        [{"datatype": "int16"}, {"datatype": "float32"}],
    ],
)
def test_unnamed_structured_table_default(datatype):
    """Default tables support unnamed string and mapping field descriptions."""
    schema = {"type": "object", "properties": {"table": {"datatype": datatype}}}
    with DataModel(schema=schema) as model:
        default = model.get_default("table")
        assert isinstance(default, Table)
        assert default.colnames == ["f0", "f1"]
        assert len(default) == 0
        assert default.dtype == model.get_dtype("table")
        model.table = default
        assert isinstance(model.table, Table)


def test_fixed_length_string_array_assignment():
    """A fixed-length string datatype remains an ordinary array."""
    schema = {"type": "object", "properties": {"array": {"datatype": ["ascii", 4]}}}
    with DataModel(schema=schema) as model:
        default = model.get_default("array")
        assert isinstance(default, np.ndarray)
        assert default.dtype == np.dtype("S4")
        model.array = np.array([b"abc", b"d"])
        assert model.array.dtype == np.dtype("S4")
        assert_array_equal(model.array, [b"abc", b"d"])


@pytest.mark.parametrize("filename", ["test.asdf", "test.fits"])
def test_table_array_shape_ndim(filename, tmp_path):
    file_path = tmp_path / filename
    with TableModel() as x:
        x.table = [
            (
                False,
                -42,
                42000,
                37.5,
                "STRING",
                [[37.5, 38.0], [39.0, 40.0], [41.0, 42.0]],
                [[37.5, 38.0], [39.0, 40.0], [41.0, 42.0]],
                [[37.5, 38.0], [39.0, 40.0], [41.0, 42.0]],
                [[37.5, 38.0], [39.0, 40.0], [41.0, 42.0]],
            )
        ]
        assert x.table.dtype == [
            ("int8_column", "=i1"),
            ("int16_column", "=i2"),
            ("uint16_column", "=u2"),
            ("float32_column", "=f4"),
            ("ascii_column", "S64"),
            ("float32_column_with_shape", "=f4", (3, 2)),
            ("float32_column_with_ndim", "=f4", (3, 2)),
            ("float32_column_with_ndim_and_shape", "=f4", (3, 2)),
            ("float32_column_with_max_ndim", "=f4", (3, 2)),
        ]

        x.save(file_path)

    with TableModel(file_path) as x:
        assert np.can_cast(
            x.table.dtype,
            [
                ("int8_column", "=i1"),
                ("int16_column", "=i2"),
                ("uint16_column", "=u2"),
                ("float32_column", "=f4"),
                ("ascii_column", "S64"),
                ("float32_column_with_shape", "=f4", (3, 2)),
                ("float32_column_with_ndim", "=f4", (3, 2)),
                ("float32_column_with_ndim_and_shape", "=f4", (3, 2)),
                ("float32_column_with_max_ndim", "=f4", (3, 2)),
            ],
            "equiv",
        )

    with TableModel() as x:
        with pytest.raises(ValueError):
            x.table = [
                (
                    False,
                    -42,
                    42000,
                    37.5,
                    "STRING",
                    # This element should fail because it's shape is (2, 2) and not (3, 2):
                    [[37.5, 38.0], [39.0, 40.0]],
                    [[37.5, 38.0], [39.0, 40.0], [41.0, 42.0]],
                    [[37.5, 38.0], [39.0, 40.0], [41.0, 42.0]],
                    [[37.5, 38.0], [39.0, 40.0], [41.0, 42.0]],
                )
            ]


@pytest.mark.parametrize("as_table", [False, True])
def test_table_assignment_reorders_and_casts_columns(as_table):
    """Table and array inputs are reordered and cast without modifying the input."""
    schema = {
        "type": "object",
        "properties": {
            "table": {
                "allow_extra_columns": True,
                "datatype": [
                    {"name": "vector", "datatype": "float32", "ndim": 1},
                    {"name": "scalar", "datatype": "int16"},
                ],
            }
        },
    }
    data = np.array(
        [(7, [1.0, 2.0], 42)],
        dtype=[("SCALAR", "i4"), ("VECTOR", "f8", (2,)), ("extra", "i4")],
    )
    value = Table(data) if as_table else data

    with DataModel(schema=schema) as model:
        model.table = value
        assert model.table.colnames == ["vector", "scalar", "extra"]
        assert model.table["vector"].dtype == np.dtype("float32")
        assert model.table["scalar"].dtype == np.dtype("int16")
        assert_array_equal(model.table["vector"], [[1.0, 2.0]])
        assert_array_equal(model.table["scalar"], [7])
        assert_array_equal(model.table["extra"], [42])

    assert value.dtype.names == ("SCALAR", "VECTOR", "extra")


@pytest.mark.parametrize("extension", ["asdf", "fits"])
@pytest.mark.parametrize("angle_type", [Angle, Longitude, Latitude])
def test_qtable_assignment_converts_quantity_columns(tmp_path, extension, angle_type):
    """QTable quantities and angles convert with a warning and retain units on round-trip."""
    schema = {
        "type": "object",
        "properties": {
            "meta": {"type": "object", "properties": {}},
            "table": {
                "fits_hdu": "TABLE",
                "allow_extra_columns": True,
                "datatype": [
                    {"name": "value", "datatype": "float32"},
                    {"name": "required_angle", "datatype": "float64"},
                ],
            },
        },
    }
    value = QTable(
        {
            "VALUE": [1.0, 2.0] * u.m,
            "required_angle": angle_type([1.0, 2.0], u.deg),
            "angle": angle_type([3.0, 4.0], u.deg),
        }
    )
    path = tmp_path / f"table.{extension}"
    expected_columns = (
        ("value", u.m, [1.0, 2.0]),
        ("required_angle", u.deg, [1.0, 2.0]),
        ("angle", u.deg, [3.0, 4.0]),
    )

    with DataModel(schema=schema) as model:
        with pytest.warns(UserWarning, match="converted to.*Table.*Column"):
            model.table = value
        assert type(model.table) is Table
        for name, unit, expected in expected_columns:
            assert type(model.table[name]) is Column
            assert model.table[name].unit == unit
            assert_array_equal(model.table[name], expected)
        model.save(path)

    with DataModel(path, schema=schema) as model:
        for name, unit, expected in expected_columns:
            assert model.table[name].unit == unit
            assert_array_equal(model.table[name], expected)
    assert isinstance(value["VALUE"], u.Quantity)
    assert isinstance(value["required_angle"], angle_type)
    assert isinstance(value["angle"], angle_type)


def test_unitless_qtable_assignment_warns():
    """Even a unitless QTable emits a conversion warning on assignment."""
    schema = {
        "type": "object",
        "properties": {"table": {"datatype": [{"name": "value", "datatype": "float64"}]}},
    }
    with DataModel(schema=schema) as model:
        with pytest.warns(UserWarning, match="converted to.*Table.*Column"):
            model.table = QTable({"value": [1.0, 2.0]})
        assert_array_equal(model.table["value"], [1.0, 2.0])


@pytest.mark.parametrize("as_extra", [False, True])
@pytest.mark.parametrize("table_type", [Table, QTable])
@pytest.mark.parametrize(
    "column",
    [
        Time(["2020-01-01", "2020-01-02"]),
        Time(np.ma.array(["2020-01-01", "2020-01-02"], mask=[False, True])),
        TimeDelta([1.0, 2.0], format="sec"),
        SkyCoord([1.0, 2.0] * u.deg, [3.0, 4.0] * u.deg),
        EarthLocation.from_geodetic([1.0, 2.0] * u.deg, [3.0, 4.0] * u.deg),
        NdarrayMixin(np.array([1.0, 2.0])),
    ],
    ids=["time", "masked-time", "timedelta", "skycoord", "earthlocation", "ndarraymixin"],
)
def test_table_assignment_rejects_unsupported_mixins(column, table_type, as_extra):
    """Unsupported required or extra mixins are rejected without replacing the table."""
    schema = {
        "type": "object",
        "properties": {
            "table": {
                "allow_extra_columns": as_extra,
                "datatype": [{"name": "value", "datatype": "float64"}],
            }
        },
    }
    name = "extra" if as_extra else "value"
    value = table_type({name: column})
    if as_extra:
        value["value"] = [10.0, 20.0]
    with DataModel(schema=schema) as model:
        model.table = Table({"value": [5.0, 6.0]})
        with pytest.raises(TypeError, match=rf"Unsupported.*{name}"):
            model.table = value
        assert_array_equal(model.table["value"], [5.0, 6.0])


def test_table_assignment_rejects_other_quantity_subclasses():
    """Custom Quantity subclasses are rejected instead of silently converted."""

    class CustomQuantity(u.Quantity):
        pass

    schema = {
        "type": "object",
        "properties": {"table": {"datatype": [{"name": "value", "datatype": "float64"}]}},
    }
    value = QTable({"value": ([1.0, 2.0] * u.m).view(CustomQuantity)})
    with DataModel(schema=schema) as model:
        with pytest.raises(TypeError, match="Unsupported.*value.*CustomQuantity"):
            model.table = value


@pytest.mark.parametrize("as_angle", [False, True])
def test_qtable_assignment_discards_masked_quantity(as_angle):
    """Masked quantities and angles warn about conversion and discarded masks."""
    schema = {
        "type": "object",
        "properties": {"table": {"datatype": [{"name": "value", "datatype": "float64"}]}},
    }
    quantity = Angle([1.0, 2.0], u.deg) if as_angle else [1.0, 2.0] * u.m
    quantity = Masked(quantity, mask=[False, True])
    value = QTable({"value": quantity})
    with DataModel(schema=schema) as model:
        with pytest.warns(UserWarning) as caught:
            model.table = value
        messages = [str(warning.message) for warning in caught]
        assert any("converted to" in message for message in messages)
        assert any("masks will be discarded" in message for message in messages)
        assert_array_equal(model.table["value"], [1.0, 2.0])
        assert model.table["value"].unit == (u.deg if as_angle else u.m)
        assert not np.ma.isMaskedArray(model.table["value"])
    assert_array_equal(value["value"].mask, [False, True])


def test_table_assignment_rejects_missing_or_extra_columns():
    """Table assignment rejects missing and disallowed extra columns."""
    schema = {
        "type": "object",
        "properties": {"table": {"datatype": [{"name": "required", "datatype": "int32"}]}},
    }
    with DataModel(schema=schema) as model:
        with pytest.raises(ValueError, match="Column names don't match schema"):
            model.table = Table({"other": [1]})
        with pytest.raises(ValueError, match="Column names don't match schema"):
            model.table = Table({"required": [1], "extra": [2]})


@pytest.mark.parametrize("input_type", ["array", "table", "list"])
@pytest.mark.parametrize(("keyword", "limit"), [("ndim", 2), ("max_ndim", 0)])
def test_table_assignment_rejects_invalid_table_dimensions(input_type, keyword, limit):
    """Array, Table, and list assignments enforce table-level dimensionality."""
    schema = {
        "type": "object",
        "properties": {
            "table": {
                "datatype": [{"name": "vector", "datatype": "float32", "shape": [2]}],
                keyword: limit,
            }
        },
    }
    data = np.array([([1.0, 2.0],)], dtype=[("vector", "f4", (2,))])
    value = {"array": data, "table": Table(data), "list": [([1.0, 2.0],)]}[input_type]
    with DataModel(schema=schema, validate_arrays=False) as model:
        with pytest.raises(ValueError, match="Array has wrong number of dimensions"):
            model.table = value
        assert model.table is None


@pytest.mark.parametrize("rows", [0, 1])
def test_table_assignment_accepts_valid_table_dimensions(rows):
    """Empty and populated tables satisfy one-dimensional schema constraints."""
    schema = {
        "type": "object",
        "properties": {
            "table": {
                "datatype": [{"name": "vector", "datatype": "float32", "shape": [2]}],
                "ndim": 1,
                "max_ndim": 1,
            }
        },
    }
    with DataModel(schema=schema, validate_arrays=False) as model:
        data = np.array([[1.0, 2.0]], dtype="f4")[:rows]
        model.table = Table({"vector": data})
        assert_array_equal(model.table["vector"], data)


def test_table_assignment_with_unnamed_and_shaped_fields():
    """Named shaped and unnamed fields are cast and padded to the schema."""
    schema = {
        "type": "object",
        "properties": {
            "table": {
                "datatype": [
                    {"name": "vector", "datatype": "float32", "shape": [3]},
                    "int16",
                ]
            }
        },
    }
    value = Table({"vector": [[1.0, 2.0]], "f1": [7]})

    with DataModel(schema=schema) as model:
        model.table = value
        assert_array_equal(model.table["vector"], [[1.0, 2.0, 0.0]])
        assert model.table["vector"].dtype == np.dtype("float32")
        assert model.table["f1"].dtype == np.dtype("int16")
        assert_array_equal(model.table["f1"], [7])


@pytest.mark.parametrize("input_type", ["numpy", "table"])
@pytest.mark.parametrize("extension", ["asdf", "fits"])
def test_table_assignment_discards_masks(tmp_path, input_type, extension):
    """Masked inputs warn and retain underlying values across FITS and ASDF saves."""
    schema = {
        "$schema": "http://stsci.edu/schemas/asdf/asdf-schema-1.1.0",
        "type": "object",
        "properties": {
            "meta": {"type": "object", "properties": {}},
            "table": {
                "fits_hdu": "TABLE",
                "allow_extra_columns": True,
                "datatype": [{"name": "vector", "datatype": "float32", "shape": [3]}],
            },
        },
    }
    data = np.array([([1.0, 2.0], 7)], dtype=[("vector", "f8", (2,)), ("extra", "i4")])
    value = np.ma.array(
        data,
        mask=[([False, True], True)],
    )
    if input_type == "table":
        value = Table(value, masked=True)
    output = tmp_path / f"table.{extension}"

    with DataModel(schema=schema) as model:
        with pytest.warns(UserWarning, match="Masked arrays are not supported"):
            model.table = value
        assert not np.ma.isMaskedArray(model.table["vector"])
        assert not np.ma.isMaskedArray(model.table["extra"])
        assert_array_equal(model.table["vector"], [[1.0, 2.0, 0.0]])
        assert_array_equal(model.table["extra"], [7])
        model.save(output)

    with DataModel(output, schema=schema) as model:
        assert not np.ma.isMaskedArray(model.table["vector"])
        assert not np.ma.isMaskedArray(model.table["extra"])
        assert_array_equal(model.table["vector"], [[1.0, 2.0, 0.0]])
        assert_array_equal(model.table["extra"], [7])

    assert_array_equal(np.ma.getmaskarray(value["vector"]), [[False, True]])
    assert_array_equal(np.ma.getmaskarray(value["extra"]), [True])


@pytest.mark.parametrize("rows", [[], [(1, [1.0, 2.0]), (2, [3.0, 4.0])]])
def test_table_assignment_from_list(rows):
    """Empty and populated row lists use schema types and reject oversized fields."""
    schema = {
        "type": "object",
        "properties": {
            "table": {
                "datatype": [
                    {"name": "scalar", "datatype": "int16"},
                    {"name": "vector", "datatype": "float32", "shape": [2]},
                ]
            }
        },
    }

    with DataModel(schema=schema) as model:
        model.table = rows
        assert model.table["scalar"].dtype == np.dtype("int16")
        assert model.table["vector"].dtype == np.dtype("float32")
        assert model.table["vector"].shape == (len(rows), 2)
        if rows:
            assert_array_equal(model.table["scalar"], [1, 2])
            assert_array_equal(model.table["vector"], [[1.0, 2.0], [3.0, 4.0]])
        with pytest.raises(ValueError):
            model.table = [(1, [1.0, 2.0, 3.0])]


def test_implicit_creation_lower_dimensionality():
    with BasicModel(np.zeros((10, 20))) as m:
        m.dq = m.get_default("dq")
        assert m.dq.shape == (20,)


def test_add_schema_entry():
    with DataModel(strict_validation=True) as dm:
        dm.add_schema_entry("meta.foo.bar", {"enum": ["foo", "bar", "baz"]})
        dm.meta.foo.bar  # noqa: B018
        dm.meta.foo.bar = "bar"
        try:
            dm.meta.foo.bar = "what?"
        except ValidationError:
            pass
        else:
            assert False


def test_validate_transform(tmp_path):
    """
    Tests that custom types, like transform, can be validated.
    """
    file_path = tmp_path / "test.asdf"
    with TransformModel(transform=models.Shift(1) & models.Shift(2), strict_validation=True) as m:
        m.validate()
        m.save(file_path)

    with TransformModel(file_path, strict_validation=True) as m:
        m.validate()


@pytest.mark.parametrize("combiner", ["anyOf", "oneOf"])
def test_merge_property_trees(combiner):
    s = {
        "type": "object",
        "properties": {
            "foobar": {
                combiner: [
                    {
                        "type": "array",
                        "items": [{"type": "string"}, {"type": "number"}],
                        "minItems": 2,
                        "maxItems": 2,
                    },
                    {
                        "type": "array",
                        "items": [{"type": "number"}, {"type": "string"}, {"type": "number"}],
                        "minItems": 3,
                        "maxItems": 3,
                    },
                ]
            }
        },
    }

    # Make sure that merge_property_trees does not destructively modify schemas
    f = merge_property_trees(s)
    assert f == s


def test_merge_property_tree_top():
    s = {
        "id": "foo",
        "allOf": [
            {
                "id": "bar",
            },
        ],
    }
    f = merge_property_trees(s)
    assert f["id"] == "foo"
