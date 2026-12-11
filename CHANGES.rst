6.1.1 (2026-12-10)
==================

Schema Changes
--------------

- Add a ``reference_pixel`` list to NIRCam specwcs models, for DHS mode
  support. (`#854
  <https://github.com/spacetelescope/stdatamodels/issues/854>`_)


6.1.0 (2026-12-02)
==================

Schema Changes
--------------

- Remove ``ifucubepars.schema``, which is unused, in favor of
  ``nirspec_ifucubepars.schema`` and ``miri_ifucubepars.schema``. (`#773
  <https://github.com/spacetelescope/stdatamodels/issues/773>`_)
- Rename "imprint" to "imprint_subtract" in the core ``cal_step`` status
  attribute. (`#775
  <https://github.com/spacetelescope/stdatamodels/issues/775>`_)
- Add coordinate table keywords for axis 1 and 2 to the ``wcsinfo`` schema.
  (`#780 <https://github.com/spacetelescope/stdatamodels/issues/780>`_)
- Add a ``cal_step`` status keyword for the ``pfpc`` step and a ``ref_file``
  name for the PFPC reference file. (`#835
  <https://github.com/spacetelescope/stdatamodels/issues/835>`_)
- Add subarray and tsovisit to extract1d IFU reference file schema. (`#853
  <https://github.com/spacetelescope/stdatamodels/issues/853>`_)
- Add new NIRCam DHS subarray names to schemas. (`#860
  <https://github.com/spacetelescope/stdatamodels/issues/860>`_)


New Features
------------

- Add optional tweak_table attribute to ImageModel, allowing storage of image
  registration tweak values for imaging mosaic products. (`#754
  <https://github.com/spacetelescope/stdatamodels/issues/754>`_)
- Add new WFSSCubeModel to support use of multi-wavelength direct image cubes
  as input to WFSS contamination modeling (`#756
  <https://github.com/spacetelescope/stdatamodels/issues/756>`_)
- Update number of sampling points for MIRI WFSS dy to t transform, and update
  linear interpolation method to cubic spline to ensure smoothness of
  derivatives. (`#779
  <https://github.com/spacetelescope/stdatamodels/issues/779>`_)
- Add optional SIMUL and CONTAM extensions to SlitModel and MultiSlitModel
  schema (`#785 <https://github.com/spacetelescope/stdatamodels/issues/785>`_)
- Allow WFSS spectral tables to contain CONTAM_FLUX and CONTAM_SURF_BRIGHT
  columns. Those columns are now optional in SpecModel and CombinedSpecModel
  tables, and required in WFSSMultiSpecModel and WFSSCombinedSpecModel tables.
  (`#818 <https://github.com/spacetelescope/stdatamodels/issues/818>`_)
- Use Newton's method solver instead of interpolation to find roots for NIRCam
  grism transforms. This makes WCS round-tripping more accurate for WFSS and
  TSGRISM observations, and speeds up disperse computation in wfss_contam for
  roughly a factor of 3 for NIRCam WFSS data. (`#823
  <https://github.com/spacetelescope/stdatamodels/issues/823>`_)
- Add new MirMrsPFPCModel datamodel for reference file support for the ``pfpc``
  step. (`#835 <https://github.com/spacetelescope/stdatamodels/issues/835>`_)
- Add new CONTAMCORR_SCI extension to 2-d WFSS models, and new CONTAMCORR_FLUX
  and CONTAMCORR_SURF_BRIGHT table columns to 1-d WFSS models, to support
  keeping contamination-corrected data separate from contamination-uncorrected
  data (`#852 <https://github.com/spacetelescope/stdatamodels/issues/852>`_)
- Update schema to allow WFSS spectra to hold their detector metadata (`#855
  <https://github.com/spacetelescope/stdatamodels/issues/855>`_)
- Add monochromatic PSF tilt to PASTASOSS ref file schema (`#857
  <https://github.com/spacetelescope/stdatamodels/issues/857>`_)
- Add int_times table to guider raw and cal model schemas (`#858
  <https://github.com/spacetelescope/stdatamodels/issues/858>`_)


Fixes
-----

- Fix slow indexing into hdulist during fits write. For one MultiSlitModel with
  250 slits, runtime of save was reduced from 18 seconds to 2 seconds. (`#791
  <https://github.com/spacetelescope/stdatamodels/issues/791>`_)
- Restore missing FITS header comments due to HDU remaking during saving.
  (`#808 <https://github.com/spacetelescope/stdatamodels/issues/808>`_)
- Make phot_unit, wave_unit, and phot_table required in WFSS photom reference
  file schemas, fixing a problem where these files were delivered without these
  metadata and crashed the pipeline (`#833
  <https://github.com/spacetelescope/stdatamodels/issues/833>`_)
- Downgrade ValueError to warning in newton solver when quadratic finds both
  roots inside bounds, and set the offending pixels to NaN in those cases.
  (`#846 <https://github.com/spacetelescope/stdatamodels/issues/846>`_)


Documentation Changes
---------------------

- Clarify that ``fits_hdu`` in schemas must be a string. (`#806
  <https://github.com/spacetelescope/stdatamodels/issues/806>`_)


6.0.0 (2026-06-23)
==================

Deprecations and Removals
-------------------------

- Removed deprecated ``DataModel.from_asdf`` and ``DataModel.from_fits``. Use
  ``DataModel.__init__`` directly instead. (`#707
  <https://github.com/spacetelescope/stdatamodels/issues/707>`_)
- Removed deprecated ``dqflags.interpret_bit_flags``. Use
  ``astropy.nddata.bitmask.interpret_bit_flags`` instead (note the
  ``mnemonic_map`` parameter is called ``flag_name_map`` in the astropy
  version). (`#707
  <https://github.com/spacetelescope/stdatamodels/issues/707>`_)
- Removed deprecated ``DataModel.get_fits_wcs`` and ``DataModel.set_fits_wcs``.
  To get the SIP approximation use ``model.meta.wcs.to_fits_sip()``; modify
  ``model.meta.wcs`` directly to set the WCS. (`#707
  <https://github.com/spacetelescope/stdatamodels/issues/707>`_)
- Removed the deprecated ``memmap`` keyword argument from
  ``DataModel.__init__`` and ``datamodels.open``. (`#707
  <https://github.com/spacetelescope/stdatamodels/issues/707>`_)
- Passing unrecognized keyword arguments to ``DataModel.__init__`` when
  ``init`` is file-like now raises ``TypeError`` instead of a deprecation
  warning. (`#707
  <https://github.com/spacetelescope/stdatamodels/issues/707>`_)
- Removed support for passing extra ``**kwargs`` through ``asdf_in_fits.open``
  and ``fits_support.from_fits_asdf`` into ``asdf.open`` (previously
  deprecated). (`#707
  <https://github.com/spacetelescope/stdatamodels/issues/707>`_)
