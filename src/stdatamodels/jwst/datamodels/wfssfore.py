from stdatamodels.jwst.datamodels.reference import ReferenceFileModel

__all__ = ["WFSSForeModel"]


class WFSSForeModel(ReferenceFileModel):
    """Fore-optics and POM mask reference file."""

    schema_url = "http://stsci.edu/schemas/jwst_datamodel/wfssfore.schema"

    def get_primary_array_name(self):  # noqa: D102
        return "mask"
