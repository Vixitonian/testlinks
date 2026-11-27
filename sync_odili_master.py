#!/usr/bin/env python3
"""
Synchronize NOG 2026 - CALL LOG - Master List.xlsx into SupaBein Project 139.
Uploader: 0816 692 7787 (ID 35, +2348166927787)
Default Region: Odili road (ID 12)
Smart Region Mapping: nearest region based on Location / Bus-Stop
Call log: Confirmation -> call_status, WhatsApp Group -> call_notes tag, Calls audit trail -> calls table.
"""
import os, sys, time, json, re, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import openpyxl
import requests

EXCEL_PATH = "/home/deploy/.bein/projects/testlinks/.bein/uploads/NOG 2026 - CALL LOG - Master List.xlsx"
CHECKPOINT_PATH = "/home/deploy/.bein/projects/testlinks/sync_odili_checkpoint.json"
LOG_PATH = "/home/deploy/.bein/projects/testlinks/sync_odili_log.txt"
EXISTING_PATH = "/home/deploy/.bein/projects/testlinks/existing_odili_coupons.json"

TOKEN = os.environ.get("SB_PAT") or os.environ.get("SUPABEIN_TOKEN")
if not TOKEN:
    print("ERROR: SupaBein token missing from environment!")
    sys.exit(1)

API_BASE = "https://supabein.dxinnovationhub.com/api/v1/data/139"
HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

UPLOADER_ID = 35
CALLER_NAME = "+2348166927787"

thread_local = threading.local()
def get_session():
    if not hasattr(thread_local, "session"):
        s = requests.Session()
        adapter = requests.adapters.HTTPAdapter(pool_connections=20, pool_maxsize=20, max_retries=3)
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

# Smart Region Resolver
def resolve_region(loc, bs):
    text = (str(loc or "") + " " + str(bs or "")).lower().strip()
    if not text or text in ["-", "none", "not applicable"]:
        return 12, "Odili road"
    
    if any(k in text for k in ["okuru", "fimie", "ozuboko", "okujagu", "abuloma jetty"]):
        return 71, "Abuloma Jetty"
    if "abuloma" in text:
        return 38, "Abuloma"
    if any(k in text for k in ["amadi ama", "amadi-ama", "amadi"]):
        return 41, "Amadi Ama"
    if any(k in text for k in ["azuabie", "azubie", "azubike"]):
        return 86, "Azubie"
    if any(k in text for k in ["trans amadi", "trans-amadi", "transamadi", "slaughter", "ordinance"]):
        return 39, "Trans Amadi"
    if any(k in text for k in ["woji", "ykc"]):
        return 6, "Woji"
    if any(k in text for k in ["elelenwo", "elelewon", "elenlenwo"]):
        return 37, "Elelenwo"
    if any(k in text for k in ["ogbunabali", "ogbunuabali", "garrison"]):
        return 95, "Ogbunnabali"
    if any(k in text for k in ["marine base", "kokoama", "eastern bypass", "eastern by pass"]):
        return 54, "Marine Base"
    if any(k in text for k in ["borokiri", "churchhill"]):
        return 25, "Borokiri"
    if any(k in text for k in ["town", "moscow road", "niger street", "lagos bus stop"]):
        return 7, "Town"
    if any(k in text for k in ["aggrey", "agrey"]):
        return 45, "Aggrey Estate"
    if any(k in text for k in ["old gra", "forces avenue", "azikiwe road", "bua office"]):
        return 26, "GRA"
    if any(k in text for k in ["new gra", "gra phase 2", "gra", "tombia"]):
        return 2, "GRA Phase 2"
    if any(k in text for k in ["d-line", "dline", "cfc", "railway"]):
        return 9, "D/Line"
    if any(k in text for k in ["elekahia", "stadium road"]):
        return 83, "Elekahia"
    if any(k in text for k in ["choba"]):
        return 112, "Choba"
    if any(k in text for k in ["rumuigbo", "psychiatry road"]):
        return 22, "Rumuigbo"
    if any(k in text for k in ["rumubiakani", "rumuobiakani"]):
        return 43, "Rumuobiakani"
    if any(k in text for k in ["rumukalabo", "rumukalagbor"]):
        return 72, "Rumukalagbor"
    if any(k in text for k in ["rumuola"]):
        return 42, "Rumuola"
    if any(k in text for k in ["rumuokoro", "rumuodumaya", "rumudumanya"]):
        return 4, "Rumuokoro"
    if any(k in text for k in ["rumuibekwe"]):
        return 23, "Rumuibekwe"
    if any(k in text for k in ["rumueme", "eligbam"]):
        return 16, "Rumueme"
    if any(k in text for k in ["ada george", "wimpey", "ogbogoro"]):
        return 33, "Ada George"
    if any(k in text for k in ["agip"]):
        return 14, "Agip"
    if any(k in text for k in ["iwofe"]):
        return 19, "Iwofe"
    if any(k in text for k in ["ozuoba"]):
        return 28, "Ozuoba"
    if any(k in text for k in ["alcon"]):
        return 27, "Alcon"
    if any(k in text for k in ["akpajo", "akpajio"]):
        return 55, "Akpajo"
    if any(k in text for k in ["eleme", "onne"]):
        return 96, "Eleme Nchia"
    if any(k in text for k in ["okrika"]):
        return 80, "Okirika"
    if any(k in text for k in ["bonny"]):
        return 13, "Bonny"
    if any(k in text for k in ["obigbo", "oyigbo"]):
        return 15, "Oyigbo"
    if any(k in text for k in ["gokana", "ogoni"]):
        return 49, "Bori"
    if any(k in text for k in ["eneka"]):
        return 32, "Eneka-Rumuapu"
    if any(k in text for k in ["eliozu", "farm road", "naf harmony"]):
        return 34, "Eloizu"
    if any(k in text for k in ["igwuruta"]):
        return 29, "Igwuruta"
    if any(k in text for k in ["rukpoku", "rukpokwu", "ruporu"]):
        return 4, "Rumuokoro"
    if any(k in text for k in ["elimgbu", "eliminigwu"]):
        return 44, "Elimgbu"
    if any(k in text for k in ["rumuokurushi", "rumuokwurushi", "rumukurusi", "rumoukrusi", "rumuodara", "rumoudara"]):
        return 10, "Okporo road"
    if any(k in text for k in ["mile 3"]):
        return 51, "Mile 3"
    if any(k in text for k in ["mile 1", "mile 4", "diobu", "ust"]):
        return 3, "Diobu"
    if any(k in text for k in ["ikwere road", "ikwerre road"]):
        return 48, "Ikwerre road"
    if any(k in text for k in ["nkpogwu", "nkogu"]):
        return 39, "Trans Amadi"
    if any(k in text for k in ["golf estate", "parkland", "jdp", "aeroplane", "riftcourt", "high land", "mtn road", "school road", "scool road", "emma estate", "lng"]):
        return 12, "Odili road"
    
    return 12, "Odili road"

