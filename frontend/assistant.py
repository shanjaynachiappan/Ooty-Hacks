"""AI Assistant: explains the data, the models and single results in plain words.
A language model on this computer (language_model.py) writes the replies from the project's own registries, reports and saved results, which are looked up for each question. Without it, those recorded answers are shown as they are.
It changes no prediction and saves nothing. The step-by-step explanations under "Explain a result" use no language model."""
import json, re
import altair as alt
import pandas as pd
import streamlit as st
import dash_core as D, language_model as LM, method as H, mission as M, ui as U
from dash_core import SM, XP
STATUS, PHOTO_CARD, SOUND_CARD = "Reports/DATASET_STATUS.md", XP.REGISTRY, SM.REGISTRY
GROUP = {"birds": "Birds", "animals": "Other animals"}
SCORE = {"entropy": "how evenly the model spreads its confidence over the species it knows (0 is decided, 1 is no idea)", "knn_energy": "how far the file is from the training files, together with how weakly the classifier responds"}
MARGIN = .10   # the rule in src/classifiers/heads.py: a smaller gap between the top two species is ambiguous
pct = lambda x, n=0: f"{x:.{n}%}"


# ---------- recorded facts
@st.cache_data
def sections(path, stamp):
    """The tables of a report, by heading, exactly as written there."""
    out, head, rows = {}, "", []
    for line in [*(D.ROOT / path).read_text(encoding="utf-8").splitlines(), "#"]:
        if line.startswith("|"): rows.append([re.sub(r"[*`]", "", c).strip() for c in line.strip().strip("|").split("|")]); continue
        if len(rows) > 2 and head not in out: out[head] = pd.DataFrame(rows[2:], columns=rows[0])
        rows = []
        if line.startswith("#"): head = line.strip("# ")
    return out
def report(head):
    f = D.ROOT / STATUS; return sections(STATUS, f.stat().st_mtime).get(head) if f.exists() else None
def models():
    """The four models in use: (name, group, what they read, species, training files, how they were checked)."""
    p, s = D.js(PHOTO_CARD)["models"], D.js(SOUND_CARD)["models"]; out = []
    for t in ("birds", "animals"): c = p[t]; q = c["sealed_test"]; out.append((D.NAMES[t], GROUP[t], "photos", c["species"], c["training_photos"], f"{pct(q['accuracy'], 1)} right on {q['photos']} sealed test photos"))
    for t in ("birds", "animals"): c = s[t]; q = c["cross_validation"]; out.append((D.SOUNDS[t], GROUP[t], "recordings", c["species"], c["training_recordings"], f"{pct(q['accuracy'])} right in cross-validation; no sealed test yet"))
    return out
def known():
    """Species name -> what each model recorded about it. The full lists come with the model files."""
    out = {}
    for t in ("birds", "animals"):
        for kind, name in (("image", D.NAMES[t]), ("audio", D.SOUNDS[t])):
            folder = f"Models/Experimental/{t}_{kind}_v1/"; f = folder + "class_mapping.json"
            if not (D.ROOT / f).exists(): continue
            q = folder + ("per_species_test.csv" if kind == "image" else "per_species_cross_validation.csv"); T = D.csv(q).set_index("species") if (D.ROOT / q).exists() else None
            card = D.js(PHOTO_CARD if kind == "image" else SOUND_CARD)["models"][t]
            for s in D.js(f).values():
                if s in card["weak"]: note = "weak: " + card["weak"][s]
                elif kind == "image" and T is not None and s in T.index: note = f"{int(T.correct[s])} of {int(T.test_files[s])} sealed test photos right"
                elif kind == "image": note = "no photos of it in the sealed test, so its accuracy is unknown"
                elif T is not None and s in T.index: note = f"{int(T.correct[s])} of {int(T.files[s])} recordings right in cross-validation"
                else: note = "no figure per species in this copy"
                out.setdefault(s, []).append((name, note))
    return out


# ---------- why one result came out as it did
def saved_sources(r):
    """(title, stored result) for each file of a saved observation."""
    e = r["evidence"]; e = json.loads(e) if isinstance(e, str) else e; return [(n, e[k]) for n, k in (("Photo", "image"), ("Recording", "audio")) if k in e]
