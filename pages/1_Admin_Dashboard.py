import streamlit as st
import os
import glob

# Ensure user is an admin to access this page
if st.session_state.get("role") != "admin":
    st.error("You do not have permission to access this page.")
    st.stop()

st.title("Admin Dashboard")
st.header("Submitted Reports")

# --- REPORT VIEWING ---
reports_dir = "reports"
if not os.path.exists(reports_dir):
    # Create the reports directory if it doesn't exist
    try:
        os.makedirs(reports_dir)
        st.info(f"Created a new '{reports_dir}' directory for you.")
    except OSError as e:
        st.error(f"Failed to create directory {reports_dir}: {e}")
        st.stop()


report_files = glob.glob(os.path.join(reports_dir, "*.md"))
report_files.sort(key=os.path.getmtime, reverse=True)

if not report_files:
    st.info("No reports have been submitted yet.")
else:
    report_filenames = [os.path.basename(f) for f in report_files]
    selected_report_filename = st.selectbox("Select a report to view", report_filenames)
    
    if selected_report_filename:
        try:
            with open(os.path.join(reports_dir, selected_report_filename), "r") as f:
                report_content = f.read()
            
            with st.expander("View Report", expanded=True):
                st.markdown(report_content)
        except Exception as e:
            st.error(f"Could not read report file: {e}")
