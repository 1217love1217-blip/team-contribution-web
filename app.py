import os
import sys
from datetime import datetime, date, timedelta

import streamlit as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from input_module import validate_task_input, verify_evidence_url, parse_verifiers
from storage_module import (
    load_records,
    save_records,
    parse_uploaded_csv,
    load_csv_rows,
    append_csv_row,
    get_team_security,
    set_team_security,
    verify_pin,
    get_team_roster,
    add_roster_member,
    build_eval_receipt_hash,
    log_audit_event,
    NOTIFY_FIELDS,
    RECEIPT_FIELDS,
    ANON_FIELDS,
)
from analysis_module import (
    get_contribution_criteria,
    get_platform_comparison,
    calculate_project_metrics,
    generate_smart_diagnosis,
    collect_multi_team_overview,
)
from report_module import (
    build_alias_map,
    display_name,
    mask_text_names,
    render_system_architecture_diagram,
    render_contribution_donut,
    render_progress_comparison_bar,
    render_task_timeline,
    build_final_settlement_report,
    build_ai_meeting_prompt,
)

for font_name in ["Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR", "DejaVu Sans"]:
    if any(font_name in f.name for f in fm.fontManager.ttflist):
        plt.rcParams["font.family"] = font_name
        break
plt.rcParams["axes.unicode_minus"] = False

