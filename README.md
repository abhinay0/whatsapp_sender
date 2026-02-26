# 📲 WhatsApp Bulk Message Sender

Automate sending personalized WhatsApp messages and documents to a list of contacts via **WhatsApp Web**.

## ✨ Features

- **Simple Contact File** — Just paste phone numbers in a `.txt` file, one per line
- **Multi-Number Support** — If a cell has multiple numbers (comma/newline separated), sends to each separately
- **Excel Import** — Extract numbers from `.xlsx`, `.csv`, or `.numbers` files into `contacts.txt`
- **Bulk Document Attachment** — Attach and send multiple files (PDFs, images, etc.) at once
- **Persistent Login** — Saves your WhatsApp Web session (no QR scan every time)
- **Auto-Reconnect** — Detects disconnection/logout and waits for you to reconnect automatically
- **Progress Tracking** — Marks each contact as SENT/FAILED/INVALID and resumes where it left off
- **Configurable Delays** — All timing settings in `config.py` to prevent detection
- **Batch Limits** — Control how many messages per run

## 📁 Project Structure

```
whatsapp_sender/
├── config.py           # ⚙️  All settings (edit this first!)
├── sender.py           # 🚀 Main script
├── message.txt         # 💬 Your message (sent as-is)
├── contacts.txt        # 📋 One phone number per line
├── Docs/               # 📎 Documents to attach
│   ├── brochure.pdf
│   └── image.jpeg
├── requirements.txt    # 📦 Python dependencies
├── sent_log.txt        # 📊 Auto-generated progress tracker
├── chrome_profile/     # 🔒 Auto-generated (WhatsApp session)
└── .venv/              # 🐍 Auto-generated (virtual environment)
```

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd whatsapp_sender
```

### 2. Set up Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure

#### a) Edit `config.py`

```python
CONTACTS_FILE = "contacts.txt"      # Your contacts file
BATCH_LIMIT = 20                    # Max messages per run
BETWEEN_CONTACTS_DELAY = (8, 15)    # Random delay between contacts
FILES_TO_SEND = [                   # Documents to attach
    "brochure.pdf",
    "proposal.pdf",
]
```

#### b) Create `contacts.txt`

Just paste phone numbers, one per line:

```
9876543210
8765432109
7654321098,6543210987
```

> Numbers can include country code (`919876543210`) or not (`9876543210` — auto-adds `91`).
> Multiple numbers on one line (comma or newline separated) are sent to separately.

#### c) Write your message

Edit `message.txt` — the content is sent exactly as-is to every contact.

#### d) Add your documents

Place files in the `Docs/` folder and list them in `config.py`.

### 4. Run

```bash
source .venv/bin/activate
python sender.py
```

On first run, scan the QR code. The script auto-detects login and waits for you.

## 📥 Import from Excel

Have an Excel file with phone numbers? Extract them to `contacts.txt`:

```bash
python sender.py --extract yourfile.xlsx
```

This works with `.xlsx`, `.csv`, and `.numbers` files. It auto-detects the phone column and extracts all numbers (handling merged cells, multiple numbers per cell, etc.).

## 🔄 Re-running & Resetting

The script tracks which numbers were sent in `sent_log.txt`. To re-run:

```bash
python sender.py
```

It automatically skips already-sent contacts.

### Reset progress (send to everyone again)

```bash
rm -f sent_log.txt
```

### Reset WhatsApp session (re-scan QR)

```bash
rm -rf chrome_profile/
```

## ⚙️ Configuration Reference

All settings in `config.py`:

| Setting | Description | Default |
|---------|-------------|---------|
| `CONTACTS_FILE` | Contacts file name | `"contacts.txt"` |
| `HEADER_ROW` | Column header row (for Excel) | `0` |
| `NAME_COLUMN` | Name column (set `None` to disable) | `None` |
| `PHONE_COLUMN` | Phone column header | `"Phone"` |
| `STATUS_COLUMN` | Status column header | `"Status"` |
| `MESSAGE_FILE` | Message template file | `"message.txt"` |
| `DOCS_FOLDER` | Documents folder path | `"Docs/"` |
| `FILES_TO_SEND` | List of file names to attach | `[]` |
| `BATCH_LIMIT` | Max messages per run | `20` |
| `PAGE_LOAD_DELAY` | Seconds for page to load | `2` |
| `MESSAGE_SEND_DELAY` | Seconds after message send | `2` |
| `FILE_PREVIEW_DELAY` | Seconds for file previews | `2` |
| `BETWEEN_CONTACTS_DELAY` | Random delay range (min, max) | `(5, 7)` |
| `CHROME_PROFILE_DIR` | Chrome session folder | `"chrome_profile/"` |

## 🔌 Auto-Reconnect

If WhatsApp disconnects or your session expires mid-run:

- **QR Code appears** → Script pauses and says "Please scan QR code", then auto-resumes after login
- **Phone disconnected** → Script waits up to 5 minutes for reconnection, then resumes
- **No Enter key needed** — it all happens automatically

## ⚠️ Important Notes

- **Chrome** must be installed on your machine
- **Don't send too fast** — WhatsApp may ban your number. Use reasonable delays
- **Phone numbers** should include country code (e.g., `91XXXXXXXXXX` for India)
- **Your phone** must stay connected to the internet while sending

## 📄 License

Personal/educational use. Use responsibly per WhatsApp's Terms of Service.