def steps(e):
    """The decision rules in their real order, with this file's own numbers: (check, what was found, stopped here)."""
    ok, bad = e["status"] == "ok", e["outcome"] == "NOISE_OR_INVALID"; rows = [("1. Can it be read?", "Yes" if ok else "No. An unreadable file supports no species.", not ok)]
    if not ok: return rows
    notes = ", ".join(e["quality_notes"]).replace("_", " "); rows.append(("2. Is it usable?", f"No: {e['reason'].replace('_', ' ')}. No species is suggested from it." if bad else f"Yes. Quality: {D.LEVEL[e['quality_level']].lower()}" + (f" ({notes})" if notes else "") + ".", bad))
    if bad: return rows
    x, t = e["unfamiliarity"], e["thresholds"]; far = x > t["unfamiliar"]; rows.append(("3. Does any known species fit?", f"Unfamiliarity {x:.2f}, limit {t['unfamiliar']:.2f}. " + ("Above it, so no known species fits well." if far else "Below it."), far))
    if far: return rows
    mid = x > t["ambiguous"]; rows.append(("4. Is it as sure as usual?", f"Unfamiliarity {x:.2f}, limit {t['ambiguous']:.2f}. " + ("Above it, so the model is less sure than for most known files." if mid else "Below it."), mid))
    if mid: return rows
    gap = e["top5"][0][1] - e["top5"][1][1]; close = gap < MARGIN; rows.append(("5. Is one species clearly ahead?", f"The best is {100 * gap:.0f} points ahead of the second; {100 * MARGIN:.0f} are needed." + (" Too close to name one." if close else ""), close))
    if not close: rows.append(("Result", "Every check passed, so the closest species is suggested. This is not a confirmed identification.", False))
    return rows
def summary(e):
    """The result in one or two sentences."""
    s = e["outcome"]
    if s == "NOISE_OR_INVALID": return f"The file was set aside before any species was considered: {e['reason'].replace('_', ' ')}. That says something about the file, not about the animal."
    (a, p), (b, q) = e["top5"][:2]; n = len(e["probs"]); lead = f"The closest of the {n} species this model knows is {D.full(a)} with {pct(p)}, then {D.full(b)} with {pct(q)}. "
    return lead + {"KNOWN_SPECIES": "The model is as sure as it usually is for species it knows, so it suggests that name.", "AMBIGUOUS": "It is less sure than usual, or torn between two species, so it does not name one.", "POTENTIALLY_UNFAMILIAR": "That is weaker than for about 95% of the known files it was set up with, so the app says that no known species fits well and asks for an expert. It is not evidence of a new species."}[s]
def turn(e):
    """What would have led to another answer. Plain arithmetic on the recorded score and limits."""
    if e["outcome"] == "NOISE_OR_INVALID": return "A clearer file. The model's guess was not used, because a poor file can confuse it as much as an unknown animal does."
    x, t = e["unfamiliarity"], e["thresholds"]; a, u = t["ambiguous"], t["unfamiliar"]
    if x > u: return f"The score of {x:.2f} would have to fall to {u:.2f} for 'ambiguous', and to {a:.2f} before a species could be named. A closer, sharper file could do that if the species is known. If it is not known, better files should not help."
    if x > a: return f"The score of {x:.2f} would have to fall to {a:.2f} before a species could be named, or rise above {u:.2f} to be called potentially unfamiliar."
    if e["outcome"] == "AMBIGUOUS": return "One species would have to be at least 10 points ahead of the next. A clearer view often settles it."
    return f"The name would be withheld if the score rose above {a:.2f} (it is {x:.2f}), or if a second species came within 10 points. A confident mistake is not caught by this check."


def by_id(i):
    d = M.records(); q = d[d.observation_id.eq(i)]; return None if q.empty else q.iloc[0].to_dict()
def model_for(e):
    """The model that gave this result, for the area map; None if another version is installed."""
    for t in ("birds", "animals"):
        if e["version"] == XP.card(t, D.ROOT)["version"]: return D.experimental(t)[0]
    p, _ = D.pipeline(True); return p if p and p.heads["image"]["version"] == e["version"] else None


