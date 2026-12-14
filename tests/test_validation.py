import gc
import warnings
import weakref

import asdf
import numpy as np
import pytest
from asdf.exceptions import ValidationError
from astropy.io import fits
from astropy.table import Table

import stdatamodels.jwst.datamodels as dm
from stdatamodels import DataModel
from stdatamodels.exceptions import ValidationWarning

from .models import BasicModel, FitsModel, RequiredModel, ValidationModel


class _DoesNotRaiseContext:
    """
    Dummy context manager for use in parametrized tests, for non-raising cases.
    """

    def __enter__(self):
        pass

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass

    def __repr__(self):
        return "does_not_raise"


# Define a singleton to use
does_not_raise = _DoesNotRaiseContext()


def test_scalar_attribute_assignment():
    model = ValidationModel()

    assert model.meta.string_attribute is None
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        model.meta.string_attribute = "foo"
    assert model.meta.string_attribute == "foo"

    with pytest.warns(ValidationWarning):
        model.meta.string_attribute = 42
    assert model.meta.string_attribute == "foo"

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        model.meta.string_attribute = None
    assert model.meta.string_attribute is None


def test_object_attribute_assignment():
    model = ValidationModel()

    assert model.meta.object_attribute.string_attribute is None
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        model.meta.object_attribute = {"string_attribute": "foo"}
    assert model.meta.object_attribute.string_attribute == "foo"

    with pytest.warns(ValidationWarning):
        model.meta.object_attribute = "bar"
    assert model.meta.object_attribute.string_attribute == "foo"

    with pytest.warns(ValidationWarning):
        model.meta.object_attribute = {"string_attribute": 42}
    assert model.meta.object_attribute.string_attribute == "foo"

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        model.meta.object_attribute = None
    assert model.meta.object_attribute is None


def test_list_attribute_assignment():
    model = ValidationModel()

    assert len(model.meta.list_attribute) == 0
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        model.meta.list_attribute.append({"string_attribute": "foo"})
    assert model.meta.list_attribute[0].string_attribute == "foo"

    with pytest.warns(ValidationWarning):
        model.meta.list_attribute.append({"string_attribute": 42})
    assert len(model.meta.list_attribute) == 1
    assert model.meta.list_attribute[0].string_attribute == "foo"

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        model.meta.list_attribute = None
    assert model.meta.list_attribute is None


def test_list_of_data_attribute_assignment():
    model = ValidationModel()
    data1 = np.zeros((10, 10))

    assert len(model.meta.list_of_data_attribute) == 0
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        model.meta.list_of_data_attribute.append(data1)
    assert np.all(model.meta.list_of_data_attribute[0] == data1)

    # Attempt to append an array with the wrong number of dimensions.
    # This should probably raise a ValidationWarning but currently raises a ValueError.
    # with pytest.warns(ValidationWarning):
    with pytest.raises(ValueError, match="Array has wrong number of dimensions"):
        model.meta.list_of_data_attribute.append(np.ones(10))
    assert len(model.meta.list_of_data_attribute) == 1
    assert np.all(model.meta.list_of_data_attribute[0] == data1)

    # Assigning to None is allowed.
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        model.meta.list_of_data_attribute = None
    assert model.meta.list_of_data_attribute is None


def test_object_assignment_with_nested_null():
    model = ValidationModel()

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        model.meta.object_attribute = {"string_attribute": None}


def test_validation_for_required(tmp_path):
    fn = tmp_path / "test.fits"
    model = RequiredModel()
    with pytest.raises(ValidationError, match="'required_attribute' is a required property"):
        model.save(fn)


@pytest.mark.parametrize(
    "init_value, env_value, passed",
    [
        (None, None, False),
        (True, None, True),
        (False, None, False),
        (None, "true", True),
        (None, "false", False),
    ],
)
def test_pass_invalid_values_attribute_assignment(monkeypatch, init_value, env_value, passed):
    if env_value is not None:
        monkeypatch.setenv("PASS_INVALID_VALUES", env_value)

    model = ValidationModel(pass_invalid_values=init_value)

    with pytest.warns(ValidationWarning):
        model.meta.string_attribute = 42

    if passed:
        assert model.meta.string_attribute == 42
    else:
        assert model.meta.string_attribute is None


@pytest.mark.parametrize(
    "suffix",
    [
        "asdf",
        "fits",
    ],
)
def test_pass_invalid_values_on_write(tmp_path, suffix):
    file_path = tmp_path / f"test.{suffix}"
    model = ValidationModel(pass_invalid_values=True)
    with pytest.warns(ValidationWarning):
        model.meta.string_attribute = 42

    ctx = pytest.warns(ValidationWarning) if suffix == "asdf" else pytest.raises(ValidationError)
    with ctx:
        model.save(file_path)

    if suffix == "asdf":
        with asdf.open(file_path) as af:
            assert af["meta"]["string_attribute"] == 42


