import os
import re
import time
import random
import urllib.parse
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains

# Import all settings from config.py
from config import (
    BASE_DIR, CONTACTS_FILE, HEADER_ROW,
    NAME_COLUMN, PHONE_COLUMN, STATUS_COLUMN,
    MESSAGE_FILE, DOCS_FOLDER, FILES_TO_SEND,
    BATCH_LIMIT, PAGE_LOAD_DELAY, MESSAGE_SEND_DELAY,
    FILE_PREVIEW_DELAY, BETWEEN_CONTACTS_DELAY,
    CHROME_PROFILE_DIR,
)


# ────────────────────────────────────────────────────────────
#  PHONE NUMBER UTILITIES
# ────────────────────────────────────────────────────────────

def clean_single_number(raw):
    """Clean a single phone number string and return it with country code."""
    num = raw.replace('\xa0', '').strip()       # remove non-breaking spaces
    num = num.split(".")[0].strip()              # remove .0 from float
    num = re.sub(r'[^\d]', '', num)             # keep digits only
    if len(num) == 10:
        num = "91" + num                         # add India country code
    return num if len(num) >= 10 else None


def extract_all_numbers(raw_phone):
    """
    Extract ALL phone numbers from a cell.
    Handles: newline-separated, comma-separated, space-separated, merged numbers.
    Returns a list of cleaned numbers.
    """
    if not raw_phone or str(raw_phone).lower() == 'nan':
        return []

    raw = str(raw_phone).replace('\xa0', ' ').strip()

    # Split by newline, comma, or multiple spaces
    parts = re.split(r'[\n,]+', raw)

    numbers = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        cleaned = clean_single_number(part)
        if cleaned and cleaned not in numbers:  # deduplicate
            numbers.append(cleaned)

    return numbers


# ────────────────────────────────────────────────────────────
#  EXCEL → contacts.txt EXTRACTION
# ────────────────────────────────────────────────────────────

def extract_from_excel(excel_path, output_txt="contacts.txt", phone_col="Phone"):
    """
    Extract all phone numbers from an Excel/CSV/Numbers file and save to contacts.txt.
    Usage: python sender.py --extract myfile.xlsx
    """
    # Resolve relative paths
    if not os.path.isabs(excel_path):
        excel_path = os.path.join(BASE_DIR, excel_path)

    if not os.path.exists(excel_path):
        print(f"❌ File not found: {excel_path}")
        return

    ext = os.path.splitext(excel_path)[1].lower()

    if ext == '.csv':
        df = pd.read_csv(excel_path)
    elif ext in ['.xls', '.xlsx']:
        df = pd.read_excel(excel_path)
    elif ext == '.numbers':
        from numbers_parser import Document
        doc = Document(excel_path)
        data = doc.sheets[0].tables[0].rows(values_only=True)
        df = pd.DataFrame(data[1:], columns=data[0])
    else:
        print(f"❌ Unsupported format: {ext}")
        return

    # Clean column names
    df.columns = [str(c).strip() for c in df.columns]

    # Try to find the phone column
    phone_column = None
    for col in df.columns:
        if col.lower() in ['phone', 'mobile', 'number', 'contact', 'phone number', 'mobile number']:
            phone_column = col
            break

    if phone_column is None:
        # Use the first column as phone numbers
        phone_column = df.columns[0]
        print(f"⚠️  No 'Phone' column found, using first column: '{phone_column}'")

    all_numbers = []
    for val in df[phone_column]:
        nums = extract_all_numbers(val)
        all_numbers.extend(nums)

    # Deduplicate while preserving order
    seen = set()
    unique_numbers = []
    for n in all_numbers:
        if n not in seen:
            seen.add(n)
            unique_numbers.append(n)

    output_path = os.path.join(BASE_DIR, output_txt)
    with open(output_path, 'w') as f:
        for n in unique_numbers:
            f.write(n + '\n')

    print(f"✅ Extracted {len(unique_numbers)} unique numbers from '{os.path.basename(excel_path)}'")
    print(f"   Saved to: {output_path}")
    print(f"   (Removed {len(all_numbers) - len(unique_numbers)} duplicates)")


