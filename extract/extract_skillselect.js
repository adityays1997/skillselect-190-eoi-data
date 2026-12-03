/*
 * SkillSelect EOI extractor - paste into the browser DevTools console.
 *
 * 1. Open the public SkillSelect EOI dashboard
 *    (https://immi.homeaffairs.gov.au/visas/working-in-australia/skillselect
 *    -> "SkillSelect EOI data") and wait until it has fully loaded.
 * 2. Open DevTools (F12) -> Console, paste this whole file, press Enter.
 * 3. A file named skillselect_<visa>_eoi_data.json downloads. Convert it to
 *    CSVs with:  python extract/bundle_to_csv.py path/to/that.json
 *
 * It uses the dashboard's own Qlik Capability API and the published
 * "Count EOIs" master measure, so small-cell suppression ("<20") is kept
 * exactly as the Department publishes it.
 */
(async () => {
  const VISA = "190SAS Skilled Australian Sponsored"; // change to e.g. "189PTS Points-Tested Stream"
  const MEASURE_ID = "fPpzEmW"; // master measure "Count EOIs"
  const PAGE_CELLS = 10000;

  const qlik = await new Promise((res, rej) => require(["js/qlik"], res, rej));
  const app = qlik.currApp();
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const esc = (s) => (/[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s);

  async function cube(fields, labels) {
    const m = await app.createCube({
      qDimensions: fields.map((f) => ({ qDef: { qFieldDefs: [f] }, qNullSuppression: true })),
      qMeasures: [{ qLibraryId: MEASURE_ID }],
      qSuppressZero: true,
      qInitialDataFetch: [],
    });
    const w = fields.length + 1;
    const h = Math.floor(PAGE_CELLS / w);
    const total = m.layout.qHyperCube.qSize.qcy;
    const lines = [labels.concat(["eoi_count"]).join(",")];
    for (let top = 0; top < total; top += h) {
      const [page] = await m.getHyperCubeData("/qHyperCubeDef", [{ qTop: top, qLeft: 0, qWidth: w, qHeight: h }]);
      for (const r of page.qMatrix) lines.push(r.map((c) => esc(c.qText)).join(","));
    }
    app.destroySessionObject(m.layout.qInfo.qId);
    console.log(`  ${labels.join(" x ")}: ${total} rows`);
    return lines.join("\n");
  }

  const T = {};
  const base = ["As At Month", "EOI Status"];
  const baseL = ["as_at_month", "eoi_status"];

  // All monthly snapshots for the chosen visa
  await app.field("As At Month").clear();
  await app.field("Visa Type").selectValues([{ qText: VISA }], false, false);
  await sleep(1500);
  console.log("Extracting all snapshots for", VISA);

  T.eoi_by_status = await cube(base, baseL);
  T.eoi_by_state = await cube([...base, "Nominated State"], [...baseL, "nominated_state"]);
  T.eoi_by_points = await cube([...base, "Score"], [...baseL, "points"]);
  T.eoi_by_state_points = await cube([...base, "Nominated State", "Score"], [...baseL, "nominated_state", "points"]);
  T.eoi_by_occupation = await cube([...base, "Occupation"], [...baseL, "occupation"]);
  T.eoi_by_occupation_group = await cube([...base, "Occupation Group"], [...baseL, "occupation_group"]);
  for (const [f, l] of [
    ["English Test Score", "english_test_score"],
    ["Australian Study Flag", "australian_study"],
    ["Professional Year", "professional_year"],
    ["Specialist Education", "specialist_education"],
    ["Regional Study", "regional_study"],
    ["Comm Language Qual", "community_language"],
    ["PartnerSkills Score", "partner_skills"],
  ]) {
    T["eoi_by_" + l] = await cube([...base, f], [...baseL, l]);
  }

  // Most detailed cut, latest snapshot only (all months would be ~1M rows)
  const months = (await app.createList({
    qDef: { qFieldDefs: ["As At Month"] },
    qInitialDataFetch: [{ qTop: 0, qLeft: 0, qWidth: 1, qHeight: 500 }],
  })).layout.qListObject.qDataPages[0].qMatrix.map((r) => r[0].qText);
  const latest = months.sort((a, b) => a.slice(3) + a.slice(0, 2) < b.slice(3) + b.slice(0, 2) ? -1 : 1).pop();
  await app.field("As At Month").selectMatch(latest, true);
  await sleep(1500);
  console.log("Latest snapshot:", latest);
  T.latest_by_month_submitted = await cube([...base, "Month Submitted"], [...baseL, "month_submitted"]);
  T.latest_occ_state_points = await cube(
    [...base, "Occupation", "Nominated State", "Score"],
    [...baseL, "occupation", "nominated_state", "points"],
  );

  const bundle = {
    source: "SkillSelect EOI dashboard (Department of Home Affairs)",
    visa: VISA,
    measure: 'Count EOIs (masked: <20 shown as "<20")',
    extracted_at: new Date().toISOString(),
    latest_snapshot: latest,
    tables: T,
  };
  const blob = new Blob([JSON.stringify(bundle)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `skillselect_${VISA.slice(0, 3)}_eoi_data.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  console.log("Done:", (blob.size / 1e6).toFixed(1), "MB");
})();
