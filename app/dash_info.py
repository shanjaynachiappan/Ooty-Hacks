"""Pages that show saved facts, reports and this session's results. No model runs here."""
import hashlib
import pandas as pd
import streamlit as st
from dash_core import *
from dash_core import XP
import ui as U
pct = lambda x: f"{x:.0%}" if x is not None else "not tested"
ANIMAL_REG, BIRD_REG = "Models/Registry/animal_models.json", "Models/Registry/bird_models.json"


PERCENT, EXPERT = {"Confidence": st.column_config.NumberColumn(format="percent")}, ("Expert name", "Expert species", "Expert notes")


def cards():
    try: return {t: XP.card(t, ROOT) for t in XP.TRACKS}
    except (OSError, ValueError, KeyError): have(ROOT / XP.REGISTRY); return None


def sealed():
    """The sealed test figures from the model registry."""
    c = cards()
    if c:
        b, a = c["birds"]["sealed_test"], c["animals"]["sealed_test"]; u = c["animals"]["sealed_unknown_test"]; st.subheader("New photo models on sealed test photos, scored once"); x, y, z = st.columns(3)
        x.metric("Birds: right species", f"{b['accuracy']:.1%}", help="Top species, whatever the outcome label"); x.caption(f"{b['photos']} photos, all {b['species_tested']} species. Macro F1 {b['macro_f1']:.3f}. Right species in the top three: {b['top3']:.1%}.")
        y.metric("Other animals: right species", f"{a['accuracy']:.1%}"); y.caption(f"{a['photos']} photos, {a['species_tested']} of {c['animals']['species']} species. Macro F1 {a['macro_f1']:.3f}. Right species in the top three: {a['top3']:.1%}.")
        z.metric("Unfamiliar animals wrongly named", f"{u['wrongly_named']:.0%}"); z.caption(f"{u['photos']} photos of {u['species']} species kept out of training. AUROC {u['auroc']:.2f} (0.5 is chance). Unfamiliar birds: no sealed test.")


def about():
    U.page("About the models", "What they were measured to do, and where they fail."); st.write("Suggests a species for a photo or a recording, and says so when it is unsure. It is an experimental prototype. It cannot confirm a species or a new species.")
    sealed()
    st.subheader("What the four outcomes mean")
    for s, (k, icon, text) in OUTCOME.items(): st.markdown(f":{k}-badge[{icon} {s}] {text}.")
    st.subheader("Can the models run here?")
    for n, (m, why) in (("New bird photo model", ready(XP_FILES("birds"))), ("New animal photo model", ready(XP_FILES("animals"))), ("Earlier bird photo and sound models", ready([BACKBONE, PERCH, "Models/Final/image_head.joblib", "Models/Final/audio_head.joblib"])), ("Earlier animal photo model", ready([BACKBONE, "Models/Friend_Dataset/Canopy_X_Animal/image_head.joblib"]))): st.write(f"- {n}: **{'files present' if m else 'not available'}**" + (f". Missing: {', '.join(why)}" if why else ""))
    for t, n in SOUNDS.items(): c = sound_card(t); st.write(f"- {n}: **files present**. {sound_facts(c)}." if c else f"- {n}: **{SM.status(t, ROOT)[0]}**, {SM.status(t, ROOT)[1]}")
    st.subheader("Main limits"); st.write("- It knows only its own species list and can give a wrong name with high confidence.\n- 14 of the 55 animal species had no sealed test photos.\n- Too few genuine photo and sound pairs exist to measure how accurate combined results are.\n- " + SAFETY)
def XP_FILES(t):
    try: return [XP.card(t, ROOT)["file"], BACKBONE]
    except (OSError, ValueError, KeyError): return [XP.REGISTRY]
def ready(files): miss = [f for f in files if not (ROOT / f).exists()]; return not miss, miss


