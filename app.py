import streamlit as st
import pandas as pd
import gspread
import smtplib

from datetime import datetime

from google.oauth2 import service_account

from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

from streamlit_calendar import calendar


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Project MERF",
    page_icon="📋",
    layout="wide"
)

# =====================================================
# GOOGLE SHEETS FUNCTIONS
# =====================================================

def get_sheet():

    SCOPES = [
        "https://www.googleapis.com/auth/spreadsheets"
    ]

    creds = service_account.Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=SCOPES
    )

    client = gspread.authorize(creds)

    sheet = client.open_by_key(
        "1EZGjn7SX1MhFls_RV4LRt0lhHa1tvOdvK7w2LqUUVLE"
    ).sheet1

    return sheet


def save_to_google_sheet(data):

    sheet = get_sheet()

    sheet.append_row(data)


def get_activities():

    try:

        sheet = get_sheet()

        records = sheet.get_all_records()

        return records

    except Exception as e:

        st.error(f"Google Sheet Error: {e}")

        return []


# =====================================================
# EMAIL FUNCTION
# =====================================================

def send_email_notification(
    data,
    memo_file=None,
    matrix_file=None
):

    try:

        sender = st.secrets["EMAIL_USER"]
        password = st.secrets["EMAIL_PASS"]

        recipients = (
            st.secrets["EMAIL_TO"]
            .split(",")
        )

        msg = MIMEMultipart()

        msg["Subject"] = "MERF Submission"

        msg["From"] = sender

        msg["To"] = ", ".join(recipients)

        body = f"""
New MERF Submission

Program Owner: {data["Program Owner"]}
Training Title: {data["Training Title"]}
Venue: {data["Venue"]}
Start Date: {data["Start Date"]}
End Date: {data["End Date"]}
QAME: {data["QAME"]}

Participants

Teaching: {data["Teaching"]}
Non-Teaching: {data["Non-Teaching"]}
Teaching Related: {data["Teaching Related"]}
"""

        msg.attach(
            MIMEText(body, "plain")
        )

        if memo_file:

            part = MIMEBase(
                "application",
                "octet-stream"
            )

            part.set_payload(
                memo_file.getvalue()
            )

            encoders.encode_base64(part)

            part.add_header(
                "Content-Disposition",
                f'attachment; filename="{memo_file.name}"'
            )

            msg.attach(part)

        if matrix_file:

            part = MIMEBase(
                "application",
                "octet-stream"
            )

            part.set_payload(
                matrix_file.getvalue()
            )

            encoders.encode_base64(part)

            part.add_header(
                "Content-Disposition",
                f'attachment; filename="{matrix_file.name}"'
            )

            msg.attach(part)

        with smtplib.SMTP_SSL(
            "smtp.gmail.com",
            465
        ) as server:

            server.login(
                sender,
                password
            )

            server.send_message(msg)

    except Exception as e:

        st.warning(
            f"Email Error: {e}"
        )


# =====================================================
# LOAD DATA
# =====================================================

records = get_activities()

df = pd.DataFrame(records)

# =====================================================
# HEADER
# =====================================================

st.image(
    "logo.gif",
    width=1400
)

left_col, right_col = st.columns(
    [2, 1]
)

# =====================================================
# LEFT COLUMN
# =====================================================

