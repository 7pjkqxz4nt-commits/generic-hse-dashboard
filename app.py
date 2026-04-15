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
    # READ FILE
    # =========================
    if uploaded_file.name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)

    df.columns = df.columns.str.strip()
    df = df.fillna("Unknown")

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

    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')

    # =========================
    # STANDARDIZE SEVERITY (FIX)
    # =========================
    df[severity_col] = df[severity_col].str.upper().str.strip()

    # =========================
    # FILTERS
    # =========================
    st.sidebar.header("Filters")

    location_filter = st.sidebar.multiselect(
        "Location",
        df[location_col].unique(),
        default=df[location_col].unique()
    )

    df = df[df[location_col].isin(location_filter)]

    # =========================
    # KPI CALCULATIONS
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
    # CHARTS
    # =========================
    st.subheader("📈 Analysis")

    col1, col2 = st.columns(2)

    with col1:
        st.plotly_chart(px.histogram(df, x=severity_col, title="Severity Distribution"), use_container_width=True)

    with col2:
        st.plotly_chart(px.histogram(df, x=type_col, title="Incident Type"), use_container_width=True)

    # Root Cause
    st.subheader("🧠 Root Cause Analysis")
    st.plotly_chart(px.histogram(df, x=root_col, title="Root Causes"), use_container_width=True)

    # Trend
    df["Month"] = df[date_col].dt.to_period("M").astype(str)
    trend = df.groupby("Month").size().reset_index(name="Count")

    st.plotly_chart(px.line(trend, x="Month", y="Count", title="Incident Trend"), use_container_width=True)

    # =========================
    # ADVANCED INSIGHTS (NEW)
    # =========================
    st.subheader("🤖 Executive Insights")

    if not df.empty:
        top_root = df[root_col].value_counts().head(3)
        st.write("🔴 Top Root Causes:")
        st.write(top_root)

        trend_direction = "⬆️ Increasing" if trend["Count"].iloc[-1] > trend["Count"].iloc[0] else "⬇️ Decreasing"
        st.write(f"Trend Direction: {trend_direction}")

        st.write(f"Most incidents at: **{df[location_col].value_counts().idxmax()}**")

    # =========================
    # DOWNLOAD DATA
    # =========================
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("Download Data", csv, "hse_data.csv", "text/csv")

    # =========================
    # PDF GENERATION (FIXED)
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
