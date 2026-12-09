import asdf
import numpy as np
import pytest
from asdf.exceptions import ValidationError
from asdf.tags.core import NDArrayType
from astropy.modeling import models
from astropy.table import Table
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


def test_unnamed_structured_array_assignment():
    schema = {
        "type": "object",
        "properties": {"array": {"datatype": ["int16", "float32"], "allow_extra_columns": True}},
    }
    value = np.array([(1.5, 7)], dtype=[("F1", "f8"), ("F0", "i4")])
    extra = np.zeros(1, dtype=[("f0", "i2"), ("f1", "f4"), ("extra", "i4")])

    with DataModel(schema=schema) as model:
        model.array = value
        assert model.array.dtype.names == ("f0", "f1")
        assert_array_equal(model.array["f0"], [7])
        assert_array_equal(model.array["f1"], [1.5])
        with pytest.raises(ValueError, match="Column names don't match schema"):
            model.array = extra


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


def test_table_assignment_rejects_missing_or_extra_columns():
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