@pytest.mark.parametrize(
    "init_value, env_value, expected_context_manager",
    [
        (None, None, pytest.warns(ValidationWarning)),
        (True, None, pytest.raises(ValidationError)),
        (False, None, pytest.warns(ValidationWarning)),
        (None, "true", pytest.raises(ValidationError)),
        (None, "false", pytest.warns(ValidationWarning)),
    ],
)
def test_strict_validation_attribute_assignment(
    monkeypatch, init_value, env_value, expected_context_manager
):
    if env_value is not None:
        monkeypatch.setenv("STRICT_VALIDATION", env_value)

    model = ValidationModel(strict_validation=init_value)

    with expected_context_manager:
        model.meta.string_attribute = 42
    assert model.meta.string_attribute is None


def test_validate():
    model = ValidationModel(pass_invalid_values=True)

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        model.meta.string_attribute = "foo"
        model.validate()

    with pytest.warns(ValidationWarning):
        model.meta.string_attribute = 42
    assert model.meta.string_attribute == 42

    with pytest.warns(ValidationWarning):
        model.validate()


@pytest.mark.parametrize(
    "suffix",
    [
        "asdf",
        "fits",
    ],
)
def test_validation_on_write(tmp_path, suffix):
    file_path = tmp_path / f"test.{suffix}"
    model = ValidationModel(pass_invalid_values=True)
    with pytest.warns(ValidationWarning):
        model.meta.string_attribute = 42

    # pass_invalid_values=True does not allow saving an invalid FITS file
    ctx = pytest.warns(ValidationWarning) if suffix == "asdf" else pytest.raises(ValidationError)

    with ctx:
        model.save(file_path)


@pytest.mark.parametrize(
    "init_value, env_value, expected_context_manager, string_attribute_value",
    [
        (None, None, pytest.warns(ValidationWarning), None),
        (True, None, pytest.warns(ValidationWarning), None),
        (False, None, does_not_raise, 42),
        (None, "true", pytest.warns(ValidationWarning), None),
        (None, "false", does_not_raise, 42),
    ],
)
def test_validate_on_assignment(
    monkeypatch, init_value, env_value, expected_context_manager, string_attribute_value
):
    if env_value is not None:
        monkeypatch.setenv("VALIDATE_ON_ASSIGNMENT", env_value)
    model = ValidationModel(validate_on_assignment=init_value)

    with expected_context_manager:
        model.meta.string_attribute = 42  # Bad assignment
    assert model.meta.string_attribute is string_attribute_value


@pytest.mark.parametrize(
    "init_value, warning_class, string_attribute_value",
    [
        (True, ValidationWarning, "bar"),
        (False, None, 42),
    ],
)
def test_validate_on_assignment_setitem(init_value, warning_class, string_attribute_value):
    model = ValidationModel(validate_on_assignment=init_value)

    # Check values assigned that are valid
    value = "foo"
    model.meta.list_attribute.append({"string_attribute": value})
    assert model.meta.list_attribute[0].string_attribute == value

    value2 = "bar"
    model.meta.list_attribute[0] = {"string_attribute": value2}
    assert model.meta.list_attribute[0].string_attribute == value2

    # Now check invalid assignments.  Currently string_attribute="bar".  Try
    # assigning an invalid type
    value3 = 42
    if warning_class is None:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            model.meta.list_attribute[0] = {"string_attribute": value3}
    else:
        with pytest.warns(warning_class):
            model.meta.list_attribute[0] = {"string_attribute": value3}

    assert model.meta.list_attribute[0].string_attribute == string_attribute_value


@pytest.mark.parametrize(
    "validate_on_assignment, warning_class, string_attribute_value",
    [
        (True, ValidationWarning, "bar"),
        (False, None, 42),
    ],
)
def test_validate_on_assignment_insert(
    validate_on_assignment, warning_class, string_attribute_value
):
    model = ValidationModel(validate_on_assignment=validate_on_assignment)

    model.meta.list_attribute.insert(0, {"string_attribute": "bar"})
    assert model.meta.list_attribute[0].string_attribute == "bar"

    if warning_class is None:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            model.meta.list_attribute.insert(0, {"string_attribute": 42})
    else:
        with pytest.warns(warning_class):
            model.meta.list_attribute.insert(0, {"string_attribute": 42})
    assert model.meta.list_attribute[0].string_attribute == string_attribute_value