- Passing ``None``, a shape tuple, a ``numpy.ndarray``, or an
  ``astropy.io.fits.HDUList`` to ``datamodels.open`` now raises ``TypeError``
  instead of a deprecation warning. Use the ``DataModel`` constructors directly
  instead. (`#707
  <https://github.com/spacetelescope/stdatamodels/issues/707>`_)
- Deprecate basic_utils.multiple_replace (`#728
  <https://github.com/spacetelescope/stdatamodels/issues/728>`_)


New Features
------------

- Added enum values to FGS_APER, MSASTATE, PATTSIZE, PRIDTYPE, SMGRDPAT,
  SUBCAT, SUBPXPAT, TARGTYPE, TEMPLATE, VISITSTA, PTHLOSS to match keyword
  dictionary. (`#631
  <https://github.com/spacetelescope/stdatamodels/issues/631>`_)
- Add a trace model image to slit datamodels. (`#697
  <https://github.com/spacetelescope/stdatamodels/issues/697>`_)
- Adds the persistence flag to the group dictionary. (`#702
  <https://github.com/spacetelescope/stdatamodels/issues/702>`_)
- Add U4COORD and V4COORD to oifits q4 table schema (`#709
  <https://github.com/spacetelescope/stdatamodels/issues/709>`_)
- Add the ``SuperstripeRampModel`` datamodel to allow superstripe mode ramps to
  have 3D ``pixeldq`` arrays and require all other ramps to have 2D ``pixeldq``
  arrays. (`#713 <https://github.com/spacetelescope/stdatamodels/issues/713>`_)
- Add "FAILED" as an option for all ``cal_step`` status keywords. (`#722
  <https://github.com/spacetelescope/stdatamodels/issues/722>`_)
- Allow model.update to accept ObjectNode as input. (`#724
  <https://github.com/spacetelescope/stdatamodels/issues/724>`_)
- Update schema for SpecPsfModel to allow multiple apertures in the same file.
  (`#734 <https://github.com/spacetelescope/stdatamodels/issues/734>`_)
- For NIRCam multistripe support, add new subarray names to enum values.
  Also, add a ``meta.exposure.read_times`` attribute to hold explicit read
  times for each group in an integration. (`#739
  <https://github.com/spacetelescope/stdatamodels/issues/739>`_)
- Add ChromCorrModel type to support NIRSpec IFU chromaticity correction (`#743
  <https://github.com/spacetelescope/stdatamodels/issues/743>`_)
- Add inverse linearity coefficients as an optional array to LinearityModel.
  (`#749 <https://github.com/spacetelescope/stdatamodels/issues/749>`_)
- Update chebyshev table schema to accommodate new column name. (`#755
  <https://github.com/spacetelescope/stdatamodels/issues/755>`_)
- Add NIRSPEC prism multistripe subarrays (`#757
  <https://github.com/spacetelescope/stdatamodels/issues/757>`_)
- Update multiple data models to accommodate additional characters in the MIRI
  SUBARRAY table entries. (`#759
  <https://github.com/spacetelescope/stdatamodels/issues/759>`_)


Bug Fixes
---------

- Fix a bug where initializing a model from a different (but compatible) model
  type did not update ``model.meta.model_type`` (`#706
  <https://github.com/spacetelescope/stdatamodels/issues/706>`_)
- Refactor DataModel.update() to perform validation on attribute assignment
  instead of a full model validation at the end, fixing confusing behavior
  where calling update would raise warnings for validation issues that the
  update call did not itself introduce. (`#710
  <https://github.com/spacetelescope/stdatamodels/issues/710>`_)
- Remove hard-coded array names from ``MultiExposureModel`` init that caused an
  error when initializing from ``ImageModel``. (`#737
  <https://github.com/spacetelescope/stdatamodels/issues/737>`_)
- Fix handling of logical/int8 FITS_rec columns when provided boolean values.
  (`#738 <https://github.com/spacetelescope/stdatamodels/issues/738>`_)
- Ensure model.shape attribute remains in sync with shape of primary array
  (`#740 <https://github.com/spacetelescope/stdatamodels/issues/740>`_)
- Disallow directly setting instance attribute of models (`#741
  <https://github.com/spacetelescope/stdatamodels/issues/741>`_)
- Add ``meta.wcs`` to the core schema and add wcs tag validation, fixing a bug
  where ``hasattr(model.meta, "wcs")`` would return False if ``wcs`` was
  schema-defined but not present, which is inconsistent with other attributes.
  Also allows TAB-expansion to show the wcs attribute. (`#746
  <https://github.com/spacetelescope/stdatamodels/issues/746>`_)
- Fix a bug in saving datamodels to FITS files that caused extra HDUs to be
  created for datamodels with list-type metadata. (`#748
  <https://github.com/spacetelescope/stdatamodels/issues/748>`_)
- Remove some schema enum lists that were incomplete, fixing some model
  validation failures. (`#751
  <https://github.com/spacetelescope/stdatamodels/issues/751>`_)


Misc
----

- Reduce overhead in validation of scalar values on assignment, minorly
  improving runtime of ObjectNode.__setattr__ (`#714
  <https://github.com/spacetelescope/stdatamodels/issues/714>`_)


5.0.2 (2026-05-06)
==================

New Features
------------

- Add SUBPRISM_IP/S subarray names to schemas. (`#730
  <https://github.com/spacetelescope/stdatamodels/issues/730>`_)


5.0.1 (2026-04-03)
==================

Bug Fixes
---------

- Fix a bug where comparing the equality of two datamodels would cause a crash
  if their arrays were not the same, instead of returning False. (`#692
  <https://github.com/spacetelescope/stdatamodels/issues/692>`_)
- Fix incorrect datatype for FWPOSTOL and PWPOSTOL (`#701
  <https://github.com/spacetelescope/stdatamodels/issues/701>`_)


5.0.0 (2026-03-25)
==================

Bug Fixes
---------

- Add filter keyword to mask schema. (`#594
  <https://github.com/spacetelescope/stdatamodels/issues/594>`_)
- Fixed a bug where MIRI WFSS incorrectly set the along-dispersion axis to be
  row instead of column (`#600
  <https://github.com/spacetelescope/stdatamodels/issues/600>`_)
- Change datatype of SossWaveGridModel wave_grid to float64 as expected by
  ATOCA code (`#642
  <https://github.com/spacetelescope/stdatamodels/issues/642>`_)
- Replace array shape assignments with reshape to avoid upcoming deprecation
  warnings from numpy. (`#648
  <https://github.com/spacetelescope/stdatamodels/issues/648>`_)
- Fix a bug where ndim and max_ndim within table-like datatypes were ignored
  during default array creation (`#659
  <https://github.com/spacetelescope/stdatamodels/issues/659>`_)
- Fix a bug where accessing array-like attributes that did not exist would set
  them to default values (`#670
  <https://github.com/spacetelescope/stdatamodels/issues/670>`_)