# ────────────────────────────────────────────────────────────
#  CONTACTS LOADING & SAVING
# ────────────────────────────────────────────────────────────

def load_contacts(file_path, header_row=0):
    """Load contacts from .txt, .xlsx, .csv, or .numbers file."""
    ext = os.path.splitext(file_path)[1].lower()

    if ext == '.txt':
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f if line.strip()]

        # Expand multi-number lines into separate entries
        all_numbers = []
        for line in lines:
            nums = extract_all_numbers(line)
            all_numbers.extend(nums)

        df = pd.DataFrame({PHONE_COLUMN: all_numbers, STATUS_COLUMN: None})

        # Load progress from sent_log.txt
        log_path = os.path.join(os.path.dirname(file_path), 'sent_log.txt')
        if os.path.exists(log_path):
            with open(log_path, 'r') as lf:
                sent_entries = {}
                for line in lf:
                    parts = line.strip().split('|')
                    if len(parts) == 2:
                        sent_entries[parts[0]] = parts[1]
            for i, row in df.iterrows():
                phone_str = str(row[PHONE_COLUMN]).strip()
                if phone_str in sent_entries:
                    df.at[i, STATUS_COLUMN] = sent_entries[phone_str]
        return df, ext

    elif ext == '.csv':
        df = pd.read_csv(file_path, header=header_row)
    elif ext in ['.xls', '.xlsx']:
        df = pd.read_excel(file_path, header=header_row)
    elif ext == '.numbers':
        from numbers_parser import Document
        doc = Document(file_path)
        data = doc.sheets[0].tables[0].rows(values_only=True)
        df = pd.DataFrame(data[header_row + 1:], columns=data[header_row])
    else:
        print(f"Unsupported file format: {ext}. Use .txt, .xlsx, .csv, or .numbers.")
        exit()

    # Clean column names
    cleaned_cols = []
    for i, c in enumerate(df.columns):
        col_str = str(c).strip() if c is not None else ''
        if col_str == '' or col_str.lower() == 'nan' or col_str.lower() == 'none':
            cleaned_cols.append(f'_drop_{i}')
        else:
            cleaned_cols.append(col_str)
    df.columns = cleaned_cols
    df = df.dropna(how='all').reset_index(drop=True)
    df = df[[c for c in df.columns if not c.startswith('_drop_')]]
    return df, ext


def save_contacts(df, file_path, ext):
    """Save updated contacts back to the file."""
    if ext == '.txt':
        log_path = os.path.join(os.path.dirname(file_path), 'sent_log.txt')
        with open(log_path, 'w') as lf:
            for _, row in df.iterrows():
                status = row.get(STATUS_COLUMN, '')
                if pd.notna(status) and str(status).strip():
                    phone = str(row[PHONE_COLUMN]).strip()
                    lf.write(f"{phone}|{status}\n")
        print(f"  (Progress saved to sent_log.txt)")
    elif ext == '.csv':
        df.to_csv(file_path, index=False)
    elif ext in ['.xls', '.xlsx']:
        df.to_excel(file_path, index=False)
    elif ext == '.numbers':
        fallback = file_path.replace('.numbers', '_updated.xlsx')
        df.to_excel(fallback, index=False)
        print(f"  (Progress saved to {os.path.basename(fallback)})")


# ────────────────────────────────────────────────────────────
#  WHATSAPP CONNECTION MONITORING
# ────────────────────────────────────────────────────────────

def wait_for_whatsapp_load(driver, timeout=60):
    """Wait for WhatsApp Web to load. Auto-detects login state."""
    print("\nOpening WhatsApp Web...")
    driver.get("https://web.whatsapp.com")

    elapsed = 0
    while elapsed < timeout:
        time.sleep(3)
        elapsed += 3

        try:
            side_panel = driver.find_elements(By.XPATH, '//div[@id="pane-side"]')
            if side_panel:
                print("✅ WhatsApp is already logged in! Proceeding...\n")
                return True
        except:
            pass

        try:
            qr = driver.find_elements(By.XPATH, '//canvas[@aria-label="Scan this QR code to link a device!"]')
            if qr:
                print("📱 QR Code detected. Please scan it with your phone.")
                print("   ⏳ Waiting for you to scan and login...")
                # Auto-wait for login instead of requiring Enter
                while True:
                    time.sleep(3)
                    try:
                        sp = driver.find_elements(By.XPATH, '//div[@id="pane-side"]')
                        if sp:
                            print("✅ Login detected! Proceeding...\n")
                            return True
                    except:
                        pass
        except:
            pass

    input("Could not auto-detect login state. Press Enter after WhatsApp is loaded...")
    return True


