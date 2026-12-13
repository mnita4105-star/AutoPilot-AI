import os
import shutil
import hashlib
import logging
import smtplib
import webbrowser
import threading
import time
from pathlib import Path
from datetime import datetime
from email.message import EmailMessage

import streamlit as st
import pandas as pd
import psutil
import schedule


# ==========================================
# AUTOPILOT AI - CONFIGURATION
# ==========================================

APP_NAME = "AutoPilot AI"
BASE_DIR = Path.home() / "AutoPilotAI"
NOTES_FILE = BASE_DIR / "notes.txt"
LOG_FILE = BASE_DIR / "activity.log"

BASE_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    filename=str(LOG_FILE),
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

CATEGORIES = {
    "Images": [".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"],
    "Videos": [".mp4", ".mkv", ".mov", ".avi"],
    "Documents": [".pdf", ".docx", ".doc", ".txt", ".pptx"],
    "Spreadsheets": [".xlsx", ".xls", ".csv"],
    "Music": [".mp3", ".wav", ".flac"],
    "Archives": [".zip", ".rar", ".7z", ".tar"],
    "Programs": [".exe", ".msi", ".dmg", ".deb"]
}


# ==========================================
# ACTIVITY LOGGER
# ==========================================

def log_activity(message):
    logging.info(message)


# ==========================================
# FILE ORGANIZER
# ==========================================

def get_category(file):
    extension = file.suffix.lower()

    for category, extensions in CATEGORIES.items():
        if extension in extensions:
            return category

    return "Others"


def organize_files(folder, execute=False):
    folder = Path(folder)

    if not folder.is_dir():
        raise ValueError("The selected folder does not exist.")

    operations = []

    for file in folder.iterdir():
        if not file.is_file():
            continue

        category = get_category(file)
        destination = folder / category / file.name

        # Avoid overwriting existing files.
        if destination.exists():
            continue

        operations.append((file, destination))

    if execute:
        for source, destination in operations:
            destination.parent.mkdir(exist_ok=True)
            shutil.move(str(source), str(destination))
            log_activity(f"Moved {source} to {destination}")

    return operations


# ==========================================
# DUPLICATE FILE FINDER
# ==========================================

def calculate_hash(file):
    digest = hashlib.sha256()

    with open(file, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def find_duplicates(folder):
    folder = Path(folder)
    hashes = {}
    duplicates = []

    if not folder.is_dir():
        raise ValueError("Invalid folder.")

    for file in folder.rglob("*"):
        if not file.is_file():
            continue

        try:
            file_hash = calculate_hash(file)

            if file_hash in hashes:
                duplicates.append({
                    "Original": str(hashes[file_hash]),
                    "Duplicate": str(file),
                    "Size (KB)": round(file.stat().st_size / 1024, 2)
                })
            else:
                hashes[file_hash] = file

        except (OSError, PermissionError):
            continue

    log_activity(f"Duplicate scan completed: {len(duplicates)} found")

    return duplicates


# ==========================================
# EXCEL AUTOMATION
# ==========================================

def read_excel(file):
    return pd.read_excel(file)


def export_excel(data, filename):
    output = BASE_DIR / filename
    data.to_excel(output, index=False)
    log_activity(f"Excel exported: {output}")
    return output


# ==========================================
# EMAIL AUTOMATION
# ==========================================

def send_email(sender, password, receiver, subject, body):
    message = EmailMessage()

    message["From"] = sender
    message["To"] = receiver
    message["Subject"] = subject

    message.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.send_message(message)

    log_activity(f"Email sent to {receiver}")


# ==========================================
# NOTES MANAGER
# ==========================================

def save_note(note):
    with open(NOTES_FILE, "a", encoding="utf-8") as file:
        file.write(
            f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}]\n"
            f"{note}\n"
        )

    log_activity("New note saved")


def get_notes():
    if NOTES_FILE.exists():
        return NOTES_FILE.read_text(encoding="utf-8")

    return "No notes yet."


# ==========================================
# BACKGROUND SCHEDULER
# ==========================================

