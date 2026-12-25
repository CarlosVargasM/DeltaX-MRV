BEGIN;
CREATE TABLE IF NOT EXISTS source_eligibility_policy (
 code TEXT PRIMARY KEY, source TEXT NOT NULL, status TEXT NOT NULL, criterion TEXT NOT NULL, decision_date TEXT NOT NULL
);
INSERT OR IGNORE INTO source_eligibility_policy VALUES
('SE-01','ETH Zürich / global canopy height','excluded','User explicitly rejected ETH because it is not an official environmental authority. Do not download, process, calibrate or present its data.', '2026-12-01'),
('SE-02','Official public environmental sources','conditional','Use official competent government, intergovernmental or public space-agency data only; verify provenance, permissions, date, resolution and methodology before acceptance. A platform hosting data does not establish official origin.', '2026-12-01'),
('SE-03','Nonofficial and unverified source proposals','blocked','Do not incorporate as eligible inputs without explicit user approval; preserve historical evidence separately.', '2026-12-01');
DELETE FROM canopy_reference_parameters WHERE code IN ('CH-01','CH-02','CH-03','CH-04','CH-05');
UPDATE canopy_reference_parameters SET source_ref='User decision 2026-12-01',criterion='Official authorized height data only; historical height is not proof of current vegetation, species, biomass or zero biomass.' WHERE code='CH-07';
-- Later explicit user authorizations take precedence over general source policy.
UPDATE source_eligibility_policy SET criterion='Use official sources and sources explicitly authorized later by the user; verify provenance, permissions, date, resolution and methodology.',decision_date='2026-12-25' WHERE code='SE-02';
UPDATE source_eligibility_policy SET criterion='Distinguish nonofficial from unverified sources. Explicitly authorized sources are eligible subject to actual technical and legal requirements; preserve historical evidence.',decision_date='2026-12-25' WHERE code='SE-03';
INSERT OR REPLACE INTO source_eligibility_policy VALUES
('SE-04','GEDI / ICESat-2 ATL03 ATL08 / CHMv2 / SoilGrids','conditional','Explicitly authorized complementary research sources; verify product identity, provenance, permissions and actual numerical availability. Reuse shared storage without duplication.','2026-12-25');
COMMIT;