def check_whatsapp_connection(driver):
    """
    Check if WhatsApp is still connected. If disconnected,
    wait for reconnection automatically.
    Returns True when connected.
    """
    try:
        # Check for common disconnect indicators
        page_src = driver.page_source.lower()

        # Check for "Phone not connected" or similar banners
        disconnect_indicators = [
            "phone not connected",
            "computer not connected",
            "trying to reach phone",
            "connect your phone",
            "1000 messages to sync",
        ]

        is_disconnected = any(ind in page_src for ind in disconnect_indicators)

        # Also check if QR code appeared (session expired)
        qr_codes = driver.find_elements(By.XPATH, '//canvas[@aria-label="Scan this QR code to link a device!"]')

        if qr_codes:
            print("\n   🔄 WhatsApp session expired! QR code detected.")
            print("   � Please scan the QR code with your phone...")
            print("   ⏳ Waiting for you to login again...")

            while True:
                time.sleep(5)
                try:
                    sp = driver.find_elements(By.XPATH, '//div[@id="pane-side"]')
                    if sp:
                        print("   ✅ Re-connected! Resuming...\n")
                        time.sleep(3)  # extra buffer after reconnect
                        return True
                except:
                    pass

        elif is_disconnected:
            print("\n   � WhatsApp disconnected. Waiting for reconnection...")

            for attempt in range(60):  # wait up to 5 minutes
                time.sleep(5)
                try:
                    new_src = driver.page_source.lower()
                    still_disconnected = any(ind in new_src for ind in disconnect_indicators)
                    if not still_disconnected:
                        print("   ✅ Reconnected! Resuming...\n")
                        time.sleep(2)
                        return True
                except:
                    pass

                if attempt % 6 == 0 and attempt > 0:
                    print(f"   ⏳ Still waiting... ({attempt * 5}s)")

            print("   ⚠️ Could not reconnect after 5 minutes.")
            input("   Press Enter to retry or Ctrl+C to stop...")
            return True

    except Exception as e:
        # If we can't even check the page, it's probably fine
        pass

    return True


# ────────────────────────────────────────────────────────────
#  MAIN SENDING LOGIC
# ────────────────────────────────────────────────────────────

