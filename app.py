"""AI code review for Odoo modules, with a Gradio interface."""

import os
from pathlib import Path

import gradio as gr
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(override=True)
openai = OpenAI()
MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")
ODOO_ADDONS = Path(os.environ["ODOO_ADDONS_PATH"])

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
    system_prompt = REVIEW_PROMPT + f"Write the whole answer in {LANGUAGES[language]}, in markdown. Translate the severity labels too."
    yield from stream_llm(system_prompt, user_prompt, reasoning_effort="low")


with gr.Blocks(title="Revue de code Odoo") as view:
    gr.Markdown("# Revue de code Odoo")
    with gr.Row():
        with gr.Column():
            module_dd = gr.Dropdown(MODULES, label="Module Odoo", value=MODULES[0])
            first_files = list_module_files(MODULES[0])
            file_dd = gr.Dropdown(first_files, label="Fichier", value=first_files[0])
            language_dd = gr.Dropdown(list(LANGUAGES), label="Langue", value="Français")
            review_btn = gr.Button("Analyser", variant="primary")
        with gr.Column():
            review_out = gr.Markdown()

    module_dd.change(update_files, inputs=module_dd, outputs=file_dd)
    review_btn.click(review_file, inputs=[module_dd, file_dd, language_dd], outputs=review_out)

if __name__ == "__main__":
    view.launch()
