#!/usr/bin/env python3
import os, sys, json, time, re, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import openpyxl

EXCEL_PATH = "/home/deploy/.bein/projects/testlinks/Mobilization_Consolidated_Mapped_Regions.xlsx"
CHECKPOINT_PATH = "/home/deploy/.bein/projects/testlinks/migration_checkpoint.json"
LOG_PATH = "/home/deploy/.bein/projects/testlinks/migration_log.txt"

TOKEN = os.environ.get("SUPABEIN_TOKEN")
if not TOKEN:
    print("ERROR: SUPABEIN_TOKEN is missing!")
    sys.exit(1)

API = "https://supabein.dxinnovationhub.com/api/v1"
HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

# Thread-local session for connection pooling
thread_local = threading.local()
def get_session():
    if not hasattr(thread_local, "session"):
        s = requests.Session()
        adapter = requests.adapters.HTTPAdapter(pool_connections=20, pool_maxsize=20, max_retries=3)
        s.mount("https://", adapter)
        thread_local.session = s
    return thread_local.session

def digits(s):
    if not s: return ""
    return re.sub(r'\D', '', str(s))

def norm_phone(s):
    d = digits(s)
    if len(d) == 13 and d.startswith("234"):
        return "+" + d
    if len(d) == 11 and d.startswith("0"):
        return "+234" + d[1:]
    if len(d) == 10:
        return "+234" + d
    if d:
        return "+" + d
    return ""

def clean_name(s):
    if not s: return "Coupon Attendee"
    val = str(s).strip()
    return val if val else "Coupon Attendee"

def log(msg):
    t = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{t}] {msg}"
    print(line, flush=True)
    with open(LOG_PATH, "a") as f:
        f.write(line + "\n")

