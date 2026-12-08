# 🔹 IMPORTS
import streamlit as st
import pandas as pd
from datetime import datetime
import gspread
from google.oauth2 import service_account
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from streamlit_calendar import calendar

if "submission_success" not in st.session_state:
    st.session_state.submission_success = False

# 🔹 GOOGLE SHEETS
def save_to_google_sheet(data):
    SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

    creds = service_account.Credentials.from_service_account_info(
        st.secrets["gcp_service_account"], scopes=SCOPES
    )

    client = gspread.authorize(creds)
    sheet = client.open_by_key("1EZGjn7SX1MhFls_RV4LRt0lhHa1tvOdvK7w2LqUUVLE").sheet1
    sheet.append_row(data)

def load_sheet_data():
    SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

    creds = service_account.Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=SCOPES
    )

    client = gspread.authorize(creds)

    sheet = client.open_by_key(
        "1EZGjn7SX1MhFls_RV4LRt0lhHa1tvOdvK7w2LqUUVLE"
    ).sheet1

    data = sheet.get_all_records()

    return pd.DataFrame(data)

# 🔹 EMAIL FUNCTION (WITH ATTACHMENTS ✅)
def send_email_notification(data, memo_file=None, matrix_file=None):
    sender = st.secrets["EMAIL_USER"]
    password = st.secrets["EMAIL_PASS"]
    recipients = st.secrets["EMAIL_TO"].split(",")

    msg = MIMEMultipart()
    msg['Subject'] = "MERF Submission"
    msg['From'] = sender
    msg['To'] = ", ".join(recipients)

    body = f"""
New MERF Submission:

Program Owner: {data['Program Owner']}
Training Title: {data['Training Title']}
Venue: {data['Venue']}
Dates: {data['Dates']}
QAME: {data['QAME']}

Participants:
Teaching: {data['Teaching']}
Non-Teaching: {data['Non-Teaching']}
Teaching Related: {data['Teaching Related']}
"""
    msg.attach(MIMEText(body, "plain"))

    # ✅ Attach Memo File
    if memo_file:
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(memo_file.getvalue())
        encoders.encode_base64(part)
        part.add_header(
            'Content-Disposition',
            f'attachment; filename="{memo_file.name}"'
        )
        msg.attach(part)

    # ✅ Attach Matrix File
    if matrix_file:
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(matrix_file.getvalue())
        encoders.encode_base64(part)
        part.add_header(
            'Content-Disposition',
            f'attachment; filename="{matrix_file.name}"'
        )
        msg.attach(part)

    # ✅ Send Email
    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
        server.login(sender, password)
        server.send_message(msg)

# 🔹 UI FORM
st.image("logo.gif", width=1400)
st.markdown("""
<h1 style="
    text-align: center;
    font-size: clamp(1.5rem, 4vw, 3rem);
    margin-bottom: 0.5rem;
">
    Monitoring and Evaluation Request Form (MERF)
</h1>
""", unsafe_allow_html=True)

program_owner = st.text_input("Program Owner")
training_title = st.text_input("Training Title")
venue = st.text_input("Venue")
dates = st.date_input("Inclusive Dates", [])

qame_list = [
    "Maam Rose Ann",
    "Sir John Vergel",
    "Maam Amrone Abegaile Mae",
    "Maam Zaida",
    "Maam Glady Judd",
    "Maam Genelyn",
    "Sir John Berben",
    "Maam Mary Ann",
    "Sir Arjie",
    "Sir Vergil Angelo",
    "Others"
]

qame_selected = st.selectbox("Internal QAME Associate Assigned", qame_list)

if qame_selected == "Others":
    qame_other = st.text_input("Specify Name")
else:
    qame_other = qame_selected

memo_file = st.file_uploader("Upload Signed Memorandum", type=["pdf", "docx"])
matrix_file = st.file_uploader("Upload Activity Matrix", type=["pdf", "docx", "xlsx"])

st.subheader("Number of Participants")
teaching = st.number_input("Teaching", min_value=0)
non_teaching = st.number_input("Non-Teaching", min_value=0)
teaching_related = st.number_input("Teaching Related", min_value=0)


