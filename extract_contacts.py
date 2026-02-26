"""
extract_contacts.py — Extract phone numbers from the master Excel sheet
and generate:
  1. contacts.txt         — All unique 10-digit numbers for WhatsApp sender
  2. google_contacts.csv  — Google Contacts importable CSV with proper grouping

Usage:
    python extract_contacts.py
    python extract_contacts.py path/to/your/file.xlsx
"""

import os
import re
import sys
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Default master file (change this or pass as argument)
DEFAULT_EXCEL = "List of Higher Educational Instituions with ESICs.xlsx"

# Google Contacts CSV columns
GOOGLE_COLS = [
    "Name Prefix", "First Name", "Middle Name", "Last Name", "Name Suffix",
    "Phonetic First Name", "Phonetic Middle Name", "Phonetic Last Name",
    "Nickname", "File As",
    "E-mail 1 - Label", "E-mail 1 - Value",
    "Phone 1 - Label", "Phone 1 - Value",
    "Phone 2 - Label", "Phone 2 - Value",
    "Phone 3 - Label", "Phone 3 - Value",
    "Phone 4 - Label", "Phone 4 - Value",
    "Phone 5 - Label", "Phone 5 - Value",
    "Address 1 - Label", "Address 1 - Country", "Address 1 - Street",
    "Address 1 - Extended Address", "Address 1 - City", "Address 1 - Region",
    "Address 1 - Postal Code", "Address 1 - PO Box",
    "Organization Name", "Organization Title", "Organization Department",
    "Birthday", "Event 1 - Label", "Event 1 - Value",
    "Relation 1 - Label", "Relation 1 - Value",
    "Website 1 - Label", "Website 1 - Value",
    "Custom Field 1 - Label", "Custom Field 1 - Value",
    "Notes", "Labels",
]


def extract_phone_numbers(text):
    """
    Extract all valid Indian 10-digit phone numbers from a text string.
    Handles: comma-separated, newline-separated, with/without country code,
    landline numbers (08554-255233), etc.
    Returns only valid 10-digit mobile numbers.
    """
    if not text or str(text).lower() == 'nan':
        return []

    text = str(text)
    # Handle float-like numbers (e.g., 9876543210.0 from Excel)
    text = re.sub(r'(\d)\.0\b', r'\1', text)

    # Find all digit sequences (with optional leading 0, dashes, spaces)
    # Match patterns like: 9876543210, 08554-255233, 91-9876543210, +919876543210
    candidates = re.findall(r'[\d][\d\s\-]{7,14}', text)

    numbers = []
    for c in candidates:
        # Remove all non-digit characters
        digits = re.sub(r'[^\d]', '', c)

        # Remove leading 0 (landline prefix like 08554)
        while digits.startswith('0'):
            digits = digits[1:]

        # Remove leading 91 country code
        if digits.startswith('91') and len(digits) == 12:
            digits = digits[2:]

        # Only keep 10-digit mobile numbers starting with 6, 7, 8, or 9
        if len(digits) == 10 and digits[0] in '6789':
            if digits not in numbers:
                numbers.append(digits)

    return numbers


def extract_institute_name(details_text):
    """Extract the college/institute name from the Institute Details column."""
    if not details_text or str(details_text).lower() == 'nan':
        return None

    text = str(details_text).strip()
    # Institute name is usually the first line, before any newline or email/phone
    first_line = text.split('\n')[0].strip()

    # Remove trailing comma, address fragments
    # Stop at "Email", "Phone", "Mobile", "Accreditation", etc.
    for stopper in ['Email', 'email', 'Phone', 'phone', 'Mobile', 'mobile',
                    'Accreditation', 'www.', 'http']:
        idx = first_line.find(stopper)
        if idx > 0:
            first_line = first_line[:idx]

    # Clean up trailing commas, spaces
    first_line = first_line.strip().rstrip(',').rstrip('.').strip()

    return first_line if first_line else None


def extract_emails(text):
    """Extract email addresses from text."""
    if not text or str(text).lower() == 'nan':
        return []
    return re.findall(r'[\w.+-]+@[\w-]+\.[\w.-]+', str(text))


