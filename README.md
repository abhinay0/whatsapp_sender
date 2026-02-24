# 📲 WhatsApp Bulk Message Sender

Automate sending personalized WhatsApp messages and documents to a list of contacts via **WhatsApp Web**.

## ✨ Features

- **Personalized Messages** — Sends a custom message to each contact with their name
- **Bulk Document Attachment** — Attach and send multiple files (PDFs, images, etc.) at once
- **Multiple Contact Formats** — Supports `.xlsx`, `.csv`, and `.numbers` (Apple) files
- **Persistent Login** — Saves your WhatsApp Web session so you only scan the QR code once
- **Auto Login Detection** — Automatically detects if you're already logged in
- **Progress Tracking** — Marks each contact as SENT/FAILED/INVALID so it can resume where it left off
- **Configurable Delays** — All timing settings are in `config.py` to prevent detection
- **Batch Limits** — Control how many messages to send per run

## 📁 Project Structure

```
whatsapp_sender/
├── config.py           # ⚙️  All settings (edit this first!)
├── sender.py           # 🚀 Main script
├── message.txt         # 💬 Your message template
├── contacts.xlsx       # 📋 Your contacts file (Phone, Name, Status)
├── Docs/               # 📎 Documents to attach
│   ├── brochure.pdf
│   └── image.jpeg
├── requirements.txt    # 📦 Python dependencies
├── chrome_profile/     # 🔒 Auto-generated (WhatsApp session data)
└── .venv/              # 🐍 Auto-generated (Python virtual environment)
```

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd whatsapp_sender
```

### 2. Create and activate virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up your files

#### a) Edit `config.py`

Open `config.py` and update:

```python
# Your contacts file name
CONTACTS_FILE = "contacts.xlsx"

# Column names matching your file
NAME_COLUMN = "Name"
PHONE_COLUMN = "Phone"

# Documents folder path
DOCS_FOLDER = os.path.join(BASE_DIR, "Docs")

# Files to attach (must be inside DOCS_FOLDER)
FILES_TO_SEND = [
    "brochure.pdf",
    "proposal.pdf",
    "training.jpeg",
]

# Adjust delays as needed
PAGE_LOAD_DELAY = 5
BETWEEN_CONTACTS_DELAY = (8, 15)
```

#### b) Create your contacts file

Create an Excel/CSV file with these columns:

| Phone | Name | Status |
|-------|------|--------|
| 919876543210 | John | |
| 918765432109 | Sarah | |

> **Note:** Phone numbers should include the country code (e.g., `91` for India).
> The `Status` column will be filled automatically (SENT/FAILED/INVALID).

#### c) Write your message

Edit `message.txt` with your message. The script will automatically prepend `"Dear {Name},"` to each message.

#### d) Add your documents

Place any documents you want to send inside the `Docs/` folder.

### 5. Run the script

```bash
source .venv/bin/activate
python sender.py
```

On first run, a Chrome window will open WhatsApp Web. **Scan the QR code** with your phone. After that, your session is saved and you won't need to scan again.

## 🔄 Re-running

The script tracks progress in your contacts file (marks contacts as `SENT`). To re-run and send to remaining contacts:

```bash
source .venv/bin/activate
python sender.py
```

### Reset progress (send to everyone again)

If using `.numbers` format, delete the generated progress file:

```bash
rm -f *_updated.xlsx
```

If using `.xlsx` or `.csv`, clear the `Status` column in your file manually.

### Reset WhatsApp session (re-scan QR)

```bash
rm -rf chrome_profile/
```

## ⚙️ Configuration Reference

All settings are in `config.py`:

| Setting | Description | Default |
|---------|-------------|---------|
| `CONTACTS_FILE` | Your contacts file name | `"contacts.xlsx"` |
| `HEADER_ROW` | Row index of column headers (0-indexed) | `0` |
| `NAME_COLUMN` | Name column header | `"Name"` |
| `PHONE_COLUMN` | Phone column header | `"Phone"` |
| `STATUS_COLUMN` | Status column header | `"Status"` |
| `MESSAGE_FILE` | Message template file | `"message.txt"` |
| `DOCS_FOLDER` | Path to documents folder | `"Docs/"` |
| `FILES_TO_SEND` | List of file names to attach | `[]` |
| `BATCH_LIMIT` | Max messages per run | `20` |
| `PAGE_LOAD_DELAY` | Seconds to wait for page load | `5` |
| `MESSAGE_SEND_DELAY` | Seconds after sending message | `2` |
| `FILE_PREVIEW_DELAY` | Seconds for file previews | `5` |
| `BETWEEN_CONTACTS_DELAY` | Random delay range between contacts | `(8, 15)` |
| `CHROME_PROFILE_DIR` | Chrome session storage path | `"chrome_profile/"` |

## ⚠️ Important Notes

- **Chrome & ChromeDriver** must be installed on your machine. Install Chrome from [google.com/chrome](https://www.google.com/chrome/).
- **Don't send too many messages too fast** — WhatsApp may temporarily ban your number. Use reasonable batch limits and delays.
- **Phone numbers must include the country code** (e.g., `91XXXXXXXXXX` for India, `1XXXXXXXXXX` for US).
- **The script uses WhatsApp Web** — your phone must be connected to the internet while sending.

## 📄 License

This project is for personal/educational use. Use responsibly and in compliance with WhatsApp's Terms of Service.
