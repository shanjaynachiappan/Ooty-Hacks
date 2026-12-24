"""The evidence board: one case as a picture of cards and lines. Every card is a saved file, place, map square or log entry; every line says what it means.
A line never means that a species was identified. board.js draws it; nothing here runs a model or changes an observation."""
import base64, io
from datetime import date
from pathlib import Path
import streamlit as st
import cases as K, dash_core as D, mission as M, observations as O, terrain as T, ui as U
HERE = Path(__file__).parent; blank, say = M.blank, M.say
GREEN, BLUE, AMBER, RED, GREY = "#6b4a2b", "#2f5f86", "#8a5a10", "#b3392c", "#6f6250"   # inks on paper: photos, recordings, unverified, conflict, context
LINE = {"image": (GREEN, "", "Photo of the observation"), "audio": (BLUE, "", "Recording of the observation"), "place": ("#80653f", "7 5", "Place of the observation"), "context": (GREY, "2 6", "Ecological context of the place"), "unverified": (AMBER, "9 5", "Associated, not verified"), "conflict": (RED, "4 4", "Prediction conflict"), "note": (GREY, "", "Note or review")}
BIGGEST = 3_000_000   # a longer recording is played in the exhibit instead, so the board stays quick
uri = lambda b, kind="jpeg": "data:image/" + kind + ";base64," + base64.b64encode(b).decode()
show = lambda s: D.common(s) or s


@st.cache_data(show_spinner=False)
def _map(stamp, lat, lon):
    """A cut-out of the real relief around one place, with a pin."""
    from PIL import Image, ImageDraw
    import numpy as np
    im = Image.open(io.BytesIO(base64.b64decode(T.relief().split(",", 1)[1]))).convert("RGBA"); W, H = im.size; m = lambda a: np.log(np.tan(np.pi / 4 + np.radians(a) / 2)); top, low = m(T.SOUTH + T.ROWS * T.STEP), m(T.SOUTH); x, y = (lon - T.WEST) / (T.COLS * T.STEP) * W, (top - m(lat)) / (top - low) * H
    s = Image.new("RGBA", im.size, (207, 221, 226, 255)); s.alpha_composite(im); r = W / (T.COLS * T.STEP) * .75; q = s.crop((int(x - r), int(y - r * .56), int(x + r), int(y + r * .56))).resize((400, 224)).convert("RGB"); d = ImageDraw.Draw(q); d.ellipse((191, 103, 209, 121), fill=(47, 127, 193), outline=(255, 255, 255), width=3); b = io.BytesIO(); q.save(b, "JPEG", quality=84); return b.getvalue()
def map_of(lat, lon):
    if T.grid() is None or not (8 <= lat <= 16 and 73 <= lon <= 79): return None
    try: return _map(T.FILE.stat().st_mtime, lat, lon)
    except (OSError, ValueError, IndexError, AttributeError): return None


@st.cache_data(show_spinner=False)
def _sound(path, stamp):
    import soundfile as sf
    p = Path(path); b = p.read_bytes()
    try: long = f"{sf.info(io.BytesIO(b)).duration:.1f} seconds"
    except Exception: long = "Could not be read"
    return long, "data:audio/" + {"mp3": "mpeg", "wav": "wav", "ogg": "ogg", "flac": "flac", "m4a": "mp4"}.get(p.suffix[1:].lower(), "wav") + ";base64," + base64.b64encode(b).decode() if len(b) <= BIGGEST else None


def lead(e):
    """The observation in the middle: the most unfamiliar one, otherwise the first exhibit."""
    order = {"POTENTIALLY_UNFAMILIAR": 0, "AMBIGUOUS": 1, "KNOWN_SPECIES": 2, "NOISE_OR_INVALID": 3}; return min(e.to_dict("records"), key=lambda r: (order[r["classification_outcome"]], r["exhibit"]))


def clashes(e):
    """Pairs of files whose closest known species differ, by the same rule as cases.agreement. One line for each pair of species."""
    ids = dict(zip(e.letter, e.observation_id)); a = K.answers(e); out, seen = [], set()
    for i, (l, k, s, g) in enumerate(a):
        for m, j, t, h in a[i + 1:]:
            if s == t or (k != j and (g != h or {x[2] for x in a if x[1] == k} & {x[2] for x in a if x[1] == j})): continue
            q = (frozenset((s, t)), frozenset((k, j)))
            if q not in seen: seen.add(q); out.append((k + ids[l], j + ids[m], f"{show(s)} or {show(t)}: unresolved"))
    for r in e.to_dict("records"):
        if (r["evidence"].get("joint") or {}).get("conflict") and not any({x, y} == {"image" + r["observation_id"], "audio" + r["observation_id"]} for x, y, _ in out): out.append(("image" + r["observation_id"], "audio" + r["observation_id"], "Photo and sound disagree: unresolved"))
    return out


