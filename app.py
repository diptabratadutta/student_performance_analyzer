from pathlib import Path
import sys

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

# Reuse the calculations written by the project team. The original file is
# named performance.py (lowercase). Register a compatibility alias so the
# unchanged analysis.py import `from Performance import ...` also works on
# Windows, where two files differing only by letter case cannot coexist.
import performance as performance_module
sys.modules.setdefault("Performance", performance_module)
from performance import calculate_performance
from analysis import (
    grade_distribution,
    overall_class_average,
    subject_wise_average,
    top_performers,
)

st.set_page_config(
    page_title="Student Performance Data Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

ROOT = Path(__file__).resolve().parent
CLEANED_FILE = ROOT / "data" / "students_cleaned.csv"
SUBJECTS = ["Maths", "Physics", "Chemistry", "English", "Computer"]
GRADE_ORDER = ["A+", "A", "B", "C", "D", "E", "F"]

# ------------------------------- Styling -------------------------------
st.markdown(
    """
    <style>
      :root { --navy:#17243b; --blue:#1674d1; --ink:#172033; --muted:#667085; }
      [data-testid="stHeader"] { background: transparent; }
      [data-testid="stToolbar"] { right: 1rem; }
      .block-container { padding-top: 1.35rem; padding-bottom: 2rem; max-width: 1500px; }
      [data-testid="stSidebar"] { background: #17243b; }
      [data-testid="stSidebar"] * { color: #f7f9fc !important; }
      [data-testid="stSidebar"] [data-testid="stRadio"] label { padding: .25rem 0; }
      [data-testid="stSidebar"] hr { border-color: #46536a; }
      .app-heading { display:flex; align-items:center; gap:12px; margin:0 0 2px 0; }
      .app-heading .emoji { font-size:30px; }
      .app-heading h1 { font-size: clamp(1.45rem, 2vw, 2rem); color:#172033; margin:0; font-weight:800; }
      .app-subtitle { color:#667085; margin:0 0 1.15rem 42px; font-size:.92rem; }
      .metric-card { border:1px solid #e6eaf0; border-radius:13px; padding:15px 17px; min-height:94px; box-shadow:0 2px 9px rgba(18,38,63,.045); }
      .metric-label { color:#475467; font-size:.82rem; margin-bottom:7px; }
      .metric-value { color:#172033; font-size:1.65rem; font-weight:800; line-height:1.2; }
      .metric-blue { background:#eaf4ff; }
      .metric-green { background:#e9f8ef; }
      .metric-purple { background:#f3edff; }
      .metric-coral { background:#fff0eb; }
      .panel { background:#fff; border:1px solid #e7ebf0; border-radius:13px; padding:12px 15px 8px 15px; }
      .panel-title { font-size:1rem; font-weight:750; color:#172033; margin:0 0 8px 0; }
      .insight-card { background:#f8fbff; border:1px solid #e3edf8; border-radius:12px; padding:13px; margin-bottom:10px; }
      .insight-title { color:#475467; font-size:.8rem; }
      .insight-value { color:#172033; font-weight:800; font-size:1.15rem; }
      .takeaway { background:#eaf4ff; border:1px solid #d7e9fc; padding:13px 16px; border-radius:12px; color:#24364b; }
      div[data-testid="stDataFrame"] { border:1px solid #e5e9ef; border-radius:10px; }
      .stTabs [data-baseweb="tab-list"] { gap:18px; }
      .stTabs [data-baseweb="tab"] { height:42px; }
      @media (max-width: 800px) { .block-container {padding-left:1rem;padding-right:1rem;} }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data

def load_and_calculate(csv_path: str, modified_time: float) -> pd.DataFrame:
    raw = pd.read_csv(csv_path)
    required = ["roll_number", "name", *SUBJECTS]
    missing = [column for column in required if column not in raw.columns]
    if missing:
        raise ValueError("The cleaned CSV is missing required columns: " + ", ".join(missing))
    raw = raw.copy()
    for subject in SUBJECTS:
        raw[subject] = pd.to_numeric(raw[subject], errors="coerce")
    raw = raw.dropna(subset=required).copy()
    # This calls the team's existing total/percentage/grade/result/rank logic.
    return calculate_performance(raw)


def heading():
    st.markdown(
        '<div class="app-heading"><span class="emoji">📊</span>'
        '<h1>Student Performance Data Analyzer</h1></div>'
        '<p class="app-subtitle">Analyze cleaned student records and academic performance.</p>',
        unsafe_allow_html=True,
    )


def metric_card(label: str, value: str, tone: str, icon: str):
    st.markdown(
        f'<div class="metric-card metric-{tone}">'
        f'<div class="metric-label">{icon} &nbsp; {label}</div>'
        f'<div class="metric-value">{value}</div></div>',
        unsafe_allow_html=True,
    )


def make_subject_chart(values: pd.Series, title: str = "Subject-wise Average Marks"):
    fig, ax = plt.subplots(figsize=(7.1, 3.25), dpi=130)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    bars = ax.bar(values.index, values.values, color="#2476d2", width=.68)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Average Marks", color="#344054", fontsize=9)
    ax.set_title(title, loc="left", fontsize=11, fontweight="bold", color="#172033", pad=12)
    ax.grid(axis="y", alpha=.2)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", labelrotation=18, labelsize=8, colors="#344054")
    ax.tick_params(axis="y", labelsize=8, colors="#667085")
    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#d0d5dd")
    for bar, value in zip(bars, values.values):
        ax.text(bar.get_x() + bar.get_width()/2, value + 1.4, f"{value:.1f}", ha="center", va="bottom", fontsize=8, color="#344054", fontweight="bold")
    fig.tight_layout()
    return fig


def make_grade_chart(grades: dict, total: int):
    counts = pd.Series(grades, dtype="int64").reindex(GRADE_ORDER, fill_value=0)
    counts = counts[counts > 0]
    fig, ax = plt.subplots(figsize=(5.4, 3.25), dpi=130)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    palette = ["#40a98b", "#69b7d9", "#2476d2", "#f0bd49", "#ed9651", "#e56b6f", "#8d79c6"]
    wedges, _ = ax.pie(
        counts.values,
        startangle=90,
        counterclock=False,
        colors=palette[: len(counts)],
        wedgeprops={"width": .34, "edgecolor": "white", "linewidth": 2},
    )
    ax.text(0, .08, f"{total}", ha="center", va="center", fontsize=19, fontweight="bold", color="#172033")
    ax.text(0, -.17, "Students", ha="center", va="center", fontsize=9, color="#667085")
    labels = [f"{grade}   {int(count)}" for grade, count in counts.items()]
    ax.legend(wedges, labels, loc="center left", bbox_to_anchor=(.92, .5), frameon=False, fontsize=8, labelcolor="#344054")
    ax.set_title("Grade Distribution", loc="left", fontsize=11, fontweight="bold", color="#172033", pad=12)
    fig.tight_layout()
    return fig


def show_top_table(data: pd.DataFrame, n: int = 5):
    top = top_performers(data, n=n).copy()
    top = top.sort_values(["Total", "name"], ascending=[False, True])
    display = pd.DataFrame({
        "Rank": top["Rank"].astype(int),
        "Student ID": top["roll_number"].astype(str),
        "Name": top["name"].astype(str),
        "Total": top["Total"].astype(int),
        "Percentage": top["Percentage"].map(lambda x: f"{x:.2f}%"),
        "Grade": top["Grade"],
    })
    st.dataframe(display, use_container_width=True, hide_index=True)


if not CLEANED_FILE.exists():
    st.error(f"Cleaned dataset not found: {CLEANED_FILE}")
    st.info("Place students_cleaned.csv inside the project's data folder.")
    st.stop()

try:
    df = load_and_calculate(str(CLEANED_FILE), CLEANED_FILE.stat().st_mtime)
except Exception as exc:
    st.error(f"Could not load the student dataset: {exc}")
    st.stop()

if df.empty:
    st.warning("No valid student records were found in the cleaned dataset.")
    st.stop()

# Sidebar navigation
with st.sidebar:
    st.markdown("<div style='text-align:center;font-size:43px;margin:10px 0 2px'>🎓</div>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align:center;margin-top:0'>Navigation</h3>", unsafe_allow_html=True)
    page = st.radio("Go to", ["Overview", "Student Records", "Individual Performance"], label_visibility="collapsed")
    st.markdown("---")
    if st.button("🔄 Refresh Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.markdown("---")
    st.caption(f"Loaded records: {len(df)}")
    st.caption(f"Subjects: {len(SUBJECTS)}")

heading()

# ------------------------------- Overview -------------------------------
if page == "Overview":
    class_average = overall_class_average(df)
    highest = float(df["Percentage"].max())
    pass_rate = float((df["Result"] == "Pass").mean() * 100)
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1: metric_card("Total Students", f"{len(df)}", "blue", "👥")
    with k2: metric_card("Class Average", f"{class_average:.2f}%", "green", "🏆")
    with k3: metric_card("Highest Percentage", f"{highest:.2f}%", "purple", "⭐")
    with k4: metric_card("Pass Percentage", f"{pass_rate:.2f}%", "coral", "✅")

    st.write("")
    left, right = st.columns([1.25, 1], gap="medium")
    with left:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        averages = pd.Series(subject_wise_average(df))
        st.pyplot(make_subject_chart(averages), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with right:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.pyplot(make_grade_chart(grade_distribution(df), len(df)), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("### 🏆 Top 5 Students")
    show_top_table(df, 5)

# ----------------------------- Student Records ----------------------------
elif page == "Student Records":
    search_col, grade_col = st.columns([2.2, 1])
    with search_col:
        search = st.text_input("🔎 Search by student name or ID", placeholder="Enter student name or ID...")
    with grade_col:
        grades = [g for g in GRADE_ORDER if g in set(df["Grade"].astype(str))]
        grade_filter = st.selectbox("Filter by grade", ["All", *grades])

    filtered = df.copy()
    if search.strip():
        mask = filtered["name"].astype(str).str.contains(search.strip(), case=False, na=False)
        mask |= filtered["roll_number"].astype(str).str.contains(search.strip(), case=False, na=False)
        filtered = filtered[mask]
    if grade_filter != "All":
        filtered = filtered[filtered["Grade"] == grade_filter]

    st.markdown(f"**Showing {len(filtered)} student(s)**")
    records = filtered.rename(columns={"roll_number": "Student ID", "name": "Name"}).copy()
    records["Percentage"] = records["Percentage"].map(lambda x: f"{x:.2f}%")
    st.dataframe(records, use_container_width=True, hide_index=True, height=440)
    st.download_button(
        "⬇️ Download Filtered Records",
        data=filtered.to_csv(index=False).encode("utf-8-sig"),
        file_name="student_performance_filtered.csv",
        mime="text/csv",
    )

# -------------------------- Individual Performance -------------------------
else:
    options = df.apply(lambda r: f"{r['name']} ({r['roll_number']})", axis=1).tolist()
    selected = st.selectbox("Select student", options)
    selected_index = options.index(selected)
    student = df.iloc[selected_index]

    m1, m2, m3 = st.columns(3, gap="medium")
    with m1: metric_card("Total Marks", f"{int(student['Total'])} / 500", "blue", "🏆")
    with m2: metric_card("Percentage", f"{student['Percentage']:.2f}%", "green", "💯")
    with m3: metric_card("Grade", str(student["Grade"]), "purple", "🎖️")

    overview_tab, subject_tab, grade_tab, insight_tab = st.tabs(
        ["Overview", "Subject Analysis", "Grade Trends", "Performance Insights"]
    )

    with overview_tab:
        c1, c2 = st.columns([1.35, 1], gap="medium")
        with c1:
            student_marks = student[SUBJECTS]
            fig, ax = plt.subplots(figsize=(7.2, 3.8), dpi=130)
            fig.patch.set_facecolor("white")
            ax.set_facecolor("white")
            bars = ax.bar(SUBJECTS, student_marks.values, color="#5146c8", width=.62)
            ax.set_ylim(0, 110)
            ax.set_ylabel("Marks", color="#344054")
            ax.set_title("Subject-wise Performance", loc="left", fontsize=11, fontweight="bold", color="#172033")
            ax.grid(axis="y", alpha=.2); ax.set_axisbelow(True)
            ax.tick_params(axis="x", rotation=18, labelsize=8, colors="#344054")
            for spine in ["top", "right", "left"]: ax.spines[spine].set_visible(False)
            for bar, value in zip(bars, student_marks.values):
                ax.text(bar.get_x()+bar.get_width()/2, value+1.5, f"{value:.0f}", ha="center", fontsize=9, color="#344054", fontweight="bold")
            fig.tight_layout()
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)
        with c2:
            st.markdown("#### Student Details")
            details = pd.DataFrame({"Field": ["Name", "Student ID", "Total", "Percentage", "Grade", "Result", "Rank"],
                                    "Value": [student["name"], student["roll_number"], int(student["Total"]), f"{student['Percentage']:.2f}%", student["Grade"], student["Result"], int(student["Rank"])]})
            st.dataframe(details, use_container_width=True, hide_index=True, height=300)

    with subject_tab:
        class_means = df[SUBJECTS].mean()
        student_values = student[SUBJECTS].astype(float)
        x = range(len(SUBJECTS))
        fig, ax = plt.subplots(figsize=(10, 4.5), dpi=130)
        fig.patch.set_facecolor("white"); ax.set_facecolor("white")
        width = .34
        ax.bar([i-width/2 for i in x], class_means.values, width, label="Class Avg", color="#55a6e8")
        ax.bar([i+width/2 for i in x], student_values.values, width, label="Selected Student", color="#5946c8")
        ax.set_xticks(list(x), SUBJECTS); ax.set_ylim(0, 110); ax.set_ylabel("Marks")
        ax.set_title("Subject Performance Comparison", loc="left", fontsize=12, fontweight="bold", color="#172033")
        ax.legend(frameon=False); ax.grid(axis="y", alpha=.2); ax.set_axisbelow(True)
        for spine in ["top", "right", "left"]: ax.spines[spine].set_visible(False)
        fig.tight_layout(); st.pyplot(fig, use_container_width=True); plt.close(fig)
        comparison = pd.DataFrame({"Subject": SUBJECTS, "Class Average": class_means.round(2).values,
                                   "Student Marks": student_values.values,
                                   "Difference": (student_values-class_means).round(2).values})
        st.dataframe(comparison, use_container_width=True, hide_index=True)

    with grade_tab:
        st.markdown("#### Class Grade Distribution")
        st.pyplot(make_grade_chart(grade_distribution(df), len(df)), use_container_width=True)
        st.caption("Grade distribution is calculated using the grade rules in the team's performance.py module.")

    with insight_tab:
        class_means = df[SUBJECTS].mean()
        best_subject = student[SUBJECTS].astype(float).idxmax()
        lowest_subject = student[SUBJECTS].astype(float).idxmin()
        st.markdown('<div class="insight-card"><div class="insight-title">Class Average</div>'
                    f'<div class="insight-value">{overall_class_average(df):.2f}%</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="insight-card"><div class="insight-title">Highest Score</div>'
                    f'<div class="insight-value">{student["Percentage"]:.2f}% · {student["name"]}</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="insight-card"><div class="insight-title">Class Pass Percentage</div>'
                    f'<div class="insight-value">{(df["Result"].eq("Pass").mean()*100):.2f}%</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="takeaway">💡 <b>Quick Takeaway</b><br>'
                    f"Strongest subject: <b>{best_subject}</b> ({student[best_subject]:.0f}/100). "
                    f"Area to improve: <b>{lowest_subject}</b> ({student[lowest_subject]:.0f}/100)."
                    '</div>', unsafe_allow_html=True)