class AutomationScheduler:

    def __init__(self):
        self.scheduler = schedule.Scheduler()
        self.thread = threading.Thread(
            target=self.run,
            daemon=True
        )
        self.thread.start()

    def run(self):
        while True:
            self.scheduler.run_pending()
            time.sleep(1)

    def schedule_organization(self, folder, run_time):
        self.scheduler.clear("file_organizer")

        self.scheduler.every().day.at(run_time).do(
            self.run_organization,
            folder
        ).tag("file_organizer")

    def run_organization(self, folder):
        try:
            operations = organize_files(folder, execute=True)
            log_activity(
                f"Scheduled organization completed: {len(operations)} files"
            )
        except Exception as error:
            log_activity(f"Scheduled task failed: {error}")


@st.cache_resource
def get_scheduler():
    return AutomationScheduler()


# ==========================================
# STREAMLIT DASHBOARD
# ==========================================

st.set_page_config(
    page_title=APP_NAME,
    page_icon="🤖",
    layout="wide"
)

st.markdown("""
<style>
    .main {
        background-color: #0e1117;
    }

    .stMetric {
        background: #1c2333;
        padding: 18px;
        border-radius: 12px;
    }

    h1, h2, h3 {
        color: #58a6ff;
    }
</style>
""", unsafe_allow_html=True)


st.title("🤖 AutoPilot AI")
st.caption("Your personal all-in-one automation dashboard")

st.sidebar.title("⚡ Navigation")

page = st.sidebar.radio(
    "Choose a module",
    [
        "Dashboard",
        "File Organizer",
        "Duplicate Finder",
        "Excel Automation",
        "Email Automation",
        "Web Automation",
        "Task Scheduler",
        "Smart Notes",
        "System Monitor",
        "Activity Logs"
    ]
)


# ==========================================
# DASHBOARD
# ==========================================

if page == "Dashboard":

    st.header("Welcome to AutoPilot AI")

    col1, col2, col3 = st.columns(3)

    col1.metric("CPU Usage", f"{psutil.cpu_percent()}%")
    col2.metric("RAM Usage", f"{psutil.virtual_memory().percent}%")
    col3.metric("Automation", "ONLINE 🟢")

    st.divider()

    st.subheader("Available Automations")

    st.write("""
    - 📁 Automatic file organization
    - 🧹 Duplicate file detection
    - 📊 Excel processing
    - 📧 Automated emails
    - 🌐 Website shortcuts
    - ⏰ Scheduled tasks
    - 📝 Personal notes
    - 💻 System monitoring
    """)

    st.success("AutoPilot AI is ready!")


# ==========================================
# FILE ORGANIZER
# ==========================================

elif page == "File Organizer":

    st.header("📁 File Organizer")

    folder = st.text_input(
        "Enter folder path",
        str(Path.home() / "Downloads")
    )

    if st.button("Preview Organization"):

        try:
            operations = organize_files(folder)

            st.write(f"Found {len(operations)} files to organize.")

            for source, destination in operations:
                st.write(f"{source.name} → {destination.parent.name}")

            st.session_state["file_operations"] = operations

        except Exception as error:
            st.error(str(error))

    if st.button("Execute Organization"):

        try:
            operations = organize_files(folder, execute=True)

            st.success(f"Successfully organized {len(operations)} files.")

        except Exception as error:
            st.error(str(error))


# ==========================================
# DUPLICATE FINDER
# ==========================================

elif page == "Duplicate Finder":

    st.header("🧹 Duplicate File Finder")

    folder = st.text_input(
        "Folder to scan",
        str(Path.home() / "Downloads")
    )

    if st.button("Scan for Duplicates"):

        with st.spinner("Scanning files..."):
            try:
                duplicates = find_duplicates(folder)

                if duplicates:
                    st.dataframe(
                        pd.DataFrame(duplicates),
                        use_container_width=True
                    )

                    st.warning(
                        "Review duplicates manually before deleting anything."
                    )

                else:
                    st.success("No duplicate files found.")

            except Exception as error:
                st.error(str(error))


# ==========================================
# EXCEL AUTOMATION
# ==========================================

elif page == "Excel Automation":

    st.header("📊 Excel Automation")

    uploaded_file = st.file_uploader(
        "Upload Excel or CSV",
        type=["xlsx", "xls", "csv"]
    )

    if uploaded_file:

        try:
            if uploaded_file.name.endswith(".csv"):
                data = pd.read_csv(uploaded_file)
            else:
                data = pd.read_excel(uploaded_file)

            st.subheader("Data Preview")
            st.dataframe(data, use_container_width=True)

            st.write("Rows:", len(data))
            st.write("Columns:", len(data.columns))

            if st.button("Generate Excel Report"):

                output = export_excel(
                    data,
                    "automated_report.xlsx"
                )

                with open(output, "rb") as file:
                    st.download_button(
                        "Download Report",
                        file,
                        file_name="automated_report.xlsx"
                    )

        except Exception as error:
            st.error(str(error))


