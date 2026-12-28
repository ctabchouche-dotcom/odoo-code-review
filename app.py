"""AI tools for local Odoo modules and the ClinicLite desktop app."""

import ast
import os
from pathlib import Path

import gradio as gr
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(override=True)
openai = OpenAI()
MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")
ODOO_ADDONS = Path(os.environ["ODOO_ADDONS_PATH"])
CLINICLITE_SRC = Path(os.getenv("CLINICLITE_PATH", ""))

MODULES = sorted(p.parent.name for p in ODOO_ADDONS.glob("*/__manifest__.py"))
if not MODULES:
    raise SystemExit(f"No Odoo modules found in {ODOO_ADDONS}")

REVIEW_PROMPT = """
You are a senior Odoo 19 developer doing a careful code review.
First explain briefly what the file does.
Then list at most 3 of the most important problems, ordered by severity.
Label each one: Critical, Medium or Minor.
For each problem, quote the relevant line, explain the concrete impact and propose a fix.
Only report real problems that you are confident about. Ignore style and speculative issues.
Take the manifest and security files into account before judging access rights.
If there is no important problem, say so.
"""

LANGUAGES = {"Français": "French", "English": "English", "العربية": "Arabic"}


def read_file(path, limit):
    return Path(path).read_text(encoding="utf-8", errors="ignore")[:limit]


ROLES = {
    "Secrétaire": "secretary",
    "Médecin": "doctor",
    "Caissier": "cashier",
    "Laborantin": "lab_tech",
    "Administrateur": "admin",
}

HELP_PROMPT = """
You are the help assistant of ClinicLite, a desktop app for a medical practice.
The user has the role: {role}.
Explain step by step how to do the task in the interface, using the real button and screen names.
Say clearly if this role is not allowed to do it.
If the information is missing from the source summary, say so.
Answer in {language}, in markdown without code blocks.

Source summary of ClinicLite:
{source}
"""


def stream_llm(system_prompt, user_prompt, reasoning_effort="none"):
    yield ""
    stream = openai.chat.completions.create(
        model=MODEL,
        reasoning_effort=reasoning_effort,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        stream=True,
    )
    result = ""
    for chunk in stream:
        if chunk.choices:
            result += chunk.choices[0].delta.content or ""
            yield result


def list_module_files(module):
    root = ODOO_ADDONS / module
    files = [root / "__manifest__.py"]
    for folder in ["models", "views", "security", "wizard", "controllers", "data"]:
        files += sorted(
            f for f in (root / folder).glob("*")
            if f.suffix in {".py", ".xml", ".csv"} and f.name != "__init__.py"
        )
    return [f.relative_to(root).as_posix() for f in files]


def update_files(module):
    files = list_module_files(module)
    return gr.Dropdown(choices=files, value=files[0])


def review_context(module, filename):
    root = ODOO_ADDONS / module
    files = [root / "__manifest__.py"] + sorted((root / "security").glob("*"))
    parts = []
    for f in files:
        name = f.relative_to(root).as_posix()
        if f.is_file() and name != filename:
            parts.append(f"### {name}\n{read_file(f, 6_000)}")
    return "\n\n".join(parts)


def review_file(module, filename, language="Français"):
    if filename not in list_module_files(module):
        yield "Choisissez un fichier de ce module."
        return
    content = read_file(ODOO_ADDONS / module / filename, 40_000)
    user_prompt = (
        f"Module: {module}\nFile to review: {filename}\n\n{content}\n\n"
        f"Context (do not review these files):\n{review_context(module, filename)}"
    )
    if language not in LANGUAGES:
        yield "Choisissez une langue proposée."
        return
    system_prompt = REVIEW_PROMPT + f"Write the whole answer in {LANGUAGES[language]}, in markdown. Translate the severity labels too."
    yield from stream_llm(system_prompt, user_prompt, reasoning_effort="low")


def summarize_python(path):
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return ""
    lines = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
            doc = ast.get_docstring(node) or ""
            lines.append(f"{node.name}: {doc.splitlines()[0] if doc else ''}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            text = node.value.strip()
            if 2 < len(text) < 80 and "\n" not in text and (" " in text or text[:1].isupper()):
                lines.append(f'"{text}"')
    return "\n".join(dict.fromkeys(lines))


def read_cliniclite():
    if not (CLINICLITE_SRC / "services" / "access.py").is_file():
        return ""
    parts = [read_file(CLINICLITE_SRC / "services" / "access.py", 2_000)]
    for folder in ["ui", "services", "models"]:
        for path in sorted((CLINICLITE_SRC / folder).glob("*.py")):
            if path.name in {"__init__.py", "theme.py", "access.py"}:
                continue
            summary = summarize_python(path)[:2_000]
            if summary:
                parts.append(f"### {folder}/{path.name}\n{summary}")
    return "\n\n".join(parts)


CLINICLITE_INFO = read_cliniclite()


def help_cliniclite(question, role, language):
    question = (question or "").strip()
    if not CLINICLITE_INFO:
        yield "Le dossier ClinicLite est introuvable. Vérifiez CLINICLITE_PATH dans .env."
        return
    if not question:
        yield "Écrivez une question."
        return
    if role not in ROLES or language not in LANGUAGES:
        yield "Choisissez un profil et une langue proposés."
        return
    system_prompt = HELP_PROMPT.format(
        role=ROLES[role],
        language=LANGUAGES[language],
        source=CLINICLITE_INFO,
    )
    yield from stream_llm(system_prompt, question)


with gr.Blocks(title="Outils IA") as view:
    with gr.Tabs():
        with gr.Tab("Revue Odoo"):
            with gr.Row():
                with gr.Column():
                    module_dd = gr.Dropdown(MODULES, label="Module Odoo", value=MODULES[0])
                    first_files = list_module_files(MODULES[0])
                    file_dd = gr.Dropdown(first_files, label="Fichier", value=first_files[0])
                    review_language = gr.Dropdown(list(LANGUAGES), label="Langue", value="Français")
                    review_btn = gr.Button("Analyser", variant="primary")
                with gr.Column():
                    review_out = gr.Markdown()

        with gr.Tab("Assistant ClinicLite"):
            with gr.Row():
                with gr.Column():
                    question_box = gr.Textbox(label="Votre question", lines=3)
                    role_dd = gr.Dropdown(list(ROLES), label="Profil", value="Secrétaire")
                    help_language = gr.Dropdown(list(LANGUAGES), label="Langue", value="Français")
                    help_btn = gr.Button("Répondre", variant="primary")
                with gr.Column():
                    help_out = gr.Markdown()

    module_dd.change(update_files, inputs=module_dd, outputs=file_dd)
    review_btn.click(review_file, inputs=[module_dd, file_dd, review_language], outputs=review_out)
    help_btn.click(help_cliniclite, inputs=[question_box, role_dd, help_language], outputs=help_out)

if __name__ == "__main__":
    view.launch()