def main():
    # Determine input file
    if len(sys.argv) >= 2:
        excel_path = sys.argv[1]
    else:
        excel_path = DEFAULT_EXCEL

    if not os.path.isabs(excel_path):
        excel_path = os.path.join(BASE_DIR, excel_path)

    if not os.path.exists(excel_path):
        print(f"❌ File not found: {excel_path}")
        return

    print(f"📂 Reading: {os.path.basename(excel_path)}")
    df = pd.read_excel(excel_path)
    print(f"   Found {len(df)} rows")

    all_unique_numbers = set()
    google_contacts = []

    for idx, row in df.iterrows():
        institute_details = str(row.get('Institute Details', ''))
        coordinator_name = str(row.get('Name of the Coordinator', ''))
        mobile_no = str(row.get('Mobile No.', ''))
        coordinator_email = str(row.get('Email Id.', ''))
        principal_email = str(row.get('Principal Mail Id.', ''))
        district = str(row.get('District', ''))
        college_type = str(row.get('Type of College', ''))

        # ──────────────────────────────────────────────
        #  CONTACT 1: Institute/College
        # ──────────────────────────────────────────────
        institute_name = extract_institute_name(institute_details)
        institute_numbers = extract_phone_numbers(institute_details)
        institute_emails = extract_emails(institute_details) + extract_emails(principal_email)

        if institute_name and institute_numbers:
            contact = {col: "" for col in GOOGLE_COLS}
            contact["First Name"] = institute_name
            contact["Organization Name"] = institute_name
            contact["Organization Department"] = college_type.strip() if college_type.lower() != 'nan' else ""
            contact["Address 1 - City"] = district.strip() if district.lower() != 'nan' else ""
            contact["Address 1 - Region"] = "Andhra Pradesh"
            contact["Address 1 - Country"] = "India"
            contact["Labels"] = "Colleges"

            # Add up to 5 phone numbers
            for i, num in enumerate(institute_numbers[:5]):
                label_col = f"Phone {i+1} - Label"
                value_col = f"Phone {i+1} - Value"
                contact[label_col] = "Work" if i == 0 else "Other"
                contact[value_col] = f"+91{num}"
                all_unique_numbers.add(num)

            # Add email
            if institute_emails:
                contact["E-mail 1 - Label"] = "Work"
                contact["E-mail 1 - Value"] = institute_emails[0]

            # Notes
            notes_parts = []
            if college_type.lower() != 'nan':
                notes_parts.append(f"Type: {college_type.strip()}")
            if district.lower() != 'nan':
                notes_parts.append(f"District: {district.strip()}")
            contact["Notes"] = " | ".join(notes_parts)

            google_contacts.append(contact)

        # Also add institute numbers to the flat list even if no name
        for num in institute_numbers:
            all_unique_numbers.add(num)

        # ──────────────────────────────────────────────
        #  CONTACT 2: Coordinator
        # ──────────────────────────────────────────────
        coordinator_numbers = extract_phone_numbers(mobile_no)

        if coordinator_name.lower() != 'nan' and coordinator_name.strip() and coordinator_numbers:
            name_parts = coordinator_name.strip().split()

            # Check for title prefix (Dr., Prof., Mr., etc.)
            prefix = ""
            title_words = ['dr.', 'dr', 'prof.', 'prof', 'mr.', 'mr', 'mrs.', 'mrs', 'ms.', 'ms', 'sri', 'smt', 'smt.']
            if name_parts and name_parts[0].lower().rstrip('.') in [t.rstrip('.') for t in title_words]:
                prefix = name_parts[0].rstrip('.')
                name_parts = name_parts[1:]  # remove prefix from name

            first_name = name_parts[0] if name_parts else coordinator_name.strip()
            last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""

            contact = {col: "" for col in GOOGLE_COLS}
            contact["Name Prefix"] = prefix
            contact["First Name"] = first_name
            contact["Last Name"] = last_name
            contact["Organization Name"] = institute_name if institute_name else ""
            contact["Organization Title"] = "Coordinator"
            contact["Organization Department"] = college_type.strip() if college_type.lower() != 'nan' else ""
            contact["Address 1 - City"] = district.strip() if district.lower() != 'nan' else ""
            contact["Address 1 - Region"] = "Andhra Pradesh"
            contact["Address 1 - Country"] = "India"
            contact["Labels"] = "Coordinators"

            for i, num in enumerate(coordinator_numbers[:5]):
                label_col = f"Phone {i+1} - Label"
                value_col = f"Phone {i+1} - Value"
                contact[label_col] = "Mobile"
                contact[value_col] = f"+91{num}"
                all_unique_numbers.add(num)

            # Add email
            coord_emails = extract_emails(coordinator_email)
            if coord_emails:
                contact["E-mail 1 - Label"] = "Work"
                contact["E-mail 1 - Value"] = coord_emails[0]

            contact["Notes"] = f"Coordinator at {institute_name}" if institute_name else "Coordinator"

            google_contacts.append(contact)

        # Also add coordinator numbers to flat list
        for num in coordinator_numbers:
            all_unique_numbers.add(num)

    # ──────────────────────────────────────────────
    #  OUTPUT 1: contacts.txt (for WhatsApp sender)
    # ──────────────────────────────────────────────
    contacts_txt_path = os.path.join(BASE_DIR, "contacts.txt")
    sorted_numbers = sorted(all_unique_numbers)
    with open(contacts_txt_path, 'w') as f:
        for num in sorted_numbers:
            f.write(num + '\n')

    print(f"\n📱 contacts.txt — {len(sorted_numbers)} unique numbers")
    print(f"   Saved to: {contacts_txt_path}")

    # ──────────────────────────────────────────────
    #  OUTPUT 2: google_contacts.csv
    # ──────────────────────────────────────────────
    csv_path = os.path.join(BASE_DIR, "google_contacts.csv")
    out_df = pd.DataFrame(google_contacts, columns=GOOGLE_COLS)
    out_df = out_df.fillna('')  # Replace NaN with empty strings
    out_df.to_csv(csv_path, index=False, encoding='utf-8-sig')

    institute_count = sum(1 for c in google_contacts if c.get("Labels") == "Colleges")
    coordinator_count = sum(1 for c in google_contacts if c.get("Labels") == "Coordinators")

    print(f"\n📇 google_contacts.csv — {len(google_contacts)} contacts")
    print(f"   • {institute_count} Institute contacts (with {sum(len(extract_phone_numbers(str(row.get('Institute Details', '')))) for _, row in df.iterrows())} phone numbers)")
    print(f"   • {coordinator_count} Coordinator contacts")
    print(f"   Saved to: {csv_path}")
    print(f"\n✅ Import google_contacts.csv into Google Contacts:")
    print(f"   1. Go to contacts.google.com")
    print(f"   2. Click Import → Select google_contacts.csv")
    print(f"   3. Done! Contacts will sync to your phone.")


if __name__ == "__main__":
    main()
