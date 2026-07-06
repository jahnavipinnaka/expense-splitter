from flask import Flask, render_template, request, redirect, url_for, make_response, flash
from fpdf import FPDF
import os

from models import (
    get_all_expenses,
    get_groups,
    add_expense,
    delete_expense,
    calculate_balances,
    settle_balances,
    get_statistics
)

app = Flask(__name__)
# Secret key is necessary to enable sessions for Flask flash notifications
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "expense-splitter-secret-key-9.5-rating")

# ===============================
# HOME
# ===============================
@app.route("/")
def home():
    selected_group = request.args.get("group")
    expenses = get_all_expenses(selected_group)
    groups = get_groups()
    balances = calculate_balances(expenses)
    settlements = settle_balances(balances)
    stats = get_statistics(expenses)
    members = sorted(list(balances.keys()))

    return render_template(
        "index.html",
        expenses=expenses,
        balances=balances,
        settlements=settlements,
        groups=groups,
        members=members,
        stats=stats,
        selected_group=selected_group
    )

# ===============================
# ADD EXPENSE
# ===============================
@app.route("/add", methods=["POST"])
def add():
    member = request.form.get("member")
    new_member = request.form.get("new_member")

    if new_member and new_member.strip():
        name = new_member.strip()
    else:
        name = member

    if not name:
        flash("Please select or enter a member name.", "danger")
        return redirect(url_for("home"))

    # Amount validation
    try:
        amount = float(request.form.get("amount", 0))
        if amount <= 0:
            raise ValueError
    except ValueError:
        flash("Amount must be a positive number.", "danger")
        return redirect(url_for("home"))

    # Group validation
    group = request.form.get("group")
    new_group = request.form.get("new_group")

    if new_group and new_group.strip():
        group_name = new_group.strip()
    else:
        group_name = group

    if not group_name:
        flash("Please select or enter a group name.", "danger")
        return redirect(url_for("home"))

    category = request.form.get("category", "Other").strip()
    split = request.form.get("split", "").strip()

    # Server-side validation of unequal split if provided
    if split:
        try:
            parts = split.split(",")
            total_split = 0.0
            for p in parts:
                if ":" not in p:
                    raise ValueError("Each split must follow Name:Amount format.")
                person, value = p.split(":")
                if not person.strip():
                    raise ValueError("Split member name cannot be empty.")
                val = float(value)
                if val < 0:
                    raise ValueError("Split amounts cannot be negative.")
                total_split += val
            
            # Allow minor floating point difference (e.g. 0.05 rupee)
            if abs(total_split - amount) > 0.05:
                flash(f"Sum of unequal splits (₹{round(total_split, 2)}) must equal total expense amount (₹{round(amount, 2)}).", "danger")
                return redirect(url_for("home", group=group_name))
        except ValueError as e:
            flash(f"Invalid split format: {str(e)}", "danger")
            return redirect(url_for("home", group=group_name))

    add_expense(name, amount, group_name, split, category)
    flash(f"Added expense of ₹{amount} for {name} in group '{group_name}' successfully!", "success")
    return redirect(url_for("home", group=group_name))

# ===============================
# DELETE
# ===============================
@app.route("/delete/<int:id>")
def delete(id):
    selected_group = request.args.get("group")
    delete_expense(id)
    flash("Expense deleted successfully.", "success")
    return redirect(url_for("home", group=selected_group))

# ===============================
# DOWNLOAD PDF
# ===============================
@app.route("/download")
def download():
    selected_group = request.args.get("group")
    expenses = get_all_expenses(selected_group)
    balances = calculate_balances(expenses)

    pdf = FPDF()
    pdf.add_page()

    if os.path.exists("DejaVuSans.ttf"):
        pdf.add_font("DejaVu", "", "DejaVuSans.ttf", uni=True)
        pdf.set_font("DejaVu", "", 18)
    else:
        pdf.set_font("Arial", "B", 18)

    title = "Expense Splitter Report"
    if selected_group:
        title += f" - {selected_group}"

    pdf.cell(0, 10, title, ln=True, align="C")
    pdf.ln(8)

    pdf.set_font("DejaVu" if os.path.exists("DejaVuSans.ttf") else "Arial", "", 12)
    pdf.cell(0, 10, f"Expenses ({selected_group or 'All Groups'})", ln=True)
    pdf.ln(2)

    # Expense List
    for e in expenses:
        cat_str = f" [{e.get('category', 'Other')}]" if e.get("category") else ""
        pdf.cell(
            0,
            8,
            f"{e['name']} paid ₹{e['amount']}{cat_str} ({e['group_name']})",
            ln=True
        )

    pdf.ln(8)

    # Balances
    pdf.set_font("DejaVu" if os.path.exists("DejaVuSans.ttf") else "Arial", "", 13)
    pdf.cell(0, 10, "Balances", ln=True)

    pdf.set_font("DejaVu" if os.path.exists("DejaVuSans.ttf") else "Arial", "", 11)
    for person, balance in balances.items():
        prefix = "+" if balance > 0 else ""
        pdf.cell(
            0,
            8,
            f"{person}: {prefix}₹{round(balance, 2)}",
            ln=True
        )

    pdf.ln(8)

    # Settlements
    pdf.set_font("DejaVu" if os.path.exists("DejaVuSans.ttf") else "Arial", "", 13)
    pdf.cell(0, 10, "Suggested Settlements", ln=True)

    pdf.set_font("DejaVu" if os.path.exists("DejaVuSans.ttf") else "Arial", "", 11)
    settlements = settle_balances(balances)

    if settlements:
        for s in settlements:
            pdf.cell(0, 8, s, ln=True)
    else:
        pdf.cell(0, 8, "Everyone is settled.", ln=True)

    pdf.ln(8)

    # Statistics
    stats = get_statistics(expenses)
    pdf.set_font("DejaVu" if os.path.exists("DejaVuSans.ttf") else "Arial", "", 13)
    pdf.cell(0, 10, "Summary", ln=True)

    pdf.set_font("DejaVu" if os.path.exists("DejaVuSans.ttf") else "Arial", "", 11)
    pdf.cell(0, 8, f"Total Expense : ₹{stats['total_expense']}", ln=True)
    pdf.cell(0, 8, f"Members : {stats['members']}", ln=True)
    pdf.cell(0, 8, f"Highest Spender : {stats['highest_spender']}", ln=True)

    filename = "Expense_Report"
    if selected_group:
        filename += f"_{selected_group.replace(' ', '_')}"
    filename += ".pdf"

    response = make_response(pdf.output(dest="S").encode("latin-1"))
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    return response

# ===============================
# MAIN
# ===============================
if __name__ == "__main__":
    app.run(debug=True)