def main():
    log("=== Starting Mobilization Data Population ===")
    
    # 1. Fetch DB Regions
    s = requests.Session()
    r = s.get(f"{API}/data/139/regions", headers=HEADERS, params={"limit": 200})
    regions = r.json().get("data", [])
    region_map = {reg["name"].strip().lower(): reg["id"] for reg in regions}
    log(f"Loaded {len(region_map)} regions from DB.")

    # 2. Fetch existing coupons to track phones/regions for duplicate marking
    log("Fetching existing coupons from DB for duplicate detection...")
    existing_phone_regions = set()
    offset = 0
    while True:
        res = s.get(f"{API}/data/139/coupons", headers=HEADERS, params={"limit": 200, "offset": offset}).json().get("data", [])
        if not res: break
        for c in res:
            p = c.get("phone")
            rid = c.get("region_id")
            if p and rid:
                existing_phone_regions.add((p, rid))
        offset += len(res)
        if len(res) < 200: break
    log(f"Found {len(existing_phone_regions)} unique phone-region pairs in DB.")

    # 3. Uploader Rules
    # Igwuruta (29) -> UID 30 (+2348035538833)
    # Igwuruta-Ali (99) -> UID 31 (+2348038051510)
    # Rumuokoro (4) -> UID 22 (+2347018692445)
    # HQ (Mgbuoba) (5) -> UID 4 (+2348144202252)
    # Airport road (8) -> UID 17 (+2342348033500)
    # Rumuosi (65) -> UID 24 (+2348162609599)
    # Woji (6) -> UID 22 (+2347018692445)
    # Trans Amadi (39) -> UID 22 (+2347018692445)
    # All others -> UID 14 (+2348033145505)
    def get_uploader(reg_name, reg_id):
        if reg_name == "igwuruta": return 30
        if reg_name == "igwuruta-ali": return 31
        if reg_id == 4: return 22
        if reg_id == 5: return 4
        if reg_id == 8: return 17
        if reg_id == 65: return 24
        if reg_id == 6: return 22
        if reg_id == 39: return 22
        return 14

    # 4. Load Excel Master Sheet
    log(f"Reading {EXCEL_PATH}...")
    wb = openpyxl.load_workbook(EXCEL_PATH, read_only=True)
    ws = wb["Master Consolidated"]
    raw_rows = list(ws.iter_rows(values_only=True))
    data_rows = raw_rows[1:] # skip header
    log(f"Read {len(data_rows)} data rows from Excel.")

    # Load checkpoint
    completed_indices = set()
    if os.path.exists(CHECKPOINT_PATH):
        try:
            with open(CHECKPOINT_PATH, "r") as f:
                completed_indices = set(json.load(f))
            log(f"Resuming from checkpoint: {len(completed_indices)} already uploaded.")
        except Exception as e:
            log(f"Checkpoint read failed ({e}), starting fresh.")

    # Prepare queue of tasks
    tasks = []
    seen_in_batch = set()
    for idx, r in enumerate(data_rows):
        if idx in completed_indices:
            continue
        # Column 0: Index, 1: Source File, 2: Name, 3: Phone, 4: Location, 5: Comment, 6: Mapped Region
        name = clean_name(r[2])
        phone = norm_phone(r[3])
        reg_str = str(r[6]).strip().lower() if r[6] else ""
        reg_id = region_map.get(reg_str)
        if not reg_id:
            log(f"ERROR: Unmatched region '{r[6]}' at row {idx}")
            continue

        creator_id = get_uploader(reg_str, reg_id)
        
        # Check duplicate
        is_dupe = False
        if phone:
            key = (phone, reg_id)
            if key in existing_phone_regions or key in seen_in_batch:
                is_dupe = True
            seen_in_batch.add(key)

        status_val = "duplicate" if is_dupe else "active"

        payload = {
            "name": name,
            "phone": phone,
            "region_id": reg_id,
            "batch_id": None,
            "photo_id": None,
            "created_by": creator_id,
            "review_status": "confirmed",
            "status": status_val
        }
        tasks.append((idx, payload))

    log(f"Tasks remaining to upload: {len(tasks)}")
    if not tasks:
        log("No tasks to run. Done!")
        return

    # Worker function
    checkpoint_lock = threading.Lock()
    inserted_count = 0
    total_to_insert = len(tasks)
    start_time = time.time()

    def do_insert(task_item):
        idx, payload = task_item
        sess = get_session()
        for attempt in range(4):
            try:
                resp = sess.post(f"{API}/data/139/coupons", headers=HEADERS, json=payload, timeout=15)
                if resp.status_code in (200, 201):
                    return idx, True, None
                elif resp.status_code == 429:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                else:
                    return idx, False, f"HTTP {resp.status_code}: {resp.text[:100]}"
            except Exception as ex:
                if attempt == 3:
                    return idx, False, str(ex)
                time.sleep(0.5 * (attempt + 1))
        return idx, False, "Max retries exceeded"

    # Run in parallel with ThreadPoolExecutor
    log("Launching 25 upload workers...")
    checkpoint_save_interval = 250
    last_checkpoint_save = 0

    with ThreadPoolExecutor(max_workers=25) as executor:
        futures = {executor.submit(do_insert, t): t for t in tasks}
        for future in as_completed(futures):
            idx, success, err = future.result()
            if success:
                with checkpoint_lock:
                    completed_indices.add(idx)
                    inserted_count += 1
                    
                    if inserted_count % 500 == 0 or inserted_count == total_to_insert:
                        elapsed = time.time() - start_time
                        rate = inserted_count / elapsed if elapsed > 0 else 0
                        remain = (total_to_insert - inserted_count) / rate if rate > 0 else 0
                        log(f"Progress: {inserted_count}/{total_to_insert} ({inserted_count/total_to_insert*100:.1f}%) | Rate: {rate:.1f} rows/s | ETA: {remain:.0f}s")

                    if inserted_count - last_checkpoint_save >= checkpoint_save_interval:
                        last_checkpoint_save = inserted_count
                        with open(CHECKPOINT_PATH, "w") as f:
                            json.dump(list(completed_indices), f)
            else:
                log(f"Warning: row {idx} failed: {err}")

    # Final checkpoint save
    with open(CHECKPOINT_PATH, "w") as f:
        json.dump(list(completed_indices), f)

    elapsed_total = time.time() - start_time
    log(f"=== Completed: {inserted_count} rows successfully inserted in {elapsed_total:.1f}s ===")

if __name__ == "__main__":
    main()
EOF