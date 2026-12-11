from datetime import date
from input_module import (
    parse_due_date,
    infer_importance,
    infer_hours,
    infer_key_deliverable,
    parse_verifiers,
)
from storage_module import load_records, load_csv_rows

CONTRIBUTION_CRITERIA = [
    {
        "산출 항목": "1. 업무 진행률 (Progress)",
        "측정 기준 및 범위": "0% ~ 100% (기본 수행도)",
        "가중치 / 보정계수": "0.00 ~ 1.00 (비례 반영)",
        "설계 목적": "실제 업무 진척도를 기본 점수로 반영",
    },
    {
        "산출 항목": "2. 업무 중요도·난이도 (Importance)",
        "측정 기준 및 범위": "1점(단순) ~ 5점(핵심 난이도), 기본 3점",
        "가중치 / 보정계수": "1.0x ~ 5.0x (핵심 비중)",
        "설계 목적": "단순 작업 개수 늘리기 방지 및 난이도 보상",
    },
    {
        "산출 항목": "3. 예상 소요 시간 (Est. Hours)",
        "측정 기준 및 범위": "0.5h ~ 100.0h (기본 3.0h)",
        "가중치 / 보정계수": "실제 투입 공수(h) 비례",
        "설계 목적": "투입 시간과 작업 볼륨 차이를 객관적으로 보정",
    },
    {
        "산출 항목": "4. 마감일 준수 가중치 (Due Weight)",
        "측정 기준 및 범위": "기한 내 완수 / 정상 진행 / 마감 경과 지연",
        "가중치 / 보정계수": "완수 1.2x / 정상 1.0x / 지연 0.8x",
        "설계 목적": "일정 지연에 페널티를 부여하고 기한 엄수 장려",
    },
    {
        "산출 항목": "5. 신뢰도 보정 (Trust Bonus)",
        "측정 기준 및 범위": "증빙 URL 첨부 / 주요 산출물 동료 승인",
        "가중치 / 보정계수": "미첨부 1.0x / URL 1.02x / 동료승인 1.05x",
        "설계 목적": "허위 진행률 입력 방지 (과도한 점수 왜곡 차단)",
    },
]

PLATFORM_COMPARISON = [
    {
        "비교 항목": "기여도 산출 방식",
        "기존 종이 팀원 평가지": "종료 후 주관적 기억·인상에 의존한 사후 채점",
        "기존 협업툴 (Notion·Asana)": "업무·일정 기록만 제공 (정량 기여도 자동 계산 없음)",
        "<팀플기여도&일정관리> (본 시스템)": "진행률·중요도·소요시간·마감준수·동료검증을 통합한 실시간 정량 점수 산출",
    },
    {
        "비교 항목": "무임승차·지연 대응",
        "기존 종이 팀원 평가지": "프로젝트 종료 후 불만 표출만 가능 (사전 예방 불가)",
        "기존 협업툴 (Notion·Asana)": "단순 마감일 표시 위주 (무임승차 경고·이관 기능 부재)",
        "<팀플기여도&일정관리> (본 시스템)": "지연·임박·참여저조 4대 위험 자동 감지 → 공식 경고 발송 및 팀장 긴급 업무 이관",
    },
    {
        "비교 항목": "문제 진단 및 의사결정",
        "기존 종이 팀원 평가지": "개선 가이드 없음",
        "기존 협업툴 (Notion·Asana)": "유료 AI 기능 위주이며 대학 조별과제 맥락 미반영",
        "<팀플기여도&일정관리> (본 시스템)": "데이터 기반 AI 문제 요약, 업무 재분배 추천 및 주간 회의록 프롬프트 자동 생성",
    },
    {
        "비교 항목": "결과 신뢰도 및 무결성",
        "기존 종이 팀원 평가지": "분실·임의 수정 위험 높음",
        "기존 협업툴 (Notion·Asana)": "산출물 증빙 URL 자동 검증 및 정산 보고서 해시 없음",
        "<팀플기여도&일정관리> (본 시스템)": "증빙 URL 접속 검증, 동료 상호 승인, 위변조 방지 감사로그 및 SHA-256 해시 발급",
    },
    {
        "비교 항목": "대학생 사용 편의성",
        "기존 종이 팀원 평가지": "수기 취합 및 엑셀 재입력 번거로움",
        "기존 협업툴 (Notion·Asana)": "초기 템플릿 설계·학습 비용이 높아 단기 팀플에 과도함",
        "<팀플기여도&일정관리> (본 시스템)": "팀원 1회 사전 등록 + 드롭다운 선택 + 진행률 슬라이더만으로 즉시 사용",
    },
]


def get_contribution_criteria() -> list:
    return CONTRIBUTION_CRITERIA


