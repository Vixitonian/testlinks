#!/usr/bin/env python3
"""Upload DC TOWN NOG 2026.xlsx coupons directly into SupaBein table for Region Town (ID 7) and Uploader +2349076013299 (ID 86)."""
import os, sys, time, json, re, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import openpyxl
import requests

EXCEL_PATH = "/home/deploy/.bein/projects/testlinks/.bein/uploads/DC TOWN NOG 2026.xlsx"
CHECKPOINT_PATH = "/home/deploy/.bein/projects/testlinks/upload_town_checkpoint.json"
LOG_PATH = "/home/deploy/.bein/projects/testlinks/upload_town_log.txt"

TOKEN = os.environ.get("SB_PAT") or os.environ.get("SUPABEIN_TOKEN")
if not TOKEN:
    print("ERROR: SupaBein token missing from environment!")
    sys.exit(1)

API_URL = "https://supabein.dxinnovationhub.com/api/v1/data/139/coupons"
HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

REGION_ID = 7
CREATED_BY = 86

thread_local = threading.local()
def get_session():
    if not hasattr(thread_local, "session"):
        s = requests.Session()
        adapter = requests.adapters.HTTPAdapter(pool_connections=25, pool_maxsize=25, max_retries=3)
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
    d = digits(s)
    if len(d) == 13 and d.startswith("234"): return "+" + d
    if len(d) == 11 and d.startswith("0"): return "+234" + d[1:]
    if len(d) == 10: return "+234" + d
    if d: return "+" + d
    return ""

def clean_name(s):
    if not s: return "Coupon Attendee"
    val = str(s).strip()
    return val if val else "Coupon Attendee"

def main():
    log("=== Starting DC TOWN NOG 2026 Upload ===")
    log(f"Excel: {EXCEL_PATH}")
    log(f"Target: Region ID {REGION_ID} (Town), Uploader ID {CREATED_BY} (+2349076013299)")

    # 1. Load Excel
    wb = openpyxl.load_workbook(EXCEL_PATH, read_only=True)
    ws = wb.active
    raw_rows = list(ws.iter_rows(values_only=True))
    log(f"Total rows in Excel sheet: {len(raw_rows)}")

    # 2. Checkpoint
    completed = set()
    if os.path.exists(CHECKPOINT_PATH):
        try:
            with open(CHECKPOINT_PATH, "r") as f:
                completed = set(json.load(f))
            log(f"Resuming from checkpoint: {len(completed)} rows already completed.")
        except Exception as e:
            log(f"Checkpoint load error: {e}")

    # 3. Build Tasks
    tasks = []
    seen_phones = set()
    for row_idx, r in enumerate(raw_rows, start=1):
        if row_idx in completed:
            continue
        c1 = r[0] if len(r) > 0 else None
        c2 = r[1] if len(r) > 1 else None
        if c1 is None and c2 is None:
            continue

        name = clean_name(c1)
        phone = norm_phone(c2)

        # Mark duplicates within sheet
        is_dupe = False
        if phone:
            if phone in seen_phones:
                is_dupe = True
            seen_phones.add(phone)

        payload = {
            "name": name,
            "phone": phone,
            "region_id": REGION_ID,
            "created_by": CREATED_BY,
            "review_status": "confirmed",
            "status": "duplicate" if is_dupe else "active"
        }
        tasks.append((row_idx, payload))

    log(f"Tasks pending upload: {len(tasks)}")
    if not tasks:
        log("All rows already uploaded. Done!")
        return

    # 4. Multi-threaded Worker
    lock = threading.Lock()
    done_count = 0
    total_tasks = len(tasks)
    start_time = time.time()

    def upload_one(item):
        row_id, payload = item
        s = get_session()
        for attempt in range(8):
            try:
                resp = s.post(API_URL, headers=HEADERS, json=payload, timeout=15)
                if resp.status_code in (200, 201):
                    return row_id, True, None
                elif resp.status_code == 429:
                    time.sleep(1.0 * (attempt + 1))
                else:
                    time.sleep(0.5 * (attempt + 1))
            except Exception as e:
                time.sleep(0.8 * (attempt + 1))
        return row_id, False, f"Failed after 8 attempts (status {getattr(resp, 'status_code', 'err')})"

    WORKERS = 8
    log(f"Starting ThreadPoolExecutor with {WORKERS} workers...")

    with ThreadPoolExecutor(max_workers=WORKERS) as executor:
        futures = {executor.submit(upload_one, t): t[0] for t in tasks}
        for f in as_completed(futures):
            row_id, ok, err = f.result()
            with lock:
                if ok:
                    completed.add(row_id)
                    done_count += 1
                else:
                    log(f"Row {row_id} upload failed: {err}")

                if done_count % 100 == 0 or done_count == total_tasks:
                    # Save checkpoint
                    try:
                        with open(CHECKPOINT_PATH, "w") as cf:
                            json.dump(list(completed), cf)
                    except Exception:
                        pass
                    elapsed = time.time() - start_time
                    rate = done_count / elapsed if elapsed > 0 else 0
                    log(f"Progress: {done_count}/{total_tasks} rows inserted ({done_count/total_tasks*100:.1f}%) ~ {rate:.1f} rows/s")

    # Final checkpoint save
    with open(CHECKPOINT_PATH, "w") as cf:
        json.dump(list(completed), cf)

    elapsed_total = time.time() - start_time
    log(f"=== DC TOWN Upload Completed in {elapsed_total:.1f}s! Total inserted: {done_count} ===")

if __name__ == "__main__":
    main()
