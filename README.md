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