def explain():
    U.page("AI Assistant: explain a result", "Pick a saved observation. The assistant walks through the decision with that file's own numbers."); d = M.records()
    if d.empty: M.nothing(); return
    d = d.assign(_o=d.classification_outcome.map({"POTENTIALLY_UNFAMILIAR": 0, "AMBIGUOUS": 1, "KNOWN_SPECIES": 2, "NOISE_OR_INVALID": 3})).sort_values(["_o", "observation_id"]); ids = list(d.observation_id)
    if st.session_state.get("explain") not in ids: st.session_state["explain"] = ids[0]
    i = st.selectbox("Observation", ids, format_func=M.label(d), key="explain"); r = d[d.observation_id.eq(i)].iloc[0].to_dict(); files = saved_sources(r); a, b = st.columns([1, 2.1], gap="large")
    with a:
        with st.container(key="pane-explain"): M.picture(r); st.markdown(U.tags(r), unsafe_allow_html=True); st.caption(" · ".join(str(x) for x in (r["location"], r["timestamp"], i) if x and x == x)); U.jump("Open the record", "archive", "All observations", "explain open", record=i)
    with b:
        for n, e in files:
            if len(files) > 1: st.subheader(n)
            one(n, e, r)
        if len(files) > 1: st.info("Photo and recording were read by separate models. Fixed rules then joined them: " + str(r["reason"]).replace("_", " ") + ".")
def one(n, e, r):
    U.panel("Why this answer?", n); st.write(summary(e))
    if e["thresholds"] and e["outcome"] != "NOISE_OR_INVALID": U.gauge(e["unfamiliarity"], e["thresholds"]["ambiguous"], e["thresholds"]["unfamiliar"], f"{e['unfamiliarity']:.2f} on the model's own scale")
    U.rows([(a, b, "Decided here" if stop else "", U.COLOURS[e["outcome"]] if stop else None) for a, b, stop in steps(e)], "1.2fr 2.6fr .8fr")
    if e["top5"] and e["outcome"] != "NOISE_OR_INVALID":
        U.panel("What the model weighed", "confidence among known species"); D.bars(e["top5"][:3]); st.caption(f"{D.confidence_note(len(e['probs']))} The score measures {SCORE.get(e['score_name'], e['score_name'])}.")
        for c in e.get("cautions", ()): st.warning(c)
    U.panel("What would change it?"); st.write(turn(e))
    if n == "Photo" and e["outcome"] != "NOISE_OR_INVALID":
        U.panel("Which areas mattered?"); st.write("The assistant hides 36 small areas of the photo, one at a time, and measures how much the leading species loses.")
        if st.button("Show which areas mattered (up to a minute)", key="areas " + r["observation_id"], icon=":material/visibility:"):
            p = M.STORE.file(r["image_path"]); m = D.attempt("The model could not be opened", model_for, e)
            if not p or m is None: st.info("The area map needs the stored photo and the model version that read it. One of them is not on this computer.")
            else:
                with st.spinner("Hiding one area at a time..."): D.attempt("The map could not be made", D.area_map, m, p.read_bytes())
    st.caption(f"Read from the stored result of {e['version']}. Nothing was predicted again. Place, season and public records played no part in this file's answer.")


# ---------- the data behind the app
def data():
    U.page("AI Assistant: training data", "Everything the models learned from, what was kept out, and the data that is only shown beside a result."); m = models(); photos, sounds = (sum(x[4] for x in m if x[2] == k) for k in ("photos", "recordings")); f = report("What happened to all 21,546 files"); n = report("Newer datasets: used only by the experimental models"); e = report("Used by the models in the app, or in their tests")
    U.kpis([("Photos used for training", f"{photos:,}", None), ("Recordings used for training", f"{sounds:,}", None), ("Bird species, photos", m[0][3], None), ("Other animal species, photos", m[1][3], None), ("Models trained by the project, in use by default", len(m), None)])
    a, b = st.columns(2, gap="large")
    with a: st.subheader("What each model learned from"); U.bars([x[0] for x in m], [x[4] for x in m], "Training files"); st.caption("Files after removing copies and keeping each person's files on one side of the split.")
    with b:
        st.subheader("What happened to 21,546 newer files")
        if f is None: st.info("The dataset report is not in this copy.")
        else: U.bars(f.Decision, [int(v.replace(",", "")) for v in f.Files], "Files"); st.caption("Only the first group could be used for training, before the split by person. The rest was kept out on purpose.")
    st.subheader("The models"); U.rows([(x[0], f"{x[3]} species, {x[4]:,} {x[2]}. {x[5]}.", "Experimental", None) for x in m])
    q = "Models/Experimental/birds_audio_v1/per_species_cross_validation.csv"
    if (D.ROOT / q).exists():
        st.subheader("Does more data help? Bird sounds, species by species"); T = D.csv(q); T = T.assign(name=T.species.map(D.full), right=100 * T.recall)
        U.show(alt.Chart(T).mark_circle(size=130, opacity=.9, color=U.BAR, stroke="#231c17", strokeWidth=2).encode(x=alt.X("files:Q", title="Training recordings"), y=alt.Y("right:Q", title="Recognised in cross-validation (%)", scale=alt.Scale(domain=[0, 100])), tooltip=[alt.Tooltip("name:N", title="Species"), alt.Tooltip("files:Q", title="Recordings"), alt.Tooltip("right:Q", title="Recognised (%)", format=".0f")]), 300)
        st.caption(f"Each dot is one species. The number of recordings alone does not decide the result: {int((T[T.files >= 50].recall < .5).sum())} species with 50 or more recordings were still recognised less than half of the time. These are development figures, not a test.")
    st.subheader("Datasets")
    for title, t in (("Original datasets", e), ("Newer datasets", n)):
        if t is not None: st.write(f"**{title}**"); st.table(t.set_index(t.columns[0]))
    st.subheader("Data that never trained the photo and sound models"); U.rows([(a, b, c, None) for a, b, c in H.SOURCES if a not in ("BioCLIP", "Perch v2")], "1.1fr 2.2fr 1.4fr"); st.caption("Raw photos, recordings, trained classifiers and per-file lists are private and are not published. Source: " + STATUS)


