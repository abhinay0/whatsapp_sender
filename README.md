# 📲 WhatsApp Bulk Message & Document Sender

Automate sending WhatsApp messages and documents to a list of contacts via **WhatsApp Web** using Selenium.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 📄 **Simple Contact File** | Paste phone numbers in `contacts.txt`, one per line — no Excel needed |
| 📥 **Excel Import** | Extract numbers from `.xlsx`, `.csv`, or `.numbers` files automatically |
| 📇 **Google Contacts Export** | Generate a CSV importable into Google Contacts with proper name/phone grouping |
| 📎 **Bulk Document Attach** | Attach and send multiple files (PDFs, images, etc.) at once per contact |
| 📱 **Multi-Number Support** | Cells with multiple numbers (comma/newline separated) send to each separately |
| 🔄 **Auto-Reconnect** | Detects WhatsApp disconnect/logout → waits for re-login automatically |
| 💾 **Progress Tracking** | Marks each contact as SENT/FAILED/INVALID; resumes where it left off |
| ⏱️ **Configurable Delays** | All timing settings in `config.py` to avoid detection |
| 🛑 **Batch Limits** | Control how many messages per run |
| 🧹 **Smart Number Cleaning** | Handles `.0` floats, non-breaking spaces, merged numbers, country codes |
| 🔒 **Persistent Login** | Saves WhatsApp Web session — scan QR only once |

---

## 📁 Project Structure

```
whatsapp_sender/
├── sender.py             # 🚀 Main sending script
├── extract_contacts.py   # 📥 Excel → contacts.txt + Google Contacts CSV
├── config.py             # ⚙️  All settings (edit this first!)
├── message.txt           # 💬 Your message (sent as-is)
├── contacts.txt          # 📋 One phone number per line (auto-generated or manual)
├── Docs/                 # 📎 Place your PDFs, images here
├── requirements.txt      # 📦 Python dependencies
├── sent_log.txt          # 📊 Auto-generated progress tracker
├── google_contacts.csv   # 📇 Auto-generated Google Contacts file
├── chrome_profile/       # 🔒 Auto-generated WhatsApp session
└── .venv/                # 🐍 Auto-generated virtual environment
```

---

## 🔄 Complete End-to-End Flow

Here's exactly what happens from start to finish:

### Step 1: You have an Excel file with contacts

Your Excel/CSV file might look like this:

| Institute Details | Name of Coordinator | Mobile No. |
|---|---|---|
| ABC College, City\nPhone: 9876543210, 9123456789 | Dr. John Smith | 8765432109 |
| XYZ Institute\n9988776655 | Prof. Jane Doe | 7654321098 |

Numbers can be embedded in text, comma-separated, newline-separated, or in a dedicated column — the script handles all formats.

### Step 2: Extract contacts

```bash
python extract_contacts.py                    # Uses default file
python extract_contacts.py yourfile.xlsx      # Specify your file
python sender.py --extract yourfile.xlsx      # Alternative method
```

**What happens:**
- Scans ALL columns for 10-digit Indian mobile numbers
- Filters out landlines (keeps only numbers starting with 6/7/8/9)
- Removes duplicates
- Strips `.0` floats, leading zeros, non-breaking spaces
- Splits merged numbers (comma/newline separated)
- Auto-adds `+91` country code

**Outputs:**
- `contacts.txt` — All unique numbers, one per line (for WhatsApp sending)
- `google_contacts.csv` — Importable into Google Contacts with:
  - Institute contacts grouped with all their numbers
  - Coordinator contacts with proper name parsing (Dr., Prof. → prefix)
  - Organization, email, district, labels

### Step 3: Write your message

Edit `message.txt` — the content is sent exactly as-is to every contact.

### Step 4: Configure settings

Edit `config.py`:

```python
CONTACTS_FILE = "contacts.txt"       # Your contacts file
BATCH_LIMIT = 20                     # Messages per run
BETWEEN_CONTACTS_DELAY = (8, 15)     # Random delay between contacts
FILES_TO_SEND = [                    # Documents to attach
    "brochure.pdf",
    "proposal.pdf",
]
```

### Step 5: Place documents (optional)

Put any PDFs, images, or documents in the `Docs/` folder and list them in `config.py`.

### Step 6: Run the sender

```bash
python sender.py
```

