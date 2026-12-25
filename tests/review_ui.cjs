// Standalone DOM test. Run with jsdom 25 installed outside the application.
const { JSDOM } = require("jsdom");
const fs = require("node:fs"),
  assert = require("node:assert/strict");
const html = fs.readFileSync("docs/review/Evaluer.html", "utf8");
let saved, exported;
function mount() {
  const dom = new JSDOM(html, {
    runScripts: "dangerously",
    url: "https://example.invalid",
    beforeParse(w) {
      w.scrollTo = () => {};
      if (saved) w.localStorage.setItem("telecom.relecture.20261225.v1", saved);
      w.Blob = Blob;
      w.URL.createObjectURL = (b) => {
        exported = b;
        return "blob:test";
      };
      w.HTMLAnchorElement.prototype.click = () => {};
      w.setTimeout = () => 0;
    },
  });
  const $ = (id) => dom.window.document.getElementById(id);
  const type = (v) => {
    $("answer").value = v;
    $("answer").dispatchEvent(new dom.window.Event("input"));
  };
  return { dom, $, type };
}
async function run() {
  let { dom, $, type } = mount();
  const data = JSON.parse($("cases").textContent);
  assert.deepEqual(
    data,
    require("../data/benchmark_candidates.json").map(
      ({ reference, human_reviewed, reviewed_on, review_decision, ...blind }) =>
        blind,
    ),
  );
  assert.equal($("list").options.length, 30);
  assert.ok($("gold").disabled);
  $("accept").click();
  assert.ok($("error").textContent);
  type("Brouillon");
  saved = dom.window.localStorage.getItem("telecom.relecture.20261225.v1");
  dom.window.close();
  ({ dom, $, type } = mount());
  assert.equal($("answer").value, "Brouillon");
  for (let i = 0; i < 15; i++) {
    assert.ok($("gold").disabled);
    type("Test " + i);
    $("accept").click();
  }
  assert.equal($("gold").disabled, false);
  $("gold").click();
  const dataset = JSON.parse(await exported.text());
  assert.equal(dataset.length, 15);
  assert.equal(new Set(dataset.map((c) => c.category)).size, 6);
  assert.ok(
    dataset.every(
      (c) =>
        c.answerable &&
        c.human_reviewed &&
        c.reference.startsWith("Test ") &&
        c.review_decision === "ACCEPTED",
    ),
  );
  if (process.argv[2])
    fs.writeFileSync(process.argv[2], JSON.stringify(dataset), { flag: "wx" });
  $("list").value = "0";
  $("list").dispatchEvent(new dom.window.Event("change"));
  type("Autre");
  assert.ok($("gold").disabled);
  $("reject").click();
  $("revise").click();
  $("backup").click();
  const state = JSON.parse(await exported.text());
  assert.equal(state.rows["SMS-01"].decision, "REJECTED");
  assert.ok(Object.values(state.rows).some((r) => r.decision === "REVISE"));
  dom.window.close();
  console.log("Review DOM checks passed");
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