# ---------- questions
def facts():
    """The topics: (title, words that point to it, answer, sources, (button, workspace, view) or None). Figures come from the registries, not from this file."""
    p, s = D.js(PHOTO_CARD)["models"], D.js(SOUND_CARD)["models"]; b, a, sb, sa = p["birds"], p["animals"], s["birds"], s["animals"]; tb, ta, u = b["sealed_test"], a["sealed_test"], a["sealed_unknown_test"]; f = report("What happened to all 21,546 files"); keep = "" if f is None else "\n\nOf 21,546 newer files that were checked:\n" + "\n".join(f"- {x.Decision}: {x.Files}" for x in f.itertuples())
    return [
        ("What data trained the models?", "data dataset datasets trained train training learn learned source sources photos recordings used collected collection images", f"Four models were trained in this project:\n" + "\n".join(f"- **{x[0]}**: {x[4]:,} {x[2]} of {x[3]} species" for x in models()) + "\n\nThe media come from iNaturalist, Xeno-canto, iNatSounds and GBIF datasets, each file under its own licence." + keep, [PHOTO_CARD, SOUND_CARD, STATUS], ("See the training data", "assistant", "Training data")),
        ("How do the photo models work?", "photo photos image images picture camera work works vision read reads", f"1. A quality check sets aside unusable photos.\n2. **BioCLIP**, a pretrained vision model, turns the whole photo and its centre into numbers. It was not changed.\n3. A small classifier, trained in this project, compares them with the known species: {b['species']} birds or {a['species']} other animals.\n4. Fixed limits decide whether the closest name may be shown.", ["docs/methodology.md", PHOTO_CARD], ("Try a photo", "discovery", "Image intelligence")),
        ("How do the sound models work?", "sound sounds audio recording recordings call calls song microphone hear listen work works read reads", f"A recording is cut into 5-second windows. **Perch v2**, a pretrained sound model that was not changed, turns each window into numbers, and a small classifier compares them with the known species: {sb['species']} birds or {sa['species']} other animals. For birds, a small extra check can call the file background noise.", ["docs/methodology.md", SOUND_CARD], ("Try a recording", "discovery", "Audio intelligence")),
        ("Who made BioCLIP and Perch?", "bioclip perch pretrained pretraining made make backbone backbones encoder encoders frozen fine tuned finetuned", "Both are public, pretrained models that other teams made. **BioCLIP** (Imageomics, MIT licence) reads photos and **Perch v2** (Apache 2.0) reads sound. This project did not change them: it trained only small classifiers on the numbers they produce. They learned from public wildlife collections that may include some of our test files, so results in the field may be worse than in the tests.", ["frontend/method.py", "docs/limitations.md"], ("Read the method", "archive", "Method")),
        ("Which licences does the data have?", "licence licences license licenses copyright commercial permission credit credits publish published share", "Each photo and recording keeps its own licence, and most do not allow commercial use. That is why raw media and trained classifiers are not published. Files with a no-derivatives licence were set aside when the newer data was checked; earlier training included some.\n\nData shown beside results:\n" + "\n".join(f"- **{n}**: {l.rstrip('.')}" for n, _, l in H.SOURCES[2:]), [STATUS, "frontend/method.py"], ("Read the method", "archive", "Method")),
        ("How accurate are the models?", "accurate accuracy reliable reliability good performance score results tested test reliable trust correct right evaluation f1", f"**Photos, sealed test, scored once**\n- Birds: {pct(tb['accuracy'], 1)} right on {tb['photos']} photos\n- Other animals: {pct(ta['accuracy'], 1)} right on {ta['photos']} photos; only {ta['species_tested']} of these {a['species']} other-animal species had test photos\n\n**Sounds, development figures only**\n- Birds: {pct(sb['cross_validation']['accuracy'])} of {sb['cross_validation']['files']:,} recordings in cross-validation\n- Other animals: {pct(sa['cross_validation']['accuracy'])} of {sa['cross_validation']['files']}\n\nThese figures use different files, so they cannot be compared with each other. Photo and sound together have not been measured.", [PHOTO_CARD, SOUND_CARD, "docs/results.md"], ("About the models", "archive", "Models")),
        ("How does the app say 'I do not know'?", "unknown unfamiliar unfamiliarity know open set openset ambiguous uncertain unsure threshold thresholds limit limits entropy outcome outcomes decide decides decision potentially", f"Every file gets an unfamiliarity score: for the new models, how evenly the confidence is spread over the known species. Two limits were set on training files, each scored by a model that had not seen it: 80% of known files fall below the first and 95% below the second.\n- Below both: the closest species is suggested\n- Between them, or the top two within 10 points: **ambiguous**\n- Above both: **potentially unfamiliar**\n\nOn {u['photos']} sealed photos of {u['species']} animal species the model had never seen, {pct(1 - u['wrongly_named'])} were left unnamed and {pct(u['wrongly_named'])} wrongly got a known name. Unfamiliar birds have no sealed test.", ["docs/open_set_explained.md", PHOTO_CARD], ("Explain a real result", "assistant", "Explain a result")),
        ("Can the app discover a new species?", "new species discover discovery discovered novel undiscovered", "No. **Potentially unfamiliar** means that no species the model knows fits well. It may be a species missing from its list, or an unusual view of a common one. Only an expert can say. No new species has been discovered or confirmed with this app.", ["docs/limitations.md"], ("Open the investigations", "investigation", "Cases")),
        ("What does the confidence mean?", "confidence confident percent percentage probability sure certainty mean", "It compares the species the model knows with each other. It is **not** the chance that the name is right: an animal the model has never seen can still get a high figure. The bird model once gave a toucan, which it does not know, a known bird's name with 99%.", ["docs/open_set_explained.md"], ("Explain a real result", "assistant", "Explain a result")),
        ("Where do the models fail?", "fail fails failure weak weakness limit limits limitation limitations wrong mistake mistakes error errors problem bias biased confused worst", f"- They know only their own species lists, and can give a wrong name with high confidence.\n- {pct(u['wrongly_named'])} of sealed photos of unfamiliar animals got a known name.\n- {len(a['untested'])} of {a['species']} other animals had no sealed test photos.\n- Weak photo species: " + "; ".join(f"{D.full(k)}, {v}" for k, v in a["weak"].items()) + f".\n- {len(sb['weak'])} of {sb['species']} birds are marked as weak by sound.\n- {SM.WILD_DOGS}\n\nNever use a result to decide whether an animal is safe.", ["docs/limitations.md", PHOTO_CARD, SOUND_CARD], ("About the models", "archive", "Models")),
        ("How was the data split to keep the test fair?", "split splits leak leakage fair sealed overlap duplicate duplicates copies validation separate held", "Files by one person, or of one species on the same day at the same place, stay on one side of the split. Copies and files used in older tests were kept out of training. The new photo models were scored **once** on a sealed test, which must not be repeated or used for tuning.\n\nOne limit remains: BioCLIP and Perch learned from public collections that may include some of these files.", ["docs/new_data.md", STATUS], ("See the training data", "assistant", "Training data")),
        ("How are photo and sound combined?", "combine combined fusion fuse multimodal together both conflict agree disagree joint", "Only if a person confirms that both are from the same animal, place and time. Birds: each answer is weighed by how decided and how clean it is, with fixed rules. If the two disagree, the app shows **Evidence Conflict Detected** and keeps both answers. Other animals are compared, not combined.\n\nThe rules are not trained, and their accuracy has not been measured: too few genuine pairs exist.", ["docs/methodology.md"], ("Open multimodal analysis", "discovery", "Multimodal analysis")),
        ("Do maps and public records change a prediction?", "map maps ecology ecological gbif ebird habitat elevation climate weather forest land season place location context environment records public satellite", "No. The classifiers never see them. Land cover, forest change, height, climate and public sightings are shown beside a result so that a person can judge it. One exception, for birds in the multimodal view: place and season that you type in can lower a joint result to ambiguous, and the page shows what changed.\n\nFew or no public records nearby never means that a species is absent.\n\n" + "\n".join(f"- **{n}**: {t} Licence: {l.rstrip('.')}." for n, t, l in H.SOURCES[2:9]), ["frontend/method.py", "docs/limitations.md"], ("Open the landscape", "ecology", "Landscape")),
        ("What is the Ghost Population data?", "ghost population occupancy detection detections detector firmware survey blind cal bias missed organisers organiser simulated synthetic real", "A survey dataset made by the hackathon organisers: 120 sites in three regions, ten species and four waves. The species and sites are codes, and it does not describe a real forest. It is separate from the photo and sound models.\n\nA statistical model learns from labelled sites how often detectors miss an animal that is there, or report one that is not, and corrects the raw counts. On labelled sites left out of the fitting, 77% of its called losses were real, against 39% for raw detections. Results for the sites without labels are provisional, because the organisers have not confirmed the site list.", ["Reports/Ghost_Population/GHOST_POPULATION_RESULTS.md"], ("Open Ghost Population", "ghost", None)),
        ("How is the field plan chosen?", "field plan visit visits budget site sites route operations plan prioritise priority", "Each site is valued by how much a visit would reduce the doubt about losses. An exact search then picks the best set within the budget, with at least two sites per region. With 30 units it picks 16 of 60 sites and covers 47% of the total value. It is a plan for coded sites: no visit has been made.", ["Reports/Ghost_Population/GHOST_POPULATION_RESULTS.md"], ("Open the field plan", "field", "Field plan")),
        ("Where do the observations in the app come from?", "observation observations demo saved camera cameras sensor sensors live feed private privacy stored store upload uploads internet", "From files added by hand. No camera or recorder is connected. Demo records are public Wikimedia Commons files with their published dates and places, read by the real models. Saved photos, recordings and results stay in the Observations folder on this computer.", ["docs/limitations.md", "demo_images/CREDITS.md"], ("Open all observations", "archive", "All observations")),
        ("Who checks the results?", "expert experts human review verify verified verification investigation case cases check person confirm confirmed", "People do. The model's answer and the human decision are stored separately, and case logs cannot be edited. Only a registered expert can mark a case as verified or rejected. No expert has reviewed a case for this project yet.", ["README.md"], ("Open the review queue", "investigation", "Review queue")),
        ("What are you, and how do you answer?", "you assistant chatbot chatgpt gpt claude llm language yourself who are bot explainable xai ai hi hello help", "I am the AI Assistant of Beyond the Canopy. For each question I look up the project's registries, reports and saved results. An open language model on this computer then words the reply; if it is not running, you see the recorded answer itself. Nothing is sent out. I can still word things wrongly, so check the named source. I did not identify any photo or sound: that is the work of the separate photo and sound models.", ["frontend/language_model.py", "frontend/assistant.py"], None),
    ]