def send_to_number(driver, wait, number, message_to_send, all_files):
    """
    Send a message and files to a single phone number.
    Returns: "SENT", "INVALID", or raises an exception on failure.
    """
    encoded_msg = urllib.parse.quote(message_to_send)
    url = f"https://web.whatsapp.com/send?phone={number}&text={encoded_msg}"
    driver.get(url)
    time.sleep(PAGE_LOAD_DELAY)

    # Check for invalid number
    page_src = driver.page_source.lower()
    if "phone number shared via url is invalid" in page_src:
        print(f"   ❌ Invalid number: {number}")
        return "INVALID"

    # Check for error popup
    try:
        ok_btns = driver.find_elements(By.XPATH, '//div[@role="button"]')
        for btn in ok_btns:
            if btn.text.strip().upper() == "OK":
                print(f"   ❌ Error popup for: {number}")
                btn.click()
                time.sleep(1)
                return "INVALID"
    except:
        pass

    # Wait for message input
    msg_box = wait.until(
        EC.presence_of_element_located(
            (By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]')
        )
    )
    time.sleep(1)

    # Send the message
    msg_box.send_keys(Keys.ENTER)
    print(f"   ✅ Text message sent!")
    time.sleep(MESSAGE_SEND_DELAY)

    # -------- SEND ALL FILES AT ONCE --------
    if all_files:
        print(f"   📎 Attaching {len(all_files)} file(s)...")

        attach_selectors = [
            '//span[@data-icon="plus"]',
            '//span[@data-icon="attach-menu-plus"]',
            '//span[@data-icon="clip"]',
            '//div[@title="Attach"]',
            '//button[contains(@aria-label,"Attach")]',
            '//span[@data-testid="clip"]',
        ]
        attach_clicked = False
        for sel in attach_selectors:
            try:
                attach_btn = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, sel))
                )
                attach_btn.click()
                attach_clicked = True
                break
            except:
                continue

        if not attach_clicked:
            print("      ⚠️ Could not open attach menu.")
        else:
            time.sleep(1)

            doc_menu_selectors = [
                '//button[.//span[contains(text(),"Document")]]',
                '//li[.//span[contains(text(),"Document")]]',
                '//div[contains(text(),"Document")]',
                '//span[contains(text(),"Document")]',
                '//button[contains(@aria-label,"Document")]',
            ]
            for sel in doc_menu_selectors:
                try:
                    menu_item = WebDriverWait(driver, 3).until(
                        EC.element_to_be_clickable((By.XPATH, sel))
                    )
                    menu_item.click()
                    break
                except:
                    continue

            time.sleep(1)

            inputs = driver.find_elements(By.XPATH, '//input[@type="file"]')
            target_input = None
            for inp in inputs:
                accept = inp.get_attribute("accept") or ""
                if accept == "*":
                    target_input = inp
                    break
            if target_input is None and inputs:
                target_input = inputs[-1]

            if target_input:
                driver.execute_script(
                    "arguments[0].setAttribute('multiple', 'multiple');",
                    target_input
                )

                all_paths = "\n".join(all_files)
                target_input.send_keys(all_paths)
                print(f"      📄 Files loaded, waiting for preview...")
                time.sleep(FILE_PREVIEW_DELAY)

                # Check for rejection popup
                try:
                    popup_btns = driver.find_elements(By.XPATH, '//div[@role="button"]')
                    for btn in popup_btns:
                        if btn.text.strip().upper() == "OK":
                            print("      ⚠️ Some files rejected.")
                            btn.click()
                            time.sleep(1)
                            break
                except:
                    pass

                # Click send
                send_selectors = [
                    '//span[@data-icon="send"]',
                    '//span[@data-icon="send-light"]',
                    '//div[@aria-label="Send"]',
                    '//button[contains(@aria-label,"Send")]',
                    '//span[@data-testid="send"]',
                ]
                sent_docs = False
                for sel in send_selectors:
                    try:
                        send_btn = WebDriverWait(driver, 8).until(
                            EC.element_to_be_clickable((By.XPATH, sel))
                        )
                        send_btn.click()
                        sent_docs = True
                        break
                    except:
                        continue

                if sent_docs:
                    print(f"      ✅ All {len(all_files)} files sent!")
                else:
                    ActionChains(driver).send_keys(Keys.ENTER).perform()
                    print(f"      ✅ Files sent (Enter)!")

            time.sleep(3)

    return "SENT"


