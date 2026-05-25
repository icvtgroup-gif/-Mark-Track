import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date
import io
import warnings
warnings.filterwarnings("ignore")

# ─── PAGE CONFIG ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Mark & Track",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── CUSTOM CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    [data-testid="stSidebar"] { background-color: #1a2744; }
    [data-testid="stSidebar"] * { color: #e8ecf5 !important; }
    [data-testid="stSidebar"] .stRadio label { font-size: 0.95rem; }
    .main-title { font-size: 2rem; font-weight: 800; color: #1a2744; margin-bottom: 0.2rem; }
    .section-header { font-size: 1.2rem; font-weight: 700; color: #1a2744; border-bottom: 2px solid #1a2744; padding-bottom: 4px; margin-bottom: 1rem; }
    .info-box { background: #eef2ff; border-left: 4px solid #4361ee; padding: 0.75rem 1rem; border-radius: 6px; margin: 0.5rem 0; font-size: 0.9rem; }
    .risk-card { background: #fff5f5; border-left: 4px solid #e53e3e; padding: 0.75rem 1rem; border-radius: 6px; margin: 0.4rem 0; }
    .overdue-tag { background: #fed7d7; color: #822727; padding: 2px 8px; border-radius: 4px; font-size: 0.8rem; font-weight: 600; }
    .due-soon-tag { background: #fefcbf; color: #744210; padding: 2px 8px; border-radius: 4px; font-size: 0.8rem; font-weight: 600; }
    .ok-tag { background: #c6f6d5; color: #22543d; padding: 2px 8px; border-radius: 4px; font-size: 0.8rem; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

# ─── SESSION STATE DEFAULTS ──────────────────────────────────────────────────────
_defaults = {
    "module_name": "My Module",
    "module_code": "MOD001",
    "academic_year": "2024/25",
    "pass_mark": 40,
    "students": pd.DataFrame(columns=["Student ID", "Full Name"]),
    "assessments": [
        {"name": "Coursework", "weight": 40},
        {"name": "Exam", "weight": 50},
        {"name": "Participation", "weight": 10},
    ],
    "marks": {},          # { student_id: { assessment_name: float } }
    "milestones": pd.DataFrame(columns=["Task", "Date", "Type", "Notes"]),
}
for _k, _v in _defaults.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v

# ─── HELPER FUNCTIONS ────────────────────────────────────────────────────────────

def get_grade_band(mark, pass_mark=40):
    if mark >= 70: return "First (1st)"
    elif mark >= 60: return "Upper Second (2:1)"
    elif mark >= 50: return "Lower Second (2:2)"
    elif mark >= pass_mark: return "Third (3rd)"
    else: return "Fail"

def days_until(d):
    if isinstance(d, str):
        d = datetime.strptime(d, "%Y-%m-%d").date()
    return (d - date.today()).days

def calculate_final_marks():
    """Return a DataFrame with all student marks and computed final marks."""
    if st.session_state.students.empty:
        return pd.DataFrame()
    assessments = st.session_state.assessments
    marks_dict = st.session_state.marks
    pass_mark = st.session_state.pass_mark
    total_weight = sum(a["weight"] for a in assessments)
    rows = []
    for _, student in st.session_state.students.iterrows():
        sid = str(student["Student ID"])
        row = {"Student ID": sid, "Full Name": student["Full Name"]}
        s_marks = marks_dict.get(sid, {})
        entered = 0
        weighted = 0.0
        for a in assessments:
            val = s_marks.get(a["name"], None)
            row[a["name"]] = val if val is not None else ""
            if val is not None:
                weighted += float(val) * (a["weight"] / total_weight)
                entered += 1
        if entered == len(assessments) and len(assessments) > 0:
            row["Final Mark"] = round(weighted, 1)
            row["Grade"] = get_grade_band(weighted, pass_mark)
            row["Status"] = "Pass" if weighted >= pass_mark else "Fail"
        else:
            row["Final Mark"] = ""
            row["Grade"] = "Incomplete"
            row["Status"] = "Pending"
        rows.append(row)
    return pd.DataFrame(rows)

def weights_ok():
    return sum(a["weight"] for a in st.session_state.assessments) == 100

# ─── SIDEBAR ─────────────────────────────────────────────────────────────────────
st.sidebar.markdown("## 🎓 Mark & Track")
st.sidebar.caption(f"**{st.session_state.module_name}** · {st.session_state.module_code}")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigation",
    ["🏠 Setup", "👥 Students", "📝 Mark Entry", "📊 Analytics", "📅 Milestones", "⚠️ At-Risk", "📤 Export"],
    label_visibility="collapsed"
)

# Upcoming deadlines in sidebar
if not st.session_state.milestones.empty:
    soon = []
    for _, r in st.session_state.milestones.iterrows():
        d = days_until(str(r["Date"]))
        if 0 <= d <= 7:
            soon.append(f"📌 **{r['Task']}** — {d}d")
    if soon:
        st.sidebar.markdown("---")
        st.sidebar.markdown("**⏰ Due within 7 days**")
        for s in soon:
            st.sidebar.warning(s)

st.sidebar.markdown("---")
st.sidebar.caption("Mark & Track v1.0")

# ════════════════════════════════════════════════════════════════════════════════
# 🏠  SETUP
# ════════════════════════════════════════════════════════════════════════════════
if page == "🏠 Setup":
    st.markdown('<div class="main-title">🏠 Module Setup</div>', unsafe_allow_html=True)
    st.write("Start here. Set your module details and define your assessment components.")
    st.markdown("---")

    col1, col2 = st.columns([1, 1], gap="large")

    with col1:
        st.markdown('<div class="section-header">Module Information</div>', unsafe_allow_html=True)
        st.session_state.module_name = st.text_input("Module Name", value=st.session_state.module_name)
        st.session_state.module_code = st.text_input("Module Code", value=st.session_state.module_code)
        st.session_state.academic_year = st.text_input("Academic Year", value=st.session_state.academic_year)
        st.session_state.pass_mark = st.number_input(
            "Pass Mark (%)", min_value=0, max_value=100, value=int(st.session_state.pass_mark), step=1
        )

    with col2:
        st.markdown('<div class="section-header">Assessment Components</div>', unsafe_allow_html=True)
        st.caption("Name each component and set its weight. Weights must total 100%.")

        to_delete = None
        for i, a in enumerate(st.session_state.assessments):
            c1, c2, c3 = st.columns([3, 2, 1])
            with c1:
                st.session_state.assessments[i]["name"] = st.text_input(
                    "Name", value=a["name"], key=f"an_{i}", label_visibility="collapsed"
                )
            with c2:
                st.session_state.assessments[i]["weight"] = st.number_input(
                    "Weight %", value=int(a["weight"]), min_value=0, max_value=100,
                    key=f"aw_{i}", label_visibility="collapsed"
                )
            with c3:
                if st.button("🗑️", key=f"del_{i}", help="Remove this component"):
                    to_delete = i

        if to_delete is not None and len(st.session_state.assessments) > 1:
            st.session_state.assessments.pop(to_delete)
            st.rerun()

        if st.button("➕ Add Component"):
            st.session_state.assessments.append({"name": "New Component", "weight": 0})
            st.rerun()

        # ✅ Total check AFTER widgets so values are up to date
        total_w = sum(st.session_state.assessments[i]["weight"] for i in range(len(st.session_state.assessments)))
        if total_w == 100:
            st.success(f"✅ Weights total 100% — ready to go")
        else:
            st.error(f"⚠️ Weights total {total_w}% — must equal exactly 100%")

    st.markdown("---")
    st.markdown('<div class="info-box">💡 <strong>Next step:</strong> Go to <strong>Students</strong> to add your class, then <strong>Mark Entry</strong> to record marks.</div>', unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════════════
# 👥  STUDENTS
# ════════════════════════════════════════════════════════════════════════════════
elif page == "👥 Students":
    st.markdown('<div class="main-title">👥 Student Management</div>', unsafe_allow_html=True)
    student_count = len(st.session_state.students)
    st.write(f"Manage your class list. Currently **{student_count} student(s)** enrolled.")
    st.markdown("---")

    tab1, tab2 = st.tabs(["➕ Add Manually", "📂 Upload CSV"])

    with tab1:
        st.subheader("Add a Single Student")
        c1, c2, c3 = st.columns([2, 3, 1])
        with c1:
            new_id = st.text_input("Student ID", placeholder="e.g. STU001")
        with c2:
            new_name = st.text_input("Full Name", placeholder="e.g. Jane Smith")
        with c3:
            st.write("")
            st.write("")
            add_btn = st.button("Add ➕", type="primary")

        if add_btn:
            if not new_id or not new_name:
                st.warning("Please fill in both Student ID and Full Name.")
            elif new_id in st.session_state.students["Student ID"].astype(str).values:
                st.warning(f"Student ID **{new_id}** already exists.")
            else:
                new_row = pd.DataFrame([{"Student ID": str(new_id), "Full Name": new_name}])
                st.session_state.students = pd.concat(
                    [st.session_state.students, new_row], ignore_index=True
                )
                st.success(f"✅ Added **{new_name}**.")
                st.rerun()

    with tab2:
        st.subheader("Upload a CSV File")
        st.write("Your CSV must have exactly these two column headers: **Student ID** and **Full Name**")

        # Template download
        template = pd.DataFrame({
            "Student ID": ["STU001", "STU002", "STU003"],
            "Full Name": ["Jane Smith", "John Doe", "Alice Brown"]
        })
        buf = io.BytesIO()
        template.to_csv(buf, index=False)
        st.download_button("📥 Download CSV Template", data=buf.getvalue(),
                           file_name="student_template.csv", mime="text/csv")

        uploaded = st.file_uploader("Choose your CSV", type=["csv"])
        if uploaded:
            try:
                df_up = pd.read_csv(uploaded)
                if "Student ID" not in df_up.columns or "Full Name" not in df_up.columns:
                    st.error("CSV must contain 'Student ID' and 'Full Name' columns.")
                else:
                    df_up = df_up[["Student ID", "Full Name"]].dropna()
                    df_up["Student ID"] = df_up["Student ID"].astype(str)
                    existing = st.session_state.students["Student ID"].astype(str).values
                    new_rows = df_up[~df_up["Student ID"].isin(existing)]
                    st.session_state.students = pd.concat(
                        [st.session_state.students, new_rows], ignore_index=True
                    )
                    st.success(f"✅ Imported **{len(new_rows)}** new student(s). Skipped {len(df_up) - len(new_rows)} duplicates.")
                    st.rerun()
            except Exception as e:
                st.error(f"Error reading file: {e}")

    st.markdown("---")
    st.markdown(f'<div class="section-header">📋 Class List — {len(st.session_state.students)} Students</div>', unsafe_allow_html=True)

    if st.session_state.students.empty:
        st.info("No students yet. Use the tabs above to add students.")
    else:
        st.dataframe(st.session_state.students, use_container_width=True, hide_index=True)

        with st.expander("🗑️ Remove a Student"):
            del_options = [
                f"{row['Student ID']} — {row['Full Name']}"
                for _, row in st.session_state.students.iterrows()
            ]
            del_choice = st.selectbox("Select student to remove", del_options)
            if st.button("Remove Selected Student", type="secondary"):
                del_id = del_choice.split(" — ")[0]
                st.session_state.students = st.session_state.students[
                    st.session_state.students["Student ID"].astype(str) != del_id
                ].reset_index(drop=True)
                st.session_state.marks.pop(del_id, None)
                st.success(f"Removed student {del_id}.")
                st.rerun()


# ════════════════════════════════════════════════════════════════════════════════
# 📝  MARK ENTRY
# ════════════════════════════════════════════════════════════════════════════════
elif page == "📝 Mark Entry":
    st.markdown('<div class="main-title">📝 Mark Entry</div>', unsafe_allow_html=True)

    if st.session_state.students.empty:
        st.warning("⚠️ No students found. Please go to **Students** first.")
    elif not weights_ok():
        st.error("⚠️ Assessment weights don't total 100%. Please fix this in **Setup**.")
    else:
        assessments = st.session_state.assessments
        st.write(f"Enter marks (0–100) for each student across {len(assessments)} assessment component(s).")
        st.markdown("---")

        for _, student in st.session_state.students.iterrows():
            sid = str(student["Student ID"])
            sname = student["Full Name"]

            if sid not in st.session_state.marks:
                st.session_state.marks[sid] = {}

            # Calculate current total for display in expander label
            s_marks = st.session_state.marks[sid]
            completed_count = sum(1 for a in assessments if a["name"] in s_marks)
            label_extra = f" — {completed_count}/{len(assessments)} marks entered"

            with st.expander(f"📌 {sname}  ({sid}){label_extra}"):
                cols = st.columns(len(assessments))
                for i, a in enumerate(assessments):
                    with cols[i]:
                        current_val = float(st.session_state.marks[sid].get(a["name"], 0.0))
                        new_val = st.number_input(
                            f"{a['name']}\n({a['weight']}%)",
                            min_value=0.0, max_value=100.0,
                            value=current_val, step=0.5,
                            key=f"mark_{sid}_{a['name']}"
                        )
                        st.session_state.marks[sid][a["name"]] = new_val

                # Show live weighted total
                total_w = sum(a["weight"] for a in assessments)
                live_total = sum(
                    float(st.session_state.marks[sid].get(a["name"], 0)) * (a["weight"] / total_w)
                    for a in assessments
                )
                grade = get_grade_band(live_total, st.session_state.pass_mark)
                status = "✅ Pass" if live_total >= st.session_state.pass_mark else "❌ Fail"
                st.info(f"**Weighted Total:** {live_total:.1f}%  |  **Grade:** {grade}  |  **{status}**")

        st.markdown("---")
        st.markdown('<div class="section-header">📋 Marksheet Preview</div>', unsafe_allow_html=True)
        df_preview = calculate_final_marks()
        if not df_preview.empty:
            st.dataframe(df_preview, use_container_width=True, hide_index=True)


# ════════════════════════════════════════════════════════════════════════════════
# 📊  ANALYTICS
# ════════════════════════════════════════════════════════════════════════════════
elif page == "📊 Analytics":
    st.markdown('<div class="main-title">📊 Analytics Dashboard</div>', unsafe_allow_html=True)
    st.markdown("---")

    df = calculate_final_marks()

    if df.empty:
        st.warning("No students found. Add students and enter marks first.")
        st.stop()

    completed = df[df["Final Mark"] != ""].copy()
    if completed.empty:
        st.info("No complete mark records yet. Enter marks for at least one student.")
        st.stop()

    completed["Final Mark"] = pd.to_numeric(completed["Final Mark"])
    total_students = len(df)
    pass_mark = st.session_state.pass_mark

    # ── Key Metrics ──────────────────────────────────────────────────────────────
    avg = completed["Final Mark"].mean()
    pass_rate = (completed["Status"] == "Pass").mean() * 100
    fail_rate = 100 - pass_rate
    highest = completed["Final Mark"].max()
    lowest = completed["Final Mark"].min()
    std_dev = completed["Final Mark"].std()

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("🎯 Class Average", f"{avg:.1f}%")
    c2.metric("✅ Pass Rate", f"{pass_rate:.1f}%")
    c3.metric("❌ Fail Rate", f"{fail_rate:.1f}%")
    c4.metric("🏆 Highest", f"{highest:.1f}%")
    c5.metric("📉 Lowest", f"{lowest:.1f}%")

    st.markdown("---")

    # ── Charts Row 1 ─────────────────────────────────────────────────────────────
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Grade Distribution")
        grade_order = ["First (1st)", "Upper Second (2:1)", "Lower Second (2:2)", "Third (3rd)", "Fail"]
        grade_colors = {
            "First (1st)": "#2e7d32",
            "Upper Second (2:1)": "#66bb6a",
            "Lower Second (2:2)": "#ffa726",
            "Third (3rd)": "#ef5350",
            "Fail": "#b71c1c"
        }
        g_counts = completed["Grade"].value_counts().reindex(grade_order, fill_value=0).reset_index()
        g_counts.columns = ["Grade", "Count"]
        fig1 = px.bar(
            g_counts, x="Grade", y="Count",
            color="Grade", color_discrete_map=grade_colors,
            text="Count"
        )
        fig1.update_traces(textposition="outside")
        fig1.update_layout(showlegend=False, xaxis_title="", yaxis_title="Students",
                           plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig1, use_container_width=True)

    with col2:
        st.subheader("Pass / Fail Split")
        pf = completed["Status"].value_counts().reset_index()
        pf.columns = ["Status", "Count"]
        fig2 = px.pie(
            pf, names="Status", values="Count",
            color="Status",
            color_discrete_map={"Pass": "#2e7d32", "Fail": "#c62828"},
            hole=0.4
        )
        fig2.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig2, use_container_width=True)

    # ── Charts Row 2 ─────────────────────────────────────────────────────────────
    col3, col4 = st.columns(2)

    with col3:
        st.subheader("Mark Distribution")
        fig3 = px.histogram(
            completed, x="Final Mark", nbins=10,
            color_discrete_sequence=["#1a2744"]
        )
        fig3.add_vline(x=pass_mark, line_dash="dash", line_color="red",
                       annotation_text=f"Pass ({pass_mark}%)", annotation_position="top right")
        fig3.add_vline(x=avg, line_dash="dot", line_color="green",
                       annotation_text=f"Avg ({avg:.1f}%)", annotation_position="top left")
        fig3.update_layout(xaxis_title="Final Mark (%)", yaxis_title="Students",
                           plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig3, use_container_width=True)

    with col4:
        st.subheader("Assessment Component Averages")
        a_names, a_avgs = [], []
        for a in st.session_state.assessments:
            if a["name"] in completed.columns:
                vals = pd.to_numeric(completed[a["name"]], errors="coerce").dropna()
                a_names.append(a["name"])
                a_avgs.append(round(vals.mean(), 1) if not vals.empty else 0)
        fig4 = px.bar(
            x=a_names, y=a_avgs,
            labels={"x": "Component", "y": "Average (%)"},
            color_discrete_sequence=["#4361ee"],
            text=a_avgs
        )
        fig4.update_traces(textposition="outside")
        fig4.update_layout(showlegend=False, plot_bgcolor="rgba(0,0,0,0)",
                           paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig4, use_container_width=True)

    # ── Student Performance Table ─────────────────────────────────────────────────
    st.markdown("---")
    st.subheader("📋 Full Marksheet")
    sort_col = st.selectbox("Sort by", ["Final Mark", "Full Name", "Grade"], index=0)
    asc = st.checkbox("Ascending", value=False)
    sorted_df = completed.sort_values(sort_col, ascending=asc)
    st.dataframe(sorted_df, use_container_width=True, hide_index=True)

    # ── Stats Table ───────────────────────────────────────────────────────────────
    st.markdown("---")
    st.subheader("📈 Descriptive Statistics")
    stats = pd.DataFrame({
        "Metric": ["Count", "Mean", "Median", "Std Dev", "Min", "Max"],
        "Value": [
            len(completed),
            f"{avg:.1f}%",
            f"{completed['Final Mark'].median():.1f}%",
            f"{std_dev:.1f}%",
            f"{lowest:.1f}%",
            f"{highest:.1f}%",
        ]
    })
    st.dataframe(stats, use_container_width=True, hide_index=True)


# ════════════════════════════════════════════════════════════════════════════════
# 📅  MILESTONES
# ════════════════════════════════════════════════════════════════════════════════
elif page == "📅 Milestones":
    st.markdown('<div class="main-title">📅 Module Milestones & Reminders</div>', unsafe_allow_html=True)
    st.write("Track assessment deadlines, exam dates, feedback releases, moderation periods, and other teaching tasks.")
    st.markdown("---")

    tab1, tab2 = st.tabs(["➕ Add Milestone", "📋 View All"])

    with tab1:
        st.subheader("Add a New Milestone")
        c1, c2 = st.columns(2)
        with c1:
            task_name = st.text_input("Task / Milestone Name", placeholder="e.g. Coursework Deadline")
            task_type = st.selectbox("Category", [
                "Assessment Deadline", "Exam", "Feedback Release",
                "Moderation", "Teaching Task", "Admin", "Other"
            ])
        with c2:
            task_date = st.date_input("Date", value=date.today())
            task_notes = st.text_area("Notes (optional)", height=80, placeholder="Any extra details…")

        if st.button("➕ Add Milestone", type="primary"):
            if not task_name:
                st.warning("Please enter a name for the milestone.")
            else:
                new_ms = pd.DataFrame([{
                    "Task": task_name,
                    "Date": task_date.strftime("%Y-%m-%d"),
                    "Type": task_type,
                    "Notes": task_notes
                }])
                st.session_state.milestones = pd.concat(
                    [st.session_state.milestones, new_ms], ignore_index=True
                )
                st.success(f"✅ Added: **{task_name}**")
                st.rerun()

    with tab2:
        if st.session_state.milestones.empty:
            st.info("No milestones added yet. Use the 'Add Milestone' tab to get started.")
        else:
            df_ms = st.session_state.milestones.copy()
            df_ms["Days Until"] = df_ms["Date"].apply(lambda d: days_until(str(d)))
            df_ms = df_ms.sort_values("Days Until").reset_index(drop=True)

            overdue = df_ms[df_ms["Days Until"] < 0]
            due_soon = df_ms[(df_ms["Days Until"] >= 0) & (df_ms["Days Until"] <= 7)]
            upcoming = df_ms[df_ms["Days Until"] > 7]

            if not overdue.empty:
                st.error(f"🚨 **{len(overdue)} Overdue Milestone(s)**")
                for _, r in overdue.iterrows():
                    st.markdown(f"- **{r['Task']}** ({r['Type']}) — {abs(r['Days Until'])} day(s) ago  —  _{r['Notes']}_")

            if not due_soon.empty:
                st.warning(f"⚠️ **{len(due_soon)} Due Within 7 Days**")
                for _, r in due_soon.iterrows():
                    d_label = "Today" if r["Days Until"] == 0 else f"in {r['Days Until']} day(s)"
                    st.markdown(f"- **{r['Task']}** ({r['Type']}) — {d_label}  —  _{r['Notes']}_")

            if not upcoming.empty:
                st.info(f"📅 **{len(upcoming)} Upcoming Milestone(s)**")

            st.markdown("---")
            st.subheader("All Milestones")
            st.dataframe(df_ms, use_container_width=True, hide_index=True)

            with st.expander("🗑️ Remove a Milestone"):
                idx = st.selectbox(
                    "Select milestone",
                    df_ms.index,
                    format_func=lambda i: f"{df_ms.loc[i, 'Task']} ({df_ms.loc[i, 'Date']})"
                )
                if st.button("Remove", type="secondary"):
                    st.session_state.milestones = (
                        st.session_state.milestones.drop(idx).reset_index(drop=True)
                    )
                    st.success("Milestone removed.")
                    st.rerun()


# ════════════════════════════════════════════════════════════════════════════════
# ⚠️  AT-RISK STUDENTS
# ════════════════════════════════════════════════════════════════════════════════
elif page == "⚠️ At-Risk":
    st.markdown('<div class="main-title">⚠️ At-Risk Student Identification</div>', unsafe_allow_html=True)
    st.write("Identify students who may need additional support based on their current marks.")
    st.markdown("---")

    df = calculate_final_marks()

    if df.empty:
        st.warning("No student data. Add students and enter marks first.")
        st.stop()

    completed = df[df["Final Mark"] != ""].copy()
    if completed.empty:
        st.info("Enter marks first to identify at-risk students.")
        st.stop()

    completed["Final Mark"] = pd.to_numeric(completed["Final Mark"])
    avg = completed["Final Mark"].mean()
    pass_mark = st.session_state.pass_mark

    # Threshold slider
    threshold = st.slider(
        "At-Risk Threshold (%)",
        min_value=0, max_value=100,
        value=min(pass_mark + 10, 100),
        help="Students below this mark will be flagged. Default is 10% above the pass mark."
    )

    at_risk = completed[completed["Final Mark"] < threshold].sort_values("Final Mark")
    safe = completed[completed["Final Mark"] >= threshold]

    c1, c2, c3 = st.columns(3)
    c1.metric("⚠️ At-Risk Students", len(at_risk))
    c2.metric("✅ Above Threshold", len(safe))
    c3.metric("📊 Class Average", f"{avg:.1f}%")

    st.markdown("---")

    if at_risk.empty:
        st.success(f"✅ No students are below {threshold}% — great news!")
    else:
        st.warning(f"**{len(at_risk)} student(s) are below {threshold}%:**")
        for _, row in at_risk.iterrows():
            gap = threshold - row["Final Mark"]
            st.markdown(f"""
            <div class="risk-card">
            <strong>⚠️ {row['Full Name']}</strong> &nbsp;·&nbsp; ID: {row['Student ID']}<br>
            Final Mark: <strong>{row['Final Mark']}%</strong> &nbsp;·&nbsp;
            Grade: <strong>{row['Grade']}</strong> &nbsp;·&nbsp;
            Status: <strong>{row['Status']}</strong><br>
            <small>{gap:.1f}% below threshold &nbsp;|&nbsp; {row['Final Mark'] - pass_mark:.1f}% from pass mark</small>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")
    st.subheader("Student Performance Chart")
    sorted_perf = completed.sort_values("Final Mark", ascending=True)
    fig = px.bar(
        sorted_perf, x="Full Name", y="Final Mark",
        color="Status",
        color_discrete_map={"Pass": "#2e7d32", "Fail": "#c62828"},
        text="Final Mark"
    )
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.add_hline(y=pass_mark, line_dash="dash", line_color="red",
                  annotation_text=f"Pass Mark ({pass_mark}%)")
    fig.add_hline(y=threshold, line_dash="dot", line_color="orange",
                  annotation_text=f"At-Risk ({threshold}%)")
    fig.update_layout(
        xaxis_title="", yaxis_title="Final Mark (%)",
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        showlegend=True
    )
    st.plotly_chart(fig, use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════════
# 📤  EXPORT
# ════════════════════════════════════════════════════════════════════════════════
elif page == "📤 Export":
    st.markdown('<div class="main-title">📤 Export to Excel</div>', unsafe_allow_html=True)
    st.write("Download your marksheet and module report as a multi-sheet Excel file.")
    st.markdown("---")

    df_marks = calculate_final_marks()

    if df_marks.empty:
        st.warning("Nothing to export yet. Add students and marks first.")
        st.stop()

    completed = df_marks[df_marks["Final Mark"] != ""].copy()
    pass_mark = st.session_state.pass_mark

    # Build the Excel file in memory
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:

        # Sheet 1 — Full Marksheet
        df_marks.to_excel(writer, sheet_name="Marksheet", index=False)

        if not completed.empty:
            completed["Final Mark"] = pd.to_numeric(completed["Final Mark"])

            # Sheet 2 — Summary Report
            avg = completed["Final Mark"].mean()
            pass_rate = (completed["Status"] == "Pass").mean() * 100
            summary = pd.DataFrame({
                "Metric": [
                    "Module Name", "Module Code", "Academic Year", "Pass Mark (%)",
                    "Total Students", "Students with Marks",
                    "Class Average (%)", "Highest Mark (%)", "Lowest Mark (%)",
                    "Standard Deviation", "Pass Rate (%)", "Fail Rate (%)",
                    "Report Generated"
                ],
                "Value": [
                    st.session_state.module_name,
                    st.session_state.module_code,
                    st.session_state.academic_year,
                    pass_mark,
                    len(df_marks),
                    len(completed),
                    round(avg, 1),
                    completed["Final Mark"].max(),
                    completed["Final Mark"].min(),
                    round(completed["Final Mark"].std(), 1),
                    round(pass_rate, 1),
                    round(100 - pass_rate, 1),
                    datetime.today().strftime("%d %b %Y")
                ]
            })
            summary.to_excel(writer, sheet_name="Summary Report", index=False)

            # Sheet 3 — Grade Distribution
            grade_order = ["First (1st)", "Upper Second (2:1)", "Lower Second (2:2)", "Third (3rd)", "Fail"]
            g_dist = completed["Grade"].value_counts().reindex(grade_order, fill_value=0).reset_index()
            g_dist.columns = ["Grade Band", "Students"]
            g_dist["Percentage (%)"] = (g_dist["Students"] / len(completed) * 100).round(1)
            g_dist.to_excel(writer, sheet_name="Grade Distribution", index=False)

            # Sheet 4 — At-Risk Students
            at_risk_df = completed[completed["Final Mark"] < (pass_mark + 10)]
            if not at_risk_df.empty:
                at_risk_df.to_excel(writer, sheet_name="At-Risk Students", index=False)

        # Sheet 5 — Milestones
        if not st.session_state.milestones.empty:
            st.session_state.milestones.to_excel(writer, sheet_name="Milestones", index=False)

    # Download button
    file_name = (
        f"MarkTrack_{st.session_state.module_code}_"
        f"{st.session_state.academic_year.replace('/', '_')}.xlsx"
    )
    st.download_button(
        label="📥 Download Excel Report",
        data=buffer.getvalue(),
        file_name=file_name,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary"
    )

    st.markdown("---")
    st.subheader("What's included in the download:")
    sheets = [
        ("✅ Marksheet", "All students, their individual marks, final marks, and grade"),
        ("✅ Summary Report", f"Module info, class average, pass rate, min/max marks"),
        ("✅ Grade Distribution", "Breakdown of students per grade band with percentages"),
        ("✅ At-Risk Students", "Students within 10% of the pass mark (if any)"),
        ("✅ Milestones", "Your full list of module milestones and deadlines"),
    ]
    for sheet_name, desc in sheets:
        st.markdown(f"- **{sheet_name}** — {desc}")
