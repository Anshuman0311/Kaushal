"""Kaushal local workspace. Run with streamlit run streamlit_app.py."""
import socket
import threading
import time
from pathlib import Path
import streamlit as st
import uvicorn
from application.backend.main import app, engine, summary
from src.common import read

st.set_page_config(page_title="Kaushal", layout="wide", initial_sidebar_state="collapsed")
@st.cache_resource
def local_service(host):
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="warning"))
    threading.Thread(target=server.run, kwargs={"sockets":[sock]}, daemon=True).start()
    for _ in range(200):
        if server.started:
            return f"http://{host}:{sock.getsockname()[1]}/"
        time.sleep(.025)
    raise RuntimeError("The local analysis service did not start.")

from urllib.parse import urlparse
host = "localhost" if urlparse(st.context.url).hostname == "localhost" else "127.0.0.1"
url = local_service(host)
st.markdown("<style>.block-container{padding-top:2.8rem;padding-bottom:1rem;max-width:1440px}</style>", unsafe_allow_html=True)
app_tab, research, files = st.tabs(["Kaushal", "Skill statistics", "Project documents"])
with app_tab:
    st.iframe(url,height=860,alt="Kaushal career explorer")
    st.link_button("Open full window",url)
with research:
    st.header("Skills across the combined study")
    pooled=summary["combined"]
    cols=st.columns(3)
    for col,label,value in zip(cols,["Documents","Resumes","Ranked roles"],[engine.corpus_size,engine.stats.total,len(engine.jobs)]):
        col.metric(label,f"{value:,}")
    skills=pooled["combined_skills"]
    chosen=st.multiselect("Compare skills",[r["skill"] for r in skills],default=[r["skill"] for r in skills[:6]])
    subset=[r for r in skills if r["skill"] in chosen]
    if subset:
        st.bar_chart(subset,x="skill",y="percent",horizontal=True,color="#136456")
        st.dataframe(subset,hide_index=True)
    st.caption("Percent of retained documents mentioning the skill. One document may mention several skills.")
    st.subheader("Hidden skill recovery")
    st.dataframe(pooled["masked_test"],hide_index=True)
    st.caption("Top 1 and top 5 are percentages of eligible test documents. The Research view in Kaushal includes the full analysis.")
with files:
    st.header("Kaushal project documents")
    for name in ["Kaushal.pdf","Kaushal.pptx","Kaushal.tex","Presenter-notes.md"]:
        path=Path("documents")/name
        if path.exists():
            st.download_button("Download "+name,path.read_bytes(),file_name=name)