def main():
    # Handle --extract command
    import sys
    if len(sys.argv) >= 3 and sys.argv[1] == '--extract':
        extract_from_excel(sys.argv[2])
        return

    # 1. Load message
    msg_path = os.path.join(BASE_DIR, MESSAGE_FILE)
    if not os.path.exists(msg_path):
        print(f"Error: {MESSAGE_FILE} not found!")
        exit()

    with open(msg_path, 'r', encoding='utf-8') as f:
        base_message = f.read().strip()

    # 2. Load contacts
    contacts_path = os.path.join(BASE_DIR, CONTACTS_FILE)
    try:
        df, ext = load_contacts(contacts_path, header_row=HEADER_ROW)
    except Exception as e:
        print(f"Error loading {CONTACTS_FILE}: {e}")
        exit()

    print("📋 Found columns:", list(df.columns))

    required_cols = [PHONE_COLUMN]
    if NAME_COLUMN:
        required_cols.append(NAME_COLUMN)
    for col in required_cols:
        if col not in df.columns:
            print(f"Error: Column '{col}' not found!")
            print(f"Available: {list(df.columns)}")
            exit()

    if STATUS_COLUMN not in df.columns:
        df[STATUS_COLUMN] = None
    df[STATUS_COLUMN] = df[STATUS_COLUMN].astype(object)

    pending = df[df[STATUS_COLUMN].isna() | (df[STATUS_COLUMN] == "")].shape[0]
    total = df.shape[0]
    print(f"📊 Total contacts: {total} | Pending: {pending} | Already sent: {total - pending}")

    if pending == 0:
        print("\n✅ All contacts already processed! Delete sent_log.txt to reset.")
        return

    # 3. Prepare documents
    all_files = []
    for file_name in FILES_TO_SEND:
        file_path = os.path.join(DOCS_FOLDER, file_name)
        if os.path.exists(file_path):
            all_files.append(file_path)
        else:
            print(f"⚠️  WARNING: '{file_name}' not found in {DOCS_FOLDER}.")

    if all_files:
        print(f"\n📎 Documents to send ({len(all_files)}):")
        for f in all_files:
            print(f"   • {os.path.basename(f)}")
    else:
        print("\n⚠️  No documents. Only text messages will be sent.")

    # 4. Launch Chrome
    options = Options()
    options.add_argument("--log-level=3")
    options.add_argument(f"--user-data-dir={CHROME_PROFILE_DIR}")
    options.add_experimental_option('excludeSwitches', ['enable-logging'])

    driver = webdriver.Chrome(options=options)
    wait_for_whatsapp_load(driver)

    wait = WebDriverWait(driver, 40)
    sent_count = 0

    print("=" * 60)
    print("🚀 Starting message delivery...")
    print("=" * 60)

    for index, row in df.iterrows():

        if sent_count >= BATCH_LIMIT:
            print(f"\n🛑 Batch limit ({BATCH_LIMIT}) reached. Stopping.")
            break

        status_val = row.get(STATUS_COLUMN)
        if pd.notna(status_val) and str(status_val).strip() != "":
            continue

        raw_phone = str(row.get(PHONE_COLUMN, ""))
        if not raw_phone or raw_phone.lower() == 'nan':
            continue

        # Extract ALL numbers from this cell (handles merged/comma/newline)
        numbers = extract_all_numbers(raw_phone)
        if not numbers:
            continue

        # Get name if configured
        name = None
        if NAME_COLUMN and NAME_COLUMN in df.columns:
            raw_name = str(row.get(NAME_COLUMN, ""))
            if raw_name and raw_name.lower() != 'nan':
                name = raw_name.strip()

        # Send to EACH number extracted from this cell
        all_statuses = []
        for num_idx, number in enumerate(numbers):
            if sent_count >= BATCH_LIMIT:
                break

            display = name if name else number
            if len(numbers) > 1:
                display = f"{display} ({num_idx + 1}/{len(numbers)})"

            print(f"\n{'─' * 50}")
            print(f"📤 [{sent_count + 1}/{BATCH_LIMIT}] Sending to: {display}")
            print(f"   📞 Number: {number}")

            try:
                # Check WhatsApp connection before each message
                check_whatsapp_connection(driver)

                result = send_to_number(driver, wait, number, base_message, all_files)
                all_statuses.append(result)

                if result == "SENT":
                    sent_count += 1
                    delay = random.randint(*BETWEEN_CONTACTS_DELAY)
                    print(f"   ⏳ Waiting {delay}s...")
                    time.sleep(delay)

            except Exception as e:
                print(f"   ❌ Error: {e}")
                all_statuses.append("FAILED")

                # Check if WhatsApp crashed/disconnected
                try:
                    check_whatsapp_connection(driver)
                except:
                    pass

        # Mark the row status based on results
        if all(s == "SENT" for s in all_statuses):
            df.at[index, STATUS_COLUMN] = "SENT"
        elif all(s == "INVALID" for s in all_statuses):
            df.at[index, STATUS_COLUMN] = "INVALID"
        elif any(s == "SENT" for s in all_statuses):
            df.at[index, STATUS_COLUMN] = "PARTIAL"
        else:
            df.at[index, STATUS_COLUMN] = "FAILED"

        save_contacts(df, contacts_path, ext)

    print("\n" + "=" * 60)
    print(f"🏁 Batch completed! Messages sent: {sent_count}")
    print("=" * 60)
    driver.quit()


if __name__ == "__main__":
    main()
