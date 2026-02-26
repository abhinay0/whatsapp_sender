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

# Import all settings from config.py
from config import (
    BASE_DIR, CONTACTS_FILE, HEADER_ROW,
    NAME_COLUMN, PHONE_COLUMN, STATUS_COLUMN,
    MESSAGE_FILE, DOCS_FOLDER, FILES_TO_SEND,
    BATCH_LIMIT, PAGE_LOAD_DELAY, MESSAGE_SEND_DELAY,
    FILE_PREVIEW_DELAY, BETWEEN_CONTACTS_DELAY,
    CHROME_PROFILE_DIR,
)


def load_contacts(file_path, header_row=0):
    """Load contacts from .xlsx, .csv, .numbers, or .txt file."""
    ext = os.path.splitext(file_path)[1].lower()

    if ext == '.txt':
        # Simple text file: one phone number per line
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f if line.strip()]
        df = pd.DataFrame({PHONE_COLUMN: lines, STATUS_COLUMN: None})
        # Load progress from sent_log.txt if it exists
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
        sheets = doc.sheets
        tables = sheets[0].tables
        data = tables[0].rows(values_only=True)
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
        # For .txt files, save progress to sent_log.txt (keeps original file clean)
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
                input("   Press Enter here AFTER scanning and chats have loaded...")
                return True
        except:
            pass

    input("Could not auto-detect login state. Please ensure WhatsApp is loaded, then press Enter...")
    return True