def main():
    log("=== Starting Odili Road Master List & Call Log Synchronization ===")
    log(f"Excel: {EXCEL_PATH}")
    log(f"Uploader: {CALLER_NAME} (User ID {UPLOADER_ID})")

    # Load existing coupons map
    existing_map = {}
    if os.path.exists(EXISTING_PATH):
        try:
            with open(EXISTING_PATH, "r") as f:
                existing_map = json.load(f)
            log(f"Loaded {len(existing_map)} known existing coupon records.")
        except Exception as e:
            log(f"Could not load existing map: {e}")

    # Load Excel sheet UPDATE
    wb = openpyxl.load_workbook(EXCEL_PATH, data_only=True)
    ws = wb["UPDATE"]
    raw_rows = list(ws.iter_rows(values_only=True))[2:] # Skip title and header
    log(f"Total raw rows in UPDATE: {len(raw_rows)}")

    # Checkpoint
    completed = set()
    if os.path.exists(CHECKPOINT_PATH):
        try:
            with open(CHECKPOINT_PATH, "r") as f:
                completed = set(json.load(f))
            log(f"Resuming from checkpoint: {len(completed)} rows already completed.")
        except Exception as e:
            log(f"Checkpoint load error: {e}")

    now_iso = time.strftime("%Y-%m-%d %H:%M:%S")
    time_short = time.strftime("%H:%M")

    # Build tasks
    tasks = []
    seen_phones = set()

    for row_idx, r in enumerate(raw_rows, start=1):
        if row_idx in completed:
            continue
        if not any(r):
            continue

        raw_name = r[1]
        raw_phone = r[2]
        raw_loc = r[3]
        raw_bs = r[4]
        raw_conf = r[5]
        raw_wa = r[6]
        raw_rem = r[7] if len(r) > 7 else None

        phone = norm_phone(raw_phone)
        if not phone:
            continue
        name = clean_name(raw_name)

        region_id, region_name = resolve_region(raw_loc, raw_bs)

        # Call outcome mapping
        conf_str = str(raw_conf).strip() if raw_conf is not None else ""
        call_status = None
        if conf_str == "Yes":
            call_status = "Is attending"
        elif conf_str == "No":
            call_status = "not attending"
        elif conf_str == "Not Sure":
            call_status = "Not Sure"
        elif conf_str == "Not Reachable":
            call_status = "Not Reachable"

        # WhatsApp group & remarks handling
        wa_str = str(raw_wa).strip().lower() if raw_wa is not None else ""
        rem_str = str(raw_rem).strip() if raw_rem is not None else ""

        call_notes = None
        if wa_str == "yes":
            call_notes = "WhatsApp Group: Yes" + (f" · {rem_str}" if rem_str else "")
        elif wa_str == "no":
            call_notes = "WhatsApp Group: No" + (f" · {rem_str}" if rem_str else "")
        elif rem_str:
            call_notes = rem_str

        # Duplicate check within sheet
        is_dupe = False
        if phone in seen_phones:
            is_dupe = True
        seen_phones.add(phone)

        is_existing = phone in existing_map
        existing_info = existing_map.get(phone)

        task_data = {
            "row_idx": row_idx,
            "name": name,
            "phone": phone,
            "region_id": region_id,
            "region_name": region_name,
            "is_dupe": is_dupe,
            "is_existing": is_existing,
            "existing_id": existing_info.get("id") if existing_info else None,
            "call_status": call_status,
            "call_notes": call_notes,
            "called_by": CALLER_NAME if call_status else None,
            "called_at": now_iso if call_status else None,
            "call_history": f"{call_status} ({time_short})" if call_status else None
        }
        tasks.append(task_data)

    log(f"Tasks pending execution: {len(tasks)}")
    if not tasks:
        log("All rows already synced. Done!")
        return

    # Process tasks
    lock = threading.Lock()
    done_count = 0
    total_tasks = len(tasks)
    start_time = time.time()

    def process_one(task):
        s = get_session()
        row_id = task["row_idx"]
        cid = None

        # 1. Update existing or insert new coupon
        for attempt in range(6):
            try:
                if task["is_existing"] and task["existing_id"]:
                    cid = task["existing_id"]
                    # If this existing coupon has call details to record:
                    if task["call_status"] or task["call_notes"]:
                        patch_data = {
                            "call_status": task["call_status"],
                            "call_notes": task["call_notes"],
                            "called_by": task["called_by"],
                            "called_at": task["called_at"],
                            "call_history": task["call_history"],
                            "updated_at": now_iso
                        }
                        p_resp = s.patch(f"{API_BASE}/coupons/{cid}", headers=HEADERS, json=patch_data, timeout=12)
                        if p_resp.status_code == 429:
                            time.sleep(2.0 * (attempt + 1))
                            continue
                else:
                    # New coupon insert
                    post_data = {
                        "name": task["name"],
                        "phone": task["phone"],
                        "region_id": task["region_id"],
                        "created_by": UPLOADER_ID,
                        "review_status": "confirmed",
                        "status": "duplicate" if task["is_dupe"] else "active",
                        "call_status": task["call_status"],
                        "call_notes": task["call_notes"],
                        "called_by": task["called_by"],
                        "called_at": task["called_at"],
                        "call_history": task["call_history"]
                    }
                    c_resp = s.post(f"{API_BASE}/coupons", headers=HEADERS, json=post_data, timeout=12)
                    if c_resp.status_code == 429:
                        time.sleep(2.0 * (attempt + 1))
                        continue
                    if c_resp.status_code in (200, 201):
                        res_json = c_resp.json()
                        cid = res_json.get("id") or (res_json.get("data") or {}).get("id")
                    else:
                        time.sleep(1.0 * (attempt + 1))
                        continue

                # 2. If call was logged, insert into calls table
                if cid and task["call_status"]:
                    call_payload = {
                        "coupon_id": cid,
                        "caller_id": UPLOADER_ID,
                        "caller_name": CALLER_NAME,
                        "feedback": task["call_status"],
                        "comment": task["call_notes"] or "",
                        "attendee_name": task["name"],
                        "attendee_phone": task["phone"],
                        "region_name": task["region_name"]
                    }
                    c_call_resp = s.post(f"{API_BASE}/calls", headers=HEADERS, json=call_payload, timeout=12)
                    if c_call_resp.status_code == 429:
                        time.sleep(2.0 * (attempt + 1))

                # Rate pacing delay
                time.sleep(0.12)
                return row_id, True, None

            except Exception as e:
                time.sleep(1.0 * (attempt + 1))

        return row_id, False, "Exhausted retries"

    WORKERS = 5
    log(f"Starting execution with {WORKERS} worker threads (polite rate pacing)...")

    with ThreadPoolExecutor(max_workers=WORKERS) as executor:
        futures = {executor.submit(process_one, t): t["row_idx"] for t in tasks}
        for f in as_completed(futures):
            row_id, ok, err = f.result()
            with lock:
                if ok:
                    completed.add(row_id)
                    done_count += 1
                else:
                    log(f"Row {row_id} failed: {err}")

                if done_count % 100 == 0 or done_count == total_tasks:
                    try:
                        with open(CHECKPOINT_PATH, "w") as cf:
                            json.dump(list(completed), cf)
                    except Exception:
                        pass
                    elapsed = time.time() - start_time
                    rate = done_count / elapsed if elapsed > 0 else 0
                    log(f"Progress: {done_count}/{total_tasks} rows processed ({done_count/total_tasks*100:.1f}%) ~ {rate:.1f} rows/s")

    with open(CHECKPOINT_PATH, "w") as cf:
        json.dump(list(completed), cf)

    elapsed_total = time.time() - start_time
    log(f"=== Odili Synchronization Completed in {elapsed_total:.1f}s! Total rows processed: {done_count} ===")

if __name__ == "__main__":
    main()
