# CS-251 Semester Project — Group 04 — Topic T6: String Matching

**Detailed learning guide:** [Algorithms, datasets and complete website README](ALGORITHMS_AND_WEBSITE_README.md)
explains all three algorithms and their time/space bounds, every website control,
alphabet choices, dataset sources, input lengths, traces and benchmark interpretation.

## Live demo: StringLab

**Deploy from GitHub:** use `backend` as the Render Web Service root and
`frontend` as the Vercel project root. See [DEPLOYMENT.md](DEPLOYMENT.md) for the
exact build/start commands and the two URL environment settings. Both roots are
self-contained; the original course files below remain in place.

The project now includes a Python FastAPI API in [backend/](backend/) and a
React + TypeScript interface in [frontend/](frontend/). The original algorithm
implementations and stored experimental results remain unchanged.

The backend virtual environment and frontend dependencies are already installed
on this machine. From the project root, use two PowerShell terminals:

```powershell
# Terminal 1: FastAPI
& './backend/.venv/Scripts/python.exe' backend/run.py --reload
```

```powershell
# Terminal 2: React
npm --prefix frontend run dev
```

Open **http://127.0.0.1:5173**. Interactive API docs: **http://127.0.0.1:8000/docs**.
Alternatively, use VS Code tasks **StringLab: API server** and **StringLab: Frontend**.

The demo includes custom-text searches, overlap highlighting, verified animated
traces, generated/custom live comparisons, recorded experiment charts with CSV
exports, and live searches over the full server log. Live runs use time-limited
workers and show skips/errors explicitly. Recorded evidence stays distinct from
current-machine timings. Fonts are bundled for use without an internet connection.

For a one-server demo, first run `npm --prefix frontend run build`, then start
the backend and open **http://127.0.0.1:8000**. See the [backend guide](backend/README.md)
and [frontend guide](frontend/README.md) for environment recreation, endpoints,
measurement limits, and tests. Do not package virtual environments, downloaded
Python runtimes, or `node_modules` for course submission.

---

**Course:** CS-251 Design and Analysis of Algorithms (BSCS-13A, Fall 2026)  
**Institution:** National University of Sciences and Technology (NUST) — SEECS  
**Instructor:** Dr. Adnan Rashid  
**Allocated Topic:** T6 — Exact String Matching (**Naïve**, **Rabin–Karp**, **Knuth–Morris–Pratt (KMP)**)  
**Submission Archive:** `CS251_Project_Group04_T6.zip`

---

## 1. Group Members & Contributions

| Role | Student Name | CMS ID | Primary Contributions |
|---|---|---|---|
| **Coordinator** | Syed Danish Abbas | `463657` | Problem model, Naïve algorithm (`naive_search`), CLI (`run_algorithm`), hand-checkable test suite, Naïve report & presentation sections |
| Member 2 | Muhammad Waleed Younas | `461215` | Rabin–Karp algorithm (`rabin_karp_search`), forced hash-collision experiments, 50,000-line server-log case study & `grep -ob` validation, Rabin–Karp report & presentation sections |
| Member 3 | Muhammad Ahmad | `479599` | KMP algorithm (`compute_prefix_function`, `kmp_search`), timing & `tracemalloc` benchmark harness, matplotlib figures, README & reproducibility, KMP report & presentation sections |

---

## 2. Repository Structure