def main():
    # 1. Load message
    msg_path = os.path.join(BASE_DIR, MESSAGE_FILE)
    if not os.path.exists(msg_path):
        print(f"Error: {MESSAGE_FILE} not found! Create it and paste your message inside.")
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

    # Validate required columns
    required_cols = [PHONE_COLUMN]
    if NAME_COLUMN:
        required_cols.append(NAME_COLUMN)
    for col in required_cols:
        if col not in df.columns:
            print(f"Error: Column '{col}' not found in your file!")
            print(f"Available columns: {list(df.columns)}")
            exit()

    if STATUS_COLUMN not in df.columns:
        df[STATUS_COLUMN] = None
    df[STATUS_COLUMN] = df[STATUS_COLUMN].astype(object)

    pending = df[df[STATUS_COLUMN].isna() | (df[STATUS_COLUMN] == "")].shape[0]
    total = df.shape[0]
    print(f"📊 Total contacts: {total} | Pending: {pending} | Already sent: {total - pending}")

    # 3. Prepare documents
    all_files = []
    for file_name in FILES_TO_SEND:
        file_path = os.path.join(DOCS_FOLDER, file_name)
        if os.path.exists(file_path):
            all_files.append(file_path)
        else:
            print(f"⚠️  WARNING: '{file_name}' not found in {DOCS_FOLDER}. Skipping.")

    if all_files:
        print(f"\n📎 Documents to send ({len(all_files)}):")
        for f in all_files:
            print(f"   • {os.path.basename(f)}")
    else:
        print("\n⚠️  No documents to send. Only text messages will be sent.")

    # 4. Launch Chrome with persistent profile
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

        # Clean the phone number:
        # - Remove non-breaking spaces and regular whitespace
        # - If multiple numbers (separated by \n or comma), take the first one
        # - Remove decimal point from float conversion (e.g., 9876543210.0)
        cleaned = raw_phone.replace('\xa0', '').strip()
        # Split by newline or comma, take the first number
        first_number = re.split(r'[\n,]', cleaned)[0].strip()
        # Remove decimal point (from .numbers float)
        number = first_number.split(".")[0].strip()
        # Remove any remaining non-digit characters
        number = re.sub(r'[^\d]', '', number)
        # Add country code if it's a 10-digit Indian number
        if len(number) == 10:
            number = "91" + number

        # Get name if NAME_COLUMN is configured
        name = None
        if NAME_COLUMN and NAME_COLUMN in df.columns:
            raw_name = str(row.get(NAME_COLUMN, ""))
            if raw_name and raw_name.lower() != 'nan':
                name = raw_name.strip()

        display_label = name if name else number
        print(f"\n{'─' * 50}")
        print(f"📤 [{sent_count + 1}/{BATCH_LIMIT}] Sending to: {display_label}")
        print(f"   📞 Number: {number}")

        # Send message as-is from message.txt (no personalization)
        message_to_send = base_message

        try:
            # -------- STEP 1: SEND TEXT MESSAGE --------
            encoded_msg = urllib.parse.quote(message_to_send)
            url = f"https://web.whatsapp.com/send?phone={number}&text={encoded_msg}"
            driver.get(url)
            time.sleep(PAGE_LOAD_DELAY)

            page_src = driver.page_source.lower()
            if "phone number shared via url is invalid" in page_src:
                print(f"   ❌ Invalid number: {number}")
                df.at[index, STATUS_COLUMN] = "INVALID"
                save_contacts(df, contacts_path, ext)
                continue

            try:
                ok_btns = driver.find_elements(By.XPATH, '//div[@role="button"]')
                for btn in ok_btns:
                    if btn.text.strip().upper() == "OK":
                        print(f"   ❌ Error popup detected for: {number}")
                        df.at[index, STATUS_COLUMN] = "INVALID"
                        save_contacts(df, contacts_path, ext)
                        btn.click()
                        time.sleep(1)
                        continue
            except:
                pass

            msg_box = wait.until(
                EC.presence_of_element_located(
                    (By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]')
                )
            )
            time.sleep(1)

            msg_box.send_keys(Keys.ENTER)
            print(f"   ✅ Text message sent to {display_label}")
            time.sleep(MESSAGE_SEND_DELAY)

            # -------- STEP 2: SEND ALL FILES AT ONCE --------
            if all_files:
                print(f"   📎 Attaching all {len(all_files)} file(s) at once...")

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
                    print("      ⚠️ Could not open attach menu. Skipping files.")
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

                    if target_input is None:
                        print("      ⚠️ No file input found. Skipping files.")
                    else:
                        driver.execute_script(
                            "arguments[0].setAttribute('multiple', 'multiple');",
                            target_input
                        )

                        all_paths = "\n".join(all_files)
                        target_input.send_keys(all_paths)
                        print(f"      📄 All {len(all_files)} files loaded, waiting for preview...")
                        time.sleep(FILE_PREVIEW_DELAY)

                        try:
                            popup_btns = driver.find_elements(By.XPATH, '//div[@role="button"]')
                            for btn in popup_btns:
                                if btn.text.strip().upper() == "OK":
                                    print("      ⚠️ Some files rejected. Dismissing popup...")
                                    btn.click()
                                    time.sleep(1)
                                    break
                        except:
                            pass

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
                            print("      ⚠️ Send btn not found, pressing Enter...")
                            from selenium.webdriver.common.action_chains import ActionChains
                            ActionChains(driver).send_keys(Keys.ENTER).perform()
                            print(f"      ✅ All files sent (Enter)!")

                    time.sleep(3)

            # Mark as SENT
            df.at[index, STATUS_COLUMN] = "SENT"
            sent_count += 1
            save_contacts(df, contacts_path, ext)

            delay = random.randint(*BETWEEN_CONTACTS_DELAY)
            print(f"   ⏳ Waiting {delay}s before next contact...")
            time.sleep(delay)

        except Exception as e:
            print(f"   ❌ Error sending to {display_label}: {e}")
            df.at[index, STATUS_COLUMN] = "FAILED"
            save_contacts(df, contacts_path, ext)
            continue

    print("\n" + "=" * 60)
    print(f"🏁 Batch completed! Messages sent: {sent_count}")
    print("=" * 60)
    driver.quit()


if __name__ == "__main__":
    main()
