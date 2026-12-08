# QR-STUDIO

**Create. Customize. Scan.**

QR-STUDIO is a professional, self-hosted QR code generator and management platform. Generate scannable
QR codes for links, Wi-Fi, contact cards, WhatsApp, email, SMS, phone numbers, locations and plain text;
customise colours, modules, corners, size and logo; export PNG, SVG and JPG; and turn ordinary codes into
dynamic links with scan analytics.

## Features

- **Nine QR formats** — URL, plain text, Wi-Fi, email, phone, SMS, WhatsApp, vCard/contact and location.
- **Live preview** — every change is rendered on the server exactly as it will be exported.
- **Customisation** — foreground, background and corner colours, square/rounded/dot modules, matching
  corner styles, size (128–2000 px), quiet zone, error correction (L/M/Q/H) and a centre logo with
  size and background controls.
- **Exports** — PNG, SVG and JPG, validated for scannability.
- **Templates** — seven ready-to-use templates (business website, restaurant menu, Wi-Fi access,
  business contact, social media, WhatsApp contact, event information).
- **Library** — save, search, filter by type, edit, delete and re-download.
- **Dynamic QR codes** — a short redirect link lets you change the destination without reprinting.
  Active/inactive status included.
- **Scan analytics** — totals, daily trend charts, top codes, device and browser categories.
  Privacy-friendly: no IP addresses, no fingerprinting.
- **Security** — CSRF protection, secure filename handling, upload validation, size limits, safe
  redirect validation and environment-based configuration.

## Technology stack

- **Backend:** Python 3.14+, Flask, SQLAlchemy, Flask-Migrate, Flask-WTF
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons, Chart.js
- **QR processing:** `qrcode`, Pillow, SVG generation
- **Database:** SQLite
- **Testing:** pytest, zxing-cpp (decoding verification)

## Screenshots

_Add screenshots of the home, generator, templates, library, analytics and detail pages here._

## Installation

```bash
git clone https://github.com/syedmuhammadsaim/QR-STUDIO.git
cd QR-STUDIO

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env   # edit SECRET_KEY and other values
```

## Running locally

```bash
# Apply migrations (optional; the app auto-creates tables in development)
export FLASK_APP=run.py
flask db upgrade

# Start the development server
python run.py
```

On Windows you can also double-click `start.bat`, which creates the virtual environment,
installs dependencies and starts the server.

The application starts on `http://127.0.0.1:5000` (or the port set in `PORT`).

## Usage

1. Open the **Generator** and choose one of the nine QR types.
2. Fill in the content fields; the preview updates as you type.
3. Adjust colours, module and corner styles, size, quiet zone, error correction and an optional logo.
4. Save the code to your library, then download PNG, SVG or JPG.
5. For a dynamic code, enable the dynamic toggle (URL type) before saving. Share the short redirect
   link; update the destination later from **My QR Codes**.
6. View scan analytics on the **Analytics** page.

## Project structure

```
QR-STUDIO/
├── app/
│   ├── __init__.py
│   ├── cli.py
│   ├── extensions.py
│   ├── models/
│   ├── routes/
│   ├── services/
│   ├── static/
│   ├── templates/
│   └── utils/
├── migrations/
├── tests/
├── config.py
├── run.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── LICENSE
```

## Testing

```bash
python -m pytest -q
```

The suite covers payload builders, rendering and scannability for every QR type, customisation, PNG/SVG/JPG
exports, dynamic redirects, destination updates, scan analytics, invalid input, upload validation and
database operations.

## Optional: Browserless managed browsers

`scripts/browserless_smoke.py` loads a page in Browserless managed Chromium with
Playwright's native protocol, so a workflow can run without a local browser install. The default target is the
public example page; pass the URL of the running app to smoke-test QR-STUDIO itself.

```bash
pip install -r requirements.txt   # includes playwright

# Add your token to .env
# BROWSERLESS_TOKEN=...           # https://browserless.io/account/

python scripts/browserless_smoke.py
python scripts/browserless_smoke.py http://127.0.0.1:5000/generator
```

The token is read from `BROWSERLESS_TOKEN` and never committed: `.env` is git-ignored and
`.env.example` only declares the variable, empty. The workflow uses Browserless' Playwright
protocol endpoint (`/chromium/playwright` on `production-sfo` by default); set
`BROWSERLESS_ENDPOINT` to use another region, keeping the `/chromium/playwright` path.


## Contribution guidelines

1. Fork the repository and create a feature branch.
2. Keep changes focused and add tests for new behaviour.
3. Run `python -m pytest -q` before submitting.
4. Open a pull request with a clear description of the change.

QR Code is a registered trademark of Denso Wave Incorporated.