```text
CS251_Project_Group04_T6/
├── README.md                                  # Exact reproduction & execution instructions
├── run_algorithm                              # Standard CLI wrapper (chmod +x)
├── environment.yml                            # Conda environment specification (cs251_t6)
├── requirements.txt                           # Pip fallback dependencies
├── src/
│   ├── algorithms.py                          # Naïve, Rabin–Karp, KMP (pure Python stdlib)
│   ├── run_algorithm.py                       # Standard CLI implementation
│   ├── datasets.py                            # Public-domain text loader & synthetic generators
│   ├── experiments.py                         # Controlled timing, comparison, collision & memory harness
│   ├── case_study.py                          # 50,000-line server-log generator & grep -ob validator
│   ├── plot_results.py                        # Generates all 7 figures and summary tables
│   ├── build_report.py                        # Compiles report/CS251_Group04_T6_Final_Report.pdf
│   └── build_presentation.py                  # Builds presentation/CS251_Group04_T6_Presentation.pptx
├── tests/
│   ├── test_correctness.py                    # 65 unit, prefix-trace, forced-collision, cross-check & CLI tests
│   ├── test_case_study.py                     # Server-log ground-truth, 30-line excerpt & grep -ob test
│   └── sample_inputs/                         # Permitted sample inputs for CLI demonstration
├── data/
│   ├── moby_dick.txt                          # Herman Melville, Moby-Dick (Project Gutenberg #2701)
│   ├── server_log.txt                         # Generated 50,000-line web-server log (seed 251)
│   ├── server_log_ground_truth.json           # Planted counts, line numbers, and byte offsets
│   ├── server_log_excerpt_30.txt              # 30-line hand-checkable excerpt (lines 101–130)
│   ├── case_study_validation.json             # Complete case-study timing & validation output
│   ├── raw_timing_results.csv                 # Raw median/min/max timing results (all experiments)
│   ├── raw_metrics_results.csv                # Exact character comparisons & RK spurious hits
│   ├── raw_collision_results.csv              # Rabin–Karp forced hash-collision sweep
│   ├── raw_memory_results.csv                 # Separate tracemalloc peak auxiliary memory runs
│   └── environment_info.json                  # Machine, OS, Python, and library versions
├── results/
│   ├── fig1_natural_english_runtime.png       # Natural English scaling (n = 10^4 .. 10^6)
│   ├── fig2_alphabet_size_runtime.png         # Random text over |Σ| in {2, 4, 26}
│   ├── fig3_adverse_inputs_runtime.png        # Adverse unary & repeated-prefix inputs
│   ├── fig4_pattern_length_scaling.png        # Pattern-length scaling (m in {5, 20, 100, 500})
│   ├── fig5_hash_collisions.png               # Forced hash-collision study (q = 7 .. 10^9+7)
│   ├── fig6_comparisons_and_memory.png        # Comparisons/char & tracemalloc peak space
│   ├── fig7_case_study_incidents.png          # Server-log case-study runtime & validation
│   ├── summary_metrics.csv                    # Summary table at n = 1,000,000, m = 20
│   └── summary_tables.md                      # Markdown summary tables
├── report/
│   └── CS251_Group04_T6_Final_Report.pdf      # Final 6–8 page PDF report
└── presentation/
    ├── CS251_Group04_T6_Presentation.pptx     # Week 16–17 presentation slides
    └── CS251_Group04_T6_Presentation.pdf      # PDF export of slides
```

---

## 3. Clean-Environment Setup (Conda)

All three string-matching algorithms use **only the Python 3 standard library**. External libraries (`matplotlib`, `numpy`, `pandas`, `pytest`, `weasyprint`, `python-pptx`, `pypdf`) are used solely for testing, plotting, and compiling deliverables.

```bash
# Option A: Recreate exact conda environment
conda env create -f environment.yml
conda activate cs251_t6

# Option B: Create manually with conda + pip
conda create -y -n cs251_t6 python=3.11 matplotlib numpy pandas pytest pip
conda activate cs251_t6
pip install weasyprint python-pptx pypdf
```

---

## 4. Exact Execution & Reproduction Instructions

### 4.1 Standard Command-Line Interface
```bash
# Run on a JSON or plain-text sample input
./run_algorithm --algorithm naive      --input tests/sample_inputs/sample_overlap.json
./run_algorithm --algorithm rabin_karp --input tests/sample_inputs/sample_log_snippet.txt --repeats 7
./run_algorithm --algorithm kmp        --input tests/sample_inputs/sample_log_snippet.txt --repeats 7

# Search the 50,000-line server log for an incident signature
./run_algorithm --algorithm kmp --input data/server_log.txt --pattern "ERROR 503" --repeats 7

# Force hash collisions in Rabin–Karp with a tiny modulus
./run_algorithm --algorithm rabin_karp --input data/server_log.txt --pattern "ERROR 503" --modulus 13
```
*(You can also run `python3 src/run_algorithm.py ...` directly on any platform.)*