- Fix duplication of TDIM header keywords on datamodel save to FITS (`#677
  <https://github.com/spacetelescope/stdatamodels/issues/677>`_)
- Fix Rotation3DToGWAConverter not accepting length-one rotation lists (`#678
  <https://github.com/spacetelescope/stdatamodels/issues/678>`_)
- Fix a bug where accessing metadata attributes that did not exist would set
  them to default values (`#688
  <https://github.com/spacetelescope/stdatamodels/issues/688>`_)


Documentation
-------------

- Major restructure of docs pages (`#622
  <https://github.com/spacetelescope/stdatamodels/issues/622>`_)
- Document "legacy" schemas that will no longer receive updates. (`#641
  <https://github.com/spacetelescope/stdatamodels/issues/641>`_)


New Features
------------

- Add PA_APER keyword to EXTRACT1D extension headers. (`#601
  <https://github.com/spacetelescope/stdatamodels/issues/601>`_)
- Add S_REGION keyword to spec meta schema (`#602
  <https://github.com/spacetelescope/stdatamodels/issues/602>`_)
- Add the following keywords to core schema for level 1b files: PWPOSOFF,
  PWPOSTOL, FWPOSOFF and FWPOSTOL. (`#603
  <https://github.com/spacetelescope/stdatamodels/issues/603>`_)
- Add new MIRI subarray keywords to core and subarray schemas (`#605
  <https://github.com/spacetelescope/stdatamodels/issues/605>`_)
- Added PictureFrame reference model (`#607
  <https://github.com/spacetelescope/stdatamodels/issues/607>`_)
- Add SUB_SHRT and SUB_LONG keywords for MIRI IFU; remove unneeded names from
  base subarray enum list (`#615
  <https://github.com/spacetelescope/stdatamodels/issues/615>`_)
- Add ta_xpos and ta_ypos attributes to SlitModel schemas, and
  meta.cal_step.targ_centroid attribute to core schema, in support of new
  targ_centroid step (`#620
  <https://github.com/spacetelescope/stdatamodels/issues/620>`_)
- Add a ``cal_step`` status keyword for the ``adaptive_trace_model`` step.
  Add a ``trace_model`` image to the IFUImageModel schema. (`#632
  <https://github.com/spacetelescope/stdatamodels/issues/632>`_)
- Give new metadata attributes to PastasossModel (`#664
  <https://github.com/spacetelescope/stdatamodels/issues/664>`_)
- Add PHOTUNIT and WAVEUNIT attributes to WFSS photom ref file schemas (`#665
  <https://github.com/spacetelescope/stdatamodels/issues/665>`_)
- Update NIRCamGrismModel to allow for nested transforms keyed off DHS stripe
  ID; update wavelengthrange schema to allow for DHS fieldpoint column; update
  RegionsModel schema to support use with NIRCam DHS subarrays. (`#666
  <https://github.com/spacetelescope/stdatamodels/issues/666>`_)
- Add MIRI WFSS Photom datamodel (`#668
  <https://github.com/spacetelescope/stdatamodels/issues/668>`_)
- Add ``get_default`` and ``get_dtype`` methods to datamodel, which return the
  schema-defined default and datatype,respectively, of the requested attribute
  (`#670 <https://github.com/spacetelescope/stdatamodels/issues/670>`_)
- Add FILTER keyword to MIRI filteroffset reference file schema. (`#671
  <https://github.com/spacetelescope/stdatamodels/issues/671>`_)
- Add support for NIRISS SOSS superstripe subarrays. Also, for superstripe
  support, allow the RampModel ``pixeldq`` array to have 3 dimensions. (`#683
  <https://github.com/spacetelescope/stdatamodels/issues/683>`_)


Misc
----

- Add UnsupportedConverter class and UnsupportedConverterError as part of
  procedure for removing legacy transforms and their converters (`#589
  <https://github.com/spacetelescope/stdatamodels/issues/589>`_)
- Add dependency on gwcs, and update Snell and MIRI_AB2Slice to avoid repeated
  code by calling gwcs methods. (`#612
  <https://github.com/spacetelescope/stdatamodels/issues/612>`_)
- Updated RSCD datamodel and added RSCD processing values to core schema (`#638
  <https://github.com/spacetelescope/stdatamodels/issues/638>`_)


Deprecations and Removals
-------------------------

- Warn when ``DataModel.history`` is used and add replacement
  ``DataModel.add_history_entry``. (`#562
  <https://github.com/spacetelescope/stdatamodels/issues/562>`_)
- Remove deprecated V23ToSky and Rotation3D transforms and associated asdf
  converter (`#589
  <https://github.com/spacetelescope/stdatamodels/issues/589>`_)
- Remove DataModel.read and DataModel.write (deprecated since 3.0.0) (`#595
  <https://github.com/spacetelescope/stdatamodels/issues/595>`_)
- Remove DataModel.open_asdf (deprecated since 3.0.1) (`#596
  <https://github.com/spacetelescope/stdatamodels/issues/596>`_)
- Remove private ``_kwtool`` module which has been migrated to a private
  repository. (`#598
  <https://github.com/spacetelescope/stdatamodels/issues/598>`_)
- Removed nsclean from cal_step status. (`#608
  <https://github.com/spacetelescope/stdatamodels/issues/608>`_)
- Remove handling of unsupported "clobber" keyword argument in
  ``DataModel.save``. (`#617
  <https://github.com/spacetelescope/stdatamodels/issues/617>`_)
- Deprecate AmiLgModel; AmiLgFitModel should be used instead (`#636
  <https://github.com/spacetelescope/stdatamodels/issues/636>`_)
- Deprecate AsnModel (`#654
  <https://github.com/spacetelescope/stdatamodels/issues/654>`_)
- Remove unused attribute 'padding' from PastasossModel schema (`#685
  <https://github.com/spacetelescope/stdatamodels/issues/685>`_)


4.1.0 (2025-09-23)
==================

Bug Fixes
---------

- Fix incorrect trace function sampling in NIRCam forward grism dispersion
  models (`#519 <https://github.com/spacetelescope/stdatamodels/issues/519>`_)
- Updated units in WFSS tables to adhere to FITS standard. (`#529
  <https://github.com/spacetelescope/stdatamodels/issues/529>`_)
- Update units to match FITS standard. (`#530
  <https://github.com/spacetelescope/stdatamodels/issues/530>`_)
- Add S_CONTAM keyword to denote wfss_contam calibration step status (`#557
  <https://github.com/spacetelescope/stdatamodels/issues/557>`_)
- Remove module-level logging configuration. (`#563
  <https://github.com/spacetelescope/stdatamodels/issues/563>`_)


Documentation
-------------

- Make documentation of stdatamodels.jwst.transforms public (`#569
  <https://github.com/spacetelescope/stdatamodels/issues/569>`_)


New Features
------------

- Added a datamodel for MIRI WFSS specwcs reference file and the transforms for
  this model. (`#493
  <https://github.com/spacetelescope/stdatamodels/issues/493>`_)
