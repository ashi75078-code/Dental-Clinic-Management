from datetime import datetime
from pathlib import Path
import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection

# ==================== PAGE CONFIG ====================
st.set_page_config(
    page_title="SmileCare Dental Hospital",
    page_icon="🦷",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==================== LOAD EXTERNAL CSS ====================
def load_css(file_name: str):
    css_path = Path(__file__).parent / file_name
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
    else:
        st.error(f"CSS file not found: {css_path}")


load_css("style.css")

# ==================== GOOGLE SHEETS CONNECTION ====================
# Reads credentials automatically from .streamlit/secrets.toml (local)
# or App Settings -> Secrets (Streamlit Community Cloud)
conn = st.connection("gsheets", type=GSheetsConnection)

TABLE_COLUMNS = {
    "patients": ["id", "name", "age", "gender", "phone", "address", "medical_history"],
    "doctors": ["id", "name", "specialization", "phone", "fee"],
    "appointments": ["id", "patient_id", "doctor_id", "service", "date", "time", "status"],
    "bills": ["id", "patient_name", "service", "amount", "date", "status"],
}


def load_table(tab_name: str) -> pd.DataFrame:
    cols = TABLE_COLUMNS[tab_name]
    try:
        df = conn.read(worksheet=tab_name, ttl=0)
        if df is None or df.empty:
            return pd.DataFrame(columns=cols)
        df = df.dropna(how="all")
        for c in cols:
            if c not in df.columns:
                df[c] = ""
        df = df[cols]
        if not df.empty:
            df["id"] = pd.to_numeric(df["id"], errors="coerce").fillna(0).astype(int)
            df = df[df["id"] > 0]
        return df.reset_index(drop=True)
    except Exception:
        return pd.DataFrame(columns=cols)


def add_row(tab_name: str, new_row: dict):
    df = load_table(tab_name)
    next_id = int(df["id"].max()) + 1 if not df.empty else 1
    new_row["id"] = next_id
    updated_df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    conn.update(worksheet=tab_name, data=updated_df[TABLE_COLUMNS[tab_name]])
    st.cache_data.clear()


def update_row_field(tab_name: str, row_id: int, field: str, value):
    df = load_table(tab_name)
    if df.empty:
        return
    df.loc[df["id"] == int(row_id), field] = value
    conn.update(worksheet=tab_name, data=df[TABLE_COLUMNS[tab_name]])
    st.cache_data.clear()


def delete_row(tab_name: str, row_id: int):
    df = load_table(tab_name)
    if df.empty:
        return
    updated_df = df[df["id"] != int(row_id)]
    conn.update(worksheet=tab_name, data=updated_df[TABLE_COLUMNS[tab_name]])
    st.cache_data.clear()


# ==================== SIDEBAR NAVIGATION ====================
st.sidebar.markdown("""
    <div style="text-align:center; padding: 10px 0 6px 0;">
        <div style="font-size:2.6rem; animation: floatTooth 3.5s ease-in-out infinite; display:inline-block;">🦷</div>
        <h2 style="margin:6px 0 2px 0; font-weight:800; color:#5eead4 !important;">SmileCare</h2>
        <p style="font-size:0.8rem; opacity:0.8; margin:0;">Dental Hospital Portal</p>
    </div>
""", unsafe_allow_html=True)

st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    ["📊 Dashboard", "🧑‍🤝‍🧑 Patients", "👨‍⚕️ Doctors", "📅 Appointments", "💳 Billing & Receipts"],
)

st.sidebar.divider()
st.sidebar.caption("🟢 Connected to Google Sheets")