def explorer(track):
    birds = track == "birds"; U.page("Bird species" if birds else "Other animal species", "Every species the models know, with its own test result."); c = cards()
    if not c or not have(ROOT / (ANIMAL_REG if not birds else "src/expansion/species_names.json")): return
    c = c[track]; O = f"Models/Experimental/{track}_image_v1/"; new = list(js(O + "class_mapping.json").values()) if (ROOT / O / "class_mapping.json").exists() else None; test = csv(O + "per_species_test.csv").set_index("species") if (ROOT / O / "per_species_test.csv").exists() else None
    if birds: d = js("src/expansion/species_names.json"); old = d["species"]; f, look = "Reports/Final_Evaluation/per_class_metrics.csv", {}
    else: d = js(ANIMAL_REG); old = next(m for m in d["models"] if m["modality"] == "image")["classes"]; f, look = "Reports/Friend_Dataset/Canopy_X_Animal/image_per_class_test.csv", d["lookalikes"]
    q = csv(f) if (ROOT / f).exists() else None; get = lambda m: None if q is None else (q[q.modality.eq(m) & q.split.eq("test")] if birds else q).set_index("species")
    P, S = get("image"), get("audio") if birds else None; col = "files" if birds else "test_files"; sure = set(new or []) | set(c["weak"]) | set(c["untested"])
    def sealed(s):
        if s in c["untested"]: return "Untested: no sealed test photos"
        if s in c["weak"]: return "Weak: " + c["weak"][s]
        if test is not None and s in test.index: n, k = int(test.test_files[s]), int(test.correct[s]); return f"{k} of {n} test photos right" + (" (too few to judge)" if n < 5 else "")
        return "Tested; figure per species not in this copy" if s in sure else "Not known here"
    q = f"Models/Experimental/{track}_audio_v1/per_species_cross_validation.csv"; cv = csv(q).set_index("species") if (ROOT / q).exists() and sound_card(track) else None; heard = lambda s: "Not connected" if cv is None else f"{int(cv.correct[s])} of {int(cv.files[s])} right in cross-validation" if s in cv.index else "Not known"
    past = lambda T, s: "" if T is None or s not in T.index else f"{T.recall[s]:.0%} of {int(T[col][s])}"
    if new is None: st.info(f"The new model knows {c['species']} species. Its full list comes with the model files, which are not on this computer. Only species named in saved reports are listed.")
    rows = [{"Species": s, "Common name": common(s), "New photo model": "Yes" if s in sure else "Not known here" if new is None else "No", "Sealed test of the new model": sealed(s) if new is None or s in new else "", "Earlier photo model": "Yes" if s in old else "No", "Earlier photo test, right": past(P, s), **({"Sound model": "Yes" if s in old else "No", "Sound test, right": past(S, s)} if birds else {}), "New sound model": heard(s)} for s in sorted(sure | set(old))]
    T = pd.DataFrame(rows); find = st.text_input("Find a species", help="Scientific or common name").strip().lower(); st.dataframe(T[T.apply(lambda r: find in " ".join(map(str, r)).lower(), axis=1)] if find else T, hide_index=True)
    st.caption(("The earlier tests reused old test files, so they are not independent." if birds else "The new sound model knows 8 of these animals.") + " Figures from different models and tests cannot be compared.")
    s = st.selectbox("Details for one species", list(T.Species), format_func=full); r = T[T.Species.eq(s)].iloc[0]; st.table(pd.DataFrame({"Fact": r.index[1:], "Value": [str(v) or "no data" for v in r.values[1:]]}))
    if s in c["weak"] or s in c["untested"]: st.warning(f"Results for {s} need extra care. {sealed(s)}.")
    if s in look: st.warning(f"The earlier model confuses it with {look[s]['unfamiliar_relative']}, which that model does not know.")
    if s in XP.SNAKES: st.warning("Snake names are often confused. Never use a result to decide whether a snake is safe.")


