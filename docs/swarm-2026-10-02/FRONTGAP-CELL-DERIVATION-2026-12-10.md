# FRONT-GAP Cell Derivation — Preregistration Attempt Record (2026-12-10)

**Status:** ATTEMPT COMPLETE; NO CANDIDATE PASSES THE GATE. No dispatch authorized by this record. Frontier tuple unchanged **435/28/5/0**.

## 1. Target cell (from retained measured rows only)

The documented gap shape (R2 §2.1: 5 unresolved FRONT-GAP cells, "unresolved timing/reference-envelope cases, not proof of a candidate win"; auditor derivation: generated.json mdl/shape encode-plane bracket q11<->zstd-19, decode-dominated by Brotli q11). Measured ANVIL shape points on open dev bytes (fast-tier oracle run 48535665564; paired S1 run 48536632779):

- generated.json shape bytes 89,158 B < Brotli q1 134,833 B (byte prize vs q1 exists);
- shape encode geo 47-214x worse than q1 (S1 verdict NO-GO);
- shape decode 1.27-2.98x worse than q1 (S1), decode-dominated by q11 in the gap cell.

Crossing arithmetic for the cell: bytes <= q1-direct (already met by shape semantics) AND geo encode <= 2.0x q1 (frozen scout bound) AND decode <= q11 reference (no worse). The binding constraints are the two work axes.

## 2. Candidate semantics attempted against the four gate elements

Gate elements: (1) prior-art lineage, (2) precise new decoder semantics distinct from closed lanes, (3) named target cell + axis prize, (4) causal ablation incl. dual bars with all costs charged and bounded amplification.

| Semantics | (2) New semantics? | (4) Measured prize arithmetic | Verdict |
|---|---|---|---|
| Shape/template fast discovery (existing --parse=shape) | No — OpenZL/PivCo occupied (adopt-class only, R2FT0) | Bytes pass; encode geo 47-214x fails <=2.0x by >20x; decode adverse | FAIL (1)(2)(4) |
| Sparse-corrected fast reference (existing --parse=sparse) | No — VCDIFF-occupied | Bytes pass vs q1; geo encode 21.01x fails <=2.0x by 10.5x (run 48542231822) | FAIL (2)(4) |
| Typed-template context coding (Q4a family) | No — generic template/context occupied | Measured prize 0 B on all F1 files (run 48547776271) | FAIL (3)(4) |
| Cross-block dictionary/window (Q2) | No — dictionary occupied | Measured gate-ON +0.159% bytes (run 48519807521): negative prize | FAIL (4) |
| Delta pre-transform (numeric) | No — xz --delta occupied | Bytes prize synthetic-only (PR #74); encode remains BWT-archival, no work prize | FAIL (2)(4) |
| Compiled hot-op book (CONTEXT directional) | Unresolved — lineage vs grammar/program-synthesis/FLI closed lane not separable on current evidence | Directional Linux single-host numbers only (no paired GHA measurement; book-build costs uncharged in those numbers; implementation absent from main protocol path) | FAIL (1)(2)(4) as preregistrable today |
| Postcoder entropy substitution (Q4b follow-on) | No — generic entropy substitution (PR #67) | Amdahl caps 3.69x/2.21x; webster cap below required 5.66x | FAIL (2)(4) |

## 3. Specific failure (evidence-tied, not generic)

Every semantics that achieves the cell's byte prize fails the work axes by an order of magnitude (closest measured geo encode among byte-winning semantics: sparse at 21.01x vs required <=2.0x), and every semantics with a plausible work prize (FastLZ-class) fails bytes (+3.7-9.2% vs q1, run 48540370088). Element (4) — a measured prize arithmetic showing bytes<q1-direct potential with geo enc/dec <=2.0x on open scout bytes — cannot be stated for any semantics distinct from the closed lanes. Preregistration therefore fails at the gate before compute, for the recorded reasons per candidate above. Reopening requires a semantics whose scout arithmetic lands inside both bounds simultaneously; none in the retained record does.
