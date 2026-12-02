BEGIN;
CREATE TABLE IF NOT EXISTS territorial_surface_parameters (
 code TEXT PRIMARY KEY, parameter TEXT NOT NULL UNIQUE, value TEXT NOT NULL, criterion TEXT NOT NULL, version TEXT NOT NULL
);
INSERT OR IGNORE INTO territorial_surface_parameters VALUES
('TS-01','area_method','projected_cell_polygon_intersection','Intersect grid cells with AOI in projected metric CRS; center classification remains a candidate, not exact land cover.','1.0'),
('TS-02','unknown_policy','retain_unknown','Cloud, ambiguity, unclassified boundary and uncovered area remain unknown; never infer absence.','1.0'),
('TS-03','infrastructure_classes','roof_building,road_paved,road_unpaved,path,parking,public_facility,industrial_facility,impervious_other','Require dated authorized official polygon references; road centerlines do not establish width.','1.0'),
('TS-04','vector_date_policy','not_after_observation','No future references in historical observations; dated reference alone is not field verification.','1.0'),
('TS-05','overlap_policy','conflict_unknown','Conflicting classes remain unknown; no double counting.','1.0'),
('TS-06','verification_status','candidate_only','Never infer biomass zero or verified crop area from preliminary classification.','1.0'),
('TS-07','area_unit','m2','Projected area in square metres; hectares = m2/10000; percent = class area/total area*100.','1.0');
CREATE TABLE IF NOT EXISTS territorial_surface_classes (
 code TEXT PRIMARY KEY, vegetation_type TEXT NOT NULL UNIQUE, surface_class TEXT NOT NULL, cultivation_group TEXT NOT NULL
);
INSERT OR IGNORE INTO territorial_surface_classes VALUES
('TC-01','annual_crop','annual_crop','crop_candidate'),
('TC-02','permanent_crop','permanent_crop','crop_candidate'),
('TC-03','crop_unspecified','crop_unspecified','crop_candidate'),
('TC-04','coffee_shade','coffee_shade','crop_candidate'),
('TC-05','coffee_sun','coffee_sun','crop_candidate'),
('TC-06','coffee_unspecified','coffee_unspecified','crop_candidate'),
('TC-07','fruit_trees','fruit_trees','crop_candidate'),
('TC-08','sugarcane','sugarcane','crop_candidate'),
('TC-09','natural_forest','natural_forest','noncrop_vegetated_candidate'),
('TC-10','tree_cover_unspecified','tree_cover_unspecified','undetermined'),
('TC-11','forest_plantation','forest_plantation','undetermined'),
('TC-12','isolated_trees','isolated_trees','undetermined'),
('TC-13','agroforestry','agroforestry','crop_candidate'),
('TC-14','shrubland','shrubland','undetermined'),
('TC-15','grassland','grassland','undetermined'),
('TC-16','cultivated_grassland','cultivated_grassland','crop_candidate'),
('TC-17','rangeland_unspecified','rangeland_unspecified','undetermined'),
('TC-18','wetland_vegetation','wetland_vegetation','undetermined'),
('TC-19','mixed_vegetation','mixed_vegetation','undetermined'),
('TC-20','nonvegetation_candidate','nonvegetation_unresolved','undetermined'),
('TC-21','vegetation_unresolved','vegetation_unresolved','undetermined'),
('TC-22','unavailable','unknown','undetermined'),
('TC-23','shrub_or_herbaceous','shrub_or_herbaceous','undetermined'),
('TC-24','savanna','savanna','undetermined'),
('TC-25','water_candidate','water_candidate','noncrop_nonvegetated_candidate'),
('TC-26','snow_ice_candidate','snow_ice_candidate','noncrop_nonvegetated_candidate'),
('TC-27','roof_building','roof_building','noncrop_nonvegetated_candidate'),
('TC-28','road_paved','road_paved','noncrop_nonvegetated_candidate'),
('TC-29','road_unpaved','road_unpaved','noncrop_nonvegetated_candidate'),
('TC-30','path','path','noncrop_nonvegetated_candidate'),
('TC-31','parking','parking','noncrop_nonvegetated_candidate'),
('TC-32','public_facility','public_facility','undetermined'),
('TC-33','industrial_facility','industrial_facility','undetermined'),
('TC-34','impervious_other','impervious_other','noncrop_nonvegetated_candidate'),
('TC-35','bare_soil','bare_soil','undetermined');
COMMIT;
