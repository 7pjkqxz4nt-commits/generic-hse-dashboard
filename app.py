import streamlit as st
import pandas as pd
import plotly.express as px
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from io import BytesIO

st.set_page_config(page_title="HSE Professional Dashboard", layout="wide")
st.title("🦺 HSE Professional Dashboard")

uploaded_file = st.file_uploader("Upload HSE File", type=["csv", "xlsx"])

if uploaded_file:

    # =========================
    # SAFE FILE READ
    # =========================
    try:
        if uploaded_file.name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
    except:
        st.error("❌ Error reading file. Check format.")
        st.stop()

    df.columns = df.columns.astype(str).str.strip()

    st.success("File uploaded successfully")

    # =========================
    # COLUMN MAPPING
    # =========================
    st.subheader("⚙️ Column Mapping")

    date_col = st.selectbox("Date Column", df.columns)
    type_col = st.selectbox("Incident Type", df.columns)
    severity_col = st.selectbox("Severity", df.columns)
    location_col = st.selectbox("Location", df.columns)
    root_col = st.selectbox("Root Cause", df.columns)

    # =========================
    # SAFE CLEANING
    # =========================
    df = df.copy()

    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')

    # Convert all selected columns safely
    for col in [severity_col, type_col, location_col, root_col]:
        df[col] = df[col].astype(str).str.upper().str.strip()

    # Remove invalid rows
    df = df[df[date_col].notna()]

    if df.empty:
        st.error("❌ No valid data after cleaning")
        st.stop()

    # =========================
    # FILTERS
    # =========================
    st.sidebar.header("Filters")

    locations = df[location_col].dropna().unique()
    location_filter = st.sidebar.multiselect("Location", locations, default=locations)

    df = df[df[location_col].isin(location_filter)]

    # =========================
    # KPI CALCULATIONS (SAFE)
    # =========================
    st.subheader("📊 HSE KPIs")

    manhours = st.number_input("Total Manhours", value=200000)

    total_incidents = len(df)

    lti = len(df[df[severity_col] == "LTI"])
    first_aid = len(df[df[severity_col].isin(["FIRST AID", "FAC"])])
    near_miss = len(df[df[severity_col] == "NEAR MISS"])

    recordable = df[df[severity_col].isin(["LTI", "MEDICAL", "RESTRICTED"])]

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
    # SAFE CHARTS
    # =========================
    st.subheader("📈 Analysis")

    try:
        col1, col2 = st.columns(2)

        with col1:
            st.plotly_chart(px.histogram(df, x=severity_col), use_container_width=True)

        with col2:
            st.plotly_chart(px.histogram(df, x=type_col), use_container_width=True)

    except:
        st.warning("⚠️ Could not generate some charts")

    # =========================
    # ROOT CAUSE
    # =========================
    st.subheader("🧠 Root Cause Analysis")

    try:
        st.plotly_chart(px.histogram(df, x=root_col), use_container_width=True)
    except:
        st.warning("⚠️ Root cause chart failed")

    # =========================
    # TREND
    # =========================
    try:
        df["Month"] = df[date_col].dt.to_period("M").astype(str)
        trend = df.groupby("Month").size().reset_index(name="Count")

        st.plotly_chart(px.line(trend, x="Month", y="Count"), use_container_width=True)
    except:
        st.warning("⚠️ Trend analysis failed")

    # =========================
    # INSIGHTS
    # =========================
    st.subheader("🤖 Insights")

    try:
        st.write(f"Top root cause: {df[root_col].value_counts().idxmax()}")
        st.write(f"Top location: {df[location_col].value_counts().idxmax()}")
        st.write(f"Top incident type: {df[type_col].value_counts().idxmax()}")
    except:
        st.warning("⚠️ Insights unavailable")

    # =========================
    # DOWNLOAD
    # =========================
    try:
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("Download Data", csv, "hse_data.csv")
    except:
        pass

    # =========================
    # SAFE PDF
    # =========================
    def create_pdf():
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer)
        styles = getSampleStyleSheet()

        content = []
        content.append(Paragraph("HSE Report", styles['Title']))
        content.append(Spacer(1, 10))

        content.append(Paragraph(f"Total Incidents: {total_incidents}", styles['Normal']))
        content.append(Paragraph(f"LTI: {lti}", styles['Normal']))
        content.append(Paragraph(f"TRIR: {round(TRIR,2)}", styles['Normal']))
        content.append(Paragraph(f"LTIFR: {round(LTIFR,2)}", styles['Normal']))

        doc.build(content)
        buffer.seek(0)
        return buffer

    if st.button("Generate PDF Report"):
        pdf = create_pdf()
        st.download_button("Download PDF", pdf, "HSE_Report.pdf")
