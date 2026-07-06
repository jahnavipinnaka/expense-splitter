import sqlite3
from contextlib import contextmanager

DATABASE = "database.db"

# ==========================
# Database Connection (Compat)
# ==========================
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# ==========================
# Context-Managed Connection
# ==========================
@contextmanager
def db_conn():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

# ==========================
# Database Initialization
# ==========================
def init_db():
    with db_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                amount REAL NOT NULL,
                group_name TEXT NOT NULL,
                split TEXT,
                category TEXT DEFAULT 'Other'
            )
        """)
        conn.commit()
        # Safe schema migration: check if column 'category' exists
        try:
            conn.execute("ALTER TABLE expenses ADD COLUMN category TEXT DEFAULT 'Other'")
            conn.commit()
        except sqlite3.OperationalError:
            # Column already exists, safe to ignore
            pass

# Initialize database schema on load
init_db()

# ==========================
# Get All Expenses
# ==========================
def get_all_expenses(group=None):
    with db_conn() as conn:
        if group:
            expenses = conn.execute(
                """
                SELECT * FROM expenses
                WHERE group_name=?
                ORDER BY id DESC
                """,
                (group,)
            ).fetchall()
        else:
            expenses = conn.execute(
                """
                SELECT * FROM expenses
                ORDER BY id DESC
                """
            ).fetchall()
        # Convert sqlite3.Row to dict to prevent thread/access binding errors in templates
        return [dict(row) for row in expenses]

# ==========================
# Get Groups
# ==========================
def get_groups():
    with db_conn() as conn:
        groups = conn.execute(
            """
            SELECT DISTINCT group_name
            FROM expenses
            ORDER BY group_name
            """
        ).fetchall()
        return [dict(row) for row in groups]

# ==========================
# Add Expense
# ==========================
def add_expense(name, amount, group_name, split, category="Other"):
    with db_conn() as conn:
        conn.execute(
            """
            INSERT INTO expenses (name, amount, group_name, split, category)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                name.strip(),
                float(amount),
                group_name.strip(),
                split.strip() if split else None,
                category.strip() if category else "Other"
            )
        )
        conn.commit()

# ==========================
# Delete Expense
# ==========================
def delete_expense(expense_id):
    with db_conn() as conn:
        conn.execute("DELETE FROM expenses WHERE id=?", (expense_id,))
        conn.commit()

# ==========================
# Calculate Balances
# ==========================
def calculate_balances(expenses):
    if not expenses:
        return {}

    balances = {}
    members = set()

    # Collect all unique members involved in these expenses
    for e in expenses:
        members.add(e["name"])
        split = e["split"]
        if split:
            try:
                parts = split.split(",")
                for p in parts:
                    if ":" in p:
                        person = p.split(":")[0].strip()
                        if person:
                            members.add(person)
            except (ValueError, IndexError):
                pass

    for m in members:
        balances[m] = 0.0

    # Calculate net balance for each person
    for e in expenses:
        payer = e["name"]
        amount = float(e["amount"])
        split = e["split"]
        balances[payer] += amount

        if split:
            try:
                parts = split.split(",")
                for p in parts:
                    if ":" in p:
                        person, value = p.split(":")
                        balances[person.strip()] -= float(value)
            except (ValueError, IndexError):
                # Fallback to equal split on malformed split configurations
                share = amount / len(members)
                for person in members:
                    balances[person] -= share
        else:
            share = amount / len(members)
            for person in members:
                balances[person] -= share

    return balances

# ==========================
# Settlement Algorithm
# ==========================
def settle_balances(balances):
    creditors = []
    debtors = []

    for person, amount in balances.items():
        if amount > 0.01:
            creditors.append([person, round(amount, 2)])
        elif amount < -0.01:
            debtors.append([person, round(-amount, 2)])

    settlements = []
    i = 0
    j = 0

    while i < len(debtors) and j < len(creditors):
        debtor = debtors[i]
        creditor = creditors[j]
        pay = min(debtor[1], creditor[1])

        settlements.append(
            f"{debtor[0]} pays {creditor[0]} ₹{round(pay, 2)}"
        )

        debtor[1] -= pay
        creditor[1] -= pay

        if debtor[1] <= 0.01:
            i += 1
        if creditor[1] <= 0.01:
            j += 1

    return settlements

# ==========================
# Dashboard Statistics
# ==========================
def get_statistics(expenses):
    total = 0.0
    members = set()
    spent = {}
    categories = {}

    for e in expenses:
        amt = float(e["amount"])
        total += amt
        members.add(e["name"])
        spent[e["name"]] = spent.get(e["name"], 0.0) + amt

        cat = e.get("category", "Other")
        if not cat:
            cat = "Other"
        categories[cat] = categories.get(cat, 0.0) + amt

    highest = "-"
    if spent:
        highest = max(spent, key=spent.get)

    return {
        "total_expense": round(total, 2),
        "members": len(members),
        "highest_spender": highest,
        "categories": {c: round(v, 2) for c, v in categories.items()}
    }