#!/usr/bin/env python3
"""Merge any downloaded PDFs not yet in the manifest, then write docs/PATENTS.md.

Image-only PDFs (no text layer) are kept with an empty text field and flagged in
the index. Run after tools/fetch_patents.py / tools/fetch_remaining.sh.
"""
import csv, hashlib, re, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
PD, TX = ROOT/"patents"/"pdf", ROOT/"patents"/"text"
MAN = ROOT/"patents"/"manifest.csv"
USPTO = "https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/{}"
FIELDS = ["number","title","priority","published","pdf_url","pdf_sha256"]

rows = {r["number"]: r for r in csv.DictReader(open(MAN))}
for pdf in sorted(PD.glob("*.pdf")):
    n = pdf.stem
    sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if n in rows:
        rows[n]["pdf_sha256"] = sha
        continue
    core = re.sub(r"^US|[A-Z]\d$", "", n)
    rows[n] = {"number": n, "title": "", "priority": "", "published": "",
               "pdf_url": USPTO.format(core), "pdf_sha256": sha}

ordered = sorted(rows.values(), key=lambda r: (r["priority"] or "9999", r["number"]))
with open(MAN, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader(); w.writerows(ordered)

def has_text(n):
    p = TX/f"{n}.txt"
    return p.exists() and len(p.read_text(encoding="utf-8", errors="replace")) > 400

# group by invention family (title), keep chronological
fam = {}
for r in ordered:
    fam.setdefault(r["title"] or "(image-only, title not extracted)", []).append(r)

KEY = {
 "US10661112B2": "Digital strength training | Foundational spec. Motor/belt/spool, load cell + Wheatstone bridge, PID torque loop, the \"filter\" concept, weight-stack vs constant-torque, VSC (eccentric/concentric/chains/spotter/ladders).",
 "US11745039B2": "Assisted racking of digital resistance | Three-layer stack (MCB / Android exercise engine / backend); setpoints Android->MCB; auto-rack when the user holds still after hitting the rep goal.",
 "US12179055B2": "Assisted racking (continuation) | Continuation of assisted racking (processor claims).",
 "US12453883B2": "Assisted unracking of digital resistance | Assisted UNracking — isokinetic readiness detection; MCB drops weight within ~1 ms if the user struggles.",
 "US10987565B2": "Exercise machine emergency motor stop | Relay default-shorts the motor leads to brake; safety signal holds it open.",
 "US10589163B2": "Exercise machine safety enhancements | Consistency/physics models -> ESTOP; the full list of out-of-spec triggers.",
 "US12714911B2": "Condition detection | Clearest description of the compute stack, the ~50 Hz USB telemetry, and the sensor list.",
 "US12569709B2": "Dual motor exercise machine | One motor per arm, individually controllable; single MCU runs both loops.",
 "US10792539B1": "Power management in exercise machine | ~200 lb @ 90 in/s envelope; energy storage to exceed instantaneous supply torque.",
 "US11738229B2": "Repetition extraction | Parent of the racking line; haptic 'bumps', 100 Hz tension sampling.",
 "US12453901B1": "Emulating effective inertia experienced by user | Flywheel-like feel via torque shaping.",
}

lines = []
lines.append("# Tonal patent map\n")
lines.append(f"Auto-generated from `patents/manifest.csv` by `tools/build_index.py`. "
             f"**{len(ordered)} US documents** assigned to Tonal Systems, Inc. "
             "(granted patents and published applications), newest-priority last. "
             "Full text (abstract/description/claims) is in `patents/text/<number>.txt` "
             "where a text layer exists; image-only scans are marked \u2014 their PDF is "
             "complete but has no extractable text.\n")
lines.append("## Start here (annotated)\n")
for num, note in KEY.items():
    r = rows.get(num)
    if r:
        title, _, body = note.partition(" | ")
        lines.append(f"- **{num}** \u2014 *{title}* ({r['priority'] or 'n/a'}). {body}")
lines.append("\n## Full corpus by invention\n")
for title in sorted(fam, key=lambda t: min(r['priority'] or '9999' for r in fam[t])):
    lines.append(f"\n### {title}")
    for r in sorted(fam[title], key=lambda r: r["number"]):
        flag = "" if has_text(r["number"]) else "  _(image-only, no text)_"
        pr = r["priority"] or "?"; pub = r["published"] or "?"
        lines.append(f"- `{r['number']}` \u2014 priority {pr}, published {pub}{flag}")
(ROOT/"docs"/"PATENTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
img = sum(1 for r in ordered if not has_text(r["number"]))
print(f"manifest={len(ordered)} image_only={img} -> docs/PATENTS.md")
