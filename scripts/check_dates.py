import csv
from datetime import datetime

CUSTOMERS_CSV = 'data/customers.csv'
TRANSACTIONS_CSV = 'data/transactions.csv'

def parse_iso_date(s):
	if s is None:
		return None
	s = s.strip()
	if s == '':
		return None
	try:
		# Expect YYYY-MM-DD
		return datetime.strptime(s, '%Y-%m-%d').date()
	except Exception:
		return None

customers = {}
cust_rows = 0
cust_missing = 0

with open(CUSTOMERS_CSV, newline='', encoding='utf-8') as f:
	reader = csv.DictReader(f)
	for r in reader:
		cust_rows += 1
		cid = int(r['customer_id'])
		sd = parse_iso_date(r.get('signup_date'))
		if sd is None:
			cust_missing += 1
		customers[cid] = sd

trans_rows = 0
trans_missing = 0
trans_min = None
trans_max = None
transactions_before_signup = 0
outside_bounds = 0
start = datetime(2022,1,1).date()
end = datetime(2024,11,25).date()

with open(TRANSACTIONS_CSV, newline='', encoding='utf-8') as f:
	reader = csv.DictReader(f)
	for r in reader:
		trans_rows += 1
		td = parse_iso_date(r.get('transaction_date'))
		if td is None:
			trans_missing += 1
			continue

		if trans_min is None or td < trans_min:
			trans_min = td
		if trans_max is None or td > trans_max:
			trans_max = td

		cid = int(r['customer_id'])
		signup = customers.get(cid)
		if signup is None:
			# Unparsable or missing signup
			transactions_before_signup += 1
		else:
			if td < signup:
				transactions_before_signup += 1

		if td < start or td > end:
			outside_bounds += 1

print('customers: rows=', cust_rows)
print('transactions: rows=', trans_rows)

print('\n--- Missing values ---')
print(cust_missing, 'missing or unparsable signup_date in customers')
print(trans_missing, 'missing or unparsable transaction_date in transactions')

print('\n--- Date ranges ---')
print('customers signup range:', min([d for d in customers.values() if d is not None]) if any(d is not None for d in customers.values()) else None,
	  'to', max([d for d in customers.values() if d is not None]) if any(d is not None for d in customers.values()) else None)
print('transactions date range:', trans_min, 'to', trans_max)

print('\nTransactions before signup or with missing signup:', transactions_before_signup)
print('\nTransactions outside expected boundary (2022-01-01 to 2024-11-25):', outside_bounds)

print('\nDone')
