# Odoo Code Review

A small Gradio app with two tools:

- an AI code review for the files of an Odoo module
- a help assistant for the ClinicLite desktop app

<img width="562" height="425" alt="Odoo Code Review screenshot" src="https://github.com/user-attachments/assets/46a1dc9f-79f9-43e3-be18-cd772366797e" />

Pick a module, one of its files and a language (French, English or Arabic), then click **Analyser**. The review is streamed into the page in the chosen language:

- a short explanation of what the file does
- at most 3 important problems, ranked by severity
- the relevant line, the impact and a suggested fix for each problem

The module manifest and security files are sent as context, so the model can take access rights into account.

The **Assistant ClinicLite** tab answers a question for a chosen role (secretary, doctor, cashier, lab technician or administrator). It uses a summary of the local ClinicLite source: functions, interface labels and access rights. Set `CLINICLITE_PATH` to the `src/cliniclite` folder.

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env
python app.py
```

Fill in `OPENAI_API_KEY`, `ODOO_ADDONS_PATH` and `CLINICLITE_PATH` in `.env` before starting.

The app only reads your local files. The selected Odoo file, or the ClinicLite summary, is sent to the OpenAI API. Neither project is included in this repository.

## Credits

Built as a personal exercise from Week 2 of the [LLM Engineering](https://github.com/ed-donner/llm_engineering) course by @ed-donner.