ALIAS, VAGUE = {"snake": XP.SNAKES}, ("data", "model", "photo", "sound", "image", "result", "species", "detect")   # vague words count half, so the telling word decides
STOP = set("a an the of to in on is are was were do does did how what which why when where can could i it its me my this that these those and or for from with by be been has have had tell about explain please give show there any your app application use system project much many".split())
def words(q): return [w for w in re.findall(r"[a-z0-9]+", q.lower().replace("-", " ")) if w not in STOP]
def same(a, b): return a == b or min(len(a), len(b)) >= 4 and (a.rstrip("s") == b.rstrip("s"))


def species_in(q):
    """Species named in the question, by scientific name, full common name, or the last word of the common name (tiger, langur)."""
    low = " " + " ".join(re.findall(r"[a-z]+", q.lower())) + " "; plain = lambda s: " " + " ".join(re.findall(r"[a-z]+", s.lower())) + " "; every = sorted(set(D.COMMON) | set(known())); full = [s for s in every if plain(s) in low or D.common(s) and (plain(D.common(s)) in low or plain(D.common(s))[:-1] + "s " in low)]
    if full: return [s for s in full if not any(s != o and plain(D.common(s)) in plain(D.common(o)) for o in full if D.common(s))]
    asked = words(q); return [s for s in every if any(same(w, k) and s in v for w in asked for k, v in ALIAS.items())] or [s for s in every if D.common(s) and any(same(w, re.findall(r"[a-z]+", D.common(s).lower())[-1]) for w in asked)]
