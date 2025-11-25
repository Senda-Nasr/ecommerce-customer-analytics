"""Clean mixed/dirty date columns in the sample CSV files created by generate_dirty_data.py
Produces cleaned files `data/customers_cleaned.csv` and `data/transactions_cleaned.csv`.

This script is written to run without third-party dependencies (works with stdlib only).
Run it locally:
    py -3 .\scripts\clean_dates.py

It shows the main cleaning steps and statistics so you can learn the transformation.
"""
import csv
import re
from datetime import datetime

# files
CUST_IN = 'data/customers_dirty.csv'
TRANS_IN = 'data/transactions_dirty.csv'
CUST_OUT = 'data/customers_cleaned.csv'
TRANS_OUT = 'data/transactions_cleaned.csv'

# configure expected bounds
START = datetime(2022,1,1).date()
END = datetime(2024,11,25).date()

# Utility: try to parse a mixed date string into date

def parse_mixed_date(s):
    if s is None:
        return None
    s = str(s).strip()
    if s == '' or s.lower() in ('unknown', 'na', 'n/a', 'not a date'):
        return None

    # remove surrounding noise like "(approx)", "(recorded)", extra GMT tokens
    s = re.sub(r"\(.*?\)", '', s).strip()
    s = s.replace('GMT', '').replace('gmt', '').strip()

    # handle trailing timezone Z by converting to +00:00 for fromisoformat
    if s.endswith('Z'):
        s = s[:-1] + '+00:00'

    # remove repeated whitespace
    s = re.sub(r'\s+', ' ', s)

    # patterns to try in order
    patterns = [
        '%Y-%m-%d',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%d %H:%M:%S',
        '%d/%m/%Y',
        '%m-%d-%Y',
        '%m/%d/%y',
        '%Y-%m-%dT%H:%M:%S%z',
        '%Y-%m-%d%z',
    ]

    # try isoformat via fromisoformat for a wide range first
    try:
        # Python's fromisoformat accepts many ISO-like strings, including offsets
        dt = datetime.fromisoformat(s)
        return dt.date()
    except Exception:
        pass

    # fallback: try known patterns
    for p in patterns:
        try:
            dt = datetime.strptime(s, p)
            return dt.date()
        except Exception:
            continue

    # last resort: try to extract a YYYY, MM, DD using regex for common numeric patterns
    m = re.search(r'(\d{4})[^\d]?(\d{1,2})[^\d]?(\d{1,2})', s)
    if m:
        y, mth, d = m.groups()
        try:
            return datetime(int(y), int(mth), int(d)).date()
        except Exception:
            return None

    # nothing matched
    return None


# 1) Read customers and normalize signup_date
customers = {}
rows_read = 0
missing_signup = 0
bad_parsed = 0
cleaned_customers_rows = []

print('Reading', CUST_IN)
with open(CUST_IN, newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for r in reader:
        rows_read += 1
        cid = int(r['customer_id'])
        sd_raw = r.get('signup_date')
        sd = parse_mixed_date(sd_raw)
        if sd is None:
            missing_signup += 1
        customers[cid] = sd

        # produce a cleaned customer row - signup_date becomes ISO format if available else empty
        cleaned_customers_rows.append({
            'customer_id': r['customer_id'],
            'age': r['age'],
            'gender': r['gender'],
            'country': r['country'],
            'signup_date': sd.isoformat() if sd else '',
            'marketing_channel': r.get('marketing_channel','')
        })

print('  total customers read:', rows_read)
print('  signup_date missing/unparsable:', missing_signup)

# Write cleaned customers
with open(CUST_OUT, 'w', newline='', encoding='utf-8') as f:
    header = ['customer_id','age','gender','country','signup_date','marketing_channel']
    writer = csv.DictWriter(f, header)
    writer.writeheader()
    writer.writerows(cleaned_customers_rows)

print('  wrote cleaned customers to', CUST_OUT)

# 2) Read transactions and normalize transaction_date
print('\nReading', TRANS_IN)
trans_rows = 0
missing_trans = 0
trans_before_signup = 0
out_of_bounds = 0
bad_parse_trans = 0
cleaned_trans_rows = []

with open(TRANS_IN, newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for r in reader:
        trans_rows += 1
        td_raw = r.get('transaction_date')
        td = parse_mixed_date(td_raw)
        if td is None:
            missing_trans += 1
            # for learning we will drop these rows (or you may choose to impute)
            continue

        # check if customer has a signup and whether transaction is earlier
        cid = int(r['customer_id'])
        signup = customers.get(cid)
        if signup is None:
            # signup was missing/unparsable — we skip transactions for those customers for now
            trans_before_signup += 1
            continue
        if td < signup:
            trans_before_signup += 1
            # choose to drop these as invalid; alternative: set to signup date or flag for review
            continue

        # check bounds
        if td < START or td > END:
            out_of_bounds += 1
            # drop out-of-range transactions
            continue

        # accepted row -> write cleaned date as ISO
        cleaned_trans_rows.append({
            'transaction_id': r['transaction_id'],
            'customer_id': r['customer_id'],
            'transaction_date': td.isoformat(),
            'product_name': r.get('product_name',''),
            'product_category': r.get('product_category',''),
            'quantity': r.get('quantity',''),
            'unit_price': r.get('unit_price',''),
            'total_amount': r.get('total_amount','')
        })

print('  total transactions read:', trans_rows)
print('  missing/unparsable transaction_date rows dropped:', missing_trans)
print('  transactions dropped because signup missing or transaction < signup:', trans_before_signup)
print('  transactions dropped due to out-of-range dates:', out_of_bounds)

# write cleaned transactions
with open(TRANS_OUT, 'w', newline='', encoding='utf-8') as f:
    header = ['transaction_id','customer_id','transaction_date','product_name','product_category','quantity','unit_price','total_amount']
    writer = csv.DictWriter(f, header)
    writer.writeheader()
    writer.writerows(cleaned_trans_rows)

print('  wrote cleaned transactions to', TRANS_OUT)

# 3) summary after cleaning
print('\nSummary after cleaning:')
print('  customers total:', rows_read)
print('  transactions (raw):', trans_rows)
print('  transactions kept (cleaned):', len(cleaned_trans_rows))
print('  transactions dropped total:', missing_trans + trans_before_signup + out_of_bounds)

print('\nDone — cleaned files are ready.')
