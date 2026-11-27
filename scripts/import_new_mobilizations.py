#!/usr/bin/env python3
"""
Import new mobilization spreadsheets into SupaBein coupons table (project 139).
Attribution rules:
- LIST MOBILIZES DOMINION CITY CHOBA -> Uploader +234 806 948 5906 (UID 49), Region Choba (112)
- Igwuruta Mobilization 1.xlsx -> Uploader +234 803 314 5505 (UID 14), Region mapped from location
- Mobilization coupons.xlsx -> Uploader +234 803 314 5505 (UID 14), Region mapped from location
- mobilizations Day 2.ods -> Uploader +234 803 314 5505 (UID 14), Region mapped from location
"""

import os, sys, json, time, re, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter
import requests
import openpyxl
import zipfile
import xml.etree.ElementTree as ET

API = "https://supabein.dxinnovationhub.com/api/v1"
TOKEN = os.environ.get("SUPABEIN_TOKEN")
if not TOKEN:
    # Try reading from token file if not in env
    for p in ["sb-p139/scripts/.tok", "../sb-p139/scripts/.tok"]:
        if os.path.exists(p):
            with open(p) as f:
                TOKEN = f.read().strip()
            break

if not TOKEN:
    print("ERROR: SUPABEIN_TOKEN not available!")
    sys.exit(1)

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

CHECKPOINT_PATH = "scripts/import_checkpoint.json"
LOG_PATH = "scripts/import_log.txt"

os.makedirs("scripts", exist_ok=True)

thread_local = threading.local()
def get_session():
    if not hasattr(thread_local, "session"):
        s = requests.Session()
        adapter = requests.adapters.HTTPAdapter(pool_connections=10, pool_maxsize=10, max_retries=3)
        s.mount("https://", adapter)
        thread_local.session = s
    return thread_local.session

def log(msg):
    t = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{t}] {msg}"
    print(line, flush=True)
    with open(LOG_PATH, "a") as f:
        f.write(line + "\n")

def digits(s):
    if not s: return ""
    return re.sub(r'\D', '', str(s))

def norm_phone(s):
    if not s: return ""
    raw = str(s).strip()
    for delim in ["/", ",", ";", " "]:
        if delim in raw:
            parts = raw.split(delim)
            for p in parts:
                np = norm_phone(p)
                if np and len(np) >= 11:
                    return np
    d = digits(raw)
    if len(d) == 13 and d.startswith("234"):
        return "+" + d
    if len(d) == 11 and d.startswith("0"):
        return "+234" + d[1:]
    if len(d) == 10:
        return "+234" + d
    if len(d) > 10 and d.startswith("234"):
        return "+" + d
    if d:
        return "+" + d
    return ""

def clean_name(s):
    if not s: return "Coupon Attendee"
    n = str(s).strip()
    while "  " in n: n = n.replace("  ", " ")
    return n if n else "Coupon Attendee"

def map_region(file_type, loc_str):
    if file_type == "choba":
        return 112, "Choba"
    loc = (loc_str or "").strip().lower()
    if file_type == "igwuruta":
        if "ali" in loc: return 99, "Igwuruta-Ali"
        if "eneka" in loc or "emeka" in loc: return 32, "Eneka-Rumuapu"
        if "etche" in loc or "chokocho" in loc: return 97, "Etche"
        if "omagwa" in loc: return 100, "Omagwa"
        if "eliozu" in loc or "eloizu" in loc: return 34, "Eloizu"
        if "elimbu" in loc or "elimgbu" in loc: return 44, "Elimgbu"
        if "eleme" in loc: return 96, "Eleme Nchia"
        if "rukpokwu" in loc: return 4, "Rumuokoro"
        return 29, "Igwuruta"
    if "ada george" in loc: return 33, "Ada George"
    if "orazi" in loc: return 35, "Orazi"
    if "rumuolum" in loc: return 107, "Rumuolumeni"
    if "gra" in loc: return 26, "GRA"
    if "iwofe" in loc or "ogbogoro" in loc: return 19, "Iwofe"
    if "eagle island" in loc or "ekoku" in loc: return 3, "Diobu"
    return 14, "Agip"

def read_ods_zip(path):
    with zipfile.ZipFile(path) as z:
        content = z.read("content.xml")
    root = ET.fromstring(content)
    rows = []
    for sheet in root.iter("{urn:oasis:names:tc:opendocument:xmlns:table:1.0}table"):
        for tr in sheet.iter("{urn:oasis:names:tc:opendocument:xmlns:table:1.0}table-row"):
            r = []
            for tc in tr.iter("{urn:oasis:names:tc:opendocument:xmlns:table:1.0}table-cell"):
                rep = tc.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:table:1.0}number-columns-repeated", "1")
                txt = " ".join("".join(p.itertext()) for p in tc.iter("{urn:oasis:names:tc:opendocument:xmlns:text:1.0}p"))
                count = min(int(rep), 20)
                for _ in range(count): r.append(txt.strip())
            while r and not r[-1]: r.pop()
            if r: rows.append(r)
    return rows

