import os
import hashlib
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import FancyBboxPatch


def configure_korean_font():
    for path in [
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
    ]:
        if os.path.exists(path):
            fm.fontManager.addfont(path)
            plt.rcParams["font.family"] = fm.FontProperties(fname=path).get_name()
            plt.rcParams["axes.unicode_minus"] = False
            return
    for font in fm.fontManager.ttflist:
        if any(k in font.name for k in ["NanumGothic", "Malgun Gothic", "AppleGothic", "Noto Sans CJK KR"]):
            plt.rcParams["font.family"] = font.name
            plt.rcParams["axes.unicode_minus"] = False
            return
    plt.rcParams["axes.unicode_minus"] = False


configure_korean_font()


def build_alias_map(member_list: list) -> dict:
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return {m: f"팀원 {letters[i] if i < len(letters) else i+1}" for i, m in enumerate(member_list)}


def display_name(real_name: str, privacy_mode: bool, alias_map: dict) -> str:
    return alias_map.get(real_name, "팀원(익명)") if privacy_mode else real_name


def mask_text_names(text: str, privacy_mode: bool, alias_map: dict) -> str:
    if not privacy_mode or not text:
        return text
    masked = text
    for real_n, alias_n in sorted(alias_map.items(), key=lambda x: len(x[0]), reverse=True):
        if real_n:
            masked = masked.replace(real_n, alias_n)
    return masked


def render_system_architecture_diagram():
    configure_korean_font()
    fig, ax = plt.subplots(figsize=(11.5, 4.3))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.5)
    ax.axis("off")

    stage1_body = """• 팀원 명단 1회 사전 등록 (드롭다운)
• 업무·마감일·진행률·중요도·소요시간
• 선택적 산출물 URL & 동료 검증
• 팀원 간편 접속 vs 팀장(PM) 인증
• SHA-256 영수증 분리형 익명 평가"""

    stage2_body = """• 객관적 가중 기여도 점수 산출
  (진행률×중요도×시간×마감×신뢰보정)
• 4대 리스크 감지 (지연·임박·편중·저조)
• 무임승차 주의 플래그(경고 2회+) 판정
• 위변조 방지 감사 로그 자동 기록"""

    stage3_body = """• 기여도 도넛 차트 · 진행률 비교 그래프
• 공식 경고 발송 & 팀장 긴급 업무 이관
• AI 문제 진단 · 업무 재분배 · 회의록
• 최종 정산 보고서 + SHA-256 해시
• 교수·운영자용 다중 팀 통합 관제"""

    stages = [
        (0.25, 0.55, 3.45, 3.35, "#EFF6FF", "#2563EB", "1단계: 사용자 입력 & 권한 분리", stage1_body),
        (4.28, 0.55, 3.45, 3.35, "#F5F3FF", "#7C3AED", "2단계: 분석 · 무결성 핵심 엔진", stage2_body),
        (8.30, 0.55, 3.45, 3.35, "#ECFDF5", "#059669", "3단계: 스마트 시각화 & 대응 출력", stage3_body),
    ]

    for x, y, w, h, fc, ec, title, body in stages:
        box = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.12,rounding_size=0.18",
            facecolor=fc, edgecolor=ec, linewidth=2.0
        )
        ax.add_patch(box)
        ax.text(x + w / 2, y + h - 0.38, title, ha="center", va="center", fontsize=10.5, fontweight="bold", color=ec)
        ax.text(x + 0.16, y + h - 1.75, body, ha="left", va="center", fontsize=8.8, color="#1E293B", linespacing=1.48)

    ax.annotate("", xy=(4.2, 2.22), xytext=(3.78, 2.22), arrowprops=dict(arrowstyle="->", lw=2.3, color="#475569"))
    ax.annotate("", xy=(8.22, 2.22), xytext=(7.8, 2.22), arrowprops=dict(arrowstyle="->", lw=2.3, color="#475569"))
    ax.set_title("<팀플기여도&일정관리> 전체 시스템 구성도 및 데이터 처리 흐름", fontsize=12, fontweight="bold", color="#0F172A", pad=6)
    plt.tight_layout()
    return fig