st.set_page_config(
    page_title="팀플기여도&일정관리 | 스마트 협업 플랫폼",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.3rem; padding-bottom: 2.2rem; max-width: 1220px; }
    .hero-card {
        background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%);
        color: #FFFFFF;
        padding: 1.25rem 1.45rem;
        border-radius: 14px;
        margin-bottom: 1rem;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.14);
    }
    .hero-card h2 { margin: 0 0 0.35rem 0; font-size: 1.42rem; color: #FFFFFF; }
    .hero-card p { margin: 0; font-size: 0.94rem; color: #DBEAFE; line-height: 1.5; }
    .formula-box {
        background-color: #F8FAFC;
        border-left: 4px solid #2563EB;
        border-radius: 8px;
        padding: 0.9rem 1.1rem;
        margin: 0.6rem 0 0.9rem 0;
        font-size: 0.92rem;
    }
    @media (max-width: 768px) {
        .block-container { padding-left: 0.7rem; padding-right: 0.7rem; }
        .hero-card h2 { font-size: 1.18rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
TEAMS_DIR = os.path.join(DATA_DIR, "teams")
DEFAULT_CSV = os.path.join(DATA_DIR, "study_log.csv")
NOTIFY_CSV = os.path.join(DATA_DIR, "notifications.csv")
RECEIPT_CSV = os.path.join(DATA_DIR, "eval_receipts.csv")
ANON_EVAL_CSV = os.path.join(DATA_DIR, "anonymous_eval.csv")
TEAM_META_CSV = os.path.join(DATA_DIR, "team_meta.csv")
ROSTER_CSV = os.path.join(DATA_DIR, "team_roster.csv")
AUDIT_CSV = os.path.join(DATA_DIR, "audit_log.csv")

os.makedirs(TEAMS_DIR, exist_ok=True)


def init_default_sample_if_missing():
    if os.path.exists(DEFAULT_CSV):
        return
    today = date.today()
    sample_rows = [
        {
            "member": "김민수",
            "task": "시장 현황 및 선행 사례 데이터 수집",
            "due_date": (today - timedelta(days=2)).strftime("%Y-%m-%d"),
            "progress": 100,
            "importance": 4,
            "est_hours": 4.0,
            "is_key_deliverable": True,
            "evidence_url": "https://github.com",
            "url_status": "✅ 접속 확인됨 (품질은 동료 승인 별도)",
            "verified_by": "이지은",
            "memo": "1차 리서치 완료 및 공유",
        },
        {
            "member": "이지은",
            "task": "핵심 알고리즘 설계 및 분석 보고서 초안",
            "due_date": (today + timedelta(days=2)).strftime("%Y-%m-%d"),
            "progress": 70,
            "importance": 5,
            "est_hours": 6.0,
            "is_key_deliverable": True,
            "evidence_url": "https://notion.so",
            "url_status": "✅ 접속 확인됨 (품질은 동료 승인 별도)",
            "verified_by": "",
            "memo": "본문 70% 작성 완료",
        },
        {
            "member": "박수빈",
            "task": "발표용 PPT 초안 레이아웃 구성",
            "due_date": (today - timedelta(days=1)).strftime("%Y-%m-%d"),
            "progress": 25,
            "importance": 4,
            "est_hours": 4.0,
            "is_key_deliverable": True,
            "evidence_url": "",
            "url_status": "",
            "verified_by": "",
            "memo": "템플릿 선정 지연",
        },
        {
            "member": "최현우",
            "task": "참고문헌 정리 및 설문 문항 검수",
            "due_date": (today + timedelta(days=5)).strftime("%Y-%m-%d"),
            "progress": 50,
            "importance": 3,
            "est_hours": 3.0,
            "is_key_deliverable": False,
            "evidence_url": "",
            "url_status": "",
            "verified_by": "",
            "memo": "정상 진행 중",
        },
    ]
    save_records(sample_rows, DEFAULT_CSV)


init_default_sample_if_missing()

team_files = {"기본 프로젝트 (조별과제)": DEFAULT_CSV}
for fname in sorted(os.listdir(TEAMS_DIR)):
    if fname.endswith(".csv"):
        team_files[f"팀: {fname[:-4]}"] = os.path.join(TEAMS_DIR, fname)

if "unlocked_teams" not in st.session_state:
    st.session_state["unlocked_teams"] = set()
if "pm_unlocked_teams" not in st.session_state:
    st.session_state["pm_unlocked_teams"] = set()

with st.sidebar:
    st.title("📊 팀플기여도&일정관리")
    st.caption("대학생 스마트 협업 · 공정 기여도 플랫폼")

    selected_team_label = st.selectbox("1. 프로젝트 팀 선택", list(team_files.keys()))
    active_csv = team_files[selected_team_label]

    with st.expander("➕ 새 팀 프로젝트 개설", expanded=False):
        new_team_name = st.text_input("팀명", placeholder="예: 경영전략_3조")
        new_members_raw = st.text_input(
            "팀원 명단 사전 등록 (쉼표 구분)",
            placeholder="예: 김민수, 이지은, 박수빈, 최현우",
            help="최초 1회만 등록하면 업무 배정 시 드롭다운에서 바로 선택할 수 있습니다.",
        )
        new_invite_code = st.text_input("팀 참여 코드 (선택)", placeholder="미입력 시 누구나 바로 접속")
        new_pm_pin = st.text_input("팀장(PM) 관리자 PIN (선택)", type="password", placeholder="예: 1234")
        if st.button("새 팀 생성", use_container_width=True):
            safe_name = "".join(c for c in new_team_name.strip() if c.isalnum() or c in ("_", "-", " ")).strip()
            if not safe_name:
                st.warning("올바른 팀명을 입력해 주세요.")
            else:
                new_path = os.path.join(TEAMS_DIR, f"{safe_name}.csv")
                new_label = f"팀: {safe_name}"
                if not os.path.exists(new_path):
                    save_records([], new_path)
                set_team_security(TEAM_META_CSV, new_label, new_invite_code, new_pm_pin)
                parsed_members = [m.strip() for m in new_members_raw.split(",") if m.strip()]
                for m_name in parsed_members:
                    add_roster_member(ROSTER_CSV, new_label, m_name)
                log_audit_event(
                    AUDIT_CSV,
                    new_label,
                    "팀장(PM)",
                    "팀 생성",
                    new_label,
                    f"팀 개설 및 초기 팀원 {len(parsed_members)}명 등록",
                )
                st.success(f"'{safe_name}' 팀이 생성되었습니다!")
                st.rerun()

    st.divider()

    sec_info = get_team_security(TEAM_META_CSV, selected_team_label)
    team_locked = bool(sec_info["invite_code"]) and (selected_team_label not in st.session_state["unlocked_teams"])

    st.subheader("2. 역할별 권한 및 접속")
    role_choice = st.radio(
        "접속 역할 선택",
        ["일반 팀원", "팀장(PM)"],
        horizontal=True,
        help="일반 팀원은 별도 인증 없이 간편하게 업무를 등록·수정하고, 팀장은 관리자 PIN으로 권한을 획득합니다.",
    )
    is_pm = False
    if role_choice == "팀장(PM)":
        if not sec_info["pm_pin"]:
            is_pm = True
            st.caption("🔓 관리자 PIN이 설정되지 않은 팀입니다. (팀장 권한 활성)")
        elif selected_team_label in st.session_state["pm_unlocked_teams"]:
            is_pm = True
            st.success("✅ 팀장(PM) 관리자 인증 완료")
        else:
            entered_pin = st.text_input("팀장(PM) PIN 입력", type="password", key="pm_pin_input")
            if st.button("팀장 인증", use_container_width=True):
                if verify_pin(entered_pin, sec_info["pm_pin"]):
                    st.session_state["pm_unlocked_teams"].add(selected_team_label)
                    st.rerun()
                else:
                    st.error("팀장 PIN이 일치하지 않습니다.")

    privacy_mode = st.toggle(
        "🔒 가명 표기 모드 (팀원 A/B/C)",
        value=False,
        help="발표 시연이나 외부 공유 시 팀원 실명을 가명(팀원 A, 팀원 B...)으로 보호합니다.",
    )
    target_progress = st.slider("목표 평균 진행률 (%)", 50, 100, 80, step=5)

    with st.expander("📂 CSV 데이터 가져오기 / 내보내기", expanded=False):
        up_file = st.file_uploader("기존 팀플 CSV 업로드", type=["csv"])
        if up_file is not None and st.button("업로드 데이터 적용", use_container_width=True):
            try:
                parsed = parse_uploaded_csv(up_file.getvalue())
                if not parsed:
                    st.error("유효한 업무 행이 없습니다. (member, task 열 확인)")
                else:
                    save_records(parsed, active_csv)
                    for r in parsed:
                        add_roster_member(ROSTER_CSV, selected_team_label, r["member"])
                    log_audit_event(
                        AUDIT_CSV,
                        selected_team_label,
                        "팀장(PM)" if is_pm else "일반 팀원",
                        "데이터 업로드",
                        selected_team_label,
                        f"CSV {len(parsed)}건 일괄 반영",
                    )
                    st.success(f"{len(parsed)}건의 업무 데이터를 불러왔습니다.")
                    st.rerun()
            except Exception as exc:
                st.error(f"CSV 파싱 오류: {exc}")

        if os.path.exists(active_csv):
            with open(active_csv, "rb") as f_dl:
                st.download_button(
                    "현재 팀 CSV 다운로드",
                    data=f_dl.read(),
                    file_name=os.path.basename(active_csv),
                    mime="text/csv",
                    use_container_width=True,
                )

if team_locked:
    st.markdown(
        f"""
        <div class="hero-card">
            <h2>🔐 [{selected_team_label}] 팀 참여 코드 확인</h2>
            <p>이 워크스페이스는 팀 참여 코드로 보호되어 있습니다. 팀원에게 공유받은 참여 코드를 입력해 주세요.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    code_input = st.text_input("팀 참여 코드", type="password", placeholder="참여 코드 입력")
    if st.button("팀 워크스페이스 입장", type="primary"):
        if code_input.strip() == sec_info["invite_code"]:
            st.session_state["unlocked_teams"].add(selected_team_label)
            st.rerun()
        else:
            st.error("참여 코드가 올바르지 않습니다.")
    st.stop()

records = load_records(active_csv)
roster = get_team_roster(ROSTER_CSV, selected_team_label, records)
for m_name in roster:
    add_roster_member(ROSTER_CSV, selected_team_label, m_name)

alias_map = build_alias_map(roster)
all_notifications = load_csv_rows(NOTIFY_CSV)
team_notifications = [n for n in all_notifications if n.get("team") == selected_team_label]
alert_counts = {}
for n in team_notifications:
    tm = n.get("target_member", "").strip()
    if tm:
        alert_counts[tm] = alert_counts.get(tm, 0) + 1

metrics = calculate_project_metrics(records, alert_counts=alert_counts)
diag = generate_smart_diagnosis(metrics, target_progress=target_progress)

role_badge_txt = "👑 팀장(PM) 모드" if is_pm else "🙋 일반 팀원 모드"
privacy_badge_txt = " · 🔒 가명 보호 활성" if privacy_mode else ""
st.markdown(
    f"""
    <div class="hero-card">
        <h2>📊 &lt;팀플기여도&amp;일정관리&gt; 스마트 협업 대시보드</h2>
        <p>현재 팀: <b>{selected_team_label}</b> · 등록 팀원: <b>{len(roster)}명</b> · 접속 권한: <b>{role_badge_txt}{privacy_badge_txt}</b></p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.expander("🧭 시스템 소개 · 기존 툴 대비 차별성 · 기여도 산출 기준 · 전체 시스템 구성도", expanded=False):
    g_tab1, g_tab2, g_tab3 = st.tabs([
        "🏆 기존 협업툴 대비 차별성 비교",
        "📐 기여도 산출 공식 및 투명 기준",
        "🏗️ 전체 시스템 구성도 및 데이터 흐름",
    ])
    with g_tab1:
        st.caption("기존 종이 평가지 및 범용 협업툴(Notion·Asana)과 비교한 대학생 팀 프로젝트 특화 경쟁력입니다.")
        st.dataframe(get_platform_comparison(), use_container_width=True, hide_index=True)

    with g_tab2:
        st.markdown(
            """
            <div class="formula-box">
            <b>📌 객관적 기여도 점수 산출 공식</b><br>
            <code>개인 업무 점수 = 진행률(%) × 업무 중요도(1~5점) × 예상 소요시간(h) × 마감 준수 가중치 × 신뢰도 보정계수</code><br>
            <code>최종 기여도 비율(%) = (개인 업무 점수 합계 ÷ 팀 전체 업무 점수 합계) × 100</code>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.dataframe(get_contribution_criteria(), use_container_width=True, hide_index=True)
        st.info(
            "💡 **산출 예시:** 중요도 4점 · 예상 5시간 업무를 기한 내 100% 완료(1.2x)하고 동료 승인(1.05x)을 받은 경우 → "
            "`100 × 4 × 5.0 × 1.2 × 1.05 = 2,520.0점`이 부여되며, 팀 전체 합계 대비 비율(%)로 공정하게 환산됩니다."
        )

    with g_tab3:
        st.caption("사용자 입력부터 데이터 분석·무결성 검증·시각화 및 AI 대응까지 이어지는 전체 시스템 구조입니다.")
        fig_arch = render_system_architecture_diagram()
        st.pyplot(fig_arch)
        plt.close(fig_arch)

tab_dash, tab_tasks, tab_members, tab_ai, tab_report = st.tabs([
    "📊 메인 대시보드",
    "📝 업무 등록 및 관리",
    "👥 팀원 분석 & 위험 알림",
    "🤖 AI 분석 & 개선 제안",
    "📑 최종 보고서 & 선택 기능",
])

with tab_dash:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("팀 전체 평균 진행률", f"{metrics['overall_avg']}%", f"목표 {target_progress}% 대비 {metrics['overall_avg'] - target_progress:+.1f}%p")
    c2.metric("전체 마감일 준수율", f"{metrics['on_time_rate']}%", f"완수 {metrics['completed_count']} / {metrics['total_tasks']}건")
    c3.metric("일정 지연 업무", f"{metrics['overdue_count']}건", "즉시 점검 필요" if metrics["overdue_count"] > 0 else "지연 없음", delta_color="inverse")
    c4.metric("마감 임박 (D-3 이내)", f"{metrics['due_soon_count']}건", "우선 처리 권장" if metrics["due_soon_count"] > 0 else "여유 양호", delta_color="off")
    c5.metric("주요 산출물 동료검증률", f"{metrics['peer_verified_rate']}%", f"증빙 첨부율 {metrics['evidence_rate']}%")

    st.subheader("🚨 프로젝트 위험 현황 요약")
    risk_cols = st.columns(2)
    with risk_cols[0]:
        if metrics["overall_avg"] < target_progress:
            st.error(f"📉 **팀 전체 진행률 저조 경고:** 현재 평균 진행률({metrics['overall_avg']}%)이 목표치({target_progress}%)에 미달합니다.")
        else:
            st.success(f"📈 **팀 진행률 양호:** 현재 평균 진행률({metrics['overall_avg']}%)이 목표치({target_progress}%)를 달성했습니다.")

        if metrics["overdue_count"] > 0:
            st.error(f"⏰ **일정 지연 경고:** 마감일이 지난 미완료 업무가 **{metrics['overdue_count']}건** 있습니다.")
        else:
            st.success("✅ **일정 지연 없음:** 모든 업무가 마감 기한 내에 진행되고 있습니다.")

    with risk_cols[1]:
        if metrics["due_soon_count"] > 0:
            st.warning(f"🔔 **마감 임박 경고:** 3일 이내 마감 예정인 업무가 **{metrics['due_soon_count']}건** 있습니다.")
        else:
            st.info("🗓️ **마감 임박 업무 없음:** D-3 이내 급한 마감 건이 없습니다.")

        low_list = [m for m in metrics["member_summary"] if m["is_low"] or m["penalty_flag"]]
        if low_list:
            names_str = ", ".join([display_name(m["member"], privacy_mode, alias_map) for m in low_list])
            st.error(f"⚖️ **기여도 불균형·참여 저조 경고:** `{names_str}` 팀원의 참여도가 팀 평균 대비 현저히 낮습니다.")
        else:
            st.success("🤝 **기여도 균형 양호:** 특정 팀원의 극단적 참여 저조가 감지되지 않았습니다.")

    if not records:
        st.info("등록된 업무가 없습니다. [📝 업무 등록 및 관리] 탭에서 첫 업무를 등록해 보세요.")
    else:
        st.subheader("📈 팀원별 기여도 비율 및 진행률 시각화")
        chart_c1, chart_c2 = st.columns(2)
        d_members = [display_name(m["member"], privacy_mode, alias_map) for m in metrics["member_summary"]]
        shares = [m["share_pct"] for m in metrics["member_summary"]]
        avgs = [m["avg_progress"] for m in metrics["member_summary"]]

        with chart_c1:
            fig_pie = render_contribution_donut(d_members, shares, metrics["total_hours"])
            st.pyplot(fig_pie)
            plt.close(fig_pie)

        with chart_c2:
            fig_bar = render_progress_comparison_bar(d_members, avgs, shares, target_progress)
            st.pyplot(fig_bar)
            plt.close(fig_bar)

        st.subheader("📅 업무별 진행 현황 및 마감 타임라인")
        fig_tl = render_task_timeline(metrics["enriched_records"], privacy_mode, alias_map)
        st.pyplot(fig_tl)
        plt.close(fig_tl)

with tab_tasks:
    st.subheader("👥 팀원 명단 관리 (1회 사전 등록 · 드롭다운 표준화)")
    r_col1, r_col2 = st.columns([3, 1])
    with r_col1:
        masked_roster = [display_name(m, privacy_mode, alias_map) for m in roster]
        st.write("**현재 등록된 팀원:** " + (", ".join([f"`{x}`" for x in masked_roster]) if masked_roster else "등록된 팀원 없음"))
    with r_col2:
        if is_pm or not roster:
            with st.popover("➕ 팀원 추가"):
                add_m_input = st.text_input("새 팀원 이름", placeholder="예: 정다은", key="add_roster_inp")
                if st.button("명단 등록", key="btn_add_roster", use_container_width=True):
                    clean_m = add_m_input.strip()
                    if not clean_m:
                        st.warning("이름을 입력해 주세요.")
                    elif clean_m in roster:
                        st.info("이미 등록된 팀원입니다.")
                    else:
                        add_roster_member(ROSTER_CSV, selected_team_label, clean_m)
                        log_audit_event(AUDIT_CSV, selected_team_label, "팀장(PM)" if is_pm else "일반 팀원", "팀원 등록", clean_m, "팀원 명단 사전 등록")
                        st.success(f"'{clean_m}' 팀원이 등록되었습니다.")
                        st.rerun()

    st.divider()
    st.subheader("➕ 새 업무 간편 등록")
    if not roster:
        st.warning("먼저 위에서 팀원 명단을 1명 이상 등록해 주세요.")
    else:
        with st.form("add_task_form", clear_on_submit=True):
            f_c1, f_c2, f_c3 = st.columns([1.1, 1.8, 1.1])
            with f_c1:
                assignee_idx = st.selectbox(
                    "담당자 선택 (드롭다운)",
                    range(len(roster)),
                    format_func=lambda i: display_name(roster[i], privacy_mode, alias_map),
                )
            with f_c2:
                task_name = st.text_input("업무명", placeholder="예: 최종 발표 PPT 제작")
            with f_c3:
                due_date_val = st.date_input("마감일", value=date.today() + timedelta(days=3))

            init_prog = st.slider("현재 진행률 (%)", 0, 100, 0, step=5)

            with st.expander("⚙️ 선택 옵션 (중요도 · 예상 시간 · 주요 산출물 증빙 URL)", expanded=False):
                opt_c1, opt_c2, opt_c3 = st.columns([1, 1, 1.2])
                with opt_c1:
                    imp_val = st.select_slider("업무 중요도·난이도", options=[1, 2, 3, 4, 5], value=3)
                with opt_c2:
                    hours_val = st.number_input("예상 소요 시간 (시간)", min_value=0.5, max_value=100.0, value=3.0, step=0.5)
                with opt_c3:
                    key_deliv = st.checkbox(
                        "📌 주요 산출물 (PPT·보고서 등 동료 승인 대상)",
                        value=False,
                        help="일반 업무는 체크하지 않아도 되며, 중요한 산출물에만 선택적으로 동료 검증을 활성화합니다.",
                    )
                ev_url = st.text_input("결과물 증빙 URL (선택)", placeholder="https://docs.google.com/... 또는 GitHub/Notion 링크")
                memo_val = st.text_input("간단 메모 (선택)", placeholder="진행 참고 사항")

            submitted = st.form_submit_button("✅ 업무 등록하기", type="primary", use_container_width=True)
            if submitted:
                chosen_member = roster[assignee_idx]
                due_str = due_date_val.strftime("%Y-%m-%d")
                ok, msg = validate_task_input(chosen_member, task_name, due_str, init_prog, imp_val, hours_val)
                if not ok:
                    st.error(msg)
                else:
                    url_check = verify_evidence_url(ev_url) if ev_url.strip() else ""
                    new_rec = {
                        "member": chosen_member,
                        "task": task_name.strip(),
                        "due_date": due_str,
                        "progress": int(init_prog),
                        "importance": int(imp_val),
                        "est_hours": float(hours_val),
                        "is_key_deliverable": bool(key_deliv or ev_url.strip()),
                        "evidence_url": ev_url.strip(),
                        "url_status": url_check,
                        "verified_by": "",
                        "memo": memo_val.strip(),
                    }
                    records.append(new_rec)
                    save_records(records, active_csv)
                    log_audit_event(
                        AUDIT_CSV,
                        selected_team_label,
                        "팀장(PM)" if is_pm else "일반 팀원",
                        "업무 등록",
                        f"{chosen_member} - {task_name.strip()}",
                        f"마감 {due_str}, 진행률 {init_prog}%, 중요도 {imp_val}점, {hours_val}h",
                    )
                    st.success("새 업무가 등록되었습니다!")
                    st.rerun()

    st.divider()
    st.subheader("✏️ 업무 진행률 수정 · 증빙 URL 검증 · 동료 상호 승인")
    if not records:
        st.info("수정할 업무가 없습니다.")
    else:
        for r in metrics["enriched_records"]:
            idx = r["index"]
            d_mem = display_name(r["member"], privacy_mode, alias_map)
            badge_str = " | ✅ 동료승인" if r["is_peer_verified"] else (" | 🔗 증빙첨부" if r["has_evidence"] else (" | 📌 주요산출물" if r["is_key_deliverable"] else ""))
            header_txt = f"[{d_mem}] {r['task']} — {r['progress']}% ({r['status_label']}{badge_str})"

            with st.expander(header_txt, expanded=(r["status_code"] == "OVERDUE")):
                u_c1, u_c2, u_c3 = st.columns([1.6, 1.1, 1.1])
                with u_c1:
                    new_prog = st.slider("진행률 업데이트 (%)", 0, 100, int(r["progress"]), step=5, key=f"prog_{idx}")
                with u_c2:
                    new_due = st.text_input("마감일 (YYYY-MM-DD)", value=r["due_date"], key=f"due_{idx}")
                with u_c3:
                    new_imp = st.selectbox("중요도 (1~5점)", [1, 2, 3, 4, 5], index=int(r["importance"]) - 1, key=f"imp_{idx}")

                u_c4, u_c5 = st.columns([2.2, 1])
                with u_c4:
                    new_url = st.text_input("증빙 URL (선택)", value=r["evidence_url"], key=f"url_{idx}", placeholder="https://...")
                with u_c5:
                    new_key = st.checkbox("주요 산출물 지정", value=bool(r["is_key_deliverable"]), key=f"key_{idx}")

                if r["url_status"]:
                    st.caption(f"URL 자동 확인 결과: **{r['url_status']}**")

                b_col1, b_col2 = st.columns([1, 1])
                with b_col1:
                    if st.button("💾 변경 사항 저장", key=f"save_{idx}", type="primary", use_container_width=True):
                        ok, msg = validate_task_input(r["member"], r["task"], new_due, new_prog, new_imp, r["est_hours"])
                        if not ok:
                            st.error(msg)
                        else:
                            old_prog = records[idx]["progress"]
                            checked_status = verify_evidence_url(new_url) if new_url.strip() else ""
                            records[idx]["progress"] = int(new_prog)
                            records[idx]["due_date"] = new_due.strip()
                            records[idx]["importance"] = int(new_imp)
                            records[idx]["evidence_url"] = new_url.strip()
                            records[idx]["url_status"] = checked_status
                            records[idx]["is_key_deliverable"] = bool(new_key or new_url.strip())
                            save_records(records, active_csv)
                            act_type = "진행률 변경" if old_prog != int(new_prog) else "업무 수정"
                            log_audit_event(
                                AUDIT_CSV,
                                selected_team_label,
                                "팀장(PM)" if is_pm else "일반 팀원",
                                act_type,
                                f"{r['member']} - {r['task']}",
                                f"진행률 {old_prog}% → {new_prog}%, 마감 {new_due.strip()}",
                            )
                            st.success("업무 정보가 업데이트되었습니다.")
                            st.rerun()

                with b_col2:
                    if is_pm:
                        if st.button("🗑️ 업무 삭제 (팀장 전용)", key=f"del_{idx}", use_container_width=True):
                            removed = records.pop(idx)
                            save_records(records, active_csv)
                            log_audit_event(
                                AUDIT_CSV,
                                selected_team_label,
                                "팀장(PM)",
                                "업무 삭제",
                                f"{removed['member']} - {removed['task']}",
                                "팀장 권한으로 업무 삭제",
                            )
                            st.warning("업무가 삭제되었습니다.")
                            st.rerun()
                    else:
                        st.caption("🔒 업무 삭제 및 담당자 이관은 팀장(PM) 모드에서 가능합니다.")

                if r["is_key_deliverable"] or r["has_evidence"]:
                    st.markdown("---")
                    st.caption("🤝 **주요 산출물 동료 상호 승인 (Peer Verify)** — 본인을 제외한 다른 팀원이 결과물을 확인하고 승인할 수 있습니다.")
                    other_members = [m for m in roster if m != r["member"]]
                    if not other_members:
                        st.caption("승인할 다른 팀원이 명단에 없습니다.")
                    else:
                        pv_c1, pv_c2 = st.columns([2, 1])
                        with pv_c1:
                            verifier_idx = st.selectbox(
                                "검증자 선택 (본인 제외)",
                                range(len(other_members)),
                                format_func=lambda i: display_name(other_members[i], privacy_mode, alias_map),
                                key=f"pv_sel_{idx}",
                            )
                        with pv_c2:
                            st.write("")
                            if st.button("✅ 산출물 동료 승인", key=f"pv_btn_{idx}", use_container_width=True):
                                verifier_real = other_members[verifier_idx]
                                cur_verifiers = parse_verifiers(records[idx].get("verified_by", ""))
                                if verifier_real in cur_verifiers:
                                    st.info("이미 해당 팀원의 동료 승인이 완료되었습니다.")
                                else:
                                    cur_verifiers.append(verifier_real)
                                    records[idx]["verified_by"] = "|".join(cur_verifiers)
                                    save_records(records, active_csv)
                                    log_audit_event(
                                        AUDIT_CSV,
                                        selected_team_label,
                                        "일반 팀원",
                                        "동료 검증 승인",
                                        f"{r['member']} - {r['task']}",
                                        f"승인자: {verifier_real}",
                                    )
                                    st.success("동료 상호 승인이 반영되었습니다!")
                                    st.rerun()

with tab_members:
    st.subheader("👥 팀원별 수행 지표 및 객관적 기여도 분석")
    if not metrics["member_summary"]:
        st.info("분석할 팀원 데이터가 없습니다.")
    else:
        summary_table = []
        for m in metrics["member_summary"]:
            summary_table.append({
                "팀원": display_name(m["member"], privacy_mode, alias_map),
                "상태 진단": m["risk_badge"],
                "담당(완수)": f"{m['task_count']}건({m['completed_count']}건)",
                "업무 완료율": f"{m['completion_rate']}%",
                "마감일 준수율": f"{m['on_time_rate']}%",
                "평균 진행률": f"{m['avg_progress']}%",
                "투입 공수": f"{m['hours_sum']}h",
                "가중 점수": f"{m['weighted_score']}점",
                "최종 기여도(%)": f"{m['share_pct']}%",
                "누적 경고": f"{m['alert_count']}회",
            })
        st.dataframe(summary_table, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("🚨 위험 감지 및 팀장 대응 (공식 경고 발송 · 긴급 업무 이관)")

    col_warn, col_xfer = st.columns(2)
    with col_warn:
        st.markdown("#### 1) 저조·지연 팀원 공식 경고 발송")
        if not roster:
            st.info("등록된 팀원이 없습니다.")
        else:
            default_warn_idx = 0
            for i, m_name in enumerate(roster):
                m_stat = next((x for x in metrics["member_summary"] if x["member"] == m_name), None)
                if m_stat and (m_stat["is_low"] or m_stat["overdue_count"] > 0):
                    default_warn_idx = i
                    break

            warn_target_idx = st.selectbox(
                "경고 대상 팀원",
                range(len(roster)),
                index=default_warn_idx,
                format_func=lambda i: display_name(roster[i], privacy_mode, alias_map),
                key="warn_target_sel",
            )
            warn_target_real = roster[warn_target_idx]
            warn_target_disp = display_name(warn_target_real, privacy_mode, alias_map)
            t_stat = next((x for x in metrics["member_summary"] if x["member"] == warn_target_real), None)

            auto_msg = (
                f"[{selected_team_label}] {warn_target_disp}님, 현재 평균 진행률 {t_stat['avg_progress'] if t_stat else 0}%, "
                f"지연 업무 {t_stat['overdue_count'] if t_stat else 0}건으로 일정 리스크가 감지되었습니다. "
                "금일 중 진행 상황을 업데이트하고 필요 시 팀장에게 업무 조정을 요청해 주세요."
            )
            warn_msg = st.text_area("공식 경고 및 독려 메시지", value=auto_msg, height=95, key="warn_msg_box")

            if is_pm:
                if st.button("📣 공식 경고 기록 및 발송", type="primary", use_container_width=True):
                    append_csv_row(
                        NOTIFY_CSV,
                        NOTIFY_FIELDS,
                        {
                            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "team": selected_team_label,
                            "target_member": warn_target_real,
                            "alert_type": "공식 경고",
                            "message": warn_msg.strip(),
                        },
                    )
                    log_audit_event(
                        AUDIT_CSV,
                        selected_team_label,
                        "팀장(PM)",
                        "공식 경고 발송",
                        warn_target_real,
                        warn_msg.strip()[:80],
                    )
                    st.success(f"{warn_target_disp} 팀원에게 공식 경고가 기록되었습니다. 아래 메시지를 복사해 단톡방에 공유하세요.")
                    st.code(warn_msg.strip(), language="text")
            else:
                st.info("🔒 공식 경고 발송은 **팀장(PM) 모드**에서 실행할 수 있습니다. (일반 팀원은 아래 초안 복사만 가능)")
                st.code(warn_msg.strip(), language="text")

    with col_xfer:
        st.markdown("#### 2) 긴급 업무 이관 및 담당자 변경 (팀장 전용)")
        if not records or len(roster) < 2:
            st.info("업무 이관을 위해서는 1건 이상의 업무와 2명 이상의 팀원이 필요합니다.")
        else:
            xfer_task_idx = st.selectbox(
                "이관할 업무 선택",
                range(len(records)),
                format_func=lambda i: f"[{display_name(records[i]['member'], privacy_mode, alias_map)}] {records[i]['task']} ({records[i]['progress']}%)",
                key="xfer_task_sel",
            )
            cur_owner = records[xfer_task_idx]["member"]
            candidates = [m for m in roster if m != cur_owner]
            new_owner_idx = st.selectbox(
                "인수받을 새 담당자",
                range(len(candidates)),
                format_func=lambda i: display_name(candidates[i], privacy_mode, alias_map),
                key="xfer_owner_sel",
            )
            xfer_reason = st.text_input("이관 사유", value="마감 지연 예방을 위한 긴급 업무 이관", key="xfer_reason_inp")

            if is_pm:
                if st.button("🔄 긴급 업무 이관 실행", type="primary", use_container_width=True):
                    new_owner_real = candidates[new_owner_idx]
                    task_title = records[xfer_task_idx]["task"]
                    records[xfer_task_idx]["member"] = new_owner_real
                    prev_memo = records[xfer_task_idx].get("memo", "")
                    records[xfer_task_idx]["memo"] = f"{prev_memo} [이관: {cur_owner}→{new_owner_real}]".strip()
                    save_records(records, active_csv)
                    log_audit_event(
                        AUDIT_CSV,
                        selected_team_label,
                        "팀장(PM)",
                        "담당자 변경 및 업무 이관",
                        task_title,
                        f"{cur_owner} → {new_owner_real} ({xfer_reason.strip()})",
                    )
                    st.success("담당자 변경 및 긴급 업무 이관이 완료되었습니다!")
                    st.rerun()
            else:
                st.info("🔒 긴급 업무 이관은 사이드바에서 **팀장(PM)** 역할을 선택해야 실행할 수 있습니다.")

    if team_notifications:
        st.markdown("#### 📜 최근 공식 경고 발송 내역")
        notif_view = []
        for n in reversed(team_notifications[-10:]):
            notif_view.append({
                "발송 일시": n.get("timestamp", ""),
                "대상 팀원": display_name(n.get("target_member", ""), privacy_mode, alias_map),
                "유형": n.get("alert_type", ""),
                "내용": mask_text_names(n.get("message", ""), privacy_mode, alias_map),
            })
        st.dataframe(notif_view, use_container_width=True, hide_index=True)

with tab_ai:
    st.subheader("🤖 AI 기반 프로젝트 문제 진단 및 개선 제안")
    st.caption("팀원별 업무 수행 데이터, 지연 현황, 투입 공수 편중도를 종합 분석하여 구체적인 해결책을 제시합니다.")

    ai_c1, ai_c2 = st.columns(2)
    with ai_c1:
        st.markdown("#### 🔍 1. 프로젝트 문제점 및 지연 위험 요약")
        for item in diag["issues"]:
            st.warning(mask_text_names(item, privacy_mode, alias_map))

    with ai_c2:
        st.markdown("#### 💡 2. AI 개선 방향 제안")
        for rec_txt in diag["recommendations"]:
            st.success(mask_text_names(rec_txt, privacy_mode, alias_map))

    st.markdown("#### ⚖️ 3. 업무 재분배 참고 의견")
    for tip in diag["redistribution_tips"]:
        st.info(mask_text_names(tip, privacy_mode, alias_map))

    st.divider()
    st.subheader("📋 주간 팀 회의록 및 협업 독려 AI 프롬프트")
    st.caption("아래 프롬프트를 복사하여 ChatGPT 또는 Gemini에 붙여넣으면 현재 팀 데이터에 맞춘 회의 안건과 공지문을 즉시 받을 수 있습니다.")
    ai_prompt_txt = build_ai_meeting_prompt(
        selected_team_label, metrics, diag, target_progress, privacy_mode, alias_map
    )
    st.code(ai_prompt_txt, language="text")

with tab_report:
    st.subheader("📑 프로젝트 최종 정산 보고서 및 무결성 검증")
    audits = [a for a in load_csv_rows(AUDIT_CSV) if a.get("team") == selected_team_label]
    report_md = build_final_settlement_report(
        selected_team_label, metrics, target_progress, privacy_mode, alias_map, audits
    )

    rep_c1, rep_c2 = st.columns([3, 1])
    with rep_c1:
        st.caption("최종 정산 보고서에는 팀원별 최종 기여도, 지연 업무, 변경 이력(감사 로그), 문서 위변조 검증용 SHA-256 해시가 자동 포함됩니다.")
    with rep_c2:
        st.download_button(
            "📥 최종 보고서 다운로드 (.md)",
            data=report_md.encode("utf-8-sig"),
            file_name=f"최종정산보고서_{date.today().strftime('%Y%m%d')}.md",
            mime="text/markdown",
            type="primary",
            use_container_width=True,
        )

    with st.expander("📄 최종 정산 보고서 전문 미리보기", expanded=True):
        st.markdown(report_md)

    st.divider()
    st.subheader("🗳️ [선택 기능] SHA-256 기반 익명 상호평가")
    st.caption(
        "프로젝트 종료 후 선택적으로 참여할 수 있습니다. 중복 투표 방지용 단방향 SHA-256 영수증과 실제 평가 점수·의견을 별도 저장소에 물리적으로 분리 저장하여 평가자 신원을 보호합니다."
    )

    if len(roster) < 2:
        st.info("상호평가를 진행하려면 팀원이 2명 이상 등록되어 있어야 합니다.")
    else:
        ev_c1, ev_c2 = st.columns(2)
        with ev_c1:
            evaluator_idx = st.selectbox(
                "본인 선택 (중복 제출 확인용 · 평가 기록에 미저장)",
                range(len(roster)),
                format_func=lambda i: display_name(roster[i], privacy_mode, alias_map),
                key="eval_me_sel",
            )
        with ev_c2:
            eval_targets = [m for m in roster if m != roster[evaluator_idx]]
            target_idx = st.selectbox(
                "평가 대상 팀원 선택",
                range(len(eval_targets)),
                format_func=lambda i: display_name(eval_targets[i], privacy_mode, alias_map),
                key="eval_target_sel",
            )

        s_c1, s_c2, s_c3 = st.columns(3)
        with s_c1:
            sc_resp = st.slider("책임감", 1, 5, 5, key="sc_resp")
        with s_c2:
            sc_collab = st.slider("협업 참여도", 1, 5, 5, key="sc_collab")
        with s_c3:
            sc_comm = st.slider("의사소통", 1, 5, 5, key="sc_comm")
        eval_comment = st.text_input("익명 협업 피드백 및 개선 의견 (선택)", placeholder="좋았던 점이나 보완 의견을 자유롭게 남겨주세요.")

        if st.button("🔒 익명 상호평가 제출", use_container_width=True):
            me_real = roster[evaluator_idx]
            tg_real = eval_targets[target_idx]
            receipt = build_eval_receipt_hash(selected_team_label, me_real, tg_real)
            existing_receipts = load_csv_rows(RECEIPT_CSV)
            if any(r.get("team") == selected_team_label and r.get("receipt_hash") == receipt for r in existing_receipts):
                st.warning("이미 해당 팀원에 대한 익명 상호평가를 제출하셨습니다. (중복 투표 차단)")
            else:
                append_csv_row(RECEIPT_CSV, RECEIPT_FIELDS, {"team": selected_team_label, "receipt_hash": receipt})
                append_csv_row(
                    ANON_EVAL_CSV,
                    ANON_FIELDS,
                    {
                        "eval_date": date.today().strftime("%Y-%m-%d"),
                        "team": selected_team_label,
                        "responsibility": sc_resp,
                        "collaboration": sc_collab,
                        "communication": sc_comm,
                        "comment": eval_comment.strip(),
                    },
                )
                st.success("익명 상호평가가 제출되었습니다! (평가자·대상자 식별 정보는 평가 기록에 저장되지 않습니다)")
                st.rerun()

        team_evals = [e for e in load_csv_rows(ANON_EVAL_CSV) if e.get("team") == selected_team_label]
        if team_evals:
            cnt_e = len(team_evals)
            avg_resp = round(sum(float(e["responsibility"]) for e in team_evals) / cnt_e, 2)
            avg_collab = round(sum(float(e["collaboration"]) for e in team_evals) / cnt_e, 2)
            avg_comm = round(sum(float(e["communication"]) for e in team_evals) / cnt_e, 2)
            m_e1, m_e2, m_e3, m_e4 = st.columns(4)
            m_e1.metric("참여 응답 수", f"{cnt_e}건")
            m_e2.metric("팀 평균 책임감", f"{avg_resp} / 5.0")
            m_e3.metric("팀 평균 협업 참여도", f"{avg_collab} / 5.0")
            m_e4.metric("팀 평균 의사소통", f"{avg_comm} / 5.0")
            comments = [e["comment"] for e in team_evals if e.get("comment", "").strip()]
            if comments:
                st.markdown("**💬 익명 팀 협업 개선 의견 모음**")
                for cm in comments:
                    st.write(f"- {mask_text_names(cm, privacy_mode, alias_map)}")

    st.divider()
    with st.expander("🏫 [확장 기능] 교수 · 프로젝트 운영자용 다중 팀 통합 관제 대시보드", expanded=False):
        st.caption("여러 팀의 프로젝트 진행률, 마감 준수율, 지연 업무 건수, 동료 검증률 및 경고 누적 현황을 한눈에 비교합니다.")
        overview_rows = collect_multi_team_overview(team_files, NOTIFY_CSV)
        st.dataframe(overview_rows, use_container_width=True, hide_index=True)