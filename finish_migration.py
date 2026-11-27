#!/usr/bin/env python3
"""Resilient, polite mobilization data migration with connection pooling and backoff."""
import os, sys, json, time, re, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import openpyxl

EXCEL_PATH = "/home/deploy/.bein/projects/testlinks/Mobilization_Consolidated_Mapped_Regions.xlsx"
CHECKPOINT_PATH = "/home/deploy/.bein/projects/testlinks/migration_checkpoint.json"
LOG_PATH = "/home/deploy/.bein/projects/testlinks/migration_log.txt"
TOK_PATH = "/home/deploy/.bein/projects/testlinks/sb-p139/scripts/.tok"

with open(TOK_PATH) as f:
    TOKEN = f.read().strip()

API = "https://supabein.dxinnovationhub.com/api/v1"
HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

thread_local = threading.local()
def get_session():
    if not hasattr(thread_local, "session"):
        s = requests.Session()
        adapter = requests.adapters.HTTPAdapter(pool_connections=10, pool_maxsize=10, max_retries=3)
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
    log("=== Resuming Mobilization Data Population (Polite 5-Worker Mode) ===")

    # 1. Fetch Regions
    s = requests.Session()
    r = s.get(f"{API}/data/139/regions", headers=HEADERS, params={"limit": 200})
    regions = r.json().get("data", [])
    region_map = {reg["name"].strip().lower(): reg["id"] for reg in regions}
    log(f"Loaded {len(region_map)} regions from DB.")

    # 2. Fetch existing coupons from DB to deduplicate
    log("Fetching all existing coupons from DB for accurate duplicate detection...")
    existing_keys = set()
    offset = 0
    while True:
        res = s.get(f"{API}/data/139/coupons", headers=HEADERS, params={"limit": 200, "offset": offset}).json().get("data", [])
        if not res: break
        for c in res:
            p = c.get("phone")
            rid = c.get("region_id")
            if p and rid:
                existing_keys.add((p, rid))
        offset += len(res)
        if len(res) < 200: break
    log(f"Found {len(existing_keys)} existing phone+region pairs in DB (total DB rows: {offset}).")

    # 3. Uploader Rules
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

    # 4. Read Excel
    log(f"Reading {EXCEL_PATH}...")
    wb = openpyxl.load_workbook(EXCEL_PATH, read_only=True)
    ws = wb["Master Consolidated"]
    raw_rows = list(ws.iter_rows(values_only=True))
    data_rows = raw_rows[1:]
    log(f"Read {len(data_rows)} data rows from Excel.")

    # Checkpoint
    completed_indices = set()
    if os.path.exists(CHECKPOINT_PATH):
        try:
            with open(CHECKPOINT_PATH, "r") as f:
                completed_indices = set(json.load(f))
            log(f"Checkpoint has {len(completed_indices)} indices.")
        except Exception:
            pass

    # Build task list
    tasks = []
    seen_in_batch = set()
    skipped_existing = 0

    for idx, r in enumerate(data_rows):
        if idx in completed_indices:
            continue

        name = clean_name(r[2])
        phone = norm_phone(r[3])
        reg_str = str(r[6]).strip().lower() if r[6] else ""
        reg_id = region_map.get(reg_str)
        if not reg_id:
            continue

        key = (phone, reg_id) if phone else None
        if key and key in existing_keys:
            # Already uploaded into DB in earlier run!
            completed_indices.add(idx)
            skipped_existing += 1
            continue

        creator_id = get_uploader(reg_str, reg_id)
        is_dupe = False
        if key:
            if key in seen_in_batch:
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

    log(f"Skipped {skipped_existing} rows already verified in DB.")
    log(f"Actual remaining tasks to insert: {len(tasks)}")

    # Update checkpoint with skipped existing
    with open(CHECKPOINT_PATH, "w") as f:
        json.dump(list(completed_indices), f)

    if not tasks:
        log("All Excel rows are already in DB! Nothing to insert.")
        return

    # Worker function with exponential backoff
    checkpoint_lock = threading.Lock()
    inserted_count = 0
    total_to_insert = len(tasks)
    start_time = time.time()

    def do_insert(task_item):
        idx, payload = task_item
        sess = get_session()
        for attempt in range(5):
            try:
                resp = sess.post(f"{API}/data/139/coupons", headers=HEADERS, json=payload, timeout=12)
                if resp.status_code in (200, 201):
                    return idx, True, None
                elif resp.status_code == 429 or "locked" in resp.text.lower():
                    time.sleep(0.4 * (attempt + 1))
                    continue
                else:
                    return idx, False, f"HTTP {resp.status_code}: {resp.text[:80]}"
            except Exception as ex:
                if attempt == 4:
                    return idx, False, str(ex)
                time.sleep(0.3 * (attempt + 1))
        return idx, False, "Max retries"

    log("Launching 5 polite upload workers...")
    checkpoint_interval = 100
    last_save = 0

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(do_insert, t): t for t in tasks}
        for future in as_completed(futures):
            idx, success, err = future.result()
            if success:
                with checkpoint_lock:
                    completed_indices.add(idx)
                    inserted_count += 1

                    if inserted_count % 250 == 0 or inserted_count == total_to_insert:
                        elapsed = time.time() - start_time
                        rate = inserted_count / elapsed if elapsed > 0 else 0
                        remain = (total_to_insert - inserted_count) / rate if rate > 0 else 0
                        log(f"Progress: {inserted_count}/{total_to_insert} ({inserted_count/total_to_insert*100:.1f}%) | Rate: {rate:.1f} rows/s | ETA: {remain:.0f}s")

                    if inserted_count - last_save >= checkpoint_interval:
                        last_save = inserted_count
                        with open(CHECKPOINT_PATH, "w") as f:
                            json.dump(list(completed_indices), f)
            else:
                log(f"Warning: row {idx} failed: {err}")

    with open(CHECKPOINT_PATH, "w") as f:
        json.dump(list(completed_indices), f)

    elapsed_total = time.time() - start_time
    log(f"=== Successfully finished: {inserted_count} rows inserted in {elapsed_total:.1f}s ===")

if __name__ == "__main__":
    main()