- Tidy up output FITS headers by removing extra blank keywords associated with
  each reference file. (`#494
  <https://github.com/spacetelescope/stdatamodels/issues/494>`_)
- Added an extension for background mask used in background step to image
  datamodel. (`#532
  <https://github.com/spacetelescope/stdatamodels/issues/532>`_)
- Add optional time dependence coefficient tables to all photom reference file
  models except MIRI MRS.
  Update the MIRI MRS time dependence coefficients to expect a power law
  functional form. (`#555
  <https://github.com/spacetelescope/stdatamodels/issues/555>`_)
- Add ``asdf_in_fits.to_hdulist`` to add an ASDF extension to an in memory
  HDUList (or create one if needed). (`#567
  <https://github.com/spacetelescope/stdatamodels/issues/567>`_)
- Added FAILED to background step completion status, options are now COMPLETED,
  SKIPPED, FAILED. (`#575
  <https://github.com/spacetelescope/stdatamodels/issues/575>`_)
- Add ``cal_logs`` handling to the ``update`` method for JWST datamodels.
  (`#579 <https://github.com/spacetelescope/stdatamodels/issues/579>`_)
- Added q4 object to oifits schema to include quad amplitudes, phases in AMI
  OIFITS data products. (`#582
  <https://github.com/spacetelescope/stdatamodels/issues/582>`_)
- Updated MIRI WFSS prism transforms to handle updates to their specwcs
  reference file: the x and y models are now both 3rd order polynomials in the
  trace parameter. (`#587
  <https://github.com/spacetelescope/stdatamodels/issues/587>`_)


Misc
----

- Refactor grism transforms to reduce repeated code and drop some
  partially-supported dispersion model types (`#528
  <https://github.com/spacetelescope/stdatamodels/issues/528>`_)
- Update DataModel init to make it so kwargs are exclusively used for
  initializing data arrays
  as model attributes, and other args are used to control how the model is
  opened and validated. (`#533
  <https://github.com/spacetelescope/stdatamodels/issues/533>`_)
- When opening models from a .fits file, close the FITS HDUList on init instead
  of retaining a FileReference to it (`#552
  <https://github.com/spacetelescope/stdatamodels/issues/552>`_)
- Make transform models available in stdatamodels.jwst.transforms namespace
  (`#569 <https://github.com/spacetelescope/stdatamodels/issues/569>`_)


Deprecations and Removals
-------------------------

- Deprecate passing kwargs into asdf.open from asdf_in_fits.open (`#533
  <https://github.com/spacetelescope/stdatamodels/issues/533>`_)
- Deprecate V23ToSky transform. Use the function
  ``jwst.assign_wcs.pointing.v23tosky`` to construct an equivalent
  ``CompoundModel`` that relies only on models from `astropy.modeling`.
  Deprecate Rotation3D transform. Use
  ``astropy.modeling.models.RotationSequence3D`` instead.
  Deprecate the converters that allow datamodels relying on V23ToSky to be
  loaded from file (note that V23ToSky has been unused by the pipeline since
  pre-launch). (`#539
  <https://github.com/spacetelescope/stdatamodels/issues/539>`_)
- Deprecate None, shape tuple, array, and HDUList as valid inits to
  datamodels.open(). DataModel.__init__() should be used directly instead.
  Deprecate assigning data arrays during model init when the init type is
  already file-like (e.g. filename, model tree, HDUList, etc) (`#540
  <https://github.com/spacetelescope/stdatamodels/issues/540>`_)
- Removed mrs_imatch from cal_step status. (`#550
  <https://github.com/spacetelescope/stdatamodels/issues/550>`_)
- Remove unused schema.build_docstring function (`#556
  <https://github.com/spacetelescope/stdatamodels/issues/556>`_)
- Change interpretation of bit flag 256 from UNRELIABLE_ERROR to RESERVED (kept
  unset for future use) (`#580
  <https://github.com/spacetelescope/stdatamodels/issues/580>`_)


4.0.0 (2025-07-11)
==================

Bug Fixes
---------

- Turn non-schema-mapped data arrays in ASDF extension into links on save
  instead of duplicating them, saving disk space and memory on re-load (`#509
  <https://github.com/spacetelescope/stdatamodels/issues/509>`_)
- Fix SlitModel deleting wht attribute on init from an already-open datamodel.
  Fix IFUImageModel deleting zeroframe attribute on init from an already-open
  datamodel.
  Fix SlitModel populating zero-filled area array on init. (`#511
  <https://github.com/spacetelescope/stdatamodels/issues/511>`_)
- Add channel and band keywords to specpsf schema. (`#513
  <https://github.com/spacetelescope/stdatamodels/issues/513>`_)


New Features
------------

- Add S_REGION keyword to WFSS spectral metadata schema. (`#524
  <https://github.com/spacetelescope/stdatamodels/issues/524>`_)


Deprecations and Removals
-------------------------

- Drop support for memory mapping when opening datamodels (`#507
  <https://github.com/spacetelescope/stdatamodels/issues/507>`_)


3.1.1 (2025-06-26)
==================

Bug Fixes
---------

- Add time-related metadata back to MultiSpecModel and SpecModel schemas, for
  backward compatibility for existing time series spectral products. (`#508
  <https://github.com/spacetelescope/stdatamodels/issues/508>`_)


3.1.0 (2025-06-18)
==================

Bug Fixes
---------

- Remove file-less AsdfFile instances from DataModel file reference tracking.
  (`#461 <https://github.com/spacetelescope/stdatamodels/issues/461>`_)
- Allow read_metadata to handle nested lists from extra_fits (`#476
  <https://github.com/spacetelescope/stdatamodels/issues/476>`_)


New Features
------------

- Add new informational processing status keywords to slit and spectral
  datamodels for NIRSpec multi-slit data. (`#431
  <https://github.com/spacetelescope/stdatamodels/issues/431>`_)
- Add ``read_metadata`` for reading partial metadata from saved files. (`#445
  <https://github.com/spacetelescope/stdatamodels/issues/445>`_)
- Update NIRSpec transforms to support slit name propagation.
  Add inverse transforms for Slit2Msa and Gwa2Slit; add Slit2MsaLegacy to
  support reading existing data products. (`#465
  <https://github.com/spacetelescope/stdatamodels/issues/465>`_)
- Add flat file format for WFSS multi-source x1d and c1d products (`#466
  <https://github.com/spacetelescope/stdatamodels/issues/466>`_)
- Add support for multi-valued defaults in table schemas (`#469
  <https://github.com/spacetelescope/stdatamodels/issues/469>`_)
- Add new spectral models for TSO spectral data, intended to combine all
  integrations into a single flat table rather than multiple FITS extensions.
  (`#477 <https://github.com/spacetelescope/stdatamodels/issues/477>`_)