def build(c, e, log):
    """Everything board.js needs, as plain values."""
    N, L, x = [], [], M.surroundings(); names = dict(zip(e.observation_id, e.letter)); top = lead(e); first = top["observation_id"]; known = set(); clash = clashes(e); state, said = K.agreement(e)
    def node(i, kind, label, title, sub, colour, **k): N.append(dict(id=i, kind=kind, label=label, title=title, sub=sub, colour=colour, open=False, find="", facts=[], **{}) | k); known.add(i)
    def line(a, b, kind, text=None): L.append(dict(a=a, b=b, type=kind, colour=LINE[kind][0], dash=LINE[kind][1], text=text or LINE[kind][2]))
    v = next((q for k in ("image", "audio") if (q := top["evidence"].get(k)) and q["top5"] and q["outcome"] != "NOISE_OR_INVALID"), None); done = c["status"] == "VERIFIED"; far = O.SOURCES
    core = [("Identification", c["finding"] if done and c["finding"] else "Unresolved"), ("Evidence status", K.STATUS[c["status"]]), ("Observation ID", first), *([("Model confidence", f"{v['top5'][0][1]:.0%} among {len(v['probs'])} species")] if v else [])]
    ans = [(f"{r['letter']}, {'photo' if k == 'image' else 'recording'}", f"{show(q['top5'][0][0])}, {q['top5'][0][1]:.0%}" if q["top5"] and q["outcome"] != "NOISE_OR_INVALID" else "No species suggested") for r in e.to_dict("records") for k in ("image", "audio") if (q := r["evidence"].get(k))]
    node("case", "case", "Species under investigation", {"POTENTIALLY_UNFAMILIAR": "Potentially unfamiliar observation", "AMBIGUOUS": "Ambiguous observation", "KNOWN_SPECIES": "Observation matching a known species", "NOISE_OR_INVALID": "Observation without a usable file"}[top["classification_outcome"]], "", GREEN, lines=core, facts=[*core, ("Case", c["case_id"]), ("Opened", c["created_at"][:10]), ("Observations", str(len(e))), ("Date", say(top["timestamp"])), ("Location", say(top["location"])), ("Habitat", say(top["habitat"]))], more=[("What each model said", ans)], warn=["Evidence Conflict Detected. This stays unresolved until someone settles it."] if state == "CONFLICT" else [], said=said, about="The closest known species is not an identification, and a high score is not proof. This app never declares a new species.")
    for r in e.to_dict("records"):
        i, own = r["observation_id"], r["observation_id"] == first; ends = []
        for k, label, tone in (("image", "Photograph", GREEN), ("audio", "Recording", BLUE)):
            if blank(r[k + "_path"]): continue
            q, p = r["evidence"].get(k), M.STORE.file(r[k + "_path"]); f = k + i; sp = q and q["top5"] and q["outcome"] != "NOISE_OR_INVALID"; out = q["outcome"] if q else r["classification_outcome"]; long, snd = _sound(str(p), p.stat().st_mtime) if k == "audio" and p else (None, None); pic = p and (U.thumb(p, 360) if k == "image" else U.sound_thumb(p)); kind = "jpeg" if k == "image" else "png"
            big = U.thumb(p, 640, None) if k == "image" and p else None
            node(f, k, f"{label} {r['letter']}", show(q["top5"][0][0]) if sp else "No species suggested", (f"{q['top5'][0][1]:.0%} confidence. " if sp else "") + f"{U.SHORT[out]}. {say(r['timestamp'], 'No date')}", tone, pic=uri(pic, kind) if pic else None, big=uri(big) if big else None, sound=snd, obs=i, day=None if blank(r["timestamp"]) else (date.fromisoformat(r["timestamp"][:10]) - date(1970, 1, 1)).days, open=out in O.FLAGGED or any(f in z[:2] for z in clash), find=f"{i} {r['file_name']} {q['top5'][0][0] if sp else ''} {r['location'] or ''}",
                 facts=[("Evidence ID", i), ("Exhibit", r["letter"]), ("Status", U.SHORT[out]), ("Observed", say(r["timestamp"])), ("Uploaded", r["created_at"][:16]), ("Location", say(r["location"])), *([("Length", long)] if long else []), ("Quality", D.LEVEL.get(q["quality_level"], "Unreadable") if q else say(r["quality"])), ("Review", U.STATUS[r["review_status"]]), ("Source", r["provenance"] or far[r["source"]])],
                 models=[dict(name="Model answer", top=[(D.full(s), float(z)) for s, z in q["top5"][:3]], note=f"{D.confidence_note(len(q['probs']))} Model: {q['version']}.")] if sp else [], warn=[z[2] + "." for z in clash if f in z[:2]] + ([] if p else ["The file is missing from this computer."]) + (list(q["cautions"]) if q else []), about=(f"Why it is in this case: {say(r['why_linked'], 'no reason given')}." + ("" if own else " It is linked by a person. Nothing shows that it is the same animal.")) + (" The recording is long: open the exhibit to play it." if k == "audio" and p and not snd else ""))
            line("case", f, k if own else "unverified"); ends.append(f)
        if not ends: continue
        if blank(r["latitude"]):
            if "noplace" not in known: node("noplace", "location", "Location", "No location recorded", "", AMBER, open=True, about="Without coordinates there is no map, no ecological context and no nearby public record. Nothing is guessed.")
            z = next(n for n in N if n["id"] == "noplace"); z["facts"].append((f"Exhibit {r['letter']}", say(r["location"], "No place name"))); z["sub"] = "Exhibits " + ", ".join(a[0].split()[1] for a in z["facts"]); line(ends[0], "noplace", "place", "Coordinates are missing"); continue
        g = f"p{r['latitude']:.3f},{r['longitude']:.3f}"
        if g not in known:
            b = map_of(r["latitude"], r["longitude"]); node(g, "location", "Location", say(r["location"], "Unnamed place"), f"{r['latitude']:.3f}, {r['longitude']:.3f}", "#80653f", pic=uri(b) if b else None, lat=float(r["latitude"]), lon=float(r["longitude"]), find=i, facts=[("Coordinates", f"{r['latitude']:.4f}, {r['longitude']:.4f}"), ("Habitat", say(r["habitat"])), ("Elevation", "Not recorded" if blank(r["elevation"]) else f"{r['elevation']:.0f} m"), ("Offline map", "Relief from Copernicus GLO-90" if b else "None for this area")]); s = x and x.square(r["latitude"], r["longitude"])
            if s:
                h = "e" + g; num = lambda k, f: "No data" if s[k] is None else f.format(s[k])
                node(h, "ecology", "Ecological context", f"{num('tree_share', '{:.0%}')} tree cover", f"{num('elevation_mean_m', '{:,.0f}')} m, {num('climate_rain_mm', '{:,.0f}')} mm rain a year", GREY, facts=[(str(a), str(b)) for a, b in M.around(r)], about=M.CAUTION); line(g, h, "context")
        line(ends[0], g, "place")
        for f in ends[1:]: line(f, g, "place")
    for a, b, t in clash: line(a, b, "conflict", t)
    notes = log[log.kind.isin(["NOTE", "EXPERT"])]
    for r in notes.head(12).to_dict("records"):
        o = r["observation_id"] if r["observation_id"] in names else None; to = next((k + o for k in ("image", "audio") if o and k + o in known), "case"); t = r["note"] or K.KIND[r["kind"]]; node(f"L{r['id']}", "note", "Expert review" if r["kind"] == "EXPERT" else "Investigator note", t if len(t) < 90 else t[:87] + "...", f"{r['time'][:16]}{', ' + r['who'] if r['who'] else ''}", "#7a3e78" if r["kind"] == "EXPERT" else GREY, find=t, facts=[("Written", r["time"][:16]), ("By", r["who"] or "Not given"), *([("New status", K.STATUS[r["new_status"]])] if r["new_status"] else [])], about=t); line(to, f"L{r['id']}", "note")
    tone = {"Photograph": GREEN, "Recording": BLUE, "Notes": GREY, "Case work": "#a58a62", "Expert review": "#7a3e78"}; ev = []
    for q in K.timeline(e, log):
        o = q["observation"]; f = next((k + o for k in ("image", "audio") if o and k + o in known), "case"); ev.append(dict(title=q["title"], when="No date" if q["when"] is None else q["when"][:10] if q["precision"] == "day" else q["when"][:16], text=(q["note"] or q["detail"] or "")[:110], node=q["id"] if q["id"] in known else f, colour=tone[q["lane"]]))
    for r in e.to_dict("records"): ev.append(dict(title=f"Exhibit {r['letter']} saved in the app", when=r["created_at"][:16], text="", node=next((k + r["observation_id"] for k in ("image", "audio") if k + r["observation_id"] in known), "case"), colour="#a58a62"))
    ev.sort(key=lambda q: "9999" if q["when"] == "No date" else q["when"]); used = {l["type"] for l in L}
    return dict(credit=T.CREDIT, case=c["case_id"], id=c["case_id"], title=c["title"], status=K.STATUS[c["status"]], nodes=N, edges=L, events=ev, legend=[(t, col, d) for k, (col, d, t) in LINE.items() if k in used], cases=[(q.case_id, q.title) for q in M.CASES.all().itertuples()], layout=M.CASES.board(c["case_id"]))


MOUNT = st.components.v2.component("canopy_board", html='<div class="bd"></div>', css=(HERE / "board.css").read_text(encoding="utf-8"), js=(HERE / "board.js").read_text(encoding="utf-8"))
def draw(c, e, log, act):
    """Shows the board. act is called with what the investigator asked for: {what, case, ...}."""
    key = "board " + c["case_id"]
    def asked():
        q = st.session_state[key].act
        if q and q.get("case") == c["case_id"]: act(q)
    return MOUNT(data=build(c, e, log), key=key, height="content", on_act_change=asked)
