"""Generate unclean/dirty e-commerce data to practice cleaning.
Creates data/customers_dirty.csv and data/transactions_dirty.csv with mixed date formats,
missing values, inconsistent date strings and some transactions before signup or out-of-range.

Run locally with:
    py -3 .\scripts\generate_dirty_data.py
"""
import csv
import random
from datetime import datetime, timedelta

random.seed(42)

N_CUSTOMERS = 5000
START_DATE = datetime(2022, 1, 1)
END_DATE = datetime(2024, 11, 25)

PRODUCTS = [
    {'name': 'Laptop', 'price': 899, 'category': 'Electronics'},
    {'name': 'Smartphone', 'price': 599, 'category': 'Electronics'},
    {'name': 'Headphones', 'price': 89, 'category': 'Electronics'},
    {'name': 'T-Shirt', 'price': 25, 'category': 'Clothing'},
    {'name': 'Jeans', 'price': 59, 'category': 'Clothing'},
    {'name': 'Sneakers', 'price': 79, 'category': 'Footwear'},
    {'name': 'Backpack', 'price': 49, 'category': 'Accessories'},
    {'name': 'Watch', 'price': 199, 'category': 'Accessories'},
    {'name': 'Book', 'price': 15, 'category': 'Books'},
    {'name': 'Coffee Maker', 'price': 79, 'category': 'Home'},
]

# Helpers to produce mixed date formats and broken values

def iso(d):
    return d.strftime('%Y-%m-%d')


def ddmmyyyy(d):
    return d.strftime('%d/%m/%Y')


def mmddyyyy(d):
    return d.strftime('%m-%d-%Y')


def two_digit_year(d):
    return d.strftime('%m/%d/%y')


def iso_with_time(d):
    return d.strftime('%Y-%m-%dT%H:%M:%S')

formats = [iso, ddmmyyyy, mmddyyyy, two_digit_year, iso_with_time]

# 1) Create customers_dirty.csv
with open('data/customers_dirty.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['customer_id','age','gender','country','signup_date','marketing_channel'])

    for cid in range(1, N_CUSTOMERS + 1):
        age = random.randint(18, 70)
        gender = random.choice(['Male', 'Female', 'Other'])
        country = random.choice(['Germany', 'Austria', 'Switzerland', 'Netherlands', 'Belgium'])
        # pick a base signup date
        signup_date = START_DATE + timedelta(days=random.randint(0, 730))

        # randomly corrupt the date in multiple ways
        r = random.random()
        if r < 0.02:
            sd = ''  # empty
        elif r < 0.07:
            sd = 'unknown'
        elif r < 0.15:
            # add noise text
            sd = iso(signup_date) + ' (approx)'
        elif r < 0.35:
            sd = random.choice([ddmmyyyy(signup_date), mmddyyyy(signup_date), two_digit_year(signup_date)])
        elif r < 0.6:
            # keep clean ISO
            sd = iso(signup_date)
        else:
            # ISO with time or whitespace
            sd = '  ' + random.choice([iso_with_time(signup_date), iso(signup_date)]) + ' '\
                 + random.choice(['', 'GMT+1'])

        marketing_channel = random.choice(['Social Media', 'Google Ads', 'Email', 'Organic', 'Referral'])
        writer.writerow([cid, age, gender, country, sd, marketing_channel])

print('✅ Wrote data/customers_dirty.csv')

# 2) Create transactions_dirty.csv
# We'll use customer IDs but introduce issues like transaction dates before signup for some rows,
# timezone parts, invalid strings, out-of-range dates and missing values.

transaction_id = 1
with open('data/transactions_dirty.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['transaction_id','customer_id','transaction_date','product_name','product_category','quantity','unit_price','total_amount'])

    for cid in range(1, N_CUSTOMERS + 1):
        # read signup for this customer so we can occasionally create transactions before signup
        # since we wrote customers above, re-generate the signup deterministic-ish here
        signup_date = START_DATE + timedelta(days=(cid * 13) % 731)

        customer_type = random.choices(['loyal', 'occasional', 'one-time', 'churned'], weights=[0.2,0.4,0.25,0.15])[0]
        if customer_type == 'loyal':
            n_transactions = random.randint(10, 50)
        elif customer_type == 'occasional':
            n_transactions = random.randint(3, 10)
        elif customer_type == 'one-time':
            n_transactions = 1
        else:
            n_transactions = random.randint(2,8)

        for _ in range(n_transactions):
            # create a transaction date in a range but sometimes intentionally bad
            max_days = (END_DATE - signup_date).days
            if max_days <= 0:
                days_after_signup = 0
            else:
                days_after_signup = random.randint(0, max_days)

            td_date = signup_date + timedelta(days=days_after_signup)

            # corrupt transaction dates sometimes
            r = random.random()
            if r < 0.02:
                tds = ''  # missing
            elif r < 0.06:
                tds = 'not a date'
            elif r < 0.12:
                # make it before signup: - random days
                before_days = random.randint(1, 365)
                td_bad = signup_date - timedelta(days=before_days)
                tds = random.choice(formats)(td_bad)
            elif r < 0.22:
                # future/out of range date beyond END_DATE
                td_bad = END_DATE + timedelta(days=random.randint(1,365))
                tds = random.choice(formats)(td_bad)
            elif r < 0.45:
                tds = random.choice(formats)(td_date)
            elif r < 0.7:
                # include time zone or time component
                tds = random.choice([iso_with_time(td_date) + 'Z', iso_with_time(td_date) + '+01:00', iso(td_date) + ' 00:00:00'])
            else:
                # sometimes add whitespace or human text
                tds = ' ' + random.choice([iso(td_date), ddmmyyyy(td_date)]) + ' (recorded)'

            product = random.choice(PRODUCTS)
            quantity = random.choice([1,1,1,2,2,3])
            price = round(product['price'] * (1 + random.uniform(-0.1, 0.1)), 2)
            total_amount = round(price * quantity, 2)

            writer.writerow([transaction_id, cid, tds, product['name'], product['category'], quantity, price, total_amount])
            transaction_id += 1

print('✅ Wrote data/transactions_dirty.csv')
print('\n✨ Dirty data generation complete. Files:')
print('   - data/customers_dirty.csv')
print('   - data/transactions_dirty.csv')