def render_contribution_donut(d_members: list, shares: list, total_hours: float):
    configure_korean_font()
    fig_pie, ax_pie = plt.subplots(figsize=(5.3, 3.9))
    palette = ["#2563EB", "#10B981", "#F59E0B", "#8B5CF6", "#EC4899", "#06B6D4"][:len(d_members)]
    if sum(shares) > 0:
        _, _, autotexts = ax_pie.pie(
            shares,
            labels=d_members,
            autopct="%1.1f%%",
            startangle=140,
            colors=palette,
            pctdistance=0.76,
            wedgeprops=dict(width=0.46, edgecolor="white", linewidth=2),
            textprops=dict(fontsize=10, fontweight="bold"),
        )
        for at in autotexts:
            at.set_color("white")
            at.set_fontsize(9.2)
        ax_pie.text(0, 0, f"총 {total_hours}h\n기여도 합계\n100%", ha="center", va="center", fontsize=9.2, fontweight="bold", color="#334155")
        ax_pie.set_title("팀원별 객관적 기여도 비율(%)", fontsize=11.5, fontweight="bold", pad=10)
    plt.tight_layout()
    return fig_pie


def render_progress_comparison_bar(d_members: list, avgs: list, shares: list, target_progress: int):
    configure_korean_font()
    fig_bar, ax_bar = plt.subplots(figsize=(6.0, 3.9))
    x = range(len(d_members))
    bars1 = ax_bar.bar([i - 0.18 for i in x], avgs, width=0.35, label="평균 진행률(%)", color="#3B82F6")
    bars2 = ax_bar.bar([i + 0.18 for i in x], shares, width=0.35, label="기여도 비율(%)", color="#10B981")
    ax_bar.axhline(target_progress, color="#EF4444", linestyle="--", linewidth=1.2, label=f"목표({target_progress}%)")
    ax_bar.set_xticks(list(x))
    ax_bar.set_xticklabels(d_members, fontsize=10, fontweight="bold")
    ax_bar.set_ylim(0, 122)
    ax_bar.set_title("팀원별 평균 진행률 vs 기여도 비교", fontsize=11.5, fontweight="bold", pad=10)
    ax_bar.legend(loc="upper right", fontsize=8.5)
    for bar in list(bars1) + list(bars2):
        h = bar.get_height()
        ax_bar.text(bar.get_x() + bar.get_width() / 2, h + 2, f"{h:.1f}%", ha="center", va="bottom", fontsize=8.3)
    plt.tight_layout()
    return fig_bar


def render_task_timeline(enriched_records: list, privacy_mode: bool, alias_map: dict):
    configure_korean_font()
    sorted_tasks = sorted(enriched_records, key=lambda x: x["due_date"], reverse=True)
    labels = [f"[{display_name(r['member'], privacy_mode, alias_map)}] {r['task'][:15]} ({r['due_date'][5:]})" for r in sorted_tasks]
    prog_vals = [r["progress"] for r in sorted_tasks]
    colors = [
        "#10B981" if r["progress"] == 100 else ("#EF4444" if r["days_diff"] < 0 else "#3B82F6")
        for r in sorted_tasks
    ]
    fig_tl, ax_tl = plt.subplots(figsize=(10.5, max(2.6, len(sorted_tasks) * 0.44)))
    bars = ax_tl.barh(labels, prog_vals, color=colors, height=0.55)
    ax_tl.set_xlim(0, 136)
    ax_tl.set_xlabel("진행률 (%) — 초록: 완수 / 파랑: 진행중 / 빨강: 마감 지연")
    for bar, r in zip(bars, sorted_tasks):
        badge = " [동료승인]" if r["is_peer_verified"] else (" [증빙첨부]" if r["has_evidence"] else (" [주요산출물]" if r["is_key_deliverable"] else ""))
        ax_tl.text(
            bar.get_width() + 1.5,
            bar.get_y() + bar.get_height() / 2,
            f"{r['progress']}% | 중요도 {r['importance']}점 · {r['est_hours']}h{badge}",
            va="center",
            fontsize=8.3,
        )
    plt.tight_layout()
    return fig_tl