# 🔹 SUBMIT
if st.button("Submit MERF"):

    if not program_owner or not training_title:
        st.error("❌ Please fill required fields")
        st.stop()

    # ✅ Just store file names (no upload anymore)
    memo_name = memo_file.name if memo_file else "No file"
    matrix_name = matrix_file.name if matrix_file else "No file"

    if isinstance(dates, (list, tuple)) and len(dates) == 2:
        formatted_dates = f"{dates[0].strftime('%B %d, %Y')} to {dates[1].strftime('%B %d, %Y')}"
    else:
        formatted_dates = str(dates)

    data_dict = {
        "Program Owner": program_owner,
        "Training Title": training_title,
        "Venue": venue,
        "Dates": formatted_dates,
        "QAME": qame_other,
        "Teaching": teaching,
        "Non-Teaching": non_teaching,
        "Teaching Related": teaching_related,
        "Memo File": memo_name,
        "Matrix File": matrix_name
    }

    # ✅ Save to sheet
    save_to_google_sheet([
        str(datetime.now()),
        program_owner,
        training_title,
        venue,
        formatted_dates,
        qame_other,
        teaching,
        non_teaching,
        teaching_related,
        memo_name,
        matrix_name
    ])

    # ✅ Send email WITH attachments
    send_email_notification(data_dict, memo_file, matrix_file)

    # ✅ Show persistent notification
    st.session_state.submission_success = True

    # ✅ Persistent Success Message
    if st.session_state.submission_success:

        st.success("""
    📅 Monitoring Schedule Confirmation

    ✅ Your activity is scheduled for monitoring.

    Thank you for your submission!
    """)


# =========================
# CALENDAR DASHBOARD
# =========================

st.divider()
st.header("📅 Calendar Dashboard")

# Mobile/Desktop Responsive Calendar CSS
st.markdown("""
<style>
.fc {
    font-size: 0.9rem;
}

@media (max-width: 768px) {
    .fc-toolbar {
        flex-direction: column !important;
        gap: 8px;
    }

    .fc-toolbar-chunk {
        display: flex;
        justify-content: center;
        flex-wrap: wrap;
    }

    .fc {
        font-size: 0.75rem;
    }

    .fc .fc-toolbar-title {
        font-size: 1rem !important;
        text-align: center;
    }

    .fc-button {
        padding: 0.2rem 0.4rem !important;
        font-size: 0.75rem !important;
    }
}
</style>
""", unsafe_allow_html=True)

try:
    df = load_sheet_data()

    events = []

    for _, row in df.iterrows():

        try:
            date_text = str(row["Dates"]).strip()

            # Handle date ranges
            if "to" in date_text:
                start_str, end_str = date_text.split("to")

                start_date = datetime.strptime(
                    start_str.strip(),
                    "%B %d, %Y"
                )

                end_date = datetime.strptime(
                    end_str.strip(),
                    "%B %d, %Y"
                )

            else:
                start_date = datetime.strptime(
                    date_text,
                    "%B %d, %Y"
                )

                end_date = start_date

            events.append({
                "title": row["Training Title"],
                "start": start_date.strftime("%Y-%m-%d"),
                "end": (end_date + timedelta(days=1)).strftime("%Y-%m-%d"),
                "allDay": True
            })

        except Exception:
            pass

    # Responsive Calendar Settings
    calendar_options = {
        "initialView": "dayGridMonth",
        "height": "auto",
        "contentHeight": "auto",
        "aspectRatio": 1.3,
        "expandRows": True,
        "stickyHeaderDates": True,
        "windowResize": True,
        "dayMaxEvents": True,
        "navLinks": True,
        "nowIndicator": True,
        "headerToolbar": {
            "left": "prev,next today",
            "center": "title",
            "right": "dayGridMonth,timeGridWeek,listWeek"
        }
    }

    with st.container():
        calendar(
            events=events,
            options=calendar_options,
            key="merf_calendar"
        )

except Exception as e:
    st.error(f"Calendar Error: {e}")

# =============================
# FOOTER
# =============================

from datetime import datetime

st.divider()

col_pic, col_text = st.columns([1, 6])

with col_pic:
    st.image("samson.jpg", width=80)

with col_text:
    st.markdown(
        f"""
        **Developed by Sir Sam**   
        Project MERF • SDO Masbate City  
        © {datetime.now().year} . All rights reserved.
        """
    )