- Add a new data array in the ``regions`` attribute to IFUImageModel, to hold a
  pixel-to-slice map for NIRSpec IFU data. (`#479
  <https://github.com/spacetelescope/stdatamodels/issues/479>`_)
- Update transform schemas to use new asdf-transform-schemas. (`#483
  <https://github.com/spacetelescope/stdatamodels/issues/483>`_)
- Allow extra columns in the NrcImgPhotomModel phot_table, to support the
  ability to specify different values by subarray. (`#484
  <https://github.com/spacetelescope/stdatamodels/issues/484>`_)
- Added new nirspec_dark model with dark_rate and dark_rate_unc extensions.
  Added p_gratin to dark and superbias models to support selecting different
  reference files based on p_gratin in CRDS. (`#485
  <https://github.com/spacetelescope/stdatamodels/issues/485>`_)
- Add new datamodel SossBkgModel to support background reference files for
  NIRISS SOSS data. (`#492
  <https://github.com/spacetelescope/stdatamodels/issues/492>`_)
- Change background alias to bkg_subtract to fix conflicting aliases for the
  step. The new alias is the one currently used for running the step or
  changing parameters from the stage2 pipeline. (`#495
  <https://github.com/spacetelescope/stdatamodels/issues/495>`_)
- Vectorize NIRCAMBackwardGrismDispersion transform (`#497
  <https://github.com/spacetelescope/stdatamodels/issues/497>`_)
- Add guidestar-related header keywords to core schema (`#500
  <https://github.com/spacetelescope/stdatamodels/issues/500>`_)


Misc
----

- Add docstring rules to pre-commit hook (`#406
  <https://github.com/spacetelescope/stdatamodels/issues/406>`_)


Deprecations and Removals
-------------------------

- Remove unused GLS_RampFitModel (`#464
  <https://github.com/spacetelescope/stdatamodels/issues/464>`_)
- Remove initialization of err array from dark datamodel init methods. (`#480
  <https://github.com/spacetelescope/stdatamodels/issues/480>`_)
- Deprecate DataModel.get_fits_wcs and DataModel.set_fits_wcs (`#482
  <https://github.com/spacetelescope/stdatamodels/issues/482>`_)
- Deprecate dqflags.interpret_bit_flags in favor of
  astropy.nddata.bitmask.interpret_bit_flags (`#486
  <https://github.com/spacetelescope/stdatamodels/issues/486>`_)
- Drop support for initializing datamodels from buffer (was already raising
  errors)
  Drop support for initializing datamodels from byte strings (`#487
  <https://github.com/spacetelescope/stdatamodels/issues/487>`_)


3.0.2 (2025-03-31)
==================

Deprecations and Removals
-------------------------

- Revert #409 to restore dqflag utility functions (`#459
  <https://github.com/spacetelescope/stdatamodels/issues/459>`_)


3.0.1 (2025-03-19)
==================

Bug Fixes
---------

- Add missing values to pexptype pdetector and pgrating schemas. (`#430
  <https://github.com/spacetelescope/stdatamodels/issues/430>`_)
- Fix ndim, max_ndim and datatype validation during FITS array writing. (`#443
  <https://github.com/spacetelescope/stdatamodels/issues/443>`_)


Documentation
-------------

- Add documentation for NoTypeWarning and ValidationWarning (`#433
  <https://github.com/spacetelescope/stdatamodels/issues/433>`_)


Misc
----

- Move NoTypeWarning and ValidationWarning to new exceptions submodule (`#433
  <https://github.com/spacetelescope/stdatamodels/issues/433>`_)


Deprecations and Removals
-------------------------

- Remove deprecated skip_fits_update and SKIP_FITS_UPDATE (`#380
  <https://github.com/spacetelescope/stdatamodels/issues/380>`_)
- Deprecate DataModel.open_asdf use asdf.open instead. (`#450
  <https://github.com/spacetelescope/stdatamodels/issues/450>`_)
- Deprecate DataModel.from_fits and DataModel.from_asdf. Use DataModel.__init__
  instead. (`#455
  <https://github.com/spacetelescope/stdatamodels/issues/455>`_)


3.0.0 (2025-03-06)
==================

Bug Fixes
---------

- Validate dimension against schema when instantiating datamodel from array
  shape (`#395 <https://github.com/spacetelescope/stdatamodels/issues/395>`_)
- Fix bug preventing NirspecQuadFlatModel instantiation from NirspecFlatModel
  (`#401 <https://github.com/spacetelescope/stdatamodels/issues/401>`_)
- Force array validation when initializing a datamodel from another datamodel
  of different type (`#403
  <https://github.com/spacetelescope/stdatamodels/issues/403>`_)
- Changed data types in MIRI LRS specwcs ref model to float64 (`#425
  <https://github.com/spacetelescope/stdatamodels/issues/425>`_)


Documentation
-------------

- Expand reference file schema documentation. (`#375
  <https://github.com/spacetelescope/stdatamodels/issues/375>`_)


New Features
------------

- added Spectral PSF reference model (`#336
  <https://github.com/spacetelescope/stdatamodels/issues/336>`_)
- Added channel keyword to MIRI LRS and imaging apcorr schemas (`#374
  <https://github.com/spacetelescope/stdatamodels/issues/374>`_)
- Add new spectral models for MIRI MRS data, including new table columns for
  residual fringe corrected flux, surface brightness, and background. (`#377
  <https://github.com/spacetelescope/stdatamodels/issues/377>`_)
- Add keywords for NIRSpec MSA quadrant and slit area scales to slit and
  spectral datamodels. (`#379
  <https://github.com/spacetelescope/stdatamodels/issues/379>`_)
- Removed the unused error array from 4D ramp models. (`#384
  <https://github.com/spacetelescope/stdatamodels/issues/384>`_)
- added MIRI LRS specwcs datamodel to jwst models (`#393
  <https://github.com/spacetelescope/stdatamodels/issues/393>`_)
- Add scaling factor to background schema (`#407
  <https://github.com/spacetelescope/stdatamodels/issues/407>`_)
- Add eight multistripe subarray keywords to support NIRCam DHS modes. (`#426
  <https://github.com/spacetelescope/stdatamodels/issues/426>`_)
- Add new schema keywords for DHS subarrays. (`#427
  <https://github.com/spacetelescope/stdatamodels/issues/427>`_)
- Add a missing subarray value for DHS. (`#428
  <https://github.com/spacetelescope/stdatamodels/issues/428>`_)


Misc
----

- Apply style checks to code to match jwst. (`#383
  <https://github.com/spacetelescope/stdatamodels/issues/383>`_)
- Increase minimum versions of asdf-astropy, asdf and astropy dependencies.
  (`#399 <https://github.com/spacetelescope/stdatamodels/issues/399>`_)
- test with latest supported version of Python (`#418
  <https://github.com/spacetelescope/stdatamodels/issues/418>`_)


Deprecations and Removals
-------------------------

