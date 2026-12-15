"""Download every school record from ekoko.my/sekolah.

Step 1: walk each state's paged listing to collect school codes.
Step 2: fetch each school page and parse the embedded `sekolah:{...}` object.
Results are appended to records.jsonl so the run can resume after interruption.
"""
import json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

OUT = sys.argv[1]
BASE = "https://ekoko.my"
STATES = ["johor", "kedah", "kelantan", "kuala-lumpur", "labuan", "melaka",
          "negeri-sembilan", "pahang", "perak", "perlis", "pulau-pinang",
          "putrajaya", "sabah", "sarawak", "selangor", "terengganu"]
UA = "Mozilla/5.0 (offline school directory builder)"


def get(url, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def collect_codes():
    path = os.path.join(OUT, "codes.json")
    if os.path.exists(path):
        return json.load(open(path))
    codes = {}
    for st in STATES:
        page, expected = 0, None
        while True:
            got = sum(1 for v in codes.values() if v == st)
            if expected is not None and got >= expected:
                break
            try:
                html = get(f"{BASE}/sekolah/negeri/{st}?page={page}", tries=3 if page else 5)
            except Exception as e:
                print(f"{st} page {page}: {e}; stopping this state", flush=True)
                break
            if expected is None:
                m = re.search(r"([\d,]+) sekolah", html)
                expected = int(m.group(1).replace(",", "")) if m else None
            found = re.findall(r'href="/sekolah/([A-Z]{3}[0-9A-Z]{4})"', html)
            new = [c for c in dict.fromkeys(found) if c not in codes]
            for c in new:
                codes[c] = st
            if not new:
                break
            page += 1
            time.sleep(0.3)
        got = sum(1 for v in codes.values() if v == st)
        print(f"{st}: {got} codes (site says {expected})", flush=True)
        if expected is not None and got < expected:
            # The listing is sorted by name; two schools with the same name can straddle a
            # page boundary, so one shows twice and the other is skipped. Find it in the
            # per-type listings (also sorted by name) and add it with add_code below.
            print(f"WARNING {st}: {expected - got} school(s) missing from the listing, "
                  f"probably a duplicate name at a page boundary. Check /sekolah/jenis/* for it.", flush=True)
    json.dump(codes, open(path, "w"))
    return codes


TOKEN = re.compile(r'\s*([A-Za-z_][A-Za-z0-9_]*):(?:"((?:[^"\\]|\\.)*)"|(-?[0-9.eE+-]+)|(!0|!1|null))\s*,?')


def parse_school(html):
    m = re.search(r"sekolah:\$R\[\d+\]=\{", html)
    if not m:
        return None
    i, rec = m.end(), {}
    while i < len(html) and html[i] != "}":
        t = TOKEN.match(html, i)
        if not t:
            return None
        k, s, n, lit = t.groups()
        if s is not None:
            rec[k] = json.loads('"' + s + '"')
        elif n is not None:
            rec[k] = float(n) if any(ch in n for ch in ".eE") else int(n)
        else:
            rec[k] = {"!0": True, "!1": False, "null": None}[lit]
        i = t.end()
    return rec


def fetch(code):
    html = get(f"{BASE}/sekolah/{code}")
    rec = parse_school(html)
    if rec is None:
        raise ValueError("no record found in page")
    time.sleep(0.15)
    return rec


def main():
    os.makedirs(OUT, exist_ok=True)
    codes = collect_codes()
    print(f"total codes: {len(codes)}", flush=True)
    recfile = os.path.join(OUT, "records.jsonl")
    done = set()
    if os.path.exists(recfile):
        for line in open(recfile):
            done.add(json.loads(line)["kod"])
    todo = [c for c in codes if c not in done]
    print(f"already have {len(done)}, fetching {len(todo)}", flush=True)
    failed = []
    with open(recfile, "a") as f, ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(fetch, c): c for c in todo}
        for n, fut in enumerate(as_completed(futs), 1):
            c = futs[fut]
            try:
                f.write(json.dumps(fut.result(), ensure_ascii=False) + "\n")
                f.flush()
            except Exception as e:
                failed.append(c)
                print(f"FAIL {c}: {e}", flush=True)
            if n % 500 == 0:
                print(f"{n}/{len(todo)}", flush=True)
    json.dump(failed, open(os.path.join(OUT, "failed.json"), "w"))
    print(f"DONE. failed: {len(failed)}", flush=True)


main()
