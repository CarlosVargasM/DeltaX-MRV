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
COMMIT;
