# AI-Empowered Document Accessibility & Conversion Suite

A full-stack project with two conversion modules:

**Module 1 — Word → Accessible PDF**
- Extracts every **image** and **hyperlink** from an uploaded Word document
- Uses AI to draft **alt text** for images and rewrite vague link labels
  ("click here" → a real description)
- Gives you a **review screen** to approve or correct every suggestion
  (this human-in-the-loop step is what makes the output actually reliable —
  fields left blank by the AI are visually flagged as "needs description"
  rather than filled with placeholder text)
- Builds a final **tagged, accessible PDF** with WeasyPrint

**Module 2 — PDF → Word**
- Upload any PDF and get back an editable `.docx`, rebuilt with `pdf2docx`
  (no extra native installs needed on Windows for this one)

Both modules share one **SQLite** database and one combined **history** page.

**Stack:** Python (Flask) · SQL (SQLite) · HTML/CSS/JavaScript

---

## Something erroring out? Run this first

```bash
cd app
python check_setup.py
```

This checks Python, every dependency, the WeasyPrint/GTK3 native library
(the #1 real cause of "everything is broken" on Windows), and the
uploads/outputs folders -- and tells you in plain English exactly what to
fix, instead of a wall of mixed-up tracebacks. Fix whatever it lists, run
it again until it says "Everything looks good!", then start the app.

## Quickest way to run it on Windows (recommended)

Two helper scripts are included so you can't accidentally skip a step:

1. Unzip this folder, open it in VS Code, open a terminal.
2. Double-click **`setup.bat`** in File Explorer (or run `.\setup.bat` in
   the VS Code terminal). This creates the virtual environment AND
   installs every dependency in one go. Run this only once.
3. Double-click **`run.bat`** (or run `.\run.bat`) every time you want to
   start the app. It activates the venv and launches Flask for you.
4. Open **http://127.0.0.1:5000** in your browser.

If you'd rather run the commands yourself, or you're on Mac/Linux, follow
the manual steps below instead.

---

## 1. Open in VS Code

1. Unzip this folder.
2. In VS Code: `File > Open Folder…` → select the unzipped `pdf_accessibility` folder.
3. Open a terminal: `Terminal > New Terminal`.

## 2. Create a virtual environment (recommended)

```bash
python -m venv venv
```

Activate it:
- **Windows (PowerShell):** `venv\Scripts\Activate.ps1`
- **Windows (cmd):** `venv\Scripts\activate.bat`
- **Mac/Linux:** `source venv/bin/activate`

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

> **Note:** `requirements.txt` pins `pydyf==0.11.0`. This is required —
> `weasyprint==62.3` breaks with newer `pydyf` releases (0.12+) and will
> crash with `AttributeError: 'super' object has no attribute 'transform'`
> when generating the PDF. If you ever see that error, run
> `pip install pydyf==0.11.0` to fix it.

`weasyprint` (the PDF engine) needs a couple of system libraries the first
time you install it:

- **Windows:** install the [GTK3 runtime](https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases) so WeasyPrint can find Pango/Cairo. If `pip install weasyprint` complains about missing DLLs, install that runtime and restart your terminal.
- **Mac:** `brew install pango`
- **Linux (Debian/Ubuntu):** `sudo apt install libpango-1.0-0 libpangocairo-1.0-0`

## 4. Run the app

```bash
cd app
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

## 5. Try it

1. Upload any `.docx` file that has images and/or hyperlinks.
2. Review the AI-suggested alt text and link labels (edit anything that's wrong).
3. Click "Generate Accessible PDF" and download the result.
4. Visit **/history** to see every document you've converted, pulled from the SQL database.

---

## About the AI suggestions

Out of the box, alt-text/link suggestions are generated with a lightweight
rule-based fallback (so the whole app runs with zero extra downloads).

To get real AI-generated captions like the original project idea
(BLIP for image captioning, FLAN-T5 for link rewriting):

```bash
pip install transformers torch
```

`app/utils/ai_suggestions.py` will automatically detect these packages and
switch to using:
- `Salesforce/blip-image-captioning-base` for image alt text
- `google/flan-t5-base` for rewriting vague link text

(the first run will download the models from Hugging Face, so you'll need
an internet connection and a few GB of free space).

## Project structure

```
pdf_accessibility/
├── requirements.txt
├── README.md
└── app/
    ├── app.py                  # Flask routes (both modules)
    ├── check_setup.py          # Run this first to diagnose any setup issue
    ├── database.py             # SQLite data access layer
    ├── utils/
    │   ├── docx_converter.py   # .docx -> HTML, extract images/links
    │   ├── ai_suggestions.py   # alt text + link text generation
    │   ├── pdf_builder.py      # HTML -> tagged accessible PDF (Module 1)
    │   └── pdf_to_word.py      # PDF -> .docx (Module 2)
    ├── templates/               # Jinja2 + HTML pages (incl. error.html)
    ├── static/                  # CSS + JS
    ├── uploads/                 # uploaded files + intermediate HTML
    └── outputs/                 # generated PDFs and .docx files
```

## Notes for your viva / report

- **Why SQLite?** Zero setup, file-based SQL database — perfect for a
  student project, easy to swap for MySQL/PostgreSQL later by changing
  `database.py` only.
- **Why WeasyPrint?** It renders real HTML/CSS to PDF and keeps `alt`
  attributes on `<img>` tags in the output PDF's structure, which is the
  core requirement for an accessible, screen-reader-friendly PDF.
- **Human-in-the-loop review** is intentional: AI captioning is never
  100% reliable, so the review screen is the actual accessibility
  safeguard, not the AI model itself.