def get_platform_comparison() -> list:
    return PLATFORM_COMPARISON


def calculate_project_metrics(
    records: list,
    alert_counts: dict = None,
    today: date = None,
) -> dict:
    if today is None:
        today = date.today()
    if alert_counts is None:
        alert_counts = {}

    if not records:
        return {
            "total_tasks": 0,
            "overall_avg": 0.0,
            "completed_count": 0,
            "in_progress_count": 0,
            "overdue_count": 0,
            "due_soon_count": 0,
            "on_time_rate": 100.0,
            "total_hours": 0.0,
            "key_deliverable_count": 0,
            "evidence_rate": 0.0,
            "peer_verified_rate": 0.0,
            "member_summary": [],
            "enriched_records": [],
        }

    enriched = []
    member_acc = {}
    total_weighted_score = 0.0
    total_progress = 0
    total_hours = 0.0
    completed_cnt = 0
    overdue_cnt = 0
    due_soon_cnt = 0
    on_time_cnt = 0
    key_deliv_cnt = 0
    evidence_cnt = 0
    peer_verified_cnt = 0

    for idx, r in enumerate(records):
        member = str(r.get("member", "")).strip()
        task = str(r.get("task", "")).strip()
        due_str = str(r.get("due_date", "")).strip()
        progress = max(0, min(100, int(float(r.get("progress", 0)))))
        importance = infer_importance(r)
        est_hours = infer_hours(r)
        is_key = infer_key_deliverable(r)
        evidence_url = str(r.get("evidence_url", "")).strip()
        verifiers = parse_verifiers(r.get("verified_by", ""))
        url_status = str(r.get("url_status", "")).strip()
        memo = str(r.get("memo", "")).strip()

        due_dt = parse_due_date(due_str)
        days_diff = (due_dt - today).days

        if progress == 100:
            due_weight = 1.2
            status_code = "DONE"
            status_label = "완수 (1.2x)"
            completed_cnt += 1
            on_time_cnt += 1
            is_on_time = True
        elif days_diff < 0:
            due_weight = 0.8
            status_code = "OVERDUE"
            status_label = f"지연 D+{abs(days_diff)} (0.8x)"
            overdue_cnt += 1
            is_on_time = False
        elif days_diff <= 3:
            due_weight = 1.0
            status_code = "SOON"
            status_label = f"임박 D-{days_diff} (1.0x)"
            due_soon_cnt += 1
            on_time_cnt += 1
            is_on_time = True
        else:
            due_weight = 1.0
            status_code = "ACTIVE"
            status_label = f"정상 D-{days_diff} (1.0x)"
            on_time_cnt += 1
            is_on_time = True

        has_evidence = bool(evidence_url and (evidence_url.startswith("http") or len(evidence_url) >= 4))
        is_peer_verified = len(verifiers) >= 1

        if is_key or has_evidence:
            key_deliv_cnt += 1
        if has_evidence:
            evidence_cnt += 1
        if is_peer_verified:
            peer_verified_cnt += 1

        if is_peer_verified:
            trust_bonus = 1.05
        elif has_evidence:
            trust_bonus = 1.02
        else:
            trust_bonus = 1.0

        w_score = round(progress * importance * est_hours * due_weight * trust_bonus, 1)
        total_weighted_score += w_score
        total_progress += progress
        total_hours += est_hours

        enriched.append({
            "index": idx,
            "member": member,
            "task": task,
            "due_date": due_str,
            "progress": progress,
            "importance": importance,
            "est_hours": est_hours,
            "is_key_deliverable": is_key or has_evidence,
            "evidence_url": evidence_url,
            "has_evidence": has_evidence,
            "verifiers": verifiers,
            "is_peer_verified": is_peer_verified,
            "url_status": url_status,
            "trust_bonus": trust_bonus,
            "due_weight": due_weight,
            "weighted_score": w_score,
            "status_code": status_code,
            "status_label": status_label,
            "days_diff": days_diff,
            "is_on_time": is_on_time,
            "memo": memo,
        })

        if member not in member_acc:
            member_acc[member] = {
                "member": member,
                "task_count": 0,
                "completed_count": 0,
                "overdue_count": 0,
                "on_time_count": 0,
                "key_count": 0,
                "evidence_count": 0,
                "verified_count": 0,
                "hours_sum": 0.0,
                "progress_sum": 0,
                "importance_sum": 0,
                "weighted_score": 0.0,
            }
        member_acc[member]["task_count"] += 1
        if progress == 100:
            member_acc[member]["completed_count"] += 1
        if not is_on_time:
            member_acc[member]["overdue_count"] += 1
        else:
            member_acc[member]["on_time_count"] += 1
        if is_key or has_evidence:
            member_acc[member]["key_count"] += 1
        if has_evidence:
            member_acc[member]["evidence_count"] += 1
        if is_peer_verified:
            member_acc[member]["verified_count"] += 1
        member_acc[member]["hours_sum"] += est_hours
        member_acc[member]["progress_sum"] += progress
        member_acc[member]["importance_sum"] += importance
        member_acc[member]["weighted_score"] += w_score

    overall_avg = round(total_progress / len(records), 1)
    in_progress_cnt = len(records) - completed_cnt - overdue_cnt
    on_time_rate = round(on_time_cnt / len(records) * 100, 1)
    denom_key = key_deliv_cnt if key_deliv_cnt > 0 else len(records)
    evidence_rate = round(evidence_cnt / denom_key * 100, 1) if key_deliv_cnt > 0 else 0.0
    peer_verified_rate = round(peer_verified_cnt / denom_key * 100, 1) if key_deliv_cnt > 0 else 0.0

    member_summary = []
    for m, d in member_acc.items():
        tc = d["task_count"]
        avg_p = round(d["progress_sum"] / tc, 1)
        completion_rate = round(d["completed_count"] / tc * 100, 1)
        member_on_time_rate = round(d["on_time_count"] / tc * 100, 1)
        avg_imp = round(d["importance_sum"] / tc, 1)
        h_sum = round(d["hours_sum"], 1)
        w_sum = round(d["weighted_score"], 1)
        share_pct = round((w_sum / total_weighted_score * 100), 1) if total_weighted_score > 0 else 0.0
        hours_share_pct = round((h_sum / total_hours * 100), 1) if total_hours > 0 else 0.0

        alerts = int(alert_counts.get(m, 0))
        is_low = avg_p < (overall_avg / 2.0)
        penalty_flag = alerts >= 2 or (is_low and d["overdue_count"] >= 1)

        if penalty_flag:
            risk_badge = "🚨 무임승차 주의"
        elif is_low or d["overdue_count"] >= 1 or alerts == 1:
            risk_badge = "⚠️ 일정·참여 주의"
        else:
            risk_badge = "✅ 정상 참여"

        member_summary.append({
            "member": m,
            "task_count": tc,
            "completed_count": d["completed_count"],
            "overdue_count": d["overdue_count"],
            "completion_rate": completion_rate,
            "on_time_rate": member_on_time_rate,
            "key_count": d["key_count"],
            "evidence_count": d["evidence_count"],
            "verified_count": d["verified_count"],
            "hours_sum": h_sum,
            "hours_share_pct": hours_share_pct,
            "avg_progress": avg_p,
            "avg_importance": avg_imp,
            "weighted_score": w_sum,
            "share_pct": share_pct,
            "alert_count": alerts,
            "is_low": is_low,
            "penalty_flag": penalty_flag,
            "risk_badge": risk_badge,
        })

    if member_summary and sum(x["share_pct"] for x in member_summary) > 0:
        member_summary.sort(key=lambda x: x["share_pct"], reverse=True)
        diff = round(100.0 - sum(x["share_pct"] for x in member_summary), 1)
        member_summary[0]["share_pct"] = round(member_summary[0]["share_pct"] + diff, 1)

    return {
        "total_tasks": len(records),
        "overall_avg": overall_avg,
        "completed_count": completed_cnt,
        "in_progress_count": in_progress_cnt,
        "overdue_count": overdue_cnt,
        "due_soon_count": due_soon_cnt,
        "on_time_rate": on_time_rate,
        "total_hours": round(total_hours, 1),
        "key_deliverable_count": key_deliv_cnt,
        "evidence_rate": evidence_rate,
        "peer_verified_rate": peer_verified_rate,
        "member_summary": member_summary,
        "enriched_records": enriched,
    }


