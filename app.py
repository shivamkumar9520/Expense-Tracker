from datetime import date

import streamlit as st

import db

st.set_page_config(page_title="Expense Tracker", layout="wide")
st.title("Expense Tracker")
db.init_db()

with st.sidebar:
    st.header("Monthly budget")
    budget = st.number_input("Budget (₹)", min_value=0.0, value=db.get_budget(), step=500.0)
    db.set_budget(budget)

    st.header("Import CSV")
    st.caption("Columns: date (YYYY-MM-DD), category, amount, note")
    file = st.file_uploader("Choose a file", type="csv")
    if file and st.button("Import"):
        try:
            st.success(f"Imported {db.import_csv(file)} rows")
        except ValueError as error:
            st.error(f"Could not import: {error}")

with st.expander("Add expense", expanded=True):
    with st.form("add", clear_on_submit=True):
        day = st.date_input("Date", date.today())
        category = st.selectbox("Category", db.CATEGORIES)
        amount = st.number_input("Amount (₹)", min_value=0.0, step=10.0)
        note = st.text_input("Note")
        if st.form_submit_button("Add"):
            if amount > 0:
                db.add(day.isoformat(), category, amount, note)
                st.success("Expense added")
            else:
                st.error("Amount must be more than 0")

df = db.load()
if df.empty:
    st.info("No expenses yet. Add your first one above.")
    st.stop()

df["month"] = df["date"].str[:7]
month = st.selectbox("Month", sorted(df["month"].unique(), reverse=True))
monthly = df[df["month"] == month]
total = monthly["amount"].sum()

left, right = st.columns(2)
left.metric("Total spent", f"₹{total:,.2f}")
if budget > 0:
    right.metric("Budget left", f"₹{budget - total:,.2f}")
    st.progress(min(total / budget, 1.0))
    if total > budget:
        st.error("You have crossed your budget for this month.")
    elif total >= 0.8 * budget:
        st.warning("You have used 80% or more of your budget.")

left, right = st.columns(2)
left.subheader("By category")
left.bar_chart(monthly.groupby("category")["amount"].sum())
right.subheader("By month")
right.bar_chart(df.groupby("month")["amount"].sum())

chosen = st.multiselect("Filter by category", db.CATEGORIES)
shown = monthly[monthly["category"].isin(chosen)] if chosen else monthly
table = shown[["id"] + db.COLUMNS]
st.dataframe(table, hide_index=True)
st.download_button("Export CSV", table.to_csv(index=False), f"expenses-{month}.csv", "text/csv")

if shown.empty:
    st.stop()

st.subheader("Edit or delete")
expense_id = int(st.selectbox("Expense ID", shown["id"].tolist()))
row = shown[shown["id"] == expense_id].iloc[0]
with st.form(f"edit-{expense_id}"):
    new_day = st.date_input("Date", date.fromisoformat(row["date"]))
    new_category = st.selectbox("Category", db.CATEGORIES,
                                index=db.CATEGORIES.index(row["category"]))
    new_amount = st.number_input("Amount (₹)", min_value=0.01, value=float(row["amount"]))
    new_note = st.text_input("Note", row["note"])
    save = st.form_submit_button("Save changes")
    remove = st.form_submit_button("Delete")

if save:
    db.update(expense_id, new_day.isoformat(), new_category, new_amount, new_note)
    st.rerun()
if remove:
    db.delete(expense_id)
    st.rerun()