def main():
    log("=== Starting Mobilization Import ===")

    # 1. Fetch DB phones
    log("Fetching all existing coupons in DB to ensure zero duplicate insertion...")
    s = requests.Session()
    offset = 0
    db_phones = set()
    while True:
        r = s.get(f"{API}/data/139/coupons", headers=HEADERS, params={"limit": 500, "offset": offset}).json().get("data", [])
        if not r: break
        for c in r:
            p = c.get("phone")
            if p: db_phones.add(p)
        offset += len(r)
        if len(r) < 500: break
    log(f"Found {offset} total DB rows, {len(db_phones)} unique existing phone numbers.")

    # 2. Parse Spreadsheets
    files = [
        ("choba", ".bein/uploads/LIST MOBILIZES DOMINION CITY CHOBA.xlsx", 49),
        ("igwuruta", ".bein/uploads/Igwuruta Mobilization 1.xlsx", 14),
        ("coupons", ".bein/uploads/Mobilization coupons.xlsx", 14),
        ("day2", ".bein/uploads/mobilizations Day 2.ods", 14)
    ]

    records_to_insert = []
    seen_in_batch = set()
    stats = Counter()

    for ftype, fpath, uid in files:
        fname = os.path.basename(fpath)
        log(f"Parsing {fname}...")
        if ftype == "choba":
            wb = openpyxl.load_workbook(fpath, data_only=True)
            ws = wb["Sheet1"]
            for row_idx in range(6, ws.max_row + 1):
                name = ws.cell(row_idx, 2).value
                ph = ws.cell(row_idx, 3).value
                if not name and not ph: continue
                stats[f"{fname}_total_rows"] += 1
                p_norm = norm_phone(ph)
                c_name = clean_name(name)
                rid, rname = map_region("choba", "")
                
                if not p_norm or len(p_norm) < 11:
                    stats[f"{fname}_invalid_phone"] += 1
                    continue
                if p_norm in db_phones:
                    stats[f"{fname}_db_duplicate"] += 1
                    continue
                if p_norm in seen_in_batch:
                    stats[f"{fname}_batch_duplicate"] += 1
                    continue
                seen_in_batch.add(p_norm)
                stats[f"{fname}_clean_new"] += 1
                records_to_insert.append({
                    "name": c_name,
                    "phone": p_norm,
                    "region_id": rid,
                    "region_name": rname,
                    "batch_id": 0,
                    "photo_id": 0,
                    "created_by": uid,
                    "status": "active",
                    "review_status": "confirmed",
                    "source_file": fname
                })

        elif ftype == "igwuruta":
            wb = openpyxl.load_workbook(fpath, data_only=True)
            ws = wb["Sheet1"]
            for row_idx in range(2, ws.max_row + 1):
                name = ws.cell(row_idx, 1).value
                ph = ws.cell(row_idx, 2).value
                loc = ws.cell(row_idx, 3).value
                if not name and not ph and not loc: continue
                stats[f"{fname}_total_rows"] += 1
                p_norm = norm_phone(ph)
                c_name = clean_name(name)
                rid, rname = map_region("igwuruta", loc)
                
                if not p_norm or len(p_norm) < 11:
                    stats[f"{fname}_invalid_phone"] += 1
                    continue
                if p_norm in db_phones:
                    stats[f"{fname}_db_duplicate"] += 1
                    continue
                if p_norm in seen_in_batch:
                    stats[f"{fname}_batch_duplicate"] += 1
                    continue
                seen_in_batch.add(p_norm)
                stats[f"{fname}_clean_new"] += 1
                records_to_insert.append({
                    "name": c_name,
                    "phone": p_norm,
                    "region_id": rid,
                    "region_name": rname,
                    "batch_id": 0,
                    "photo_id": 0,
                    "created_by": uid,
                    "status": "active",
                    "review_status": "confirmed",
                    "source_file": fname
                })

        elif ftype == "coupons":
            wb = openpyxl.load_workbook(fpath, data_only=True)
            for sname in ["Sheet1", "Sheet2"]:
                ws = wb[sname]
                for row_idx in range(1, ws.max_row + 1):
                    v1, v2 = ws.cell(row_idx, 1).value, ws.cell(row_idx, 2).value
                    v3 = ws.cell(row_idx, 3).value if ws.max_column >= 3 else None
                    if str(v1).strip().lower() in ["names", "name"] and str(v2).strip().lower() in ["numbers", "number"]:
                        continue
                    if not v1 and not v2 and not v3: continue
                    stats[f"{fname}_total_rows"] += 1
                    p_norm = norm_phone(v2)
                    c_name = clean_name(v1)
                    rid, rname = map_region("coupons", v3)
                    
                    if not p_norm or len(p_norm) < 11:
                        stats[f"{fname}_invalid_phone"] += 1
                        continue
                    if p_norm in db_phones:
                        stats[f"{fname}_db_duplicate"] += 1
                        continue
                    if p_norm in seen_in_batch:
                        stats[f"{fname}_batch_duplicate"] += 1
                        continue
                    seen_in_batch.add(p_norm)
                    stats[f"{fname}_clean_new"] += 1
                    records_to_insert.append({
                        "name": c_name,
                        "phone": p_norm,
                        "region_id": rid,
                        "region_name": rname,
                        "batch_id": 0,
                        "photo_id": 0,
                        "created_by": uid,
                        "status": "active",
                        "review_status": "confirmed",
                        "source_file": fname
                    })

        elif ftype == "day2":
            d2_raw = read_ods_zip(fpath)
            for r in d2_raw[1:]:
                v1 = r[0] if len(r) > 0 else ""
                v2 = r[1] if len(r) > 1 else ""
                v3 = r[2] if len(r) > 2 else ""
                if not v1 and not v2 and not v3: continue
                stats[f"{fname}_total_rows"] += 1
                p_norm = norm_phone(v2)
                c_name = clean_name(v1)
                rid, rname = map_region("day2", v3)
                
                if not p_norm or len(p_norm) < 11:
                    stats[f"{fname}_invalid_phone"] += 1
                    continue
                if p_norm in db_phones:
                    stats[f"{fname}_db_duplicate"] += 1
                    continue
                if p_norm in seen_in_batch:
                    stats[f"{fname}_batch_duplicate"] += 1
                    continue
                seen_in_batch.add(p_norm)
                stats[f"{fname}_clean_new"] += 1
                records_to_insert.append({
                    "name": c_name,
                    "phone": p_norm,
                    "region_id": rid,
                    "region_name": rname,
                    "batch_id": 0,
                    "photo_id": 0,
                    "created_by": uid,
                    "status": "active",
                    "review_status": "confirmed",
                    "source_file": fname
                })

    log("=== Parsing & Deduplication Stats ===")
    for k, v in sorted(stats.items()):
        log(f"  {k}: {v}")

    total_to_insert = len(records_to_insert)
    log(f"Total clean new records to insert: {total_to_insert}")

    # Load checkpoint
    completed_phones = set()
    if os.path.exists(CHECKPOINT_PATH):
        try:
            with open(CHECKPOINT_PATH) as f:
                completed_phones = set(json.load(f))
            log(f"Loaded checkpoint with {len(completed_phones)} previously inserted phones.")
        except Exception as e:
            log(f"Checkpoint error: {e}")

    tasks = [r for r in records_to_insert if r["phone"] not in completed_phones]
    log(f"Remaining tasks to insert: {len(tasks)}")

    if not tasks:
        log("All tasks already completed!")
        return

    checkpoint_lock = threading.Lock()
    inserted_count = 0
    start_time = time.time()

    def do_insert(record):
        sess = get_session()
        payload = {
            "name": record["name"],
            "phone": record["phone"],
            "region_id": record["region_id"],
            "batch_id": record["batch_id"],
            "photo_id": record["photo_id"],
            "created_by": record["created_by"],
            "status": record["status"],
            "review_status": record["review_status"]
        }
        for attempt in range(6):
            try:
                resp = sess.post(f"{API}/data/139/coupons", headers=HEADERS, json=payload, timeout=15)
                if resp.status_code in (200, 201):
                    return record["phone"], True, None
                elif resp.status_code == 429 or "locked" in resp.text.lower():
                    time.sleep(0.5 * (attempt + 1))
                    continue
                else:
                    return record["phone"], False, f"HTTP {resp.status_code}: {resp.text[:80]}"
            except Exception as ex:
                if attempt == 5:
                    return record["phone"], False, str(ex)
                time.sleep(0.4 * (attempt + 1))
        return record["phone"], False, "Max retries exceeded"

    # Use 5 concurrent workers with gentle pacing
    log("Launching 5 polite upload workers...")
    checkpoint_interval = 50
    last_save = 0

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(do_insert, r): r for r in tasks}
        for future in as_completed(futures):
            rec = futures[future]
            phone, success, err = future.result()
            with checkpoint_lock:
                if success:
                    completed_phones.add(phone)
                    inserted_count += 1
                else:
                    log(f"Failed to insert {phone} ({rec['name']}): {err}")

                if inserted_count - last_save >= checkpoint_interval:
                    last_save = inserted_count
                    with open(CHECKPOINT_PATH, "w") as f:
                        json.dump(list(completed_phones), f)
                    elapsed = time.time() - start_time
                    rate = inserted_count / elapsed if elapsed > 0 else 0
                    log(f"Progress: {inserted_count}/{len(tasks)} inserted ({rate:.1f} rec/s)")

    # Final checkpoint save
    with open(CHECKPOINT_PATH, "w") as f:
        json.dump(list(completed_phones), f)

    elapsed = time.time() - start_time
    log(f"=== Import Completed: {inserted_count} inserted in {elapsed:.1f}s ===")

if __name__ == "__main__":
    main()
