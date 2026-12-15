"""Turn records.jsonl into data/schools.json, data/schools.csv and data/schools.js."""
import csv, json, os, re, sys

SRC, DEST = sys.argv[1], sys.argv[2]
os.makedirs(DEST, exist_ok=True)

FIELDS = ["kod", "nama", "jenis", "peringkat", "negeri", "ppd", "bandar", "alamat",
          "poskod", "telefon", "emel", "bil_murid", "bil_guru", "lat", "lng"]
HEAD = ["Code", "Name", "Type", "Level", "State", "PPD", "Town", "Address",
        "Postcode", "Phone", "Email", "Pupils", "Teachers", "Latitude", "Longitude"]


def clean(r):
    out = {k: r.get(k) for k in FIELDS}
    for k in ("nama", "jenis", "peringkat", "negeri", "ppd", "bandar", "alamat", "emel", "telefon", "poskod"):
        v = out[k]
        out[k] = re.sub(r"\s+", " ", str(v)).strip() if v is not None else ""
    # Postcodes are 5 digits; the source stored them as numbers and lost leading zeros.
    if re.fullmatch(r"\d{1,4}", out["poskod"]):
        out["poskod"] = out["poskod"].zfill(5)
    # Malaysian phone numbers start with 0; the source dropped it.
    if re.fullmatch(r"[1-9]\d{6,9}", out["telefon"]):
        out["telefon"] = "0" + out["telefon"]
    for k in ("lat", "lng"):
        if out[k] in (0, "", None):
            out[k] = None
    return out


recs = {}
for line in open(os.path.join(SRC, "records.jsonl"), encoding="utf-8"):
    r = json.loads(line)
    recs[r["kod"]] = clean(r)
rows = sorted(recs.values(), key=lambda r: (r["negeri"], r["nama"]))

json.dump(rows, open(os.path.join(DEST, "schools.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

with open(os.path.join(DEST, "schools.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(HEAD)
    for r in rows:
        w.writerow(["" if r[k] is None else r[k] for k in FIELDS])

# Compact array-of-arrays form for the page (loads from file:// with no server).
with open(os.path.join(DEST, "schools.js"), "w", encoding="utf-8") as f:
    f.write("window.SCHOOL_FIELDS=" + json.dumps(FIELDS) + ";\n")
    f.write("window.SCHOOL_ROWS=" + json.dumps([[r[k] for k in FIELDS] for r in rows],
                                               ensure_ascii=False, separators=(",", ":")) + ";\n")

# Compact JSON for the online page (fetched over HTTP; the server compresses it).
import datetime
with open(os.path.join(DEST, "schools.data.json"), "w", encoding="utf-8") as f:
    json.dump({"stamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "source": "ekoko.my/sekolah (KPM data)",
               "fields": FIELDS,
               "rows": [[r[k] for k in FIELDS] for r in rows]},
              f, ensure_ascii=False, separators=(",", ":"))

print(len(rows), "schools written")
print("no coordinates:", sum(1 for r in rows if r["lat"] is None))
print("no pupil count:", sum(1 for r in rows if not r["bil_murid"]))