def about_species(found):
    k = known(); out = []
    if not k: return "The species lists come with the model files, which are not on this computer.", [PHOTO_CARD]
    d = M.records()
    for s in found[:4]:
        q = d[d.best_match.eq(s)] if len(d) else d
        out.append(f"**{D.full(s)}**\n" + ("\n".join(f"- {n}: knows it; {note}" for n, note in k[s]) if s in k else "- None of the four new models knows it. A photo or recording of it should come back as ambiguous or unfamiliar, but can still get a wrong name.") + ("\n- Saved here as the closest species: " + ", ".join(f"{x.observation_id} ({U.SHORT[x.classification_outcome].lower()})" for x in q.head(3).itertuples()) if len(q) else ""))
    if len(found) > 4: out.append(f"{len(found) - 4} more species match. Use the full name to see one of them.")
    if any(s in XP.SNAKES for s in found): out.append("Snake names are often confused. Never use a result to decide whether a snake is safe.")
    return "\n\n".join(out), [PHOTO_CARD, SOUND_CARD, "Models/Experimental/"]


def topics(q):
    """The recorded topics that fit a question, best first."""
    T = facts(); exact = [x for x in T if x[0].lower() == q.strip().lower()]; asked = set(words(q))
    if exact or not asked: return exact
    use = {w: sum(any(same(w, k) for k in x[1].split()) for x in T) for w in asked}; score = lambda x: sum((.5 if any(same(w, v) for v in VAGUE) else 1) / use[w] for w in asked if use[w] and any(same(w, k) for k in x[1].split()))
    return [x for v, _, x in sorted(((score(x), -n, x) for n, x in enumerate(T)), key=lambda z: z[:2], reverse=True) if v >= .25]