def label_page(s):
    k, icon, text = OUTCOME[s]; far = s == "POTENTIALLY_UNFAMILIAR"; st.markdown(f":{k}-badge[{icon} {s}] {text}.")
    st.write("The unfamiliarity score is above the model's upper limit: the known species fit less well, or the model was less sure between them, than for almost all known files. It may be a species the model does not know, or an unusual view of one it does. **It is not evidence of a new species.** An expert must check it." if far else "The file is only partly like the known species, the top two species are close, or a photo and recording do not agree. No species should be taken from it. A clearer file may help.")
    st.subheader("How often this happened in tests with unfamiliar species"); rows = []; c = cards(); u = c and c["animals"]["sealed_unknown_test"]; add = lambda n, f, a, b, w, x: rows.append({"Model": n, "Test": f, "Potentially unfamiliar": pct(a), "Ambiguous": pct(b), "Wrongly named": pct(w), "AUROC": x and f"{x:.2f}"})
    if u: add("New animal photo", f"Sealed: {u['photos']} photos, {u['species']} species", u["potentially_unfamiliar"], u["ambiguous"], u["wrongly_named"], u["auroc"]); add("New bird photo", "No sealed test with unfamiliar birds", None, None, None, "")
    if (ROOT / ANIMAL_REG).exists(): e = js(ANIMAL_REG)["models"][0]["metrics"]["reserved_unfamiliar"]; add("Earlier animal photo", f"{e['files']} photos", e["flagged_unfamiliar"], e["ambiguous"], e["wrongly_named"], e["auroc"])
    f = "Reports/Final_Evaluation/open_set_metrics.csv"
    if (ROOT / f).exists():
        for m, n in (("audio", "Bird sound"), ("image", "First bird photo (replaced by v2, which has no fresh test)")): x = csv(f); x = x[x.modality.eq(m) & x.unknown_set.str.startswith("FRESH") & x.subset.eq("all")].iloc[0]; add(n, f"{x.n_unknown} files, 2 species", x.flagged_unfamiliar, x.ambiguous, x.wrongly_called_known, x.auroc)
    st.table(pd.DataFrame(rows)); st.caption("The rows use different files, so they cannot be compared with each other. The rest were noise or invalid. AUROC: 0.5 is chance, 1 is perfect.")
    if c: st.write(f"Known species can also get no name. In the sealed tests, the new models left {1 - c['birds']['sealed_test']['named_share']:.0%} of bird photos and {1 - c['animals']['sealed_test']['named_share']:.0%} of animal photos of known species without a name.")
    st.subheader("From this session"); h = history([s])
    if h.empty: st.info("No result with this outcome in this session."); return
    st.dataframe(h, hide_index=True, column_config=PERCENT); st.write("**For an expert.** The download lists these cases with empty columns for the expert's name, species and notes. Send the files with it: they are not included. The app never names a new species.")
    st.download_button("Download for expert review (CSV)", h.assign(**{q: "" for q in EXPERT}).to_csv(index=False).encode("utf-8-sig"), f"expert_review_{s.lower()}.csv", "text/csv")


def history_page():
    U.page("Session history", "Every result from this browser session."); st.write("This list disappears when you reload or close the page. Observations that you saved stay under All observations. Photos and recordings are not part of the download."); h = history()
    if h.empty: st.info("No results yet. Identify a photo or a recording first."); return
    pick = st.multiselect("Show outcomes", list(OUTCOME), default=list(OUTCOME)); h = h[h.Outcome.isin(pick)]; st.dataframe(h, hide_index=True, column_config=PERCENT)
    st.download_button("Download as CSV", h.to_csv(index=False).encode("utf-8-sig"), "session_results.csv", "text/csv", disabled=h.empty)
    if st.button("Clear the list"): st.session_state.pop("history"); st.rerun()


@st.cache_data(show_spinner="Checking the files...")
def digest(p, _stamp):
    with open(p, "rb") as f: return hashlib.file_digest(f, "sha256").hexdigest()
