# sch_list

An offline directory of every school in Malaysia: one HTML page that browses the schools by category and runs with no server and no internet.

## Open it

Download the repository, keep `index.html` next to the `data` folder, and open `index.html` in a browser. Only the "Open in Google Maps" link needs internet.

## What the page does

- **Browse by category:** State, Type, Level, PPD and Town, each with school counts. The counts follow the other filters you have on.
- **Search** by name, code, town, postcode, email or phone. Press `/` to jump to the search box.
- **Table:** sortable columns, paging and a totals row (schools, pupils, teachers) for the current filter.
- **Summary view:** schools, primary and secondary counts, pupils, teachers and pupils per teacher for each value of the chosen category.
- **Detail panel** for each school, with clickable email and phone.
- **Export CSV** of whatever is filtered. Excel keeps the postcodes' and phones' leading zeros.
- **Edit, add and delete schools.** See below.

## Editing

Every school's detail panel has **Edit school** and **Delete school**, and **Add school** is in the top bar. The form checks the code format, duplicate codes, postcodes, email, phone and coordinates before saving. Every save and delete can be undone.

Changes are kept in the browser on that computer (`localStorage`). To make them permanent or share them, open **Changes → Save data file** and put the downloaded `schools.js` in `data/` in place of the old one.

## Data

| File | Contents |
| --- | --- |
| `data/schools.js` | The copy the page loads |
| `data/schools.csv` | The same records for Excel (UTF-8) |
| `data/schools.json` | The same records as JSON |

Fields: code, name, type, level, state, PPD, town, address, postcode, phone, email, pupils, teachers, latitude, longitude.

Source: the public school directory at [ekoko.my/sekolah](https://ekoko.my/sekolah), which republishes Ministry of Education (KPM) school data. Postcodes and phone numbers had lost their leading zeros there, and these are restored. "TIADA" means "none".

## Refresh the data

```sh
python3 scripts/scrape.py out        # downloads every school page (about 30 minutes); resumes if stopped
python3 scripts/build.py out data    # writes data/schools.json, schools.csv and schools.js
```