### 4.2 Run the Full Correctness & Validation Test Suite
```bash
pytest -v tests/
```
All **66 tests** (hand-checkable edge cases, KMP prefix traces, forced Rabin–Karp collisions with `q ∈ {2, 3, 7, 13, 101}`, cross-checks against Python's `str.find`, CLI smoke tests, and server-log `grep -ob` validation) pass.

### 4.3 Reproduce All Experiments, Case Study, Figures, Report & Slides
```bash
# 1. Run the 50,000-line server-log case study and grep -ob validation (~1.5 min)
python3 src/case_study.py

# 2. Run the full controlled experimental suite (seed 251, median of 7 runs, ~5 min)
python3 src/experiments.py

# 3. Regenerate all 7 matplotlib figures and summary tables in results/
python3 src/plot_results.py

# 4. Recompile the final PDF report
python3 src/build_report.py
```

The StringLab presentation has **11 main slides and two hidden optional appendices**,
with native editable PowerPoint charts, tables, algorithm diagrams and timed speaker
notes. It covers the React/FastAPI architecture, algorithm walkthroughs, recorded
experiments and the live demo. To update both
the PowerPoint and its PDF export on **Windows with desktop PowerPoint and Excel
installed**, run from the project root:

```powershell
powershell -NoProfile -File src/update_presentation_demo.ps1
```

The Word rehearsal script divides the 4:50 talk among Danish (slides 1–4),
Waleed (slides 5–7) and Ahmad (slides 8–11). It includes spoken paragraphs,
demo cues, expanded algorithm explanations and viva preparation. Rebuild it
on Windows with desktop Word installed:

```powershell
powershell -NoProfile -File src/build_presentation_script.ps1
```

Both builders read `src/presentation_content.json` to keep timing, ownership
and slide notes aligned. Deliverables are in `presentation/`. The PDF includes
the two appendix slides for reference; the PowerPoint hides them during the
main slideshow. The earlier `src/build_presentation.py` and
`src/redesign_presentation.ps1` generators produce older layouts and will
overwrite the current presentation if run. Updating the current deck does not
rerun or change the original algorithm experiments.

---

## 5. Summary of Implemented Algorithms & Key Findings

| Algorithm | Preproc. | Expected Time | Worst-Case Time | Aux. Space | Key Empirical Takeaway |
|---|---|---|---|---|---|
| **Naïve** | $O(1)$ | $O(n)$ on large $\|\Sigma\|$ | $O(nm)$ | $O(1)$ (~200 B) | Fastest or tied on high-entropy English text & ASCII logs (~1.00–1.04 cmp/char), but **143× slower** than KMP on adverse `a^n` (`n=10^5, m=500`). |
| **Rabin–Karp** | $\Theta(m)$ | $O(n + km)$ with few collisions | $O(nm)$ | $O(1)$ (~360 B) | Zero observed spurious hits at $q=10^9+7$ in the recorded sweep, not a universal guarantee. Repeated true matches still require verification; about **161× slower** than KMP on the recorded unary all-match case. |
| **KMP** | $\Theta(m)$ | $\Theta(n + m)$ | $\Theta(n + m)$ | $\Theta(m)$ (~40 B/char) | Linear worst-case time; wins **8/12** recorded text-size workloads at $n=10^6$. The clean implementation can repeat comparisons, so do not claim a strict $2n$ actual scan-comparison bound. |

---

## 6. Recorded Experimental Environment
- **CPU:** 13th Gen Intel(R) Core(TM) i5-1335U (12 logical cores)
- **RAM:** 15.47 GB
- **OS:** Linux 6.6.87.1-microsoft-standard-WSL2 (x86_64)
- **Interpreter:** Python 3.11.18 (CPython) in conda environment `cs251_t6`
- **Libraries:** `matplotlib 3.11.2`, `numpy 2.4.6`, `pandas 3.1.0`, `pytest 9.1.1`
- **Controls:** Seed `251`, `time.perf_counter_ns()`, separate `tracemalloc` and instrumented passes. Of 300 stored timing rows, 299 use seven repetitions and one uses three. The historical 60-second threshold is checked after a call returns; the live API instead uses a killable 12-second worker. See the [detailed guide](ALGORITHMS_AND_WEBSITE_README.md#13-how-execution-and-measurement-work) for the distinction.
