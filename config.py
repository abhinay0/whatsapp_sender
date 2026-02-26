import os

# =====================================================================
#                        CONFIGURATION FILE
#       Edit the values below to match your setup before running
# =====================================================================

# Base path of this project (auto-detected, no need to change)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ─────────────────────────────────────────────────────────────────────
#  CONTACTS FILE
# ─────────────────────────────────────────────────────────────────────
# The file containing phone numbers.
# Supported formats: .txt (one number per line), .xlsx, .csv, .numbers (Apple)
# For .txt: just paste one phone number per line, no headers needed!
CONTACTS_FILE = "contacts.txt"

# Header row index in your contacts file (0-indexed).
# Set to 0 if the first row contains column headers like "Phone", "Name".
# Set to 1 if there's a title row above the actual headers.
HEADER_ROW = 0

# Column names in your contacts file (case-sensitive, must match exactly)
# Set NAME_COLUMN to None if your file doesn't have a Name column.
# Set it to the column name (e.g., "Name") to enable personalized messages.
NAME_COLUMN = None
PHONE_COLUMN = "Phone"
STATUS_COLUMN = "Status"

# ─────────────────────────────────────────────────────────────────────
#  MESSAGE
# ─────────────────────────────────────────────────────────────────────
# The text file containing your message.
# Edit "message.txt" to change what gets sent.
MESSAGE_FILE = "message.txt"

# ─────────────────────────────────────────────────────────────────────
#  DOCUMENTS / FILES TO SEND
# ─────────────────────────────────────────────────────────────────────
# Folder where your documents (PDFs, images, etc.) are stored.
# Default: "Docs" subfolder inside this project.
# You can set a full path like: "/Users/yourname/Desktop/MyDocs"
DOCS_FOLDER = os.path.join(BASE_DIR, "Docs")

# List the exact file names you want to attach.
# These files must exist inside DOCS_FOLDER.
FILES_TO_SEND = [
    "SPIRIT AI Academic.pdf",
    "SPIRIT AI SOLUTIONS Training Proposal.pdf",
    "SPIRIT AI SOLUTIONS Training.jpeg",
    "SPIRITAI SOLUTIONS Training Overview.pdf",
]

# ─────────────────────────────────────────────────────────────────────
#  BATCH & DELAY SETTINGS
# ─────────────────────────────────────────────────────────────────────
# Maximum number of messages to send in one run.
BATCH_LIMIT = 20

# Delay (in seconds) after the page loads before sending message.
PAGE_LOAD_DELAY = 2

# Delay (in seconds) after typing the message before proceeding.
MESSAGE_SEND_DELAY = 2

# Delay (in seconds) to wait for file previews to load after attaching.
FILE_PREVIEW_DELAY = 2

# Delay range (in seconds) between each contact (random value picked).
# Helps avoid detection. Format: (min_seconds, max_seconds)
BETWEEN_CONTACTS_DELAY = (5, 7)

# ─────────────────────────────────────────────────────────────────────
#  CHROME / BROWSER SETTINGS
# ─────────────────────────────────────────────────────────────────────
# Directory to store Chrome profile data.
# This persists your WhatsApp Web login so you don't scan QR every time.
# Each user gets their own profile automatically.
CHROME_PROFILE_DIR = os.path.join(BASE_DIR, "chrome_profile")