- Remove deprecated schema_editor (`#373
  <https://github.com/spacetelescope/stdatamodels/issues/373>`_)
- Remove fits metaschema, use updated asdf metaschema. (`#378
  <https://github.com/spacetelescope/stdatamodels/issues/378>`_)
- Drop support for python 3.10 (`#392
  <https://github.com/spacetelescope/stdatamodels/issues/392>`_)
- Remove deprecated DataModel.get_fileext() method (`#400
  <https://github.com/spacetelescope/stdatamodels/issues/400>`_)
- Remove unused dqflags and basic_utils submodules. (`#409
  <https://github.com/spacetelescope/stdatamodels/issues/409>`_)
- Remove unused Extract1dImageModel and MultiExtract1dImageModel. (`#419
  <https://github.com/spacetelescope/stdatamodels/issues/419>`_)
- Remove unused can_broadcast, to_camelcase, ensure_ascii, fits_hdu_name and
  bytes2human functions. (`#420
  <https://github.com/spacetelescope/stdatamodels/issues/420>`_)
- Remove unused OulierPars model. (`#421
  <https://github.com/spacetelescope/stdatamodels/issues/421>`_)
- Deprecate Datamodel.read and Datamodel.write. (`#424
  <https://github.com/spacetelescope/stdatamodels/issues/424>`_)


2.2.0 (2024-12-20)
==================

Bug Fixes
---------

- Change IRS2Model parent class to ReferenceFileModel (`#348
  <https://github.com/spacetelescope/stdatamodels/issues/348>`_)
- Update schema FITS keyword titles to match keyword dictionary. (`#354
  <https://github.com/spacetelescope/stdatamodels/issues/354>`_)
- Avoid unnecessary validation on Model.__init__. (`#356
  <https://github.com/spacetelescope/stdatamodels/issues/356>`_)
- Allow ``merge_property_trees`` to retain input schema id in
  ``model.schema["id"]``. (`#364
  <https://github.com/spacetelescope/stdatamodels/issues/364>`_)


Documentation
-------------

- Add to schema docs describing schema types. (`#338
  <https://github.com/spacetelescope/stdatamodels/issues/338>`_)


New Features
------------

- Adding datamodel schema for jwst refpix convolution kernel. (`#321
  <https://github.com/spacetelescope/stdatamodels/issues/321>`_)
- Add python 3.13 support. (`#333
  <https://github.com/spacetelescope/stdatamodels/issues/333>`_)
- Add new keyword dictionary comparison tool for developers. (`#337
  <https://github.com/spacetelescope/stdatamodels/issues/337>`_)
- Add CALIB and PA keywords to amioi schema (`#357
  <https://github.com/spacetelescope/stdatamodels/issues/357>`_)
- Add DHS readout patterns to JWST schema (`#360
  <https://github.com/spacetelescope/stdatamodels/issues/360>`_)
- Add NRM reference file keywords to schema. (`#361
  <https://github.com/spacetelescope/stdatamodels/issues/361>`_)
- Add hybrid full-frame boolean to core exposure schema (`#362
  <https://github.com/spacetelescope/stdatamodels/issues/362>`_)
- Modify warning filters to re-show identical ValidationWarnings on
  re-validation. (`#367
  <https://github.com/spacetelescope/stdatamodels/issues/367>`_)


Misc
----

- allow new-look ModelContainer to be the default container when opening any
  list-like (`#330
  <https://github.com/spacetelescope/stdatamodels/issues/330>`_)


Deprecations and Removals
-------------------------

- Deprecate schema_editor submodule. (`#352
  <https://github.com/spacetelescope/stdatamodels/issues/352>`_)
- Deprecate DataModel.get_fileext. (`#363
  <https://github.com/spacetelescope/stdatamodels/issues/363>`_)


2.1.2 (2024-11-07)
==================

New Features
------------

- Updated schema subarray enums with new WFS&C subarray names. (`#358
  <https://github.com/spacetelescope/stdatamodels/issues/358>`_)


2.1.1 (2024-09-26)
==================

New Features
------------

- Add function to ``jwst.Level1bModel`` which fills moving target tables with
  missing columns (`#329
  <https://github.com/spacetelescope/stdatamodels/issues/329>`_)


2.1.0 (2024-09-17)
==================

Bug Fixes
---------

- Fix invalid ``abvegaoffset`` and ``coords`` schemas. (`#327
  <https://github.com/spacetelescope/stdatamodels/issues/327>`_)


Documentation
-------------

- use ``towncrier`` to handle change log entries (`#326
  <https://github.com/spacetelescope/stdatamodels/issues/326>`_)


New Features
------------

- Add ``mt_v2`` and ``mt_v3`` keywords to ``moving_target`` schema (`#263
  <https://github.com/spacetelescope/stdatamodels/issues/263>`_)
- Added ``MEDIUMDEEP2`` and ``MEDIUMDEEP8`` to allowed readout patterns in JWST
  core schema, ``READPATT``, and ``PREADPATT``. (`#315
  <https://github.com/spacetelescope/stdatamodels/issues/315>`_)
- add grating keyword to dark and superbias schemas (`#317
  <https://github.com/spacetelescope/stdatamodels/issues/317>`_)
- Update JWST datamodel ``irs2`` datatype to provide ``numpy>=2.0``
  compatibility. (`#319
  <https://github.com/spacetelescope/stdatamodels/issues/319>`_)
- Add datamodel and schema for ``PastasossModel``, a new reference file type
  for JWST NIRISS SOSS exposures. (`#320
  <https://github.com/spacetelescope/stdatamodels/issues/320>`_)
- Add keyword to JWST core schema to track status of new step
  ``clean_flicker_noise``. (`#328
  <https://github.com/spacetelescope/stdatamodels/issues/328>`_)


Deprecations and Removals
-------------------------

- replace usages of ``copy_arrays`` with ``memmap`` (`#306
  <https://github.com/spacetelescope/stdatamodels/issues/306>`_)
- remove uses of now unused ``ignore_version_mismatch`` (`#313
  <https://github.com/spacetelescope/stdatamodels/issues/313>`_)
- Remove deprecated ``R_DRIZPAR`` keyword from core schema as well as
  ``jwst.datamodels.DrizParsModel``. (`#316
  <https://github.com/spacetelescope/stdatamodels/issues/316>`_)


2.0.0 (2024-06-24)
===================