def generate_smart_diagnosis(metrics: dict, target_progress: int = 80) -> dict:
    issues = []
    recommendations = []
    redistribution_tips = []

    members = metrics.get("member_summary", [])
    enriched = metrics.get("enriched_records", [])
    overall_avg = metrics.get("overall_avg", 0.0)
    overdue_cnt = metrics.get("overdue_count", 0)
    due_soon_cnt = metrics.get("due_soon_count", 0)

    if overall_avg < target_progress:
        gap = round(target_progress - overall_avg, 1)
        issues.append(f"팀 전체 평균 진행률({overall_avg}%)이 목표 기준({target_progress}%) 대비 {gap}%p 부족합니다.")
        recommendations.append("금주 회의에서 마감 임박·지연 업무의 중간 점검 체크포인트를 설정하고, 세부 산출물 범위를 우선순위별로 조정하세요.")

    if overdue_cnt > 0:
        overdue_tasks = [r for r in enriched if r["status_code"] == "OVERDUE"]
        sample_names = ", ".join([f"{r['member']}('{r['task']}')" for r in overdue_tasks[:3]])
        issues.append(f"마감 기한이 경과한 지연 업무가 총 {overdue_cnt}건 감지되었습니다 ({sample_names}).")
        recommendations.append("지연 업무 담당자와 즉시 진행 장애 요인을 점검하고, 48시간 내 완료가 어려울 경우 팀장 권한으로 부분 업무 분할·이관을 실행하세요.")

    if due_soon_cnt > 0:
        issues.append(f"3일 이내 마감 예정(D-3 임박) 업무가 {due_soon_cnt}건 대기 중입니다.")
        recommendations.append("마감 임박 주요 산출물은 제출 24시간 전까지 초안을 공유하여 동료 상호 승인을 완료하도록 일정을 앞당기세요.")

    if len(members) >= 2:
        top_m = members[0]
        bottom_m = members[-1]
        share_gap = round(top_m["share_pct"] - bottom_m["share_pct"], 1)
        equal_share = round(100.0 / len(members), 1)

        if top_m["hours_share_pct"] >= equal_share * 1.45 or share_gap >= 25.0:
            issues.append(
                f"특정 팀원 업무 편중 및 기여도 격차 발생: 최고 기여자({top_m['member']}, {top_m['share_pct']}% · {top_m['hours_sum']}h)와 "
                f"최저 기여자({bottom_m['member']}, {bottom_m['share_pct']}% · {bottom_m['hours_sum']}h) 간 지분 격차가 {share_gap}%p입니다."
            )
            recommendations.append(
                f"'{top_m['member']}' 팀원에게 집중된 후속 작업(자료 취합·발표 준비 등)의 일부를 상대적으로 여유가 있는 '{bottom_m['member']}' 팀원에게 재배분하여 번아웃과 무임승차를 동시에 예방하세요."
            )

            transferable = [
                r for r in enriched
                if r["member"] == top_m["member"] and r["progress"] < 70
            ]
            if transferable:
                cand = transferable[0]
                redistribution_tips.append(
                    f"추천 이관 후보: [{top_m['member']}]의 미완료 업무 '{cand['task']}' (진행률 {cand['progress']}%, {cand['est_hours']}h) → [{bottom_m['member']}]에게 분할 또는 이관 검토"
                )
            else:
                redistribution_tips.append(
                    f"신규 배분 권고: 향후 추가되는 발표 대본·최종 검수 태스크는 [{bottom_m['member']}] 팀원에게 우선 할당하는 것을 권장합니다."
                )

        low_members = [m for m in members if m["is_low"]]
        for lm in low_members:
            issues.append(f"참여 저조 위험: '{lm['member']}' 팀원의 평균 진행률({lm['avg_progress']}%)이 팀 평균의 절반({overall_avg/2:.1f}%) 미만입니다.")

    if not issues:
        issues.append("현재 심각한 일정 지연이나 심각한 기여도 불균형 징후가 발견되지 않았습니다.")
        recommendations.append("현재의 업무 분담과 진행 속도를 유지하면서, 주요 산출물(PPT·보고서)에 증빙 링크를 첨부해 동료 상호 승인을 진행하세요.")
        redistribution_tips.append("현재 팀원 간 업무 배분이 양호하여 즉각적인 업무 이관이 필요하지 않습니다.")

    return {
        "issues": issues,
        "recommendations": recommendations,
        "redistribution_tips": redistribution_tips,
    }


def collect_multi_team_overview(team_files_map: dict, notify_csv: str) -> list:
    all_notifications = load_csv_rows(notify_csv)
    overview = []
    for label, path in team_files_map.items():
        recs = load_records(path)
        t_notifs = [n for n in all_notifications if n.get("team") == label]
        a_counts = {}
        for n in t_notifs:
            tm = n.get("target_member", "").strip()
            if tm:
                a_counts[tm] = a_counts.get(tm, 0) + 1
        m = calculate_project_metrics(recs, alert_counts=a_counts)
        overview.append({
            "팀 프로젝트명": label,
            "참여 인원": f"{len(m['member_summary'])}명",
            "총 업무(완수)": f"{m['total_tasks']}건({m['completed_count']}건)",
            "팀 평균 진행률": f"{m['overall_avg']}%",
            "마감일 준수율": f"{m['on_time_rate']}%",
            "지연 업무 건수": f"{m['overdue_count']}건",
            "동료 검증률": f"{m['peer_verified_rate']}%",
            "경고 누적 현황": f"{len(t_notifs)}회",
        })
    return overview