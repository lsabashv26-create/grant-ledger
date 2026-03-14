import streamlit as st
import pandas as pd
import plotly.express as px
import time

# 1. System Configuration
st.set_page_config(page_title="Grant Ledger", layout="wide")
st.title("Grant Ledger")
st.markdown("### Departmental Spending & AI Fiscal Oversight (Y-T-D)")

# 2. Database Initialization
if 'budgets' not in st.session_state:
    st.session_state.budgets = pd.DataFrame([
        {"Department": "Main", "Cost Center": "1", "Project ID": "1001", "Category": "Personnel Services",
         "Budgeted": 250000},
        {"Department": "Main", "Cost Center": "1", "Project ID": "1001", "Category": "Fringe", "Budgeted": 75000},
        {"Department": "Main", "Cost Center": "2", "Project ID": "1003", "Category": "OTPS", "Budgeted": 100000},
        {"Department": "Main", "Cost Center": "3", "Project ID": "1004", "Category": "Indirect Cost", "Budgeted": 50000}
    ])

if 'ledger' not in st.session_state:
    st.session_state.ledger = pd.DataFrame([
        {"Invoice ID": "INV-001", "Project ID": "1001", "Category": "Personnel Services", "Vendor": "Apex",
         "Invoiced": 50000, "Paid": 50000},
        {"Invoice ID": "INV-002", "Project ID": "1003", "Category": "OTPS", "Vendor": "BioRad", "Invoiced": 45000,
         "Paid": 0}
    ])

# 3. Sidebar: AI PDF Ingestion Simulation
st.sidebar.header("Agentic Workflow: Invoice Ingestion")
uploaded_file = st.sidebar.file_uploader("Upload PDF Invoice", type=["pdf"])

if uploaded_file is not None:
    with st.sidebar.status("Processing PDF via LLM OCR..."):
        time.sleep(1.5)
        st.write("Extracting Vendor Data...")
        time.sleep(1)
        st.write("Mapping to Cost Center...")
        time.sleep(1)

    new_invoice = {
        "Invoice ID": f"INV-00{len(st.session_state.ledger) + 1}",
        "Project ID": "1003",
        "Category": "OTPS",
        "Vendor": "Auto-Extracted Vendor",
        "Invoiced": 15000,
        "Paid": 0
    }
    st.session_state.ledger = pd.concat([st.session_state.ledger, pd.DataFrame([new_invoice])], ignore_index=True)
    st.sidebar.success(f"Successfully logged {new_invoice['Invoice ID']}")

# 4. Core Logic & Math Calculations
df_budgets = st.session_state.budgets
df_ledger = st.session_state.ledger

total_budgeted = df_budgets['Budgeted'].sum()
total_invoiced = df_ledger['Invoiced'].sum()
total_paid = df_ledger['Paid'].sum()
total_unpaid = total_invoiced - total_paid
available_balance = total_budgeted - total_invoiced

# Calculate Total Unique Projects
total_projects = df_budgets['Project ID'].nunique()

# 5. Dashboard Output Level 1: Executive Metrics
st.subheader("Departmental Spending (Level 1)")
col1, col2, col3, col4, col5, col6 = st.columns(6)
col1.metric("Total Projects", total_projects)
col2.metric("Total Budgeted", f"${total_budgeted:,.0f}")
col3.metric("Total Invoiced", f"${total_invoiced:,.0f}")
col4.metric("Total Paid", f"${total_paid:,.0f}")
col5.metric("Unpaid (Liability)", f"${total_unpaid:,.0f}")
col6.metric("Available Balance", f"${available_balance:,.0f}")

st.divider()

# 6. Data Merging for Granular Views & Visuals
ledger_grouped = df_ledger.groupby(['Project ID', 'Category']).agg({'Invoiced': 'sum', 'Paid': 'sum'}).reset_index()
merged_df = pd.merge(df_budgets, ledger_grouped, on=['Project ID', 'Category'], how='left').fillna(0)
merged_df['Unpaid'] = merged_df['Invoiced'] - merged_df['Paid']
merged_df['Available'] = merged_df['Budgeted'] - merged_df['Invoiced']

# 7. Visual Analytics (Plotly)
st.subheader("Financial Visualizations")
v_col1, v_col2 = st.columns(2)

with v_col1:
    # Stacked Bar Chart for Burn Rate
    # Reshape data to stack Paid, Unpaid, and Available parts of the budget
    burn_df = merged_df.melt(id_vars='Project ID', value_vars=['Paid', 'Unpaid', 'Available'], var_name='Fund Status',
                             value_name='Amount')
    fig_burn = px.bar(burn_df, x='Project ID', y='Amount', color='Fund Status',
                      title="Project Burn Rate & Liability Tracker",
                      color_discrete_map={'Paid': '#2ca02c', 'Unpaid': '#d62728', 'Available': '#1f77b4'})
    st.plotly_chart(fig_burn, use_container_width=True)

with v_col2:
    # Treemap for Portfolio Distribution
    fig_tree = px.treemap(df_budgets, path=['Department', 'Cost Center', 'Project ID', 'Category'], values='Budgeted',
                          title="Departmental Portfolio Allocation")
    st.plotly_chart(fig_tree, use_container_width=True)

st.divider()

# 8. Granular Tables
col_proj, col_cat = st.columns(2)
with col_proj:
    st.subheader("Totals per Project ID")
    project_summary = merged_df.groupby('Project ID')[
        ['Budgeted', 'Invoiced', 'Paid', 'Unpaid', 'Available']].sum().reset_index()
    st.dataframe(project_summary.style.format(
        formatter={c: "${:,.0f}" for c in ['Budgeted', 'Invoiced', 'Paid', 'Unpaid', 'Available']}),
                 use_container_width=True)

with col_cat:
    st.subheader("Totals per Budget Category")
    category_summary = merged_df.groupby('Category')[
        ['Budgeted', 'Invoiced', 'Paid', 'Unpaid', 'Available']].sum().reset_index()
    st.dataframe(category_summary.style.format(
        formatter={c: "${:,.0f}" for c in ['Budgeted', 'Invoiced', 'Paid', 'Unpaid', 'Available']}),
                 use_container_width=True)

st.divider()

# 9. Raw Transaction Ledger & Payment Action
c1, c2 = st.columns([2, 1])
with c1:
    st.subheader("Raw Transaction Ledger")
    st.dataframe(df_ledger, use_container_width=True)

with c2:
    st.subheader("Pay Outstanding Invoices")
    unpaid_invoices = df_ledger[df_ledger['Invoiced'] > df_ledger['Paid']]
    if not unpaid_invoices.empty:
        invoice_to_pay = st.selectbox("Select Invoice to Mark as Paid", unpaid_invoices['Invoice ID'])
        if st.button("Process Payment"):
            st.session_state.ledger.loc[st.session_state.ledger['Invoice ID'] == invoice_to_pay, 'Paid'] = \
            st.session_state.ledger.loc[st.session_state.ledger['Invoice ID'] == invoice_to_pay, 'Invoiced']
            st.rerun()
    else:
        st.success("All invoices are currently paid.")