# Wiremit transfers service: Graduate Trainee take- home 

Customers send USD to their saved recipients. The fee is 3% of the amount, with a minimum of USD 2.00. Amounts must be between USD 10 and USD 1,000.

Built in **Python** on
**PostgreSQL**, with a **React** web client 

# Task 1: Database 
what each file holds 
`schema.sql` -> Tables `customers`,`recipients`
`seed.sql` -> Sample data
`queries.sql` -> 1. stuck PENDING transfers, 2. totals per customer this month, 3. customers who never sent

## Running it 


```bash
cd task4
docker compose exec db psql -U wiremit -d wiremit -f /sql/queries.sql
```

With a local PostgreSQL instead:

```bash
createdb wiremit
psql -d wiremit -f schema.sql -f seed.sql
psql -d wiremit -f queries.sql
```

# Task 2: Fix the fee calculation 
The orignal problem

```
def calculate _fee(amount): 
    fee = amount * 0.3
    if fee < 2: 
        fee == 2
    return round(fee)
```

## Run the tests

```bash
pip install -e task2 pytest
cd task2 && pytest -v
```


# Task 3 :THE API

The fee comes from The Task 2 package (`wiremit_fees`). 

## Run locally (without Docker)

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\bin\activate
pip install ./task2 -r task3/requirements-dev.txt
cd task3
export DB_HOST=localhost DB_USER=wiremit DB_PASSWORD=... DB_NAME=wiremit 
uvicorn app.main:app --reload
```

## Tests

```bash
cd task3
pytest -v
```

# Task 4: Run it anywhere
Should have Docker Desktop 

```bash
cd task4
cp .env.example .env          # then set DB_PASSWORD to anything you like
docker compose up --build     # add -d to run in the background
```

The schema and seed run **only when the database volume is empty**. To start again from the
sample data:

```bash
docker compose down -v && docker compose up --build
```
# Task 5: Presentation: Putting it together

## 0. Start the backend

```bash
cd task4
cp .env.example .env
docker compose up --build -d
```

## 1. Web: React + Vite (`web/`)

```bash
cd task5/web
cp .env.example .env      # VITE_API_URL=http://localhost:8000
npm install
npm run dev               # http://localhost:5173
```

One page, with:

- a customer picker ("signed in as", for the demo)
- a **Send money** form with a recipient and an amount
- a **Transfers** table: newest first, with status filter chips (All / PENDING / PAID / FAILED /
  CANCELLED), coloured status badges, and **Cancel** on PENDING rows
- an API health indicator. Error messages are the API's own, for example
  *"amount must be between USD 10.00 and USD 1000.00"*

## 2. Mobile: Flutter (`mobile/`)

```bash
cd task5/mobile
flutter pub get
flutter run -d chrome                         # quickest for a screen-share
flutter run -d emulator-5554                  # Android emulator (uses http://10.0.2.2:8000)
flutter run --dart-define=API_URL=http://192.168.1.20:8000   # real phone on the same Wi-Fi
```

One screen with:

- a customer dropdown in the app bar
- status filter chips and a pull-to-refresh list of transfers, with **Cancel** on PENDING ones
- a **Send money** button that opens a bottom sheet with recipient + amount; API errors show inline
