"""The screen you use. Start with: ./run.command"""
import re

import streamlit as st

from analyzer import inputs, llm, matching, research, store

st.set_page_config(page_title="Job Analyzer", layout="wide")


def safe(text) -> str:
    """Web and model text is shown as plain text, never as links or images."""
    return re.sub(r"([\\`*_\[\]<>!#$|~])", r"\\\1", str(text))


def link(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        return ""
    return "[source](" + url.replace("(", "%28").replace(")", "%29").replace(" ", "%20") + ")"


def show(report: dict) -> None:
    job, s = report["job"], report["score"]
    st.header(f"{safe(job['role'])} at {safe(job['company'])}")
    a, b = st.columns(2)
    a.metric("Verdict", report["verdict"])
    b.metric("Match score", "n/a" if s["total"] is None else f"{s['total']}/100")
    for reason in report["reasons"]:
        st.markdown(f"- {safe(reason)}")
    for problem in report.get("problems", []):
        st.warning(f"This research step failed and was skipped. {safe(problem)}")

    st.subheader("Requirement by requirement")
    st.dataframe([{"Requirement": r["text"], "Type": r["kind"], "Status": r["status"],
                   "Proof from resume": r["evidence"] or r["note"]} for r in report["rows"]],
                 hide_index=True)
    if report["resume_tips"]:
        st.subheader("Resume suggestions")
        for tip in report["resume_tips"]:
            st.markdown(f"- {safe(tip)}")

    st.subheader("Salary")
    st.markdown(f"**In the job description:** {safe(job['stated_salary'] or 'not stated')}")
    for f in report["salary"]:
        st.markdown(f"- **{f['scope']}**, {safe(f['role'])}: {f['low_lpa']:g} to {f['high_lpa']:g} LPA. "
                    f"\"{safe(f['quote'])}\" {link(f['url'])}")
    if not report["salary"]:
        st.markdown("No reliable salary figures found.")
    if report.get("adzuna"):
        st.caption("Adzuna: number of advertised jobs by salary (rupees a year, lower end of each band)")
        st.bar_chart({"Jobs": report["adzuna"]})

    if report["company"]:
        st.subheader("Company")
        for topic, points in report["company"].items():
            st.markdown(f"**{research.TOPICS[topic][0]}**")
            for p in points:
                st.markdown(f"- {safe(p['point'])} {link(p['url'])}")
            if not points:
                st.markdown("- Not found (the free search can come back empty; running again may help)")
    if job["red_flags"]:
        st.subheader("Red flags in the job description")
        for flag in job["red_flags"]:
            st.markdown(f"- {safe(flag)}")
    st.caption("Open the sources before deciding. A small local model can misread things.")


def analyse(jd_text, resume_text, my_years, my_min, do_research) -> dict:
    with st.status("Working. This can take several minutes.") as status:
        status.write("Reading the job description")
        job = matching.parse_job(jd_text)
        if job["min_years"] and not my_years:
            st.warning("Your experience is set to 0 years. Change it in the left panel if that is wrong.")
        status.write("Matching your resume")
        judged = matching.judge(job, resume_text)
        s = matching.score(judged["rows"], job["min_years"], my_years, judged["domain_fit"])

        company, salary, adzuna, problems = {}, [], {}, []
        if do_research and job["company"]:
            for topic, (label, _) in research.TOPICS.items():
                status.write(f"Researching: {label}")
                try:
                    company[topic] = research.topic_facts(job["company"], topic)
                except llm.LLMError as e:
                    problems.append(f"{label}: {e}")
        if do_research and job["role"]:
            status.write("Looking for salary figures")
            try:
                salary = research.salary_figures(job["company"], job["role"], job["location"])
            except llm.LLMError as e:
                problems.append(f"Salary: {e}")
            adzuna = research.adzuna_histogram(job["role"])
        status.update(label="Done", state="complete")

    # Only pay stated by the employer affects the verdict.
    stated = job["stated_salary"]
    offered = 0.0
    if re.search(r"lpa|lakh|lac", stated, re.I):
        numbers = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", stated)]
        offered = max(numbers, default=0.0)
    result, reasons = matching.verdict(s["total"], s["missing_must"], offered, my_min)
    return {"job": job, "score": s, "rows": judged["rows"], "resume_tips": judged["resume_tips"],
            "company": company, "salary": salary, "adzuna": adzuna, "problems": problems,
            "verdict": result, "reasons": reasons}


st.title("Job Analyzer")
with st.sidebar:
    upload = st.file_uploader("Your resume", type=["pdf", "docx", "txt"])
    my_years = st.number_input("Your total experience (years)", 0.0, 50.0, 0.0, 0.5)
    my_min = st.number_input("Minimum pay you want (LPA, 0 to ignore)", 0.0, 1000.0, 0.0, 0.5)
    do_research = st.checkbox("Research company and salary", value=True)
    st.caption(f"Model: {llm.MODEL} (runs on this laptop)")

new_tab, history_tab = st.tabs(["New job", "History"])
with new_tab:
    url = st.text_input("Job link")
    pasted = st.text_area("Or paste the job description (used instead of the link)", height=220)
    if st.button("Analyse", type="primary"):
        try:
            if not upload:
                raise inputs.InputError("Upload your resume in the left panel first.")
            if not (pasted.strip() or url.strip()):
                raise inputs.InputError("Give a job link or paste the description.")
            resume_text = inputs.read_resume(upload.name, upload.getvalue())
            jd_text = pasted.strip() or inputs.read_job_link(url.strip())
            report = analyse(jd_text, resume_text, my_years, my_min, do_research)
            report["link"] = url.strip()
            store.save(report)
            st.session_state["report"] = report
        except (inputs.InputError, llm.LLMError) as e:
            st.error(str(e))
    if "report" in st.session_state:
        show(st.session_state["report"])

with history_tab:
    past = store.history()
    if not past:
        st.write("Nothing yet.")
    else:
        st.dataframe([{"Checked": p["created"], "Company": p["job"]["company"], "Role": p["job"]["role"],
                       "Score": p["score"]["total"], "Verdict": p["verdict"]} for p in past], hide_index=True)
        pick = st.selectbox(
            "Open a report", past, index=None,
            format_func=lambda p: f"{p['created']}  {p['job']['company']}  {p['job']['role']}")
        if pick:
            show(pick)