def build_final_settlement_report(
    team_label: str, metrics: dict, target_pct: int, privacy_mode: bool, alias_map: dict, team_audits: list
) -> str:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    body_lines = [
        f"# [최종 정산 보고서] {team_label}",
        f"- **보고서 생성 일시:** {now_str}",
        f"- **개인정보 보호 모드:** {'활성 (가명 처리: 팀원 A/B/C)' if privacy_mode else '비활성 (실명 표기)'}",
        f"- **기여도 산출 공식:** `진행률(%) × 업무 중요도(1~5점) × 소요 시간(h) × 마감 가중치(완수 1.2x / 정상 1.0x / 지연 0.8x) × 신뢰도 보정(미첨부 1.0x / URL 1.02x / 동료승인 1.05x)`",
        f"- **전체 프로젝트 요약:** 총 업무 {metrics['total_tasks']}건 ({metrics['total_hours']}h) | 전체 평균 진행률 **{metrics['overall_avg']}%** (목표 {target_pct}%) | 전체 마감일 준수율 **{metrics['on_time_rate']}%** | 지연 업무 **{metrics['overdue_count']}건**",
        "",
        "## 1. 팀원별 최종 기여도 및 업무 수행 현황",
        "| 순위 | 팀원 | 담당(완수) | 업무 완료율 | 마감일 준수율 | 투입 공수 | 평균 진행률 | 최종 기여도(%) | 상태 및 경고 |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for idx, m in enumerate(metrics["member_summary"], start=1):
        d_name = display_name(m["member"], privacy_mode, alias_map)
        note_txt = f"{m['risk_badge']} (경고 {m['alert_count']}회)" if m["alert_count"] > 0 or m["penalty_flag"] else m["risk_badge"]
        body_lines.append(
            f"| {idx}위 | {d_name} | {m['task_count']}건({m['completed_count']}건) | {m['completion_rate']}% | {m['on_time_rate']}% | {m['hours_sum']}h | {m['avg_progress']}% | **{m['share_pct']}%** | {note_txt} |"
        )

    body_lines.extend([
        "",
        "## 2. 지연 업무 목록",
    ])
    delayed = [r for r in metrics["enriched_records"] if r["status_code"] == "OVERDUE"]
    if not delayed:
        body_lines.append("- 마감 기한이 경과한 지연 업무가 없습니다.")
    else:
        body_lines.extend([
            "| 담당자 | 업무명 | 마감일 | 지연 일수 | 현재 진행률 | 중요도 |",
            "| :---: | :--- | :---: | :---: | :---: | :---: |",
        ])
        for r in delayed:
            d_name = display_name(r["member"], privacy_mode, alias_map)
            body_lines.append(
                f"| {d_name} | {r['task']} | {r['due_date']} | +{abs(r['days_diff'])}일 | {r['progress']}% | {r['importance']}점 |"
            )

    body_lines.extend([
        "",
        "## 3. 업무별 상세 수행 및 증빙·동료검증 내역",
        "| 담당자 | 업무명 | 마감일 | 진행률 | 중요도 | 소요시간 | 가중 점수 | 증빙·검증 상태 |",
        "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for r in metrics["enriched_records"]:
        d_name = display_name(r["member"], privacy_mode, alias_map)
        if r["is_peer_verified"]:
            v_names = ", ".join([display_name(v, privacy_mode, alias_map) for v in r["verifiers"]])
            ev_txt = f"동료 승인 완료({v_names})"
        elif r["has_evidence"]:
            ev_txt = f"증빙 첨부 ({r['evidence_url']})"
        elif r["is_key_deliverable"]:
            ev_txt = "주요 산출물 (검증 대기)"
        else:
            ev_txt = "일반 업무"
        body_lines.append(
            f"| {d_name} | {r['task']} | {r['due_date']} | {r['progress']}% | {r['importance']}점 | {r['est_hours']}h | {r['weighted_score']}점 | {ev_txt} |"
        )

    body_lines.extend([
        "",
        "## 4. 주요 변경 이력 (위변조 방지 감사 로그)",
        "| 작업 일시 | 권한 | 작업 유형 | 대상 | 변경 내용 |",
        "| :---: | :---: | :---: | :---: | :--- |",
    ])
    if not team_audits:
        body_lines.append("| - | - | - | - | 기록된 변경 이력 없음 |")
    else:
        for au in team_audits[-20:]:
            t_masked = mask_text_names(au.get("target", ""), privacy_mode, alias_map)
            d_masked = mask_text_names(au.get("detail", ""), privacy_mode, alias_map)
            body_lines.append(
                f"| {au.get('timestamp', '')} | {au.get('actor_role', '')} | {au.get('action_type', '')} | {t_masked} | {d_masked} |"
            )

    body_lines.extend([
        "",
        "## 5. 개인정보 보호 및 데이터 열람·보관 정책",
        "- **열람 권한 구분:** 일반 팀원은 소속 팀의 업무·기여도·공식 경고 및 집계된 익명 평가 통계만 열람 가능하며, 팀장(PM)은 팀원 등록·업무 이관·공식 경고 권한을 보유합니다. 교수·운영자는 통합 관제 대시보드를 통해 팀별 요약 지표만 확인합니다.",
        "- **보관 및 비식별화 원칙:** 가명 표기 모드 활성화 시 보고서 및 대시보드 전 영역에서 실명이 가명(`팀원 A/B/C`)으로 치환됩니다. 익명 상호평가는 중복 방지용 단방향 SHA-256 영수증과 평가 점수·의견을 별도 파일에 물리적으로 분리 저장하여 평가자 역추적을 원천 차단합니다.",
    ])

    raw_content = "\n".join(body_lines)
    doc_hash = hashlib.sha256(raw_content.encode("utf-8")).hexdigest().upper()
    body_lines.extend([
        "",
        "---",
        f"- **SHA-256 문서 무결성 확인용 해시:** `{doc_hash}`",
    ])
    return "\n".join(body_lines)


def build_ai_meeting_prompt(
    team_label: str,
    metrics: dict,
    diag: dict,
    target_progress: int,
    privacy_mode: bool,
    alias_map: dict,
) -> str:
    member_lines = "\n".join([
        f"- {display_name(m['member'], privacy_mode, alias_map)}: 평균 진행률 {m['avg_progress']}%, 기여도 {m['share_pct']}%, 완료율 {m['completion_rate']}%, 마감준수율 {m['on_time_rate']}%, 소요시간 {m['hours_sum']}h"
        for m in metrics["member_summary"]
    ])
    risk_lines = "\n".join([f"- {mask_text_names(x, privacy_mode, alias_map)}" for x in diag["issues"]])

    return f"""당신은 대학생 팀 프로젝트를 돕는 스마트 협업 코치입니다.
아래 [{team_label}]의 실시간 분석 데이터를 바탕으로 이번 주 회의 안건과 실행 방안을 작성해 주세요.

[1. 프로젝트 전체 현황]
- 총 업무: {metrics['total_tasks']}건 (총 {metrics['total_hours']}h) | 전체 평균 진행률: {metrics['overall_avg']}% (목표 {target_progress}%)
- 전체 마감일 준수율: {metrics['on_time_rate']}% | 지연 업무: {metrics['overdue_count']}건 | 마감 임박: {metrics['due_soon_count']}건

[2. 팀원별 기여도 및 수행 지표]
{member_lines}

[3. 자동 감지된 문제점 및 위험 요소]
{risk_lines}

[요청 사항]
1. 이번 주 팀 회의에서 논의할 핵심 안건 3가지
2. 업무 편중과 일정 지연을 해소하기 위한 구체적 업무 재분배 방안
3. 진행률이 낮은 팀원에게 부담을 주지 않으면서 협업을 독려하는 카카오톡 메시지 초안 1개"""
