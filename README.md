# Improvement of "Voice AI in Firms: A Natural Field Experiment on Automated Job Interviews" (Jabarian and Henkel)

arXiv 2607.28222, version 2, September 2026.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, that goes from a recruiting firm's application records to the job offers, job starts and retention under human and AI
interviewers. The records are private, so no result of the paper has been reproduced from data. Everything is in `improved/`. It holds none of
the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://arxiv.org/abs/2607.28222v2. The authors published no code and no data for it. Section 2 of the report lists the places
  searched.
- **The paper's tables and figures as files**: in its source, https://arxiv.org/src/2607.28222v2. The checks of the paper's numbers read them.
- **The analysis plan**: AEA RCT Registry, trial 15385, https://www.socialscienceregistry.org/trials/15385.
- **The application and employment records**: private, held by PSG Global Solutions and given to the authors under a data-use agreement. The paper
  names no way to ask for them. The registry page has a button to request information that is not public.

## Running

Python 3.11 with numpy, pandas and scipy, PyMuPDF for the checks and statsmodels for the tests. From `improved/`, with the paper's source
unpacked in `arxiv_source/`:

    python3 code/printed_values.py arxiv_source                            # the paper's tables, to compare with
    python3 code/printed_checks.py arxiv_source out/checks_printed.txt     # checks of the paper's own numbers
    OMP_NUM_THREADS=1 python3 test/run_tests.py                            # made-up files, a few seconds

The step that needs the private records is in `improved/README.md`.
