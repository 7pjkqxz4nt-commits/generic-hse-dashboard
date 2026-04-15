import streamlit as st
import pandas as pd
import plotly.express as px
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

st.set_page_config(page_title="HSE Professional Dashboard", layout="wide")

st.title("🦺 HSE Professional Dashboard")

# =========================
# Upload File
# =========================
uploaded_file = st.file_uploader("Upload HSE File", type=["csv", "xlsx"])

if uploaded_file:

    if uploaded_file.name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)

    st.success("File uploaded successfully")

    # =========================
    # Column Mapping
    # =========================
    st.subheader("Column Mapping")

    date_col = st.selectbox("Date Column", df.columns)
    type_col = st.selectbox("Incident Type", df.columns)
    severity_col = st.selectbox("Severity", df.columns)
    location_col = st.selectbox("Location", df.columns)
    root_col = st.selectbox("Root Cause", df.columns)

    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')

    # =========================
    # Sidebar Filters
    # =========================
    st.sidebar.header("Filters")

    location_filter = st.sidebar.multiselect(
        "Location",
        df[location_col].dropna().unique(),
        default=df[location_col].dropna().unique()
    )

    df = df[df[location_col].isin(location_filter)]

    # =========================
    # KPI Calculations
    # =========================
    st.subheader("📊 HSE KPIs")

    manhours = st.number_input("Total Manhours", value=200000)

    total_incidents = len(df)
    lti = len(df[df[severity_col] == "LTI"])
    first_aid = len(df[df[severity_col] == "First Aid"])
    near_miss = len(df[df[severity_col] == "Near Miss"])

    recordable = df[df[severity_col].isin(["LTI", "Medical", "Restricted"])]

    TRIR = (len(recordable) * 200000) / manhours if manhours else 0
    LTIFR = (lti * 1000000) / manhours if manhours else 0

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric("Total Incidents", total_incidents)
    col2.metric("LTI", lti)
    col3.metric("First Aid", first_aid)
    col4.metric("Near Miss", near_miss)
    col5.metric("TRIR", round(TRIR, 2))

    st.metric("LTIFR", round(LTIFR, 2))

    # =========================
    # Charts
    # =========================
    st.subheader("📈 Analysis")

    col1, col2 = st.columns(2)

    with col1:
        fig1 = px.histogram(df, x=severity_col, title="Severity Distribution")
        st.plotly_chart(fig1, use_container_width=True)

    with col2:
        fig2 = px.histogram(df, x=type_col, title="Incident Type")
        st.plotly_chart(fig2, use_container_width=True)

    # Root Cause Analysis
    st.subheader("🧠 Root Cause Analysis")

    fig_root = px.histogram(df, x=root_col, title="Root Causes")
    st.plotly_chart(fig_root, use_container_width=True)

    # Trend
    df["Month"] = df[date_col].dt.to_period("M").astype(str)

    trend = df.groupby("Month").size().reset_index(name="Count")

    fig_trend = px.line(trend, x="Month", y="Count", title="Incident Trend")
    st.plotly_chart(fig_trend, use_container_width=True)

    # =========================
    # AI Insights
    # =========================
    st.subheader("🤖 Insights")

    if not df.empty:
        st.write(f"Most common root cause: {df[root_col].value_counts().idxmax()}")
        st.write(f"Most incidents at location: {df[location_col].value_counts().idxmax()}")
        st.write(f"Most incident type: {df[type_col].value_counts().idxmax()}")

    # =========================
    # Download Data
    # =========================
    csv = df.to_csv(index=False).encode("utf-8")

    st.download_button("Download Data", csv, "hse_data.csv", "text/csv")

    # =========================
    # PDF Report
    # =========================
    def create_pdf():
        doc = SimpleDocTemplate("HSE_Report.pdf")
        styles = getSampleStyleSheet()
        content = []

        content.append(Paragraph("HSE Report", styles['Title']))
        content.append(Spacer(1, 10))

        content.append(Paragraph(f"Total Incidents: {total_incidents}", styles['Normal']))
        content.append(Paragraph(f"LTI: {lti}", styles['Normal']))
        content.append(Paragraph(f"TRIR: {round(TRIR,2)}", styles['Normal']))
        content.append(Paragraph(f"LTIFR: {round(LTIFR,2)}", styles['Normal']))

        doc.build(content)

    if st.button("Generate PDF Report"):
        create_pdf()
        with open("HSE_Report.pdf", "rb") as f:
            st.download_button("Download PDF", f, "HSE_Report.pdf")
