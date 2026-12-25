"""Render a standalone, read-only review from the project excerpts and documentary decisions."""

import json
from collections import Counter
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "docs/review"
OUTPUT = REVIEW / "Evaluer-Web.html"
LABELS = {"ACCEPTED": "Accepté", "REVISE": "À revoir", "REJECTED": "Rejeté"}
CATEGORIES = {
    "destination": "Destination",
    "filtrage": "Filtrage",
    "expediteur": "Expéditeur",
    "capacite": "Capacité",
    "compte": "Compte",
    "message": "Message",
    "hors_perimetre": "Hors périmètre",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def card(row, candidate, scope_url):
    identifier = escape(row["id"])
    choice = row["decision"]
    evidence = []
    for passage in candidate["supporting_passages"]:
        code = passage["code"]
        url = next(u for u in row["sources"] if u.endswith("/" + code))
        evidence.append(
            f'<blockquote lang="en"><a target="_blank" rel="noreferrer" href="{escape(url)}">'
            f"Twilio {escape(code)} · {escape(passage['section'])} ↗</a>"
            f"<p>{escape(passage['content'])}</p></blockquote>"
        )
    if not evidence:
        evidence.append(
            "<p>Aucun passage attendu. "
            f'<a target="_blank" rel="noreferrer" href="{escape(scope_url)}">'
            "Périmètre du dictionnaire Twilio ↗</a></p>"
        )
    change = ""
    if row["suggested_question"]:
        change = (
            '<div class="change"><b>Question proposée</b>'
            f"<p>{escape(row['suggested_question'])}</p></div>"
        )
    status = "Cas métier" if row["answerable"] else "Contrôle · Refus attendu"
    return f"""
<article id="{identifier}" data-decision="{choice}" data-category="{row["category"]}">
<header><b>{identifier} · {CATEGORIES[row["category"]]}</b>
<small>{status}</small><strong>{LABELS[choice]}</strong></header>
<h2>{escape(row["question"])}</h2>
<label for="ref-{identifier}">Votre réponse de référence</label>
<textarea rows="4" id="ref-{identifier}" lang="fr" readonly>{escape(row["reference"])}</textarea>
<div class="reason"><b>Motif de la décision</b><p>{escape(row["reason"])}</p></div>
{change}
<details open><summary>Justification documentaire</summary>{"".join(evidence)}</details>
</article>
"""


def render():
    data = read(REVIEW / "M4-revue-web.json")
    candidates = read(ROOT / "data/benchmark_candidates.json")
    rows = data["cases"]
    if len(rows) != 30 or [r["id"] for r in rows] != [c["id"] for c in candidates]:
        raise ValueError("Expected all thirty questions in their original order")
    for row, candidate in zip(rows, candidates, strict=True):
        for key in ("question", "category", "answerable", "sources", "expected_codes"):
            if row[key] != candidate[key]:
                raise ValueError(f"Changed evidence for {row['id']} / {key}")
        if row["human_reviewed"] is not False or row["reviewed_on"] is not None:
            raise ValueError("Documentary review cannot attest to human review")
        if not row["reference"].strip() or not row["reason"].strip():
            raise ValueError("Missing reference or rationale")
        if bool(row["suggested_question"]) != (row["decision"] == "REVISE"):
            raise ValueError("Each revision needs a proposed question")
    counts = Counter(r["decision"] for r in rows)
    options = "".join(
        f'<option value="{key}">{label} ({counts[key]})</option>' for key, label in LABELS.items()
    )
    items = "".join(card(r, c, data["scope_url"]) for r, c in zip(rows, candidates, strict=True))
    return (
        TEMPLATE.replace("@METHOD@", escape(data["method"]))
        .replace("@OPTIONS@", options)
        .replace("@ITEMS@", items)
        .replace("@TOTAL@", str(len(rows)))
        .replace("@YES@", str(counts["ACCEPTED"]))
        .replace("@CHECK@", str(counts["REVISE"]))
        .replace("@NO@", str(counts["REJECTED"]))
        .replace("@DATE@", escape(data["date"]))
    )


TEMPLATE = """<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TelecomCopilot · Références M4</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f6fa;color:#222940;
font:15px/1.55 system-ui,sans-serif}
main{max-width:900px;padding:32px 16px;margin:auto}
h1,h2{line-height:1.22;letter-spacing:-.03em;margin:12px 0 16px}
h1{font-size:clamp(26px,4vw,38px)}h2{font-size:clamp(21px,3vw,26px)}
p{margin:5px 0}small,summary,.intro{color:#555d75}
nav,header{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
nav{position:sticky;top:0;background:#f5f6fa;z-index:1;padding:14px 0}
button,select,input{padding:10px 12px;font:inherit;font-size:14px;color:inherit;
border-radius:9px;background:white;border:1px solid #cbd0e1;max-width:100%}
button,summary,select{cursor:pointer}button:hover{border-color:#7258bd}
input{flex:1;min-width:130px}button:disabled{opacity:.5;cursor:default}
article{scroll-margin-top:90px;border:1px solid #dde0eb;background:#fff;
padding:clamp(17px,4vw,32px);border-radius:17px;margin-bottom:20px}
strong{margin-left:auto;padding:5px 12px;border-radius:30px;font-size:14px;
background:#dcf6ed;color:#086043}
[data-decision=REVISE] strong{background:#ffedc9;color:#864305}
[data-decision=REJECTED] strong{background:#ffebeb;color:#992525}
label,b{font-size:14px;font-weight:650}
textarea{display:block;width:100%;resize:vertical;border:1px solid #d3c8f5;
margin:7px 0 16px;border-radius:10px;padding:14px;background:#f7f5ff;
color:#282043;font:16px/1.6 system-ui,sans-serif;field-sizing:content;min-height:90px}
.change{background:#fff6e8;padding:12px 14px;border-radius:10px;margin-top:14px}
summary{font-weight:600}details{margin-top:20px;border-top:1px solid #eceaf2;padding-top:15px}
blockquote{margin:14px 0 0;padding-left:14px;color:#45516a;border-left:3px solid #d7dcf0}
a{color:#4b38a2;font-size:14px}output{font-size:13px;font-variant-numeric:tabular-nums}
@media(max-width:600px){input{flex-basis:100%}article{scroll-margin-top:175px}
nav{gap:6px}button,select{font-size:13px;padding:8px}textarea{min-height:180px}}
@media print{nav{display:none}article{break-inside:avoid}main{padding:0}body{background:white}}
</style>
</head>
<body><main>
<b>TelecomCopilot · M4 · @DATE@</b>
<h1>Réponses de référence</h1>
<p><b>@TOTAL@ décisions · @YES@ acceptées · @CHECK@ à revoir · @NO@ rejetées</b></p>
<p class="intro">@METHOD@ Les contrôles hors périmètre évaluent le refus de répondre.
Les champs sont en lecture seule. Les décisions sont intégrées au fichier.</p>
<nav aria-label="Parcourir la revue">
<input id="query" type="search" aria-label="Rechercher" placeholder="Question, code ou mot-clé">
<select id="filter" aria-label="Décision"><option value="">Toutes les décisions</option>@OPTIONS@</select>
<button id="previous" aria-label="Précédente">←</button><output aria-live="polite"></output>
<button id="next" aria-label="Suivante">→</button>
<button id="all">Tout afficher</button>
</nav>
<p id="empty" hidden>Aucun résultat. Modifiez la recherche ou la décision.</p>
@ITEMS@
</main>
<script>
const cards=Array.from(document.querySelectorAll("article"));
const byId=id=>document.getElementById(id);
let index=0,all=false;
function show(reset=false){
 const text=byId("query").value.trim().toLocaleLowerCase("fr");
 const filter=byId("filter").value;
 const matches=cards.filter(c=>(!filter||c.dataset.decision===filter)
   && c.textContent.toLocaleLowerCase("fr").includes(text));
 if(reset)index=0;
 index=Math.max(0,Math.min(index,matches.length-1));
 for(const c of cards)c.hidden=all?!matches.includes(c):c!==matches[index];
 byId("empty").hidden=matches.length>0;
 document.querySelector("output").textContent=all||!matches.length?
 String(matches.length):String(index+1)+" / "+matches.length;
 byId("previous").disabled=all||index===0;
 byId("next").disabled=all||index+1>=matches.length;
 byId("all").textContent=all?"Une question":"Tout afficher";
 for(const c of matches){
   const t=c.querySelector("textarea");
   if(!c.hidden){t.style.height="auto";t.style.height=(t.scrollHeight+4)+"px"}
 }
}
function move(delta){index+=delta;show();window.scrollTo(0,0)}
byId("next").onclick=()=>move(1);
byId("previous").onclick=()=>move(-1);
byId("all").onclick=()=>{all=!all;move(0)};
byId("filter").onchange=byId("query").oninput=()=>{show(true);window.scrollTo(0,0)};
window.addEventListener("resize",()=>show());
show();
</script>
</body></html>
"""


if __name__ == "__main__":
    OUTPUT.write_text(render(), encoding="utf-8")
