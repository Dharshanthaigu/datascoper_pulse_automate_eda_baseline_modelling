# Pulse - Learning Journal

This document is a detailed technical record of how Pulse was built: every
core pandas/numpy/Python concept used, why it was chosen, and every real
error encountered along the way with its root cause and fix. The README
covers *what* the project does; this covers *how* and *why*, including the
mistakes.

---

## Table of Contents

1. [Environment Setup, Start to Finish](#environment-setup-start-to-finish)
2. [Core Concepts Used](#core-concepts-used)
3. [Full Error Log](#full-error-log)

---

## Environment Setup, Start to Finish

### 1. Project folder + virtual environment

```powershell
mkdir C:\Dev\pulse
cd C:\Dev\pulse
python -m venv venv
.\venv\Scripts\Activate
```

**Why a venv:** isolates this project's dependencies (pandas, scikit-learn,
etc.) from whatever else is installed system-wide on Windows. Without it,
two projects needing different library versions would conflict.

**Why `.\venv\Scripts\Activate` every time:** activation puts `venv\Scripts`
at the front of PATH for that terminal session only. Close the terminal,
and you're back to system Python - there is no "stays activated forever."
The `(venv)` prefix in the prompt is the visual confirmation it worked.

### 2. Installing dependencies

```powershell
pip install pandas numpy matplotlib scikit-learn jinja2 pytest
pip freeze > requirements.txt
```

**Why `pip freeze > requirements.txt`:** captures the *exact* versions
installed, not just the package names. This is what lets someone else (or
CI) reproduce the identical environment with `pip install -r
requirements.txt`, rather than getting whatever the latest version happens
to be on install day, which could behave differently.

### 3. Installing the project itself as an editable package

```powershell
pip install -e .
```

**Why editable (`-e`):** without it, `import pulse` would fail unless the
code was copied into Python's site-packages. The `-e` flag instead creates
a link back to the source folder, so `import pulse` works from anywhere in
the venv while still letting you edit the source files directly and see
changes immediately - no reinstall needed for normal code edits (only
needed again when `setup.py` itself changes, e.g. adding `entry_points`).

### 4. setup.py and the console_scripts entry point

```python
from setuptools import setup, find_packages

setup(
    name="pulse",
    version="0.1.0",
    packages=find_packages(),
    entry_points={
        "console_scripts": [
            "pulse=pulse.cli:main",
        ],
    },
)
```

**`find_packages()`:** auto-discovers every folder containing an
`__init__.py` (i.e. every real Python package) under the project root, so
`pulse/core` and `pulse/utils` get included automatically without listing
them by hand.

**`entry_points` / `console_scripts`:** tells setuptools "generate an
executable called `pulse` that, when run, imports `pulse.cli` and calls its
`main()` function." This is literally what turns `python -m pulse.cli run
...` into just `pulse run ...` - a real shell command. Internally, pip
writes a small `.exe` (on Windows) into `venv\Scripts\pulse.exe` that does
exactly that import-and-call.

### 5. Project structure (final)

```
pulse/
├── pulse/
│   ├── cli.py
│   ├── core/
│   │   ├── loader.py
│   │   ├── cleaner.py
│   │   ├── merger.py
│   │   ├── eda.py
│   │   ├── report.py
│   │   └── model.py
│   └── utils/
│       └── logger.py
├── templates/
│   └── report.html
├── tests/
├── data/raw/  (committed)  +  data/processed/  (gitignored)
├── results/  (gitignored)
├── .github/workflows/ci.yml
├── setup.py
├── requirements.txt
└── .gitignore
```

### 6. Git + GitHub

```powershell
git init
git config user.name "..."
git config user.email "..."
git add .
git commit -m "..."
git remote add origin https://github.com/<user>/<repo>.git
git branch -M main
git push -u origin main
```

**Why commit locally throughout but delay the push:** the original plan
was to build the entire project first so the GitHub history shows a
complete, working tool from the start, rather than a repo with weeks of
half-finished commits. (In practice, an early push happened by accident -
harmless, just not the original plan - and pushing was later resumed
incrementally instead.)

### 7. CI (GitHub Actions)

`.github/workflows/ci.yml` runs `pytest -v` on every push to `main`, on a
clean Ubuntu runner with Python 3.12 (deliberately different from the local
dev machine's Python 3.14.6 - see Error Log entry on this). This proves the
project works from a completely fresh checkout, not just "on my machine."

---

## Core Concepts Used

### Python fundamentals

**Lists & dicts (`loader.py`)**
```python
sample: List[Dict[str, str]] = []
...
sample.append(dict(row))
```
`csv.DictReader` turns each CSV row into an ordinary dict keyed by column
name. Building a list of these dicts (capped at `sample_rows`) gives a
lightweight, dependency-free preview of a file's structure before ever
loading it into pandas - useful for quickly inspecting an unfamiliar CSV.

**File I/O (`loader.py`)**
```python
with open(path, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
```
`newline=""` is required when using the `csv` module on Windows - without
it, Windows' CRLF line endings can cause the csv module to see extra blank
rows. `encoding="utf-8"` is explicit rather than relying on the OS default,
which avoids silent mojibake on files with non-ASCII characters.

**argparse subcommands (`cli.py`)**
```python
subparsers = parser.add_subparsers(dest="command", required=True)
p_clean = subparsers.add_parser("clean", help="...")
p_clean.set_defaults(func=cmd_clean)
```
Each subcommand (`clean`, `merge`, `eda`, `train`, `run`) gets its own
argument set and is wired to a specific function via `set_defaults(func=
...)`. `main()` then just calls `args.func(args)` - no manual if/elif chain
needed to dispatch to the right command.

### pandas

**Reading/writing CSVs (`loader.py`)**
```python
df = pd.read_csv(path)
df.to_csv(path, index=False)
```
`index=False` on write is important - without it, pandas writes its
internal row-number index as an extra unnamed column, which then
re-appears as `Unnamed: 0` if the file is reloaded. Caught explicitly by
`test_save_csv_does_not_write_index_column`.

**Null detection and handling (`cleaner.py`)**
```python
nulls = df.isnull().sum()
df = df.dropna(thresh=thresh, axis=1)
df[col] = df[col].fillna(median_val)
```
`isnull().sum()` gives a per-column count of missing values. `dropna(thresh=
N, axis=1)` drops *columns* (axis=1) that have fewer than N non-null
values - used here to drop columns where too high a percentage are null
(e.g. Titanic's `Cabin`, which is mostly empty) rather than trying to
meaningfully fill them. `fillna(median_val)` replaces remaining numeric
nulls with the column's median rather than mean, since median is robust to
outliers (a few extreme values won't skew it the way they would a mean).

**Duplicate removal (`cleaner.py`)**
```python
df = df.drop_duplicates()
```
Compares every column across rows; a row is a duplicate only if *all*
column values match another row exactly.

**String cleaning (`cleaner.py`)**
```python
df[col] = df[col].str.strip()
lowered = df[col].astype(str).str.lower()
n_unique_orig = int(df[col].astype(str).nunique())
n_unique_lower = int(lowered.nunique())
if n_unique_orig > n_unique_lower:
    df[col] = lowered
```
`.str.strip()` removes leading/trailing whitespace across an entire
column in one vectorized call (no manual loop). The casing-standardization
logic compares how many *unique* values exist before vs. after
lowercasing - if lowercasing reduces the count (e.g. "Yes"/"yes"/"YES" all
collapsing to "yes"), that's a signal the column had inconsistent casing
representing the same underlying values, so the column gets lowercased.

**groupby + aggregation (`merger.py`)**
```python
agg = (
    orders.groupby("customer_id")
    .agg(total_amount=("amount", "sum"), order_count=("order_id", "count"))
    .reset_index()
)
```
`groupby("customer_id")` buckets all order rows by customer, and `.agg(...)`
computes one summary statistic per bucket - total spend and number of
orders per customer - collapsing 500 order rows down to one row per
customer. `.reset_index()` turns the resulting groupby index back into a
normal column so it can be merged like any other DataFrame.

**merge / join (`merger.py`)**
```python
merged = customers.merge(agg, on="customer_id", how="inner")
```
Equivalent to a SQL inner join: keeps only customers that have a matching
`customer_id` in the aggregated orders table. Any customer with zero orders
would be dropped - which is why the code separately calculates and reports
`customers_without_orders` *before* the join, so that information isn't
silently lost.

**select_dtypes (`cleaner.py`, `eda.py`, `model.py`)**
```python
numeric_cols = df.select_dtypes(include="number").columns
str_cols = df.select_dtypes(include=["object", "string"]).columns
```
Filters columns by their pandas dtype rather than checking each one
manually - used throughout to apply different cleaning/encoding logic to
numeric vs. text columns.

**describe() (`eda.py`)**
```python
df.describe(include="all").fillna("")
```
Generates summary statistics (count, mean, std, min/max for numeric;
unique/top/freq for categorical) for every column in one call.
`include="all"` ensures non-numeric columns are included too (by default
`describe()` only covers numeric columns). `.fillna("")` cleans up the
NaN cells that naturally appear where a stat doesn't apply to a given dtype
(e.g. "mean" doesn't apply to a string column).

### numpy (used indirectly through pandas/sklearn)

pandas DataFrames are built on numpy arrays under the hood - every column
is effectively a numpy array with a dtype. This project doesn't call numpy
directly very often, but it's present every time pandas does numeric work:
`.median()`, `.sum()`, `corr()`, and sklearn's internal matrix operations
all operate on numpy arrays. The correlation matrix in `eda.py`
(`numeric_df.corr()`) returns a DataFrame, but the actual correlation math
is numpy linear algebra underneath.

### matplotlib

**Non-interactive backend (`eda.py`)**
```python
matplotlib.use("Agg")
```
Must be set *before* importing `pyplot`. "Agg" is a backend that renders to
an image buffer instead of trying to open a GUI window - required in a
CLI/server/CI context where there's no display to show a window on. Without
this, matplotlib can crash or hang on headless environments like GitHub
Actions runners.

**Figure to base64 (`eda.py`)**
```python
buf = io.BytesIO()
fig.savefig(buf, format="png", bbox_inches="tight", dpi=100)
plt.close(fig)
buf.seek(0)
encoded = base64.b64encode(buf.read()).decode("utf-8")
```
Renders the chart into an in-memory byte buffer instead of a file on disk,
then base64-encodes those bytes into a text string that can be embedded
directly inside an HTML `<img src="data:image/png;base64,...">` tag - so
the HTML report is a single self-contained file with no separate image
files to manage or lose. `plt.close(fig)` is necessary to free memory;
without it, matplotlib keeps every figure open in memory for the life of
the process, which would leak memory across many chart generations.

### Jinja2

**Template rendering (`report.py`)**
```python
env = Environment(loader=FileSystemLoader(TEMPLATE_DIR), autoescape=select_autoescape(["html"]))
template = env.get_template("report.html")
html = template.render(dataset_name=..., charts=..., dtypes=...)
```
Jinja2 separates the HTML *structure* (in `report.html`, with `{{ }}`
placeholders and `{% if %}` / `{% for %}` logic) from the Python *data*
that fills it in. `autoescape=select_autoescape(["html"])` automatically
escapes special HTML characters in any inserted text (preventing a stray
`<` or `&` in a column name from breaking the page's HTML structure).

### scikit-learn

**Train/test split (`model.py`)**
```python
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
```
Splits data so the model is trained on 80% and evaluated on the remaining
20% it never saw during training - this is what makes the accuracy score
meaningful rather than just memorization. `random_state=42` makes the split
reproducible (same split every run). `stratify=y` ensures the train and
test sets each preserve the same proportion of each class as the full
dataset - important for Titanic since survival isn't 50/50.

**Label encoding (`model.py`)**
```python
df[col] = LabelEncoder().fit_transform(df[col].astype(str))
```
sklearn models require numeric input - `LabelEncoder` converts text
categories (e.g. "male"/"female") into integers (0/1) so the model can use
them. Simple and explicit rather than one-hot encoding, appropriate for a
baseline model rather than a tuned production pipeline.

**Logistic Regression + Random Forest (`model.py`)**
```python
LogisticRegression(max_iter=1000, random_state=42)
RandomForestClassifier(random_state=42)
```
Two different baseline algorithm families on purpose: Logistic Regression
is a simple linear model (fast, interpretable, a good sanity-check
baseline), Random Forest is an ensemble of decision trees (usually a
stronger baseline that captures non-linear patterns). Comparing both gives
a sense of whether the problem benefits from a more complex model - in this
project's results, Random Forest (0.8101 accuracy) modestly outperformed
Logistic Regression (0.7989), suggesting some non-linear structure in the
Titanic data.

**Metrics (`model.py`)**
```python
accuracy_score(y_test, preds)
precision_score(y_test, preds, average="weighted", zero_division=0)
recall_score(...)
f1_score(...)
confusion_matrix(y_test, preds)
```
Accuracy alone can be misleading on imbalanced classes (e.g. a model that
always predicts "did not survive" could still score high accuracy if most
passengers didn't survive). Precision, recall, and F1 give a fuller
picture; the confusion matrix shows the exact breakdown of correct/
incorrect predictions per class. `average="weighted"` handles the
multi-class-capable calculation correctly even though this project's
target is binary. `zero_division=0` prevents a warning/crash if a class is
never predicted in a given run.

### pytest

**Fixtures (used throughout `tests/`)**
```python
@pytest.fixture(scope="module")
def cleaned_titanic():
    df, _ = clean(load_csv("data/raw/titanic.csv"))
    return df
```
A fixture is reusable setup code that pytest automatically provides to any
test function that requests it as a parameter. `scope="module"` means the
expensive load+clean operation runs once per test *file*, not once per
individual test - meaningfully faster when many tests in the same file need
the same starting data.

**tmp_path (used in several test files)**
```python
def test_save_csv_creates_file(tmp_path):
    output_path = str(tmp_path / "out.csv")
```
A built-in pytest fixture that provides a unique, automatically-cleaned-up
temporary directory per test - used so tests that write files don't pollute
the real project folders or interfere with each other.

**pytest.raises**
```python
with pytest.raises(FileNotFoundError):
    load_csv("data/raw/does_not_exist.csv")
```
Asserts that a specific exception type is raised inside the block - used
throughout to confirm error handling actually works as designed, not just
that the happy path works.

---

## Full Error Log

Every real error encountered while building this project, in the order
they occurred, with root cause and fix. Includes both genuine code bugs
and tooling/workflow mistakes - both are useful to have a record of.

### 1. pandas 3.0.4 / Python 3.14 - `nunique()` TypeError on Arrow-backed strings

- **Error:** `TypeError: '<' not supported between instances of 'str' and 'int'`
- **Where:** `cleaner.py`, casing-standardization step
- **Root cause:** pandas 3.0.4 on Python 3.14 returned a lazy/proxy value
  from `.nunique()` on Arrow-backed string-dtype columns that printed like
  an int but failed when compared with `>`.
- **Fix:** Forced `.astype(str)` before calling `.nunique()`, and wrapped
  the result in `int()` to force real evaluation rather than a lazy proxy.

### 2. `dropped_colums` vs `dropped_columns` typo

- **Error:** `KeyError: 'dropped_columns'`
- **Where:** `cleaner.py` audit dict
- **Root cause:** Misspelled dict key when first writing the audit dict
  (`dropped_colums`), then later code/tests referenced the correctly
  spelled `dropped_columns`.
- **Fix:** Corrected the key name to `dropped_columns` consistently.

### 3. NameError in `test_merger.py`

- **Error:** `NameError: name 'orders' is not defined`
- **Where:** `test_merge_returns_dataframe_and_audit`
- **Root cause:** Fixture unpacked as `customers, order = cleaned_data`
  (singular), but the function call used `orders` (plural) - a typo
  mismatch between the unpack and the call.
- **Fix:** Renamed the unpack variable to `orders`.

### 4. `pulse/setup.py` - stray duplicate file

- **Symptom:** An untracked file `pulse/setup.py` appeared in `git status`,
  separate from the real project-root `setup.py`.
- **Root cause:** Likely created accidentally during repeated attempts to
  get `entry_points` saved into `setup.py` - an edit landed in the wrong
  folder.
- **Fix:** Deleted the stray file with `Remove-Item pulse\setup.py`.

### 5. `setup.py` missing `entry_points` - `pulse` command not found

- **Error:** `'pulse' is not recognized as the name of a cmdlet...`,
  `Test-Path venv\Scripts\pulse.exe` returning `False` repeatedly
- **Root cause:** Multiple attempts to add `entry_points` to `setup.py`
  (a manual VS Code edit, then a PowerShell heredoc) were each followed
  immediately by `pip install -e .` and verification - but the actual
  file-write step was skipped or didn't take effect in two separate
  attempts, so `setup.py` still had its original content (no
  `entry_points`) every time `pip install` ran. `pip` was succeeding each
  time, just rebuilding from an unchanged file.
- **Fix:** Ran the `Set-Content` heredoc command in isolation, then
  immediately ran `Get-Content setup.py` to confirm the file had actually
  changed *before* running `pip install -e .` again. Only once the file
  genuinely contained `entry_points` did the install correctly generate
  `venv\Scripts\pulse.exe`.
- **Lesson:** Two Ctrl+C interruptions during earlier `pip install -e .`
  runs initially looked like the likely cause, but were a red herring -
  the real problem was upstream, in `setup.py` never actually being
  edited. When a fix doesn't take effect after multiple attempts, verify
  each individual step actually executed before re-running anything
  downstream of it.

### 6. `.gitignore` saved as literal heredoc text

- **Symptom:** `results/` (including `.csv`/`.html`/`.json` output files)
  showed as fully untracked in `git status`, despite `.gitignore`
  supposedly containing rules to ignore them.
- **Root cause:** Same pattern as Error 5 - a
  `@"..."@ | Out-File -Encoding utf8 .gitignore` heredoc command was typed
  directly into a file editor instead of being run as an actual PowerShell
  command, so the literal command text became the file's content instead
  of being executed.
- **Fix:** Ran the heredoc as a real terminal command (not pasted into an
  editor), simplified the rule to a single `results/` line instead of two
  narrower patterns, and verified with `Get-Content .gitignore`
  immediately afterward before trusting it.

### 7. Typo in `test_model.py` - wrong filename

- **Error:** `FileNotFoundError: CSV not found at: data/raw/titani.csv`
- **Where:** `cleaned_titanic` fixture in `test_model.py`
- **Root cause:** Typo while typing/pasting the test file - `titanic.csv`
  became `titani.csv` (missing the "c").
- **Fix:** Corrected the filename.

### 8. Pylance "could not be resolved" warning on `setuptools` import

- **Symptom:** VS Code/Pylance flagged
  `from setuptools import setup, find_packages` as unresolved.
- **Root cause (turned out to be real, not cosmetic):** Initially assumed
  to be a harmless IDE/interpreter-selection display issue (a common false
  alarm when VS Code's Python interpreter isn't pointed at the active
  venv). On closer check via
  `python -c "import setuptools; print(setuptools.__version__)"`, it
  turned out `setuptools` was genuinely **not installed** in the venv -
  some newer Python/venv setups don't auto-bundle `setuptools` the way
  older versions did.
- **Fix:** `pip install setuptools`, then re-ran `pip install -e .` and the
  full `pytest` suite to confirm nothing else was silently broken by its
  absence.
- **Lesson:** Don't assume an IDE warning is purely cosmetic just because
  it commonly is - a quick direct check (`python -c "import X"`) costs
  seconds and rules out a real bug masquerading as a display quirk.
