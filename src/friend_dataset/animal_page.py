"""The earlier photo model for 20 other animals, shown inside the dashboard page "Identify a photo"."""
import hashlib, sys
import pandas as pd
import streamlit as st
import animal_inference as AI
if str(AI.ROOT / "src/research") not in sys.path: sys.path.append(str(AI.ROOT / "src/research"))
import knowledge_graph as KG, priority as PR
FINDINGS = AI.ROOT / "Reports/Friend_Dataset/Canopy_X_Animal/Research/research_findings.md"
COLOUR = dict(KNOWN_SPECIES="green", AMBIGUOUS="orange", POTENTIALLY_UNFAMILIAR="violet", NOISE_OR_INVALID="gray")
LEVEL = {"good": "Good", "caution": "Use with caution", "poor": "Poor"}
NEW_MODELS = AI.ROOT / "Reports/EXPERIMENTAL_IMAGE_MODELS.md"
TRUST = .5   # design choice: this experimental model counts half in the review ranking
CAP = TRUST * (PR.WEIGHTS["novelty"] + PR.WEIGHTS["uncertainty"])   # one photo has no conflict or ecology part


@st.cache_resource
def model(_encoder=None): return AI.AnimalPhotos(encoder=_encoder)


def render(bird_pipeline, record=None):
    """bird_pipeline: function returning an object with the shared BioCLIP encoder, or None. record: adds the result to the session history."""
    st.warning(AI.DISCLAIMER)
    st.warning("Never use a result to decide whether an animal is safe to approach, handle or eat, or for a medical decision. This model knows no snakes: keep away from every snake, whatever name is shown.")
    if NEW_MODELS.exists():
        with st.expander("New experimental photo models (selectable in this app)"): st.markdown(NEW_MODELS.read_text(encoding="utf-8"))
    try: b = bird_pipeline(); m = model(b.bioclip if b else None)
    except Exception as e: st.error(f"The animal model is not available: {e if isinstance(e, ValueError) else 'its files are missing or could not be loaded'}. The bird pages are not affected."); return
    t, u = m.card["metrics"]["test_scored_once"], m.card["metrics"]["reserved_unfamiliar"]; look = m.registry["lookalikes"]
    st.error(f"This model cannot reliably notice unfamiliar animals. In testing, it gave a known species name to {u['wrongly_named']:.1%} of {u['files']} photos of species it had never seen.")
    st.write(f"It knows {len(m.classes)} mammals, reptiles and amphibians, and no birds. On {t['files']} test photos of those species, {t['accuracy']:.1%} were right.")
    with st.expander("Species it knows, and lookalikes it confuses"):
        st.write(", ".join(m.classes)); st.table(pd.DataFrame([(k, v["unfamiliar_relative"], f"{v['wrongly_named']:.0%} of {v['files']}") for k, v in look.items()], columns=["Known species", "Similar species it does not know", "Photos of the similar species given a known name"]))
    if FINDINGS.exists():
        with st.expander("Research checks on the animal data, including what failed"): st.markdown(FINDINGS.read_text(encoding="utf-8"))
    f = st.file_uploader("Animal photo", type=["jpg", "jpeg", "png", "webp"])
    if not f: return
    try: r = m.predict(f.getvalue())
    except Exception as e: st.error(f"The photo could not be analysed: a model or library failed ({type(e).__name__}). Nothing was identified."); return
    noise = r["state"] == "NOISE_OR_INVALID"
    if record: record("photo " + hashlib.sha256(f.getvalue()).hexdigest()[:16] + " earlier animal", "Photo", f"Earlier animal photo model ({r['version']})", r["state"], r["reason"], None if noise else r["top5"][0][0], None if noise else r["confidence"])
    st.subheader(r["state"], divider=COLOUR[r["state"]])
    if r["status"] != "ok": st.error(f"No prediction: {r['reason']}. Try another JPG, PNG or WEBP photo."); return
    st.image(f, width=360); st.write("Why: " + r["reason"] + ".")
    if r["state"] == "NOISE_OR_INVALID":   # no species is shown, because the photo supports none
        st.metric("Photo quality", LEVEL[r["quality_level"]]); st.warning("No species is suggested: this photo cannot support an identification. Try a clearer one.")
        if r["quality_notes"]: st.write("Quality notes: " + ", ".join(r["quality_notes"]))
        st.caption(f"Model: {r['version']}."); return
    top = r["top5"][0][0]
    a, b, c = st.columns([2, 1, 1]); a.metric("Closest known species", top); b.metric(f"Confidence among the {len(m.classes)}", f"{r['confidence']:.0%}"); c.metric("Photo quality", LEVEL[r["quality_level"]])
    if r["state"] == "POTENTIALLY_UNFAMILIAR": st.warning("Do not rely on this name: the photo is unlike the training photos. This is not evidence of a new species.")
    elif r["state"] == "AMBIGUOUS": st.warning("Do not rely on this name: the model is unsure.")
    else: st.info(f"The photo looks most like {top}. This does not prove that the animal is {top}.")
    if r["lookalike"]: v = r["lookalike"]; st.warning(f"Lookalike risk: this could also be {v['unfamiliar_relative']}, which the model does not know. In testing, {v['wrongly_named']:.0%} of its photos were given a known species name.")
    st.write(f"Unfamiliarity score: {r['unfamiliarity']:.2f}. Ambiguous above {r['thresholds']['ambiguous']:.2f}, potentially unfamiliar above {r['thresholds']['unfamiliar']:.2f}. A low score does not rule out an unfamiliar species.")
    if r["quality_notes"]: st.write("Quality notes: " + ", ".join(r["quality_notes"]))
    st.table(pd.DataFrame([(s, f"{p:.1%}") for s, p in r["top5"]], columns=["Known species", "Confidence"]))
    a = PR.assess(dict(id="upload", results=[{**r, "trust": TRUST}])); st.subheader("Expert review")
    st.write(f"{'Suggested' if a['eligible'] else 'Not prioritised'}, priority {a['priority']:.2f}. The highest possible value on this page is {CAP:.2f}, because the model is experimental and there is only one photo. Why: {'; '.join(a['why'])}."); st.caption("The ranking weights are design choices, not validated. It misses unfamiliar animals that the model names confidently, so every result still needs an expert.")
    if KG.OUT.exists():
        g = KG.load(); q = g.relatives(top)
        with st.expander(f"Facts about {top}, with sources"):
            st.write("These describe the closest known species, not the animal in the photo."); st.write("\n".join("- " + x for x in g.explain(top)))
            if q: st.write(f"Same {q['shared']} ({q['name']}) in this project: {', '.join(q['species'])}.")
    st.caption(f"Model: {r['version']}. Confidence only compares the {len(m.classes)} known species with each other. Training photos: iNaturalist and GBIF contributors, mostly CC BY-NC.")