- Remove deprecated jwst.datamodels models: DataModel, DrizProductModel,
  MIRIRampModel, MultiProductModel [#171]

- Increase CRDS minimum version to 11.17.1 [#171]

- Removed deprecated ``deprecate_class``, ``cast_arrays`` and
  ``jwst.datamodels.util`` [#298]

- Remove ``stdatamodels.jwst.datamodels.schema`` which is an out-of-date
  duplicate of ``stdatamodels.schema`` [#175]

- Remove unnecessary references to overwritten datamodel
  attributes to free up memory [#301]

- Remove unused ``deprecated_properties`` [#303]


1.10.1 (2024-03-25)
===================

- Added ALL_MRS to allowed values for keyword MRSPRCHN in core
  schema. [#285]

- Provide existing ``AsdfFile`` instance to ``validate`` to
  speed up assignment validation ``check_value``. [#276]

- Deprecate ``deprecate_class`` unused by downstream. [#274]

- Add cache to hdu accesses during ``_load_from_schema``
  to speed up file opening. [#278]

- Remove ``TEXPTIME`` keyword from the JWST core datamodel schema
  because it duplicates the information of ``XPOSURE``. [#277]

- Deprecate ``check_memory_allocation``. This function did not
  work as intended. [#273]

- Decrease size of ``SPECTYP`` and ``TARGET`` columns in
  ``OI_TARGET`` table of oifits schema to 16 characters. [#281]

- Change ``integration_number`` from int16 to int32 in ``group``
  schema. [#283]

- Fix datamodel schema ids for abvegaoffset, keyword_lampmode, nrsfs_apcorr [#258]

- Drop support for python 3.9 [#287]

- Convert ``FITS_rec`` instances read from old files where a
  hdu was linked in the old schema (but is no longer linked)
  when rewriting files. [#268]

- Deprecate ``skip_fits_update`` and environment variable
  ``SKIP_FITS_UPDATE``. Future behavior will be as if
  ``skip_fits_update`` was ``False`` and the FITS headers
  will always be read [#270]

- Increase minimum required asdf version [#288]

- Add ``S_BPXSLF`` keyword to the JWST core schema to reflect the addition
  of the ``badpix_selfcal`` step. [#305]


1.10.0 (2024-02-29)
===================

Bug Fixes
---------

- Adding "IMAGER" as another allowed value for the "MRSPRCHN"
  keyword, in order to support proper handling of MIRI MRS
  and Imager exposures done in parallel. [#259]

- Fix mask schema to allow for non-integer ngroups selectors [#256]

Changes to API
--------------

- Add ``NRMModel`` for new NIRISS NRM reference file [#253]

Other
-----

- Add ``grating`` keyword to JWST ``barshadow`` ref file schema to match
  parkeys on crds [#260]

- Add ``average_dark_current`` in both scalar keyword and array extension
  options to ``DarkModel`` and ``MIRIDarkModel``. Add the array extension
  to the ``RampModel``, for tracking the average dark current. [#265]

- Add ``EXTRXSTR``, ``EXTRXSTP``, ``EXTRYSTR``, and ``EXTRYSTP`` keywords
  to the jwst ``MultiSpec`` schema. [#264]


1.9.1 (2024-01-25)
==================

Bug Fixes
---------

-

Changes to API
--------------

- Remove ``json_id`` argument use for callbacks passed
  to ``asdf.treeutil.walk_and_modify`` [#244]

Other
-----

- Add ``ngroups`` keyword to JWST ``mask`` ref file schema to match
  parkeys on crds [#249]

- Added keywords ``noutputs`` and ``bunit`` to the JWST
  readnoise and superbias datamodel schemas. [#250]

- Updated JWST core datamodel schema to include the new
  ``TMEASURE`` keyword for measurement time. [#248]


1.9.0 (2023-12-11)
==================

Bug Fixes
---------

- Fix search in documentation [#241]

Changes to API
--------------

- Deprecate ``cast_arrays`` argument to ``from_fits_hdu`` and
  ``cast_fits_arrays`` argument to ``Datamodel.__init__`` [#214]

- Use ``DataModel.__init__`` ``memmap`` argument when opening ASDF
  files [#232]

Other
-----

- Updated JWST core datamodel schema to include the new step status keyword
  "S_NSCLEN" for the new "nsclean" calibration step. [#237]

- Adding emicorr datamodel and schema, as well as
  corresponding completion and reference file keywords [#200]

1.8.4 (2023-12-04)
==================

Bug Fixes
---------

- Fixed ``ValidationError`` during ``AmiOIModel.update`` [#234]

- Fix ``rebuild_fits_rec_dtype`` handling of unsigned integer columns
  with shapes [#213]

- Fix unit roundtripping when writing to a datamodel with a table
  to a FITS file [#242]

Changes to API
--------------

- Sort keyword files used for schema_editor to make output non-arbitrary
  copy schema before merging to avoid schema modification [#227]

Other
-----

- Add mrsptcorr ref_file to core.schema [#228]

- Avoid unnecessary validation during ``DataModel.clone`` [#230]

- Replace uses of ``utcnow`` (deprecated in python 3.12) [#231]

- Updated JWST MIRI imager photom model to include time-dependent correction
  coeffs. [#235]


1.8.3 (2023-10-02)
==================

Other
-----

- Add ``channel`` keyword to MIRI MRS Apcorr schema [#224]

1.8.2 (2023-09-26)
==================

Other
-----

- Update ``RefractionIndexFromPrism`` converting single element ndarrays
  to scalar values before use to avoid ``DeprecationWarning`` introduced
  in numpy 1.25 [#210]

- Add band to ``GainModel`` schema to account for miri crds file updates
  [#219]


1.8.1 (2023-09-13)
==================

Bug Fixes
---------

-

Changes to API
--------------

-

Other
-----

- Add ``AmiLgFitModel`` class and schema [#199]

- Switch schema refs from tags to equivalent uris [#201]

- Add ``DITH_RA`` and ``DITH_DEC`` to JWST core schema metadata,
  to be used in spectral extraction window centering. [#203]

- Change format of the MirMrsPtCorrModel to use a 1d reference table
  instead of 2d FITS image extensions [#196]

- Convert ``FITS_rec`` instances to arrays before serializing or
  validating with asdf [#205]


1.8.0 (2023-08-24)
==================

Other
-----

- Remove ignored V23ToSkyConverter from jwst.transforms version 1.0.0
  asdf extension [#184]

- Use ValidationError and type validator from asdf instead of from jsonschema
  directly, remove jsonschema as a direct dependency, increase asdf minimum
  version to 2.15.0.  [#177]

- Use binary masks for DQ calculations in dynamicdq [#185]

- Add keyword_filter.schema reference to gain schema to accomodate
  addition of FILTER as a CRDS selector for GAIN ref files. [#197]

- Add charge_migration (new name for undersampling_correction) with keyword
  S_CHGMIG to cal_step section of core schema.  Change UNDERSAMP DQ flag to
  CHARGELOSS. [#194]

- Add option to ``allow_extra_columns`` in datamodel schema that defines
  structured arrays (tables) and allow extra columns in tables [#189]

- Fix typo in ``outlierifuoutput`` schema for ``kernel_ysize`` [#191]


1.7.2 (2023-08-14)
==================

- Added the new keyword "GSC_VER" to the JWST core datamodels schema. [#190]


1.7.1 (2023-07-11)
==================

Other
-----

- Added two new header keywords to the JWST core schema target section:
  TARGCAT and TARGDESC, which record the target category and description
  as given by the user in the APT. [#179]

- Enable searching docs directory for doctests and fix failing doctest. [#182]

- Add error column to NIRSpec flat schema's ``flat_table`` definition,
  and remove fixed shape definition for other table columns. [#183]

Bug Fixes
---------

- Link FITS_rec instances to created HDU on save to avoid data duplication. [#178]


1.7.0 (2023-06-29)
==================

Other
-----

- Update the allocation of the ZEROFRAME array for the RampModel. [#176]

- Added two new header keywords to the JWST core schema exposure section: PRIMECRS and
  EXTNCRS, which are used to record the rate of primary cosmic rays and extended cosmic
  rays (Snowballs and Showers). [#173]

- Add OIFITS compatible schema and ``AmiOIModel`` [#174]


1.6.0 (2023-06-15)
==================

Other
-----

- Update jwst outlierpars schema to support new IFU outlier detection algorithm
  and add new ``OutlierIFUOutputModel`` data model. [#164]

- Reduce interpolation vector length in NIRCam backwards transform
  to improve computation times [#165]

- Update of JWST/MIRI MRS photom datamodel to include the time dependent correction. [#166]

- Add a parameter to jwst outlierpars schema to support a second level of
  flagging outliers for JWST MIRI/MRS and NIRSpec IFU data. [#167]

- Close for opened files [#169]

1.5.0 (2023-05-16)
==================

Other
-----

- Provide second-order polynomial transforms for NIRCam WFSS grisms. [#124]

- Deprecate ``stdatamodels.jwst.datamodels.DataModel`` in favor of
  ``stdatamodels.jwst.datamodels.JwstDataModel``. [#160]

- Provide backwards compatibility for grism transform schemas; remove inverse
  models from required properties of transform schemas. [#161]

- Add wavelength tables for NIRSpec Drizzle cubepars reference file model. [#162]

1.4.0 (2023-04-19)
==================

Other
-----

- Add pixel replacement step keyword to jwst.datamodels core schema, and change
  DQ bit 28 from ``UNRELIABLE_RESET`` to ``FLUX_ESTIMATED``. [#149]

- drop support for Python 3.8 [#143]

- use Mamba to build docs [#155]

- Remove the defunct ``s3_utils`` module, so that ``stpipe`` no longer needs to depend
  on this package. This also removes the ``aws`` install option as this is no longer need. [#154]

- Remove use of deprecated ``pytest-openfiles`` ``pytest`` plugin. This has been replaced by
  catching ``ResourceWarning`` instances. [#152]

- Fix open file handles, which were previously ignored by ``pytest-openfiles``, but which raise
  blocked ``ResourceWarning`` errors. [#153]

1.3.1 (2023-03-31)
==================

Other
-----

- Add units to BARTDELT and HELIDELT jwst keywords in datamodels schema. [#147]

1.3.0 (2023-03-13)
==================

Other
-----

- Added inverse functionality to ``dynamic_mask``, which allows for
  properly saving of datamodels with ``dq_def`` defined. [#132]

- Move the ``dqflags`` and related code from ``stcal`` to this package
  so that the ``stcal`` dependency can be dropped. [#134]

- increase ``requires-python`` to ``3.8`` [#144]

- Add R_MRSXAR as the keyword for the jwst straylight mrsxartcorr reference filename in core schema in stdatamodels.jwst.datamodels [#145]

Bug Fixes
---------

- Add support for reading from already open HDUList to asdf_in_fits.open [#136]

1.2.0 (2023-03-02)
==================

Other
-----
- Add UNDERSAMP flag to dqflags and undersample correction metadata to core schema
  in stdatamodels.jwst.datamodels [#127]

1.1.0 (2023-02-16)
==================

Other
-----

- Add helper functions to aid in migration of ASDF-in-FITS
  uses from asdf to this package [#114]

1.0.0 (2023-02-14)
==================

Bug Fixes
---------

Other
-----

- Reimplement support for ASDF-in-FITS in this package. [#110]
- Move ``jwst.datamodels`` from the ``jwst`` package into this package. [#112]
- Move ``jwst.transforms`` from the ``jwst`` package into this package. [#113]

0.4.5 (2023-01-12)
==================

Bug Fixes
---------

- improve datamodels memory usage [#109]

Other
-----

- added environments in ``tox.ini`` to support Tox 4 [#108]

0.4.4 (2022-12-27)
==================

Bug Fixes
---------

- Increase asdf version to >=2.14.1 to fix hdu data duplication [#105]
- Remove use of deprecated ``override__dir__`` [#103]
- Add requirement of asdf-astropy >= 0.3.0 to prevent future issues with using deprecated
  astropy serialization methods [#104]

0.4.3 (2022-06-03)
==================

- Pin astropy min version to 5.0.4. [#94]

0.4.2 (2022-03-15)
==================

- Fix FITS writing validators with jsonschema 4.x. [#92]

0.4.1 (2022-03-07)
==================

- Changed the way NDArrayType wrappers are handled on write. [#89]
- Bugfix for JWST failing with latest asdf-transform-schemas. [#90]

0.4.0 (2021-11-18)
==================

- Add schema feature to forward deprecated model attributes to
  a new location. [#86]

- Support casting of FITS_rec tables with unsigned integer columns. [#87]

0.3.0 (2021-09-03)
==================

- Remove NDData interface from DataModel. [#77]

- Add cast_fits_arrays and validate_arrays options for controlling
  array validation behavior. [#79]

- Prevent data corruption by raising an error when asked to cast a
  table with a pseudo-unsigned integer column. [#82]

- Remove DataModel.my_attribute function. [#72]

0.2.4 (2021-08-26)
==================

- Workaround for setuptools_scm issues with recent versions of pip. [#83]

0.2.3 (2021-06-15)
==================

- Don't allow ASDF hdus to get passed through ``extra_fits``, and don't
  write out any ASDF extension if ``self._no_asdf_extension=True`` [#71]

0.2.2 (2021-06-09)
==================

- Make arrays contiguous on save to prevent issue with duplicate
  array data between ASDF and FITS. [#70]

0.2.1 (2021-03-08)
==================

- Stop setting level of package loggers. [#64]

0.2.0 (2021-02-15)
==================

- Remove automatic management of meta.date attribute and create
  on_init hook. [#44]

- Fix bug where asdf.tags.core.NDArrayType instances remain
  in flat dict when include_arrays=False. [#58]

- Improve handling of open files among shallow copies
  of a DataModel. [#59, #60]

0.1.0 (2020-12-04)
==================

- Create package and import code from jwst.datamodels. [#1, #27]

- Remove stdatamodels.open. [#2]

- Fix validation behavior when an object with nested None values is
  assigned to a DataModel attribute. [#45]

- Rename is_builtin_fits_keyword to make clear that it is
  used outside of this package. [#47]

- Add flag to disable validation on DataModel attribute
  assignment. [#36]
