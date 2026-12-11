import re
import urllib.request
from datetime import datetime, date


def parse_due_date(due_str: str) -> date:
    clean = str(due_str).strip()
    for fmt in ("%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(clean, fmt).date()
        except ValueError:
            continue
    return date.today()


def validate_task_input(
    member: str,
    task: str,
    due_date_str: str,
    progress: int,
    importance: int = 3,
    est_hours: float = 3.0,
) -> tuple[bool, str]:
    if not str(member).strip():
        return False, "담당자를 선택해 주세요."
    if not str(task).strip():
        return False, "업무명을 입력해 주세요."
    try:
        datetime.strptime(str(due_date_str).strip(), "%Y-%m-%d")
    except ValueError:
        return False, "마감일 형식이 올바르지 않습니다 (YYYY-MM-DD)."
    if not (0 <= int(progress) <= 100):
        return False, "진행률은 0%에서 100% 사이여야 합니다."
    if not (1 <= int(importance) <= 5):
        return False, "업무 중요도는 1점에서 5점 사이여야 합니다."
    if not (0.5 <= float(est_hours) <= 100.0):
        return False, "예상 소요 시간은 0.5시간에서 100시간 사이여야 합니다."
    return True, "유효한 입력입니다."


def infer_importance(row: dict) -> int:
    raw_imp = str(row.get("importance", "")).strip()
    if raw_imp.isdigit():
        return max(1, min(5, int(raw_imp)))
    memo = str(row.get("memo", ""))
    match = re.search(r"가중치\s*(\d)", memo)
    if match:
        return max(1, min(5, int(match.group(1))))
    return 3


def infer_hours(row: dict) -> float:
    raw_h = str(row.get("est_hours", "")).strip()
    try:
        val = float(raw_h)
        if val > 0:
            return round(min(100.0, val), 1)
    except ValueError:
        pass
    memo = str(row.get("memo", ""))
    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:시간|h)", memo, re.IGNORECASE)
    if match:
        return round(max(0.5, min(100.0, float(match.group(1)))), 1)
    return 3.0


def infer_key_deliverable(row: dict) -> bool:
    raw_flag = str(row.get("is_key_deliverable", "")).strip().lower()
    if raw_flag in ("1", "true", "yes", "y", "주요"):
        return True
    if raw_flag in ("0", "false", "no", "n", ""):
        if str(row.get("evidence_url", "")).strip():
            return True
    return False


def parse_verifiers(raw_val: str) -> list:
    if not raw_val:
        return []
    return [x.strip() for x in str(raw_val).split("|") if x.strip()]


def verify_evidence_url(url: str) -> str:
    clean = str(url).strip()
    if not clean:
        return ""
    if not re.match(r"^https?://[^\s/$.?#].[^\s]*$", clean, re.IGNORECASE):
        return "⚠️ URL 형식 오류"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        req = urllib.request.Request(clean, method="HEAD", headers=headers)
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            if 200 <= resp.status < 400:
                return "✅ 접속 확인됨 (품질은 동료 승인 별도)"
    except Exception:
        pass
    try:
        req_get = urllib.request.Request(clean, method="GET", headers={**headers, "Range": "bytes=0-512"})
        with urllib.request.urlopen(req_get, timeout=3.0) as resp:
            if 200 <= resp.status < 400:
                return "✅ 접속 확인됨 (품질은 동료 승인 별도)"
            return f"⚠️ 응답코드 {resp.status}"
    except Exception:
        return "🔗 형식 유효 (접속 미확인)"