# ==========================================
# EMAIL AUTOMATION
# ==========================================

elif page == "Email Automation":

    st.header("📧 Email Automation")

    st.info(
        "For Gmail, use a Google App Password with 2-Step Verification. "
        "Never use your regular account password."
    )

    sender = st.text_input("Your Gmail address")
    password = st.text_input("Google App Password", type="password")
    receiver = st.text_input("Recipient email")
    subject = st.text_input("Email subject")
    body = st.text_area("Email message")

    if st.button("Send Email"):

        if not all([sender, password, receiver, subject, body]):
            st.warning("Please complete all fields.")

        else:
            try:
                send_email(
                    sender,
                    password,
                    receiver,
                    subject,
                    body
                )

                st.success("Email sent successfully!")

            except Exception as error:
                st.error(f"Email failed: {error}")


# ==========================================
# WEB AUTOMATION
# ==========================================

elif page == "Web Automation":

    st.header("🌐 Web Automation")

    website = st.text_input(
        "Enter website URL",
        "https://www.google.com"
    )

    if st.button("Open Website"):

        if website.startswith(("https://", "http://")):
            webbrowser.open(website)
            log_activity(f"Opened website: {website}")
            st.success("Website opened in your browser.")

        else:
            st.error("Enter a valid HTTP or HTTPS URL.")


# ==========================================
# TASK SCHEDULER
# ==========================================

elif page == "Task Scheduler":

    st.header("⏰ Task Scheduler")

    st.write("Schedule your Downloads folder to be organized daily.")

    folder = st.text_input(
        "Folder to organize",
        str(Path.home() / "Downloads")
    )

    run_time = st.time_input(
        "Daily execution time",
        value=datetime.strptime("09:00", "%H:%M").time()
    )

    if st.button("Schedule Daily Automation"):

        if not Path(folder).is_dir():
            st.error("Folder does not exist.")

        else:
            scheduler = get_scheduler()

            scheduler.schedule_organization(
                folder,
                run_time.strftime("%H:%M")
            )

            st.success(
                f"Daily organization scheduled for {run_time.strftime('%H:%M')}."
            )

    st.caption(
        "The scheduler runs while this application remains running. "
        "Keep your computer awake."
    )


# ==========================================
# SMART NOTES
# ==========================================

elif page == "Smart Notes":

    st.header("📝 Smart Notes")

    note = st.text_area("Write something...")

    if st.button("Save Note"):

        if note.strip():
            save_note(note)
            st.success("Note saved!")

        else:
            st.warning("Write something first.")

    st.divider()

    st.subheader("Saved Notes")
    st.text(get_notes())


# ==========================================
# SYSTEM MONITOR
# ==========================================

elif page == "System Monitor":

    st.header("💻 System Monitor")

    col1, col2 = st.columns(2)

    col1.metric(
        "CPU Usage",
        f"{psutil.cpu_percent(interval=1)}%"
    )

    col2.metric(
        "Memory Usage",
        f"{psutil.virtual_memory().percent}%"
    )

    disk = psutil.disk_usage(str(Path.home()))

    st.metric(
        "Disk Usage",
        f"{disk.percent}%"
    )

    st.write("Available RAM:",
             f"{round(psutil.virtual_memory().available / (1024**3), 2)} GB")

    st.write("Available Disk:",
             f"{round(disk.free / (1024**3), 2)} GB")


# ==========================================
# ACTIVITY LOGS
# ==========================================

elif page == "Activity Logs":

    st.header("📋 Activity Logs")

    if LOG_FILE.exists():

        logs = LOG_FILE.read_text(
            encoding="utf-8",
            errors="replace"
        )

        st.text_area(
            "Automation History",
            logs,
            height=450
        )

        if st.button("Clear Activity Logs"):
            LOG_FILE.write_text("", encoding="utf-8")
            st.success("Logs cleared.")
            st.rerun()

    else:
        st.info("No activity recorded yet.")


# ==========================================
# FOOTER
# ==========================================

st.sidebar.divider()

st.sidebar.success("SYSTEM ONLINE")

st.sidebar.caption(
    "AutoPilot AI v1.0 | Built with Python"
)