def reply(q):
    """(answer, sources, button or None). Order: a saved observation, a species, a topic, or an honest 'not recorded'."""
    i = re.search(r"obs-[0-9a-f]{10}", q.lower())
    if i:
        i = i[0].upper(); r = by_id(i)
        if r is None: return f"No observation {i} is saved on this computer.", [], ("Open all observations", "archive", "All observations")
        return "\n\n".join(f"**{i}, {n.lower()}: {U.SHORT[e['outcome']]}.** {summary(e)}\n\n**What would change it?** {turn(e)}" for n, e in saved_sources(r)), ["the stored result of " + i], ("See every step", "assistant", "Explain a result", dict(explain=i))
    found = species_in(q)
    if found: a, b = about_species(found); return a, b, ("Open the species list", "discovery", "Bird species" if any("bird" in n for n, _ in known().get(found[0], [])) else "Other animals")
    x = next(iter(topics(q)), None)
    if x: return ("" if x[0].lower() == q.strip().lower() else f"**{x[0]}**\n\n") + x[2], x[3], x[4]
    return "I have no recorded answer to that, so I will not guess. I can explain the training data, the models, their accuracy and limits, the maps, Ghost Population, any species in the lists, or a saved observation if you give its number (OBS-...).", [], None


ASK = ["What data trained the models?", "How accurate are the models?", "How does the app say 'I do not know'?", "Where do the models fail?", "Do maps and public records change a prediction?", "What is the Ghost Population data?"]
def records_for(q, last=""):
    """What the language model may use for one question: (text, sources, button). last: the question before, for follow-ups such as 'and for sounds?'."""
    text, src, go = reply(q); more = topics(q)
    if last and (not src or not re.search(r"obs-", q.lower()) and re.search(r"\b(that|this|it|its|them|those|they)\b|^and\b", q.lower())):   # a follow-up: the subject of the question before comes first
        a, s, g = reply(last)
        if s: text, src, go = (a + "\n\n" + text, [*s, *(x for x in src if x not in s)], g) if src and a != text else (a, s, g)
    base = "Models: " + " ".join(f"{x[0]}: {x[3]} species, {x[4]:,} training {x[2]}, {x[5]}." for x in models()) + " Photos are read by BioCLIP. Sound recordings are read by Perch v2, never by BioCLIP. Both are pretrained and frozen; only small classifiers were trained. Four outcomes: known species, ambiguous, potentially unfamiliar, noise or invalid."
    return "\n\n".join([base, *(["MOST RELEVANT RECORD:\n" + text] if src else ["Nothing in the records matches this question."]), *(f"ALSO:\n{x[0]}\n{x[2][:900]}" for x in more[:3] if x[2] not in text)]), src, go
