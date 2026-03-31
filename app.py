import streamlit as st
import pandas as pd
import os
from reconcile import reconcile

# ------------------ PAGE CONFIG ------------------
st.set_page_config(page_title="Smart Reconciliation Dashboard", layout="wide")

# ------------------ UI ------------------
st.markdown("""
<style>
body { background-color: #0E1117; color: white; }
h1, h2, h3 { color: white; }
</style>
""", unsafe_allow_html=True)

st.title("💰 Smart Reconciliation Dashboard")

# ------------------ SIDEBAR ------------------
st.sidebar.header("⚙️ Settings")
threshold = st.sidebar.slider("Amount Tolerance", 0.0, 5.0, 1.0)

st.sidebar.header("📂 Upload CSV Files")
txn_file = st.sidebar.file_uploader("Transactions CSV", type=["csv"])
set_file = st.sidebar.file_uploader("Settlements CSV", type=["csv"])

# ------------------ PATH SETUP ------------------
base_path = os.path.dirname(__file__)
data_path = os.path.join(base_path, "data")
user_path = os.path.join(base_path, "user_data")

os.makedirs(user_path, exist_ok=True)

# ------------------ VALIDATION ------------------
def validate_transactions(df):
    required = ["txn_id", "amount", "txn_date"]
    
    if not all(col in df.columns for col in required):
        return False, "Missing required columns"
    
    try:
        pd.to_datetime(df["txn_date"])
        df["amount"] = df["amount"].astype(float)
    except:
        return False, "Invalid date or amount format"
    
    if df.empty:
        return False, "File is empty"
    
    return True, "Valid"


def validate_settlements(df):
    required = ["settlement_id", "txn_id", "amount", "settlement_date"]
    
    if not all(col in df.columns for col in required):
        return False, "Missing required columns"
    
    try:
        pd.to_datetime(df["settlement_date"])
        df["amount"] = df["amount"].astype(float)
    except:
        return False, "Invalid date or amount format"
    
    if df.empty:
        return False, "File is empty"
    
    return True, "Valid"

# ------------------ LOAD DATA ------------------
def load_data():
    txn_user = os.path.join(user_path, "transactions.csv")
    set_user = os.path.join(user_path, "settlements.csv")

    txn_default = os.path.join(data_path, "transactions.csv")
    set_default = os.path.join(data_path, "settlements.csv")

    try:
        # ✅ Use user data ONLY if BOTH valid
        if (
            os.path.exists(txn_user) and os.path.getsize(txn_user) > 0 and
            os.path.exists(set_user) and os.path.getsize(set_user) > 0
        ):
            transactions = pd.read_csv(txn_user)
            settlements = pd.read_csv(set_user)

            st.success("📂 Using user uploaded data")
            return transactions, settlements

        # ❌ Otherwise fallback
        else:
            st.warning("⚠️ User data incomplete → using default data")
            return pd.read_csv(txn_default), pd.read_csv(set_default)

    except Exception as e:
        st.error(f"Error reading user data: {e}")
        st.info("📁 Falling back to default data")

        return pd.read_csv(txn_default), pd.read_csv(set_default)


transactions, settlements = load_data()

# ------------------ HANDLE UPLOAD ------------------
if txn_file:
    try:
        temp = pd.read_csv(txn_file)
        valid, msg = validate_transactions(temp)

        if valid:
            temp.to_csv(os.path.join(user_path, "transactions.csv"), index=False)
            transactions = temp
            st.sidebar.success("Transactions saved ✅")
        else:
            st.sidebar.error(f"Transactions Error: {msg}")
    except:
        st.sidebar.error("Error reading transactions file ❌")

if set_file:
    try:
        temp = pd.read_csv(set_file)
        valid, msg = validate_settlements(temp)

        if valid:
            temp.to_csv(os.path.join(user_path, "settlements.csv"), index=False)
            settlements = temp
            st.sidebar.success("Settlements saved ✅")
        else:
            st.sidebar.error(f"Settlements Error: {msg}")
    except:
        st.sidebar.error("Error reading settlements file ❌")

# ------------------ SEARCH ------------------
search = st.text_input("🔍 Search Transaction ID")

if search:
    transactions = transactions[transactions['txn_id'].astype(str).str.contains(search)]
    settlements = settlements[settlements['txn_id'].astype(str).str.contains(search)]

# ------------------ DISPLAY ------------------
st.markdown("## 📊 Transactions")
st.dataframe(transactions, use_container_width=True)

st.markdown("## 🏦 Settlements")
st.dataframe(settlements, use_container_width=True)

# ------------------ RECONCILE ------------------
issues, results, accuracy = reconcile(transactions, settlements)

# ------------------ FILTER ------------------
st.markdown("## 🎛️ Filters")

if not issues.empty:
    selected_issue = st.selectbox(
        "Filter by Issue Type",
        ["All"] + list(issues["Issue Type"].unique())
    )
    
    if selected_issue != "All":
        issues = issues[issues["Issue Type"] == selected_issue]

# ------------------ RESULTS ------------------
st.markdown("## 📌 Reconciliation Status")
st.dataframe(results, use_container_width=True)

st.markdown("## 🚨 Issues Detected")
if issues.empty:
    st.success("No issues found ✅")
else:
    st.dataframe(issues, use_container_width=True)

# ------------------ SUMMARY ------------------
st.markdown("## 📈 Summary")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Transactions", len(transactions))
c2.metric("Settlements", len(settlements))
c3.metric("Issues", len(issues))
c4.metric("Accuracy %", accuracy)

# ------------------ CHART ------------------
if not issues.empty:
    st.markdown("## 📊 Issue Breakdown")
    st.bar_chart(issues['Issue Type'].value_counts())

# ------------------ ANOMALY ------------------
st.markdown("## ⚠️ High Value Transactions")

anomaly = transactions[transactions["amount"] > 250]

if anomaly.empty:
    st.success("No anomalies detected")
else:
    st.warning("High value transactions found!")
    st.dataframe(anomaly)

# ------------------ DOWNLOAD ------------------
csv = issues.to_csv(index=False).encode('utf-8')

st.download_button(
    label="📥 Download Report",
    data=csv,
    file_name='reconciliation_report.csv',
    mime='text/csv',
)