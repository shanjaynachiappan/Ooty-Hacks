"""Opens a view of the dashboard inside a simulated session, for the page tests. The menu has eight sections; most have several views."""
import sys
from pathlib import Path
# name used in the tests: (address of the section, view)
ROUTES = {
    "Command Centre": ("", None), "All observations": ("archive", "All observations"), "Photo": ("discovery", "Image intelligence"), "Recording": ("discovery", "Audio intelligence"), "Photo and sound": ("discovery", "Multimodal analysis"), "Unknown discovery": ("investigation", "Unexplained patterns"),
    "Recorded observations": ("ecology", "Recorded observations"), "Review queue": ("investigation", "Review queue"), "Analytics": ("archive", "Analytics"), "Ghost Population": ("ghost", None), "Bird species": ("discovery", "Bird species"), "Other animals": ("discovery", "Other animals"),
    "Models": ("archive", "Models"), "This session": ("discovery", "This session"), "Files and reports": ("archive", "Files and reports"), "Landscape": ("ecology", "Landscape"), "Species records": ("ecology", "Species records"), "Field plan": ("field", "Field plan"), "Observed places": ("field", "Observed places"), "Method": ("archive", "Method"), "Cases": ("investigation", "Cases"), "Investigations": ("archive", "Investigations"),
    "Assistant": ("assistant", "Ask"), "Explain a result": ("assistant", "Explain a result"), "Training data": ("assistant", "Training data"),
}
PAGES = list(ROUTES); SECTIONS = ["", "discovery", "investigation", "ecology", "ghost", "field", "assistant", "archive"]
MODULES = ("dash_core", "dash_info", "mission", "ui", "observations", "ghost", "command", "landscape", "fieldwork", "method", "terrain", "cases", "investigation", "assistant", "language_model")


def sections(at): return [str(i.get("url_pathname") or "") for i in at._registered_pages.values()]
def go(at, name):
    """Opens one view in the same session, as a click in the menu does."""
    s, v = ROUTES[name]; at._page_hash = next(h for h, i in at._registered_pages.items() if (i.get("url_pathname") or "") == s)
    at.query_params.clear()   # a click in the menu starts with a clean address
    if v: at.query_params[s] = v; at.session_state[s] = v
    return at.run()
def shown(at, name):
    """True if this view, and not another one, is on the page."""
    s, v = ROUTES[name]; return at.session_state[s] == v if v else not at.exception
def fresh(app, name, timeout=60, clear=True):
    """A new session with the app's own modules loaded again."""
    import streamlit as st
    from streamlit.testing.v1 import AppTest
    if clear:
        for m in MODULES: sys.modules.pop(m, None)
        sys.path[:] = [p for p in sys.path if Path(p).name != "frontend"]; st.cache_resource.clear(); st.cache_data.clear()
    return go(AppTest.from_file(str(app), default_timeout=timeout).run(), name)