with left_col:

    st.title(
        "MERF - Monitoring and Evaluation Request Form"
    )

    program_owner = st.text_input(
        "Program Owner"
    )

    training_title = st.text_input(
        "Training Title"
    )

    venue = st.text_input(
        "Venue"
    )

    dates = st.date_input(
        "Inclusive Dates",
        []
    )

    qame_list = [
        "Rose Ann B. Oliva",
        "John Vergel B. Catalina",
        "Amrone Abegaile Mae B. Borromeo",
        "Zaida C. Mendoza",
        "Glady Judd D. Perez",
        "Genelyn Cristobal",
        "John Berben A. Alcala",
        "Mary Ann C. Andales",
        "Arjie A. Señano",
        "Vergil Angelo B. Catalina",
        "Others"
    ]

    qame_selected = st.selectbox(
        "Internal QAME Associate Assigned",
        qame_list
    )

    if qame_selected == "Others":

        qame_other = st.text_input(
            "Specify Name"
        )

    else:

        qame_other = qame_selected

    memo_file = st.file_uploader(
        "Upload Signed Memorandum",
        type=["pdf", "docx"]
    )

    matrix_file = st.file_uploader(
        "Upload Activity Matrix",
        type=["pdf", "docx", "xlsx"]
    )

    st.subheader(
        "Number of Participants"
    )

    teaching = st.number_input(
        "Teaching",
        min_value=0
    )

    non_teaching = st.number_input(
        "Non-Teaching",
        min_value=0
    )

    teaching_related = st.number_input(
        "Teaching Related",
        min_value=0
    )

    if st.button("Submit MERF"):

        if not program_owner:

            st.error(
                "Program Owner is required."
            )

            st.stop()

        if not training_title:

            st.error(
                "Training Title is required."
            )

            st.stop()

        if len(dates) != 2:

            st.error(
                "Select Start and End Date."
            )

            st.stop()

        start_date = dates[0]

        end_date = dates[1]

        memo_name = (
            memo_file.name
            if memo_file
            else "No File"
        )

        matrix_name = (
            matrix_file.name
            if matrix_file
            else "No File"
        )

        save_to_google_sheet([
            str(datetime.now()),
            program_owner,
            training_title,
            venue,
            str(start_date),
            str(end_date),
            qame_other,
            teaching,
            non_teaching,
            teaching_related,
            memo_name,
            matrix_name
        ])

        data_dict = {
            "Program Owner": program_owner,
            "Training Title": training_title,
            "Venue": venue,
            "Start Date": start_date,
            "End Date": end_date,
            "QAME": qame_other,
            "Teaching": teaching,
            "Non-Teaching": non_teaching,
            "Teaching Related": teaching_related
        }

        send_email_notification(
            data_dict,
            memo_file,
            matrix_file
        )

        st.success(
            "✅ MERF submitted successfully!"
        )

# =====================================================
# RIGHT COLUMN CALENDAR
# =====================================================

with right_col:

    st.subheader(
        "Activity Calendar"
    )

    events = []

    if not df.empty:

        if (
            "Training Title" in df.columns
            and "Start Date" in df.columns
        ):

            for _, row in df.iterrows():

                try:

                    events.append({

                        "title":
                            str(
                                row["Training Title"]
                            ),

                        "start":
                            str(
                                row["Start Date"]
                            ),

                        "end":
                            str(
                                row["End Date"]
                            )
                    })

                except:
                    pass

    calendar(
        events=events,
        options={
            "initialView":
                "dayGridMonth",
            "height":
                600
        }
    )

# =====================================================
# ANALYTICS
# =====================================================

st.divider()

st.subheader(
    "📊 Analytics Dashboard"
)

if not df.empty:

    try:

        df["Start Date"] = pd.to_datetime(
            df["Start Date"]
        )

        today = pd.Timestamp.today()

        week_count = len(
            df[
                df["Start Date"]
                .dt.isocalendar()
                .week
                ==
                today.isocalendar().week
            ]
        )

        month_count = len(
            df[
                df["Start Date"]
                .dt.month
                ==
                today.month
            ]
        )

        quarter_count = len(
            df[
                df["Start Date"]
                .dt.quarter
                ==
                today.quarter
            ]
        )

        year_count = len(
            df[
                df["Start Date"]
                .dt.year
                ==
                today.year
            ]
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Week",
            week_count
        )

        c2.metric(
            "Month",
            month_count
        )

        c3.metric(
            "Quarter",
            quarter_count
        )

        c4.metric(
            "Year",
            year_count
        )

    except Exception as e:

        st.warning(
            f"Analytics Error: {e}"
        )

# =====================================================
# RECENT ACTIVITIES
# =====================================================

st.subheader(
    "📋 Recent Activities"
)

if not df.empty:

    st.dataframe(
        df,
        use_container_width=True
    )

else:

    st.info(
        "No activities found."
    )

# =====================================================
# FOOTER
# =====================================================

st.divider()

col_pic, col_text = st.columns(
    [1, 6]
)

with col_pic:

    st.image(
        "samson.jpg",
        width=80
    )

with col_text:

    st.markdown(
        f"""
**Developed by Sir Sam**  
Project MERF • SDO Masbate City  
© {datetime.now().year} All rights reserved.
"""
    )
