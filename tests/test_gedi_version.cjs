const assert=require("node:assert/strict");
const E=require("../engine/mrv.js");
const engine=typeof E.createEngine==="function"?E.createEngine():E;
const area=engine.fromBounds([-89,13,-88.99,13.01]);
for (const source of ["GEDI02_A","GEDI02_B"]) {
  const base=engine.catalogURL(source,area,"2020-01-01","2020-01-02");
  assert.equal(new URL(base).searchParams.get("version"),"003");
  assert.equal(new URL(engine.catalogURL(source,area,"2020-01-01","2020-01-02",{gediVersion:"002"})).searchParams.get("version"),"002");
}
assert.throws(()=>engine.catalogURL("GEDI02_A",area,"2020-01-01","2020-01-02",{gediVersion:"001"}));
console.log("GEDI version default, historic selection and invalid version verified");
