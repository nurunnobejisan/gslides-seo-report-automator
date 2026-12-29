# GSlides SEO & AI Visibility Report Automator

Half-automation tool for generating client-ready **Cogwheel Marketing — Final SEO & AI Visibility Analysis** presentations directly from a dummy Google Slides template and a single JSON data file.

---

## Features

- **Template-Safe Copying:** Duplicates your dummy Google Slides template so the original deck is never modified.
- **Auto-Cleanup:** Removes the internal instruction slide (`ob_rules`) automatically.
- **Smart Replacement Engine:** Replaces dummy labels, client/hotel metadata, KPIs, auto-calculated deltas (`▲` / `▼` / `●`), work completed totals, and Appendix A2 notes in a single batch call.
- **Dry-Run Mode:** Preview every planned text and metric replacement before creating a slide deck.
- **Zero External Python Dependencies:** Uses Python 3.9+ standard library with the `gslides` CLI.

---

## Project Structure

```text
gslides-seo-report-automator/
├── generate_report.py           # Main automation CLI script
├── client_data.template.json    # Structured input template for client data
├── requirements.txt             # Runtime dependency notes
├── .gitignore                   # Protects secrets and client-specific outputs
└── README.md                    # Documentation
```

---

## Quick Start

### 1. Create your client data file
```bash
cp client_data.template.json my_client.json
```
Fill in `my_client.json` with your client's real values (hotel name, domain, dates, organic revenue/traffic, ranking keywords, AI visibility, share of voice, work completed counts, and Appendix A2 notes).

### 2. Preview all replacements (Dry Run)
```bash
python3 generate_report.py --data my_client.json --dry-run
```

### 3. Generate the Google Slides report
```bash
python3 generate_report.py --data my_client.json
```
The script prints the direct link to your newly generated Google Slides deck.

---

## CLI Options

| Flag | Description |
| :--- | :--- |
| `--data <path>` | Path to the client JSON data file (required). |
| `--template-url <url>` | Override the `template_url` defined in the JSON file. |
| `--dry-run` | Print planned operations without calling `gslides`. |
| `--keep-rules` | Keep the `ob_rules` instruction slide instead of deleting it. |
| `--save-batch <path>` | Save the generated `gslides mutate batch` JSON file for inspection. |

---

## Security

- Never commit `my_client.json`, `.env`, or Google credentials (`credentials.json` / `token.json`). All are ignored by `.gitignore`.