# --------------------------------------------------------------------
# Validation flag interaction testing.

# This test is the same as one above, but with strict_validation=True.
# This ensures strict_validation=True doesn't effect this test.


@pytest.mark.parametrize(
    "validate_on_assignment, strict_validation, expected_context_manager, value",
    [
        (True, False, pytest.warns(ValidationWarning), None),
        (True, True, pytest.raises(ValidationError), None),
        (False, False, does_not_raise, 42),
        (False, True, does_not_raise, 42),
    ],
)
def test_validate_on_assignment_strict_validation(
    tmp_path, validate_on_assignment, strict_validation, expected_context_manager, value
):
    model = ValidationModel(
        validate_on_assignment=validate_on_assignment, strict_validation=strict_validation
    )

    with expected_context_manager:
        model.meta.string_attribute = 42
    assert model.meta.string_attribute is value


@pytest.mark.parametrize(
    "validate_on_assignment, pass_invalid_values, expected_context_manager, value",
    [
        (True, False, pytest.warns(ValidationWarning), None),
        (True, True, pytest.warns(ValidationWarning), 42),
        (False, False, does_not_raise, 42),
        (False, True, does_not_raise, 42),
    ],
)
def test_validate_on_assignment_pass_invalid_values(
    validate_on_assignment, pass_invalid_values, expected_context_manager, value
):
    model = ValidationModel(
        validate_on_assignment=validate_on_assignment, pass_invalid_values=pass_invalid_values
    )

    # pass_invalid_values=True allows for assignment,
    # even with validate_on_assignment=True
    with expected_context_manager:
        model.meta.string_attribute = 42  # Bad assignment
    assert model.meta.string_attribute == value


def test_ndarray_validation(tmp_path):
    file_path = tmp_path / "test.asdf"

    # Wrong dtype
    with asdf.AsdfFile() as af:
        af["data"] = np.ones((4, 4), dtype=np.float64)
        af.write_to(file_path)

    with pytest.raises(
        ValidationError, match="Array datatype 'float64' is not compatible with 'float32'"
    ):
        with BasicModel(file_path, strict_validation=True, validate_arrays=True) as model:
            model.validate()

    # Wrong dimensions
    with asdf.AsdfFile() as af:
        af["data"] = np.ones((4,), dtype=np.float32)
        af.write_to(file_path)

    with pytest.raises(ValidationError, match="Wrong number of dimensions: Expected 2, got 1"):
        with BasicModel(file_path, strict_validation=True, validate_arrays=True) as model:
            model.validate()


def test_ndarray_datatype_validation(tmp_path):
    file_path = tmp_path / "test.fits"
    m = FitsModel(validate_arrays=True)
    m.instance["data"] = np.ones((4, 4), dtype=np.float64)
    with pytest.raises(
        ValidationError, match="Array datatype 'float64' is not compatible with 'float32'"
    ):
        m.save(file_path)


def test_table_array_validation():
    """Strict array validation accepts a nested table without changing it or its units."""
    schema = {
        "type": "object",
        "properties": {
            "group": {
                "type": "object",
                "properties": {
                    "table": {
                        "datatype": [
                            {"name": "value", "datatype": "float32"},
                            {"name": "vector", "datatype": "int16", "ndim": 1},
                        ],
                        "ndim": 1,
                        "max_ndim": 1,
                    }
                },
            }
        },
    }
    table = Table({"value": np.array([1.5], dtype="f4"), "vector": np.array([[1, 2]], dtype="i2")})
    table["value"].unit = "micron"

    with DataModel(schema=schema, validate_arrays=True, strict_validation=True) as model:
        model.group.table = table
        stored = model.group.table
        model.validate()
        assert model.group.table is stored
        assert isinstance(stored, Table)
        assert str(stored["value"].unit) == "micron"
        np.testing.assert_array_equal(stored["vector"], [[1, 2]])


@pytest.mark.parametrize(
    ("table_schema", "match"),
    [
        ({"datatype": [{"name": "value", "datatype": "int16"}]}, "not compatible"),
        (
            {"datatype": [{"name": "value", "datatype": "float32", "ndim": 1}]},
            "Wrong number of dimensions in field 0",
        ),
        ({"datatype": [{"name": "value", "datatype": "float32"}], "ndim": 2}, "Expected 2, got 1"),
        (
            {"datatype": [{"name": "value", "datatype": "float32"}], "max_ndim": 0},
            "Expected max of 0, got 1",
        ),
    ],
)
def test_table_array_validation_rejects_invalid_data(table_schema, match):
    """Array validation rejects invalid table datatypes and dimensions without mutation."""
    schema = {
        "type": "object",
        "properties": {"group": {"type": "object", "properties": {"table": table_schema}}},
    }
    table = Table({"value": np.array([1.5], dtype="f4")})
    with DataModel(schema=schema, validate_arrays=True, strict_validation=True) as model:
        model.instance["group"] = {"table": table}
        with pytest.raises(ValidationError, match=match):
            model.validate()
        assert model.instance["group"]["table"] is table


