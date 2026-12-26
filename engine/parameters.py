"""SQLite registry of versioned technical parameters."""
import os
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIGRATION = Path(__file__).resolve().parent / "sql" / "001_parameters.sql"

def retire_formula_catalog(connection):
    """Old SQL055 databases retain historical evidence under retired names; never load them as active."""
    existing={r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "formula_catalog" not in existing:return
    if "biomass_config" in existing:return
    tables=("formula_input_observations","formula_input_bindings","formula_execution_results",
            "formula_execution_runs","formula_vector_inputs","formula_execution","formula_execution_checks",
            "formula_audit","formula_variables","formula_provenance","formula_source_details",
            "institutional_method_use","esa_v3_height_coefficients","formula_constants","formula_catalog")
    for table in tables:
        if table in existing:
            connection.execute('ALTER TABLE "'+table+'" RENAME TO "retired_sql055_'+table+'"')
    connection.commit()

def initialize(connection):
    connection.executescript(MIGRATION.read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "002_cloud_filter_parameters.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "003_spatial_resolution.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "004_standards_biomass.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "005_biomass_freshness.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "006_negative_review.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "007_biomass_cover.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "008_development_governance.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "009_coverage_gate.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "010_radar_sources.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "011_vegetation_types.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "012_coffee_reference.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "013_vegetation_reference_default.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "014_marn_vegetation_classes.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "015_source_access_register.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "016_earthdata_access_validation.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "017_nasa_download_verified.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "018_simacc_access.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "019_regional_sources.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "020_canopy_reference.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "021_official_source_policy.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "022_atl08_geosegments.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "023_territorial_surfaces.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "024_osm_complementary.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "025_parallel_evidence.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "026_pilot_scope.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "027_cultivation_satellite.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "028_cultivation_calibration.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "029_cultivation_experiment.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "030_copernicus_connection.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "031_worldcereal.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "032_worldcereal_experiment.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "033_cultivation_binary.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "034_redd_ccad_giz.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "035_missing_data_policy.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "036_crop_tree_identification.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "037_crop_tree_simplified.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "038_other_surfaces_residual.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "039_territorial_context.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "040_coffee_shade.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "041_model_continuity.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "042_own_model_provenance.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "043_triple_provenance.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "045_revoke_unauthorized_ridge.sql").read_text(encoding="utf-8"))
    retire_formula_catalog(connection)
    connection.executescript((MIGRATION.parent / "056_single_biomass_model.sql").read_text(encoding="utf-8"))

    connection.executescript((MIGRATION.parent / "061_ndvi_correction.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "062_ndvi_cloud_source.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "063_cooperative_monthly.sql").read_text(encoding="utf-8"))
    from cooperative_master import seed_cooperatives
    seed_cooperatives(connection)
    connection.commit()
    connection.executescript((MIGRATION.parent / "064_task7_policy.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "065_co2_presentation.sql").read_text(encoding="utf-8"))
    connection.executescript((MIGRATION.parent / "066_co2_presentation_absolute.sql").read_text(encoding="utf-8"))
    if connection.execute("SELECT value FROM task7_policy WHERE parameter='version'").fetchone()[0] == "2026-12-08-v1":
        connection.executescript((MIGRATION.parent / "067_task7_start_dec2024.sql").read_text(encoding="utf-8"))
    from cooperative_master import MASTER_URL
    if connection.execute("SELECT value FROM task7_policy WHERE parameter='registry'").fetchone()[0] != MASTER_URL:
        connection.executescript((MIGRATION.parent / "068_cooperative_master_reference.sql").read_text(encoding="utf-8"))
    if connection.execute("SELECT value FROM task7_policy WHERE parameter='version'").fetchone()[0] == "2026-12-09-v2":
        connection.executescript((MIGRATION.parent / "071_task7_coordinate_reference.sql").read_text(encoding="utf-8"))

def ndvi_filter_configuration():
    path=os.environ.get("DELTAX_DB")
    with sqlite3.connect(path or ":memory:",timeout=30) as c:
        initialize(c)
        return (dict(c.execute("SELECT parameter,value FROM ndvi_correction_rules")),
                dict(c.execute("SELECT parameter,value FROM ndvi_cloud_source_rules")))

def load():
    # CLI workflows use a fresh registry unless a persistent database is configured.
    path = os.environ.get("DELTAX_DB")
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(path or ":memory:", timeout=30)
    try:
        initialize(c)
        c.row_factory = sqlite3.Row
        return {table: [dict(row) for row in c.execute("SELECT * FROM " + table + " ORDER BY code")]
                for table in ("indicator_parameters", "exclusion_parameters", "methodology_requirements", "cloud_filter_parameters", "spatial_resolution_requirements", "indicator_resolution_status", "external_standard_parameters", "biomass_source_parameters", "biomass_quality_rules", "biomass_freshness_parameters", "biomass_fallback_sources", "negative_review_parameters", "negative_review_procedures", "negative_diagnostic_filters", "biomass_cover_rules", "biomass_cover_transitions", "development_governance_requirements", "coverage_screen_classes", "coverage_gate_parameters", "coverage_reference_sources", "radar_source_parameters", "infrastructure_source_parameters", "vegetation_type_rules", "vegetation_reference_classes", "vegetation_type_parameters", "vegetation_vector_classes", "source_access_register", "source_access_events", "lidar_quality_parameters", "regional_source_register", "canopy_reference_parameters", "source_eligibility_policy", "atl08_read_parameters", "territorial_surface_parameters", "territorial_surface_classes", "parallel_evidence_parameters", "pilot_scope", "cultivation_satellite_rules", "cultivation_satellite_models", "cultivation_calibration_parameters", "copernicus_connection_parameters", "worldcereal_parameters", "cultivation_binary_parameters", "spectral_signature_rules", "missing_data_policy", "crop_tree_reference_classes", "crop_tree_output_classes", "crop_tree_simplified_rules", "territorial_context_parameters", "coffee_shade_parameters", "model_continuity_rules", "own_model_provenance_controls", "formula_catalog", "formula_variables", "formula_execution", "formula_vector_inputs", "formula_support", "biomass_config", "biomass_coefficients")}
    finally:
        c.close()

def spectral_configuration():
    data = load()
    specs = {r["indicator"]: (r["reference_band"], r["resolution_m"], tuple(r["bands"].split(",")), r["formula"])
             for r in data["indicator_parameters"]}
    excluded = {r["scl_code"] for r in data["exclusion_parameters"]
                if r["method"] == "SCL" and r["implementation"] == "implemented"}
    allowed = tuple(sorted(set(range(12)) - excluded))
    if allowed != (4, 5) or set(specs) != {"NDVI","EVI","SAVI","NDRE","NDMI","NBR"}:
        raise ValueError("Unexpected technical parameter registry")
    return specs, allowed
