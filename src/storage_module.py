import os
import csv
import io
import hashlib
from datetime import datetime
from input_module import infer_importance, infer_hours, infer_key_deliverable

FIELDNAMES = [
    "member", "task", "due_date", "progress", "importance",
    "est_hours", "is_key_deliverable", "evidence_url", "url_status", "verified_by", "memo"
]
NOTIFY_FIELDS = ["timestamp", "team", "target_member", "alert_type", "message"]
RECEIPT_FIELDS = ["team", "receipt_hash"]
ANON_FIELDS = ["eval_date", "team", "responsibility", "collaboration", "communication", "comment"]
META_FIELDS = ["team", "invite_code", "pm_pin"]
ROSTER_FIELDS = ["team", "member_name"]
AUDIT_FIELDS = ["timestamp", "team", "actor_role", "action_type", "target", "detail"]


def _normalize_row(row: dict) -> dict:
    return {
        "member": str(row.get("member", "")).strip(),
        "task": str(row.get("task", "")).strip(),
        "due_date": str(row.get("due_date", "")).strip(),
        "progress": max(0, min(100, int(float(row.get("progress", 0))))),
        "importance": infer_importance(row),
        "est_hours": infer_hours(row),
        "is_key_deliverable": infer_key_deliverable(row),
        "evidence_url": str(row.get("evidence_url", "")).strip(),
        "url_status": str(row.get("url_status", "")).strip(),
        "verified_by": str(row.get("verified_by", "")).strip(),
        "memo": str(row.get("memo", "")).strip(),
    }


def load_records(csv_path: str) -> list:
    if not os.path.exists(csv_path):
        return []
    records = []
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if not row.get("member") or not row.get("task"):
                continue
            records.append(_normalize_row(row))
    return records


def save_records(records: list, csv_path: str):
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for r in records:
            writer.writerow({
                "member": str(r.get("member", "")).strip(),
                "task": str(r.get("task", "")).strip(),
                "due_date": str(r.get("due_date", "")).strip(),
                "progress": int(r.get("progress", 0)),
                "importance": int(r.get("importance", 3)),
                "est_hours": float(r.get("est_hours", 3.0)),
                "is_key_deliverable": "1" if r.get("is_key_deliverable") else "0",
                "evidence_url": str(r.get("evidence_url", "")).strip(),
                "url_status": str(r.get("url_status", "")).strip(),
                "verified_by": str(r.get("verified_by", "")).strip(),
                "memo": str(r.get("memo", "")).strip(),
            })


def parse_uploaded_csv(raw_bytes: bytes) -> list:
    raw = raw_bytes.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(raw))
    records = []
    for row in reader:
        if not row.get("member") or not row.get("task"):
            continue
        records.append(_normalize_row(row))
    return records


def load_csv_rows(csv_path: str) -> list:
    if not os.path.exists(csv_path):
        return []
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def append_csv_row(csv_path: str, fieldnames: list, row_dict: dict):
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    file_exists = os.path.exists(csv_path)
    with open(csv_path, "a", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row_dict)


def hash_pin(raw_pin: str) -> str:
    clean = str(raw_pin).strip()
    if not clean:
        return ""
    return "sha256:" + hashlib.sha256(clean.encode("utf-8")).hexdigest()


def verify_pin(entered: str, stored: str) -> bool:
    if not stored:
        return True
    if stored.startswith("sha256:"):
        return hash_pin(entered) == stored
    return str(entered).strip() == str(stored).strip()


def get_team_security(meta_csv: str, team_label: str) -> dict:
    rows = load_csv_rows(meta_csv)
    for r in reversed(rows):
        if r.get("team") == team_label:
            return {
                "invite_code": str(r.get("invite_code", "")).strip(),
                "pm_pin": str(r.get("pm_pin", "")).strip(),
            }
    return {"invite_code": "", "pm_pin": ""}


def set_team_security(meta_csv: str, team_label: str, invite_code: str, pm_pin: str):
    append_csv_row(
        meta_csv,
        META_FIELDS,
        {
            "team": team_label,
            "invite_code": str(invite_code).strip(),
            "pm_pin": hash_pin(pm_pin) if str(pm_pin).strip() else "",
        },
    )


def get_team_roster(roster_csv: str, team_label: str, records: list) -> list:
    roster_rows = [r for r in load_csv_rows(roster_csv) if r.get("team") == team_label]
    ordered = []
    seen = set()
    for r in roster_rows:
        name = str(r.get("member_name", "")).strip()
        if name and name not in seen:
            seen.add(name)
            ordered.append(name)
    for rec in records:
        name = str(rec.get("member", "")).strip()
        if name and name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered


def add_roster_member(roster_csv: str, team_label: str, member_name: str):
    clean = str(member_name).strip()
    if not clean:
        return
    existing = [
        r for r in load_csv_rows(roster_csv)
        if r.get("team") == team_label and r.get("member_name", "").strip() == clean
    ]
    if not existing:
        append_csv_row(roster_csv, ROSTER_FIELDS, {"team": team_label, "member_name": clean})


def build_eval_receipt_hash(team_label: str, evaluator_name: str, target_name: str) -> str:
    raw = f"{team_label}::{evaluator_name.strip()}::{target_name.strip()}::ANON_RECEIPT_2026".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def log_audit_event(audit_csv: str, team_label: str, actor_role: str, action_type: str, target: str, detail: str):
    append_csv_row(
        audit_csv,
        AUDIT_FIELDS,
        {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "team": team_label,
            "actor_role": actor_role,
            "action_type": action_type,
            "target": target,
            "detail": detail,
        },
    )