**What happens per contact:**
1. ✅ Checks WhatsApp connection (auto-waits if disconnected)
2. 📱 Opens chat via `web.whatsapp.com/send?phone=91XXXXXXXXXX`
3. ✉️ Types and sends the message from `message.txt`
4. 📎 Attaches and sends all documents from `Docs/`
5. 💾 Marks as SENT in `sent_log.txt`
6. ⏳ Waits random delay (8-15s default) before next
7. 🔄 If multi-number cell, sends to each number separately

### Step 7: Resume anytime

Just run `python sender.py` again — it skips already-sent contacts automatically.

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/abhinay0/whatsapp_sender.git
cd whatsapp_sender
```

### 2. Set up Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate    # macOS/Linux
pip install -r requirements.txt
```

### 3. Set up contacts

**Option A: Paste numbers directly**

Create `contacts.txt` with one number per line:
```
9876543210
9123456789
8765432109
```

**Option B: Extract from Excel**
```bash
python extract_contacts.py yourfile.xlsx
```

### 4. Edit your message

```bash
# Edit message.txt with your message
nano message.txt
```

### 5. Run

```bash
python sender.py
```

On first run, scan the QR code in the Chrome window. Your session is saved for future runs.

---

## 📥 Import Contacts to Phone

After running `extract_contacts.py`, import `google_contacts.csv` into your Google account:

1. Go to [contacts.google.com](https://contacts.google.com)
2. Click **Import** → Select `google_contacts.csv`
3. Done! Contacts sync to your phone automatically

---

## 🔌 Error Handling & Auto-Reconnect

The script handles all these scenarios automatically:

| Scenario | What Happens |
|----------|-------------|
| Invalid number | Marked `INVALID`, skipped |
| WhatsApp error popup | Detected and dismissed, marked `INVALID` |
| WhatsApp disconnected | Auto-waits up to 5 min for reconnect |
| QR code appears mid-run | Pauses → waits for scan → resumes |
| Send failure | Marked `FAILED`, continues to next |
| Multi-number partial | Marked `PARTIAL` if some succeeded |
| Empty/null numbers | Silently skipped |
| Float numbers (9876543210.0) | Cleaned automatically |
| Non-breaking spaces | Stripped automatically |

---

## ⚙️ Configuration Reference

All settings in `config.py`:

| Setting | Description | Default |
|---------|-------------|---------|
| `CONTACTS_FILE` | Contacts file name | `"contacts.txt"` |
| `HEADER_ROW` | Column header row (for Excel) | `0` |
| `NAME_COLUMN` | Name column (`None` to disable) | `None` |
| `PHONE_COLUMN` | Phone column header | `"Phone"` |
| `STATUS_COLUMN` | Status column header | `"Status"` |
| `MESSAGE_FILE` | Message file | `"message.txt"` |
| `DOCS_FOLDER` | Documents folder | `"Docs/"` |
| `FILES_TO_SEND` | List of files to attach | `[]` |
| `BATCH_LIMIT` | Max messages per run | `20` |
| `PAGE_LOAD_DELAY` | Page load wait (seconds) | `5` |
| `MESSAGE_SEND_DELAY` | Post-message wait | `2` |
| `FILE_PREVIEW_DELAY` | File preview wait | `5` |
| `BETWEEN_CONTACTS_DELAY` | Random delay range | `(8, 15)` |
| `CHROME_PROFILE_DIR` | Chrome session folder | `"chrome_profile/"` |

---

## 🔄 Re-running & Resetting

```bash
# Re-run (automatically skips already-sent contacts)
python sender.py

# Reset progress (send to everyone again)
rm -f sent_log.txt

# Reset WhatsApp session (re-scan QR)
rm -rf chrome_profile/
```

---

## 📋 Supported Contact Formats

| Format | How to use |
|--------|-----------|
| `.txt` | One number per line, no headers needed |
| `.xlsx` | Excel file with Phone column |
| `.csv` | CSV file with Phone column |
| `.numbers` | Apple Numbers file |

For `.txt` files, the script auto-handles:
- Numbers with/without country code (`9876543210` or `919876543210`)
- Multiple numbers per line (`9876543210, 9123456789`)
- Float format (`9876543210.0`)
- Whitespace and special characters

---

## ⚠️ Important Notes

- **Chrome** must be installed on your machine
- **Don't send too fast** — WhatsApp may ban your number. Use reasonable delays
- **10-digit Indian numbers** auto-get `91` prefix. For other countries, include the full country code
- **Your phone** must stay connected to internet while sending

---

## 📄 License

Personal/educational use. Use responsibly per WhatsApp's Terms of Service.