# ==================== 1. DASHBOARD ====================
if page == "📊 Dashboard":
    st.markdown("""
        <div class="dental-hero">
            <div class="hero-text">
                <div class="hero-badge">✨ Modern Dental Care & Management</div>
                <h1>SmileCare Dental Hospital</h1>
                <p>Manage patient records, specialist doctors, appointments, and billing invoices with permanent Google Sheets cloud storage.</p>
            </div>
            <div class="hero-tooth-box">🦷</div>
        </div>
    """, unsafe_allow_html=True)

    patients_df = load_table("patients")
    doctors_df = load_table("doctors")
    appts_df = load_table("appointments")
    bills_df = load_table("bills")

    paid_rev = 0.0
    if not bills_df.empty:
        bills_df["amount"] = pd.to_numeric(bills_df["amount"], errors="coerce").fillna(0.0)
        paid_rev = bills_df.loc[bills_df["status"] == "Paid", "amount"].sum()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("👥 Total Patients", len(patients_df))
    col2.metric("👨‍⚕️ Active Doctors", len(doctors_df))
    col3.metric("📅 Appointments", len(appts_df))
    col4.metric("💰 Paid Revenue", f"₹{paid_rev:,.0f}")

    st.markdown("### 🪥 Featured Dental Treatments")
    st.markdown("""
        <div class="service-grid">
            <div class="service-card">
                <div class="service-icon">✨</div>
                <div class="service-title">Teeth Whitening</div>
                <div class="service-desc">Safe laser brightening for a sparkling smile.</div>
                <div class="service-price">From ₹2,500</div>
            </div>
            <div class="service-card">
                <div class="service-icon">🩺</div>
                <div class="service-title">Root Canal</div>
                <div class="service-desc">Painless single-sitting endodontic therapy.</div>
                <div class="service-price">From ₹3,500</div>
            </div>
            <div class="service-card">
                <div class="service-icon">😁</div>
                <div class="service-title">Braces & Aligners</div>
                <div class="service-desc">Invisible aligners & orthodontic care.</div>
                <div class="service-price">From ₹15,000</div>
            </div>
            <div class="service-card">
                <div class="service-icon">🛡️</div>
                <div class="service-title">Dental Implants</div>
                <div class="service-desc">Permanent, natural-looking tooth replacement.</div>
                <div class="service-price">From ₹20,000</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("### 📋 Recent Appointments")
    if not appts_df.empty:
        p_map = dict(zip(patients_df["id"], patients_df["name"])) if not patients_df.empty else {}
        d_map = dict(zip(doctors_df["id"], doctors_df["name"])) if not doctors_df.empty else {}
        appts_df["patient_id"] = pd.to_numeric(appts_df["patient_id"], errors="coerce").fillna(0).astype(int)
        appts_df["doctor_id"] = pd.to_numeric(appts_df["doctor_id"], errors="coerce").fillna(0).astype(int)

        display_df = pd.DataFrame({
            "ID": appts_df["id"],
            "Patient": appts_df["patient_id"].map(p_map).fillna("Unknown"),
            "Doctor": appts_df["doctor_id"].map(d_map).fillna("Unknown"),
            "Treatment": appts_df["service"],
            "Date": appts_df["date"],
            "Time": appts_df["time"],
            "Status": appts_df["status"],
        }).sort_values(by="ID", ascending=False).head(15)

        st.dataframe(display_df, use_container_width=True, hide_index=True)
    else:
        st.info("No appointments booked yet. Register a patient and doctor, then book an appointment!")


# ==================== 2. PATIENTS ====================
elif page == "🧑‍🤝‍🧑 Patients":
    st.title("🧑‍🤝‍🧑 Patient Records")
    col_form, col_list = st.columns([1, 2], gap="large")

    with col_form:
        st.subheader("Register Patient")
        with st.form("add_patient_form", clear_on_submit=True):
            name = st.text_input("Full Name *")
            age = st.number_input("Age", min_value=0, max_value=120, value=25)
            gender = st.selectbox("Gender", ["Male", "Female", "Other"])
            phone = st.text_input("Phone Number *")
            address = st.text_input("Address")
            history = st.text_area("Medical / Dental History")
            submitted = st.form_submit_button("Add Patient", type="primary", use_container_width=True)

            if submitted:
                if not name.strip() or not phone.strip():
                    st.warning("Patient Name and Phone Number are required.")
                else:
                    add_row("patients", {
                        "name": name.strip(),
                        "age": int(age),
                        "gender": gender,
                        "phone": phone.strip(),
                        "address": address.strip(),
                        "medical_history": history.strip(),
                    })
                    st.success(f"Patient '{name}' saved to Google Sheets!")
                    st.balloons()
                    st.rerun()

    with col_list:
        st.subheader("All Patients")
        df = load_table("patients")
        search = st.text_input("Search by name or phone", placeholder="Type to filter...")

        if not df.empty and search.strip():
            kw = search.strip().lower()
            df = df[
                df["name"].astype(str).str.lower().str.contains(kw, na=False)
                | df["phone"].astype(str).str.lower().str.contains(kw, na=False)
            ]

        if not df.empty:
            st.dataframe(df.sort_values(by="id", ascending=False), use_container_width=True, hide_index=True)
            del_id = st.selectbox("Delete Patient by ID", df["id"].tolist())
            if st.button("Delete Selected Patient"):
                delete_row("patients", del_id)
                st.success("Patient deleted.")
                st.rerun()
        else:
            st.info("No patient records found.")


# ==================== 3. DOCTORS ====================
elif page == "👨‍⚕️ Doctors":
    st.title("👨‍⚕️ Doctors & Specialists")
    col_form, col_list = st.columns([1, 2], gap="large")

    with col_form:
        st.subheader("Add Doctor")
        with st.form("add_doctor_form", clear_on_submit=True):
            d_name = st.text_input("Doctor Name *", placeholder="Dr. Full Name")
            d_spec = st.text_input("Specialization *", placeholder="e.g. Endodontist")
            d_phone = st.text_input("Phone Number *")
            d_fee = st.number_input("Consultation Fee (₹)", min_value=0.0, value=500.0, step=50.0)
            submitted = st.form_submit_button("Add Doctor", type="primary", use_container_width=True)

            if submitted:
                if not d_name.strip() or not d_spec.strip() or not d_phone.strip():
                    st.warning("Name, Specialization, and Phone are required.")
                else:
                    add_row("doctors", {
                        "name": d_name.strip(),
                        "specialization": d_spec.strip(),
                        "phone": d_phone.strip(),
                        "fee": float(d_fee),
                    })
                    st.success(f"Doctor '{d_name}' saved to Google Sheets!")
                    st.rerun()

    with col_list:
        st.subheader("Active Doctors")
        df = load_table("doctors")
        if not df.empty:
            st.dataframe(df.sort_values(by="id", ascending=False), use_container_width=True, hide_index=True)
            del_id = st.selectbox("Delete Doctor by ID", df["id"].tolist())
            if st.button("Delete Selected Doctor"):
                delete_row("doctors", del_id)
                st.success("Doctor deleted.")
                st.rerun()
        else:
            st.info("No doctors found. Add your first doctor on the left.")


# ==================== 4. APPOINTMENTS ====================
elif page == "📅 Appointments":
    st.title("📅 Appointments")
    col_form, col_list = st.columns([1, 2], gap="large")

    patients_df = load_table("patients")
    doctors_df = load_table("doctors")

    with col_form:
        st.subheader("Book Appointment")
        if patients_df.empty or doctors_df.empty:
            st.warning("Please register at least one Patient and one Doctor first.")
        else:
            patient_map = {f"{int(r['id'])} - {r['name']}": int(r["id"]) for _, r in patients_df.iterrows()}
            doctor_map = {f"{int(r['id'])} - {r['name']}": int(r["id"]) for _, r in doctors_df.iterrows()}

            with st.form("book_appt_form"):
                p_sel = st.selectbox("Patient *", list(patient_map.keys()))
                d_sel = st.selectbox("Doctor *", list(doctor_map.keys()))
                service = st.selectbox(
                    "Treatment",
                    ["General Checkup", "Root Canal", "Teeth Whitening", "Scaling & Cleaning", "Braces", "Tooth Extraction", "Dental Implant"],
                )
                a_date = st.date_input("Date", value=datetime.now())
                a_time = st.text_input("Time", value="10:30 AM")
                submitted = st.form_submit_button("Confirm Booking", type="primary", use_container_width=True)

                if submitted:
                    add_row("appointments", {
                        "patient_id": patient_map[p_sel],
                        "doctor_id": doctor_map[d_sel],
                        "service": service,
                        "date": str(a_date),
                        "time": a_time.strip(),
                        "status": "Confirmed",
                    })
                    st.success("Appointment confirmed and saved!")
                    st.rerun()

    with col_list:
        st.subheader("Scheduled Appointments")
        appts_df = load_table("appointments")
        if not appts_df.empty:
            p_map = dict(zip(patients_df["id"], patients_df["name"])) if not patients_df.empty else {}
            d_map = dict(zip(doctors_df["id"], doctors_df["name"])) if not doctors_df.empty else {}
            appts_df["patient_id"] = pd.to_numeric(appts_df["patient_id"], errors="coerce").fillna(0).astype(int)
            appts_df["doctor_id"] = pd.to_numeric(appts_df["doctor_id"], errors="coerce").fillna(0).astype(int)

            display_df = pd.DataFrame({
                "ID": appts_df["id"],
                "Patient": appts_df["patient_id"].map(p_map).fillna("Unknown"),
                "Doctor": appts_df["doctor_id"].map(d_map).fillna("Unknown"),
                "Treatment": appts_df["service"],
                "Date": appts_df["date"],
                "Time": appts_df["time"],
                "Status": appts_df["status"],
            }).sort_values(by="ID", ascending=False)

            st.dataframe(display_df, use_container_width=True, hide_index=True)

            st.divider()
            c1, c2, c3, c4 = st.columns([1.2, 1, 1, 1])
            sel_id = c1.selectbox("Select Appointment ID", display_df["ID"].tolist())
            if c2.button("Mark Completed"):
                update_row_field("appointments", sel_id, "status", "Completed")
                st.rerun()
            if c3.button("Mark Cancelled"):
                update_row_field("appointments", sel_id, "status", "Cancelled")
                st.rerun()
            if c4.button("Delete"):
                delete_row("appointments", sel_id)
                st.rerun()
        else:
            st.info("No appointments scheduled yet.")


# ==================== 5. BILLING & RECEIPTS ====================
elif page == "💳 Billing & Receipts":
    st.title("💳 Billing & Receipts")
    col_form, col_list = st.columns([1, 2], gap="large")

    patients_df = load_table("patients")
    default_patient = patients_df["name"].iloc[0] if not patients_df.empty else ""

    with col_form:
        st.subheader("Create Invoice")
        with st.form("add_bill_form", clear_on_submit=True):
            b_patient = st.text_input("Patient Name *", value=default_patient)
            b_service = st.text_input("Treatment *", placeholder="e.g. Root Canal")
            b_amount = st.number_input("Amount (₹) *", min_value=0.0, value=500.0, step=100.0)
            b_status = st.selectbox("Payment Status", ["Paid", "Pending"])
            submitted = st.form_submit_button("Generate Bill", type="primary", use_container_width=True)

            if submitted:
                if not b_patient.strip() or not b_service.strip():
                    st.warning("Patient Name and Treatment are required.")
                else:
                    add_row("bills", {
                        "patient_name": b_patient.strip(),
                        "service": b_service.strip(),
                        "amount": float(b_amount),
                        "date": datetime.now().strftime("%Y-%m-%d"),
                        "status": b_status,
                    })
                    st.success("Invoice saved to Google Sheets!")
                    st.rerun()

    with col_list:
        st.subheader("Invoices")
        bills_df = load_table("bills")
        if not bills_df.empty:
            st.dataframe(bills_df.sort_values(by="id", ascending=False), use_container_width=True, hide_index=True)

            st.divider()
            sel_id = st.selectbox("Select Bill ID", bills_df["id"].tolist())
            selected = bills_df[bills_df["id"] == sel_id].iloc[0]
            bid = int(selected["id"])
            patient = selected["patient_name"]
            service = selected["service"]
            amount = float(pd.to_numeric(selected["amount"], errors="coerce") or 0.0)
            date = selected["date"]
            status = selected["status"]

            receipt = (
                "====================================\n"
                "     SMILECARE DENTAL HOSPITAL      \n"
                "====================================\n"
                f"Invoice ID : #{bid}\n"
                f"Date       : {date}\n"
                f"Patient    : {patient}\n"
                f"Treatment  : {service}\n"
                f"Amount     : Rs. {amount:,.2f}\n"
                f"Status     : {status}\n"
                "====================================\n"
                "       Thank you for visiting!      \n"
            )

            c1, c2, c3 = st.columns(3)
            if c1.button("Mark as Paid"):
                update_row_field("bills", sel_id, "status", "Paid")
                st.rerun()
            c2.download_button(
                label="Download Receipt (.txt)",
                data=receipt,
                file_name=f"invoice_{bid}.txt",
                mime="text/plain",
            )
            if c3.button("Delete Bill"):
                delete_row("bills", sel_id)
                st.rerun()
        else:
            st.info("No bills generated yet.")