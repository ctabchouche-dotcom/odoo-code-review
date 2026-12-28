# Odoo Code Review

A small Gradio app that reviews the files of an Odoo module with an OpenAI model.

![Odoo Code Review screenshot](screenshot.png)

Pick a module, one of its files and a language (French, English or Arabic), then click **Analyser**. The review is streamed into the page in the chosen language:

- a short explanation of what the file does
- at most 3 important problems, ranked by severity
- the relevant line, the impact and a suggested fix for each problem

The module manifest and security files are sent as context, so the model can take access rights into account.

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env
python app.py
```

Fill in `OPENAI_API_KEY` and `ODOO_ADDONS_PATH` in `.env` before starting.

The app only reads your Odoo files. The selected file is sent to the OpenAI API.

## Credits

Built as a personal exercise from Week 2 of the [LLM Engineering](https://github.com/ed-donner/llm_engineering) course by @ed-donner.
<img width="562" height="425" alt="Capture d&#39;écran 2026-12-28 134832" src="https://github.com/user-attachments/assets/46a1dc9f-79f9-43e3-be18-cd772366797e" />

