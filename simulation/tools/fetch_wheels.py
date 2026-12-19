"""Download wheels directly, in parallel, for slow networks where pip's index reads stall.

pip reads PyPI's large /simple index pages, which were very slow on the venue Wi-Fi
(about 20 KB/s), while direct file downloads ran at about 2-3 MB/s. This fetches the
small JSON metadata per package and downloads the right wheel for this interpreter.
Then install offline:
    .venv/Scripts/python -m pip install --no-index --find-links wheels <packages>

Run with any Python (standard library only):
    python tools/fetch_wheels.py wheels numpy scipy ...
    python tools/fetch_wheels.py wheels --url https://download.pytorch.org/whl/cu128/torch-...whl
"""
from __future__ import annotations

import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TAG = "cp314"          # interpreter tag of the project venv
PLAT = "win_amd64"


def pick(req: str):
    """req is a name or a requirement such as 'mpmath<1.4,>=1.1.0' (needs `packaging` for specs)."""
    name = req
    spec = ""
    for i, ch in enumerate(req):
        if ch in "<>=!~":
            name, spec = req[:i], req[i:]
            break
    with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/json", timeout=60) as r:
        d = json.load(r)
    files = d["urls"]
    if spec:
        from packaging.specifiers import SpecifierSet
        from packaging.version import InvalidVersion, Version
        ok = []
        for v in d["releases"]:
            try:
                if Version(v) in SpecifierSet(spec) and not Version(v).is_prerelease and d["releases"][v]:
                    ok.append(Version(v))
            except InvalidVersion:
                pass
        files = d["releases"][str(max(ok))]
    for pred in (lambda f: f"-{TAG}-{TAG}-{PLAT}" in f,
                 lambda f: "-abi3-" in f and f.endswith(f"{PLAT}.whl"),
                 lambda f: f.endswith("-none-any.whl") or f.endswith("py3-none-any.whl")):
        for f in files:
            if f["filename"].endswith(".whl") and pred(f["filename"]):
                return f["url"], f["filename"]
    raise RuntimeError(f"no wheel for {name} {d['info']['version']}")


def get(url: str, dest: Path):
    if dest.exists():
        return f"have {dest.name}"
    tmp = dest.with_suffix(".part")
    urllib.request.urlretrieve(url, tmp)
    tmp.replace(dest)
    return f"got  {dest.name}"


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    args = sys.argv[2:]
    urls = [args[i + 1] for i, a in enumerate(args) if a == "--url"]
    names = [a for i, a in enumerate(args) if a != "--url" and (i == 0 or args[i - 1] != "--url")]

    def job_name(n):
        try:
            url, fn = pick(n)
            return get(url, out / fn)
        except Exception as e:      # report and continue with the rest
            return f"FAIL {n}: {e}"

    def job_url(u):
        fn = urllib.request.unquote(u.rsplit("/", 1)[1])
        return get(u, out / fn)

    with ThreadPoolExecutor(8) as ex:
        for msg in list(ex.map(job_name, names)) + list(ex.map(job_url, urls)):
            print(msg, flush=True)


if __name__ == "__main__":
    main()
