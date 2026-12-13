# Kaushal

**Prakhar Mishra · 230137003**  
Department of Mathematics, HBTU Kanpur  
Supervised by **Professor Rekha Bali**

Kaushal compares a student profile with 34 career paths and explains the contribution of recognized skills and examples of work. Its research dashboard explores 123,481 documents from three sources. The application runs on the local computer.

[Download the release ZIP](https://github.com/Anshuman0311/Kaushal/releases/latest/download/Kaushal.zip) · [Project report](documents/Kaushal.pdf) · [PowerPoint](documents/Kaushal.pptx) · [Presenter notes](documents/Presenter-notes.md)

## Run locally

Use Python 3.11, 64-bit. Extract the ZIP first. On Windows double-click **start.cmd**. The first launch needs internet access to install packages. Open http://127.0.0.1:8501 if the browser does not open automatically. Leave the terminal running. Stop with Ctrl+C.

For manual setup, run these commands from the directory containing streamlit_app.py. On macOS or Linux replace the activation line with `source .venv/bin/activate`.

```sh
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python verify.py
python -m streamlit run streamlit_app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Streamlit starts the local FastAPI engine on a free loopback port. The existing React interface runs inside the first tab. Use **Open full window** for a larger canvas. Two native Streamlit tabs allow skill comparisons and document downloads. No API key, model download, Node installation or separate server command is needed. Allow pop-ups for role reports. Uploads are processed locally and the app does not save uploaded files.

## Demonstration

1. Enter Python, SQL, Statistics, Excel. Under projects enter “Used SQL and Excel for sales forecasting”. Leave all markets selected.
2. Explore careers and open Data Analyst. Inspect coverage, fit, skill gaps and the two market histories. Try a hypothetical skill and reset it.
3. Remove “sales” from the project and rerun. Data Analyst moves to first place. This sensitivity to wording is a limitation worth showing.
4. Scroll to the map and switch indicators. In Research inspect the combined study and the held-out test.

## Evidence and boundaries

The 148,333 inputs produced 123,481 retained documents, including **2,476 resumes** and **121,005 advertisements**. The narrower ranking catalogue has 2,999 eligible mapped ads. A top-five hidden-skill recovery rate of 46.55% measures term recovery. It does not measure hiring accuracy. ATS-style coverage is a heuristic. Annual salary curves are modeled using title references and occupational wage distributions. Dates, assumptions and links appear with the charts.

The release contains anonymous counts, aggregate patterns for all six filter combinations, the study tables, analysis code, salary snapshots and prebuilt browser assets. The original private workspace retains source text, row-level records, embedding caches and training intermediates. They are unnecessary for the app. Rebuilding the research from scratch requires independently obtaining the exact provider files listed in config/approved_tables.json and satisfying the source terms. Use a separate working copy and new run identifier for research. Install analysis-requirements.txt for optional analysis tools.

Original collections include [Kaggle resumes](https://www.kaggle.com/datasets/snehaanbhawal/resume-dataset), [LinkedIn postings](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings) and [PromptCloud Naukri postings](https://www.kaggle.com/datasets/PromptCloudHQ/jobs-on-naukricom). See data/metadata/licenses.json for the source-specific notices, including attribution, share-alike and noncommercial restrictions. No rights to the underlying data are granted here. Market series use the World Bank, ILO, Natural Earth, Indian PLFS, US BLS, Indeed and Glassdoor. References and methods are in the report.

## Reproduction

- Run `python verify.py` to compare six complete ranking responses. For the browser smoke test install Playwright and Chrome, leave Streamlit running, and run `python tests/streamlit_smoke.py 8501`. The test refreshes three figures.
- The standalone explorer is available with `python -m uvicorn application.backend.main:app --host 127.0.0.1 --port 8772`. The optional tests in tests/e2e use this port, except browser.py which runs under scripts.browser_test.
- To rebuild the frontend, use npm ci inside application/frontend and run `npx esbuild main.tsx --bundle --minify --outfile=app.js`.
- From documents run `pdflatex Kaushal.tex` twice. Keep the adjacent output/pdf directory in place for Appendix A. The source uses standard LaTeX packages. Plots are included. To regenerate them use `python figures.py` with Matplotlib installed.
- The PowerPoint contains speaker notes. Its text is editable and its figures are exported study exhibits. A JavaScript slide builder is supplied for environments with @oai/artifact-tool. Run `node build.mjs .` inside documents in a scratch copy.