def answer(q, talk, name):
    """Writes one reply on the page while it is made, and returns what to keep: (question, text, sources, button, written by, figures it got wrong, the record behind it).
    A reply with a figure that is not in the records is not shown: the recorded answer takes its place."""
    last = talk[-1][0] if talk else ""; text, src, go = records_for(q, last); box = st.empty()
    try:
        with box.container():
            note = st.empty(); note.caption("Reading the records..." if LM.loaded(name) else "The language model is starting. The first reply can take up to two minutes.")
            def flow():
                for k, piece in enumerate(LM.talk(name, q, text, [(x[0], x[1]) for x in talk[-2:]])):
                    if not k: note.empty()
                    yield piece
            said = st.write_stream(flow())
        if isinstance(said, str) and said.strip():
            odd = LM.unsupported(said, text); record = text.split("MOST RELEVANT RECORD:\n")[-1].split("\n\nALSO:\n")[0] if src else ""
            if not odd: return q, said, src, go, name, [], record
            if src: box.empty(); return q, record, src, go, None, odd, ""
            return q, said, src, go, name, odd, ""
    except (OSError, ValueError): pass
    box.empty(); return q, *reply(q), None, [], ""


def put(q): st.session_state["asked"] = q
def typed():
    q = (st.session_state.get("question") or "").strip()[:500]
    if q: put(q)
def ask():
    U.page("AI Assistant", "Ask about the data, the models or a result. Project facts come from this project's own records."); a, b = st.columns([2.1, 1], gap="large"); talk = st.session_state.setdefault("talk", []); name = LM.model()
    talk[:] = [(*x, *(None, [], "")[len(x) - 4:]) for x in talk]   # a tab left open during an update keeps its older, shorter entries
    if name and "warmed" not in st.session_state: st.session_state["warmed"] = True; LM.warm(name)
    with b, st.container(key="pane-topics"):
        U.panel("Good questions")
        for q in ASK: st.button(q, key="ask " + q, on_click=put, args=(q,), width="stretch")
        d = M.records(); odd = d[d.classification_outcome.eq("POTENTIALLY_UNFAMILIAR")] if len(d) else d
        if len(odd): q = f"Why was {odd.observation_id.iloc[0]} not named?"; st.button(q, key="ask odd", on_click=put, args=(q,), width="stretch")
        if talk: st.button("Clear the conversation", icon=":material/delete:", on_click=talk.clear, type="tertiary")
    with a, st.container(key="pane-talk"):
        U.panel("Conversation", f"{name}, on this computer; nothing is sent out" if name else "Recorded answers; no language model is running")
        if not talk and not st.session_state.get("asked"):
            with st.chat_message("assistant", avatar=":material/forest:"): st.write("Hello. Ask me what the models learned from, how they decide, how well they were tested, or why a saved observation got its result. Try a question on the right, or just type.")
        for n, (q, text, src, go, by, odd, record) in enumerate(talk):
            with st.chat_message("user", avatar=":material/person:"): st.text(q)
            with st.chat_message("assistant", avatar=":material/forest:"):
                st.markdown(text)
                if odd and by: st.warning("No project record supports these figures: " + ", ".join(odd) + ".")
                elif odd: st.info("The language model's reply had figures that are not in the project's records, so the recorded answer is shown instead.")
                st.caption((f"Written by {by}, which can make mistakes. " if by else "Recorded answer. ") + ("Records used: " + ", ".join(src) if src else "No project record was found for this question."))
                if record:
                    with st.expander("The project record behind this reply"): st.markdown(record)
                if go: U.jump(go[0], go[1], go[2], f"talk {n}", icon=":material/arrow_forward:", **(go[3] if len(go) > 3 else {}))
        q = st.session_state.pop("asked", None)
        if q:
            with st.chat_message("user", avatar=":material/person:"): st.text(q)
            with st.chat_message("assistant", avatar=":material/forest:"): new = answer(q, talk, name) if name else (q, *reply(q), None, [], "")
            talk.append(new); st.rerun()
        st.chat_input("Ask anything about the data, a model, a species or OBS-...", key="question", on_submit=typed, max_chars=500)