def models_table():
    rows = []; c = cards() or {}
    for t, m in c.items(): rows.append((NAMES[t], m["version"], m["species"], "Selectable, experimental", m["file"], m["sha256"]))
    for t, n in SOUNDS.items():
        m = SM.card(t, ROOT)
        if m: rows.append((n, m["version"], m["species"], "Selectable, experimental", m["file"], m["sha256"]))
    for f in (BIRD_REG, ANIMAL_REG):
        for m in js(f)["models"] if have(ROOT / f) else []: rows.append((m["name"], m["version"], len(m.get("classes", [])) or 20, ("Selectable" if m["modality"] == "image" else "Used for bird sound") if m["active"] else "Not used for answers", m["file"], m["sha256"]))
    if have(M / "Backbones/backbones.json"): rows += [(k, "pretrained, frozen", None, "Reads the sound" if k == "perch" else "Reads the photo", "Models/Backbones/" + v["file"], v["sha256"]) for k, v in js("Models/Backbones/backbones.json").items() if isinstance(v, dict) and "file" in v]
    check = st.button("Check the files against their recorded checksums")
    def status(f, want):
        p = ROOT / f
        if not p.exists(): return "Missing"
        return "Present, not checked" if not check else "Matches" if digest(str(p), p.stat().st_mtime) == want else "DOES NOT MATCH"
    st.dataframe(pd.DataFrame([(*r[:4], status(r[4], r[5]), r[4]) for r in rows], columns=["Model", "Version", "Species", "Use", "File status", "File"]), hide_index=True)


def data_page():
    U.page("Files and reports", "Model files, checksums, data reports and experiments."); t = st.tabs(["Models", "Model results", "First models", "Unfamiliar species", "Groups", "Bird versus noise", "Photo and sound pairs", "Data", "Experiments", "Novelty audit"])
    with t[0]:
        models_table()
        if (R / "EXPERIMENTAL_IMAGE_MODELS.md").exists():
            with st.expander(EXPANDER): md(R / "EXPERIMENTAL_IMAGE_MODELS.md")
    with t[1]: md(R / "UPDATED_MODEL_COMPARISON.md"); st.divider(); st.subheader("Model comparison"); table("Reports/MODEL_COMPARISON.csv")
    with t[2]:
        i, a = "Reports/Fold0_Image_Baseline/image_seed_comparison.csv", "Reports/Fold0_Audio_Baseline/audio_baseline_metrics.csv"
        if have(ROOT / i) and have(ROOT / a):
            b = csv(a); b = b[b.split.eq("test")].set_index("metric").value; x, y = st.columns(2); x.metric("First photo model, old test files, mean of 3 seeds", f"{csv(i).test_accuracy.mean():.1%}"); y.metric("First sound model, old test files", f"{b['accuracy']:.1%}")
            st.write("These two figures are for the first, simpler models, kept for comparison. Each test set has fewer than 120 files, so treat these as rough estimates.")
        md(R / "Fold0_Image_Baseline/image_baseline_summary.md"); picture(R / "Fold0_Image_Baseline/plot_confusion_matrix_normalized.png"); picture(R / "Fold0_Image_Baseline/plot_training_curves.png"); st.divider(); md(R / "Fold0_Audio_Baseline/audio_baseline_summary.md"); picture(R / "Fold0_Audio_Baseline/plot_confusion_matrix.png")
    with t[3]: st.info("The unfamiliar-species photo figures below are for the first photo classifier. Its replacement, v2, has not been tested on fresh unknown species."); md(R / "FINAL_ML_STATUS.md"); st.divider(); st.subheader("Earlier pilot"); md(R / "Open_Set_Pilot/open_set_summary.md")
    with t[4]:
        md(R / "Clustering/clustering_summary.md"); p = R / "Clustering/cluster_summary.csv"
        if p.exists(): st.dataframe(pd.read_csv(p))
        else: st.info("The table with details of each group is not included in this copy of the project.")
    with t[5]: md(R / "Bird_Noise_Pilot/bird_noise_summary.md")
    with t[6]: md(R / "Multimodal_Readiness/multimodal_readiness.md")
    with t[7]: md(R / "DATASET_STATUS.md"); st.subheader("Bird files available per species"); table("Reports/CANOPY_X_Audit/species_media_availability.csv")
    with t[8]: table("Reports/EXPERIMENT_REGISTRY.csv")
    with t[9]: md(R / "NOVELTY_METHODS_AUDIT.md")
