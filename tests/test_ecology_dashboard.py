"""Opens the real dashboard pages with the public ecological data, and without it: python tests/test_ecology_dashboard.py. Needs saved or demo observations. It saves nothing."""
import sys; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "frontend"))
from streamlit.testing.v1 import AppTest
out = []
def t(n, ok): out.append(bool(ok)); print("PASS" if ok else "FAIL", n)
def text(at): return " ".join(str(x.value) for k in ("title", "subheader", "markdown", "warning", "error", "info", "caption") for x in getattr(at, k)) + " ".join(x.value.to_string() for k in ("table", "dataframe") for x in getattr(at, k))
import dash_nav as N
def page(name): return N.fresh(R / "frontend/streamlit_app.py", name, clear=False)
S = "Surroundings, from public maps and records"
db = R / "Observations/observations.sqlite"; before = db.read_bytes() if db.exists() else b""
if not before: print("SKIPPED: no saved observations on this computer"); sys.exit(0)
at = page("Recorded observations"); x = text(at); f = [d.value for d in at.dataframe if "Public records within 25 km" in d.value.columns]
t("ecology page opens without an error", not at.exception); t("ecology page shows the surroundings table", S in x and len(f) == 1 and len(f[0]) > 0); t("map values are filled for the demo places", len(f) == 1 and f[0]["Average height (m)"].notna().mean() > .8); t("the page says what the numbers are not", "not measurements at the spot" in x and "does not mean that the species is absent" in x)
if f: print(f[0].to_string())
at = page("Review queue"); at.selectbox(key="queue").set_value("All observations").run(); ids = at.selectbox(key="open").options; seen = none = 0; bad = []; import sqlite3; c = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True); have = c.execute("select count(*) from observations where latitude is not null").fetchone()[0]; c.close()
for i in range(len(ids)):
    at.selectbox(key="open").select_index(i).run(); x = text(at)
    if at.exception: bad.append(ids[i])
    seen += S in x; none += S not in x
t(f"every record opens ({len(ids)})", not bad); t(f"records with coordinates show their surroundings ({seen}), the others do not ({none})", seen == have > 0 and none == len(ids) - have)
import mission as M
real = M.PUBLIC; M.PUBLIC = R / "no such folder"
at = page("Recorded observations"); same = sys.modules.get("mission") is M; x = text(at); t("without the data the page still opens and says so", not at.exception and (not same or "not installed on this computer" in x)); M.PUBLIC = real
t("the saved observations are unchanged", db.read_bytes() == before)
print(f"{sum(out)} of {len(out)} passed"); sys.exit(not all(out))
