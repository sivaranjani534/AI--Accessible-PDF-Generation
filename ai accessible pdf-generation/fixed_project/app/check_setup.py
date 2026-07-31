"""
check_setup.py
--------------
Run this FIRST if anything errors out:

    python check_setup.py

It checks every piece this app depends on, one at a time, and tells you
in plain English exactly what's missing and how to fix it -- instead of
a Flask traceback that mixes several unrelated errors together.
"""

import sys

def ok(msg):
    print(f"  [OK]   {msg}")

def fail(msg):
    print(f"  [FAIL] {msg}")

print("=" * 60)
print("Checking your setup...")
print("=" * 60)

problems = []

# 1. Python version
print("\n1. Python version")
v = sys.version_info
if v >= (3, 9) and v < (3, 13):
    ok(f"Python {v.major}.{v.minor}.{v.micro} (supported)")
elif v >= (3, 13):
    print(f"  [WARN] Python {v.major}.{v.minor}.{v.micro} is newer than this app "
          f"was tested on. It will likely still work, but if you hit weird "
          f"errors, installing Python 3.11 or 3.12 alongside it and using "
          f"that for this project's venv is the safest fix.")
else:
    fail(f"Python {v.major}.{v.minor}.{v.micro} is too old. Install Python 3.11+.")
    problems.append("Upgrade Python to 3.11 or newer.")

# 2. Core packages
print("\n2. Required packages")
for pkg, import_name in [
    ("Flask", "flask"),
    ("mammoth", "mammoth"),
    ("beautifulsoup4", "bs4"),
    ("weasyprint", "weasyprint"),
    ("pydyf", "pydyf"),
    ("pdf2docx", "pdf2docx"),
]:
    try:
        __import__(import_name)
        ok(f"{pkg} is installed")
    except OSError as e:
        # WeasyPrint's own native-library error (GTK3 missing on Windows)
        fail(f"{pkg} is installed but failed to load its native libraries: {e}")
        problems.append(
            "Install the GTK3 runtime for Windows, then CLOSE and REOPEN your "
            "terminal (and VS Code) so it picks up the new PATH:\n"
            "     https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases\n"
            "     (Mac: run  brew install pango   |   Linux: sudo apt install libpango-1.0-0 libpangocairo-1.0-0)"
        )
    except ImportError:
        fail(f"{pkg} is NOT installed")
        problems.append(
            f"Run:  pip install -r requirements.txt   (from the project's top folder, "
            f"with your venv activated)"
        )

# 3. pydyf / weasyprint version compatibility (known breaking combo)
print("\n3. pydyf / WeasyPrint version compatibility")
try:
    import pydyf
    import weasyprint
    wv = getattr(weasyprint, "__version__", "unknown")
    pv = getattr(pydyf, "__version__", "unknown")
    if pv not in ("0.11.0",):
        print(f"  [WARN] pydyf version is {pv}, weasyprint is {wv}. "
              f"weasyprint==62.3 needs pydyf==0.11.0 exactly, or PDF "
              f"generation crashes with 'AttributeError: super object has "
              f"no attribute transform'. Fix: pip install pydyf==0.11.0")
        problems.append("Run:  pip install pydyf==0.11.0")
    else:
        ok(f"weasyprint {wv} + pydyf {pv} (known-good combo)")
except Exception:
    pass  # already reported above

# 4. Can we actually render a PDF end-to-end?
print("\n4. End-to-end PDF render test")
try:
    from weasyprint import HTML
    HTML(string="<h1>Test</h1>").write_pdf("/tmp/_check_setup_test.pdf" if sys.platform != "win32" else "check_setup_test.pdf")
    ok("Successfully generated a test PDF")
except Exception as e:
    fail(f"Could not generate a test PDF: {e}")
    problems.append("See the WeasyPrint fix under step 2/3 above.")

# 4b. PDF -> Word engine test
print("\n4b. PDF -> Word engine test")
try:
    from pdf2docx import Converter
    ok("pdf2docx / PyMuPDF imported successfully (no extra native installs needed)")
except Exception as e:
    fail(f"Could not import pdf2docx: {e}")
    problems.append("Run:  pip install -r requirements.txt")

# 5. Folders
print("\n5. Required folders")
import os
for folder in ("uploads", "outputs"):
    if os.path.isdir(folder):
        ok(f"'{folder}' folder exists")
    else:
        os.makedirs(folder, exist_ok=True)
        ok(f"'{folder}' folder was missing, created it")

print("\n" + "=" * 60)
if problems:
    print(f"Found {len(problems)} thing(s) to fix:\n")
    for i, p in enumerate(problems, 1):
        print(f"{i}. {p}\n")
else:
    print("Everything looks good! Run:  python app.py")
print("=" * 60)