@pytest.mark.parametrize(
    ("extension", "validate_arrays", "strict_validation", "outcome"),
    [
        ("fits", False, False, "error"),
        ("fits", False, True, "error"),
        ("fits", True, False, "error"),
        ("fits", True, True, "error"),
        ("asdf", False, False, "saved"),
        ("asdf", False, True, "saved"),
        ("asdf", True, False, "warning"),
        ("asdf", True, True, "error"),
    ],
)
@pytest.mark.parametrize(
    ("edit", "message"),
    [("rename", "Wrong name in field"), ("dtype", "not compatible")],
)
def test_inplace_table_edit_save_validation(
    tmp_path, extension, validate_arrays, strict_validation, outcome, edit, message
):
    """
    Saving an in-place table edit follows FITS and ASDF array-validation settings.

    This test bakes in a known issue where FITS saves don't respect validate_arrays
    and just raises an error regardless.
    """
    schema = {
        "type": "object",
        "properties": {
            "meta": {"type": "object", "properties": {}},
            "table": {
                "fits_hdu": "TABLE",
                "datatype": [{"name": "value", "datatype": "float32"}],
            },
        },
    }
    path = tmp_path / f"edited.{extension}"
    with DataModel(
        schema=schema, validate_arrays=validate_arrays, strict_validation=strict_validation
    ) as model:
        model.table = Table({"value": np.array([1.5], dtype="f4")})
        if edit == "rename":
            model.table.rename_column("value", "VALUE")
        else:
            model.table.replace_column("value", np.array([1.5], dtype="f8"))

        if outcome == "error":
            with pytest.raises(ValidationError, match=message):
                model.save(path)
        elif outcome == "warning":
            with pytest.warns(ValidationWarning, match=message):
                model.save(path)
        else:
            with warnings.catch_warnings():
                warnings.simplefilter("error", ValidationWarning)
                model.save(path)

    if outcome != "error":
        with asdf.open(path) as af:
            table = af["table"]
            if edit == "rename":
                assert table.colnames == ["VALUE"]
            else:
                assert table["value"].dtype == np.dtype("f8")


def test_validation_memory_leak():
    """
    Test that assigning an array to a model and then overwriting
    the attribute with a new array doesn't result in the model keeping
    a reference to the assigned array.
    """
    # basic model validates `data` to be a float32 with 2 dimensions
    model = BasicModel((10, 10))

    # get the default array
    original_array = model.data

    # make a new valid array
    new_array = np.ones_like(original_array)

    # assign it to the model
    model.data = new_array

    # grab a weakref to the new array
    new_array_ref = weakref.ref(new_array)

    # re-assign the original array
    model.data = original_array

    # delete the new array (which should no longer be linked to the model)
    del new_array

    # and collect garbage to free the array
    gc.collect()

    # verify that the weakref fails to resolve
    assert new_array_ref() is None


@pytest.mark.parametrize("ext", ["asdf", "fits"])
def test_validate_on_read(tmp_path, ext):
    """
    asdf 6.0.0 changed the default validate_on_read to False. These tests
    check that open and DataModel.__init__ still validate the input on read.
    """
    tmp_fn = tmp_path / f"tmp.{ext}"
    fn = tmp_path / f"test.{ext}"

    # save fits and asdf files with a non-schema-defined array "other"
    m = FitsModel()
    m.other = np.ones((4, 4), dtype=np.float32)
    m.save(tmp_fn)

    def invalidate_content(content):
        return content.replace(b"datatype: float32", b"datatype: boats32")

    if ext == "asdf":
        with open(tmp_fn, "rb") as f, open(fn, "wb") as wf:
            wf.write(invalidate_content(f.read()))
    else:  # ext == "fits"
        with fits.open(tmp_fn) as ff:
            column = ff["ASDF"].data["ASDF_METADATA"]
            ff["ASDF"].data["ASDF_METADATA"] = np.frombuffer(
                invalidate_content(column.tobytes()), dtype=column.dtype
            )
            ff.writeto(fn)

    with pytest.raises(asdf.exceptions.ValidationError):
        FitsModel(fn)
    with pytest.raises(asdf.exceptions.ValidationError):
        dm.open(fn)
