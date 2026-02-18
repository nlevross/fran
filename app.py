import streamlit as st
import google.generativeai as genai
import os
import datetime
import base64
from utils import send_webhook #, send_email_with_gmail

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Franchise Viability Screener",
    page_icon="📋",
    layout="wide"
)

# --- AUTHENTICATION ---
def check_password():
    """Returns `True` if the user is authenticated."""
    if st.session_state.get("authenticated", False):
        return True

    try:
        USER_PASSWORD = st.secrets["USER_PASSWORD"]
        ADMIN_PASSWORD = st.secrets["ADMIN_PASSWORD"]
    except KeyError:
        st.error("Please set both `USER_PASSWORD` and `ADMIN_PASSWORD` in your `.streamlit/secrets.toml` file.")
        st.stop()

    password = st.text_input("Enter Password", type="password", key="password_input")
    if not password:
        st.stop()

    if password == ADMIN_PASSWORD:
        st.session_state["authenticated"] = True
        st.session_state["role"] = "admin"
        st.rerun()
    elif password == USER_PASSWORD:
        st.session_state["authenticated"] = True
        st.session_state["role"] = "user"
        st.rerun()
    else:
        st.error("The password you entered is incorrect.")
        st.stop()
    return False

if not check_password():
    st.stop()
    
# --- GEMINI API CONFIGURATION ---
try:
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
    genai.configure(api_key=GEMINI_API_KEY)
except KeyError:
    st.error("Please add your Gemini API key to your `.streamlit/secrets.toml` file.")
    st.info("Add `GEMINI_API_KEY = 'YOUR_API_KEY_HERE'` to your secrets file.")
    st.stop()

# --- SESSION STATE INITIALIZATION ---
if 'step' not in st.session_state:
    st.session_state.step = 0
    st.session_state.responses = {}

# --- UI ELEMENTS ---
st.image("https://em-content.zobj.net/source/twitter/376/chart-increasing_1f4c8.png", width=100)
st.title("Franchise Viability Screener")
st.markdown("---")

TOTAL_STEPS = 7
progress_bar = st.progress(0)

# --- FORM STEP FUNCTIONS ---

def step_0_welcome():
    st.header("Step 1: Security & Confidentiality")
    st.write("Welcome! Before we assess your business potential, please acknowledge that this conversation is for preliminary due diligence purposes.")
    
    st.warning("""
    **Third-Party Platform Disclaimer:** 
    By proceeding, you acknowledge that the information provided will be processed using third-party services (including Google Gemini for analysis and Zapier for data handling). 
    While we take steps to protect your data, please avoid sharing highly sensitive trade secrets or non-public financial identifiers.
    """)

    st.warning("""
    **Electronic Transmission & Assumption of Risk:** 
    You understand and agree that any personal information or corporate financial information you submit will be transmitted electronically. 
    Electronic transmission may be subject to interception, loss, or unauthorized access despite reasonable safeguards. 
    By proceeding, you assume all risks associated with electronic transmission and release Literal North and its service providers from liability for any unauthorized access, disclosure, or transmission errors to the extent permitted by law.
    """)
    
    agreed = st.radio(
        "Do you agree to the confidentiality terms?",
        ('Yes', 'No'),
        index=None,
        key="confidentiality"
    )

    st.subheader("Your Contact Information")
    contact_name = st.text_input("Your Full Name", key="contact_name")
    applicant_email = st.text_input("Your Email Address", key="applicant_email")
    applicant_phone = st.text_input("Your Phone Number", key="applicant_phone")

    if st.button("Next →", type="primary"):
        email_ok = "@" in applicant_email and "." in applicant_email if applicant_email else False
        phone_digits = "".join([c for c in applicant_phone if c.isdigit()]) if applicant_phone else ""
        phone_ok = len(phone_digits) >= 10

        if agreed == 'Yes' and contact_name and applicant_email and applicant_phone and email_ok and phone_ok:
            st.session_state.responses.update({
                'confidentiality': agreed,
                'contact_name': contact_name,
                'applicant_email': applicant_email,
                'applicant_phone': applicant_phone
            })
            st.session_state.step = 1
            st.rerun()
        elif agreed == 'No':
            st.warning("You must agree to the confidentiality terms to proceed.")
        else:
            if not email_ok:
                st.warning("Please enter a valid email address.")
            elif not phone_ok:
                st.warning("Please enter a valid phone number (at least 10 digits).")
            else:
                st.warning("Please select an option and complete all required fields.")

def step_1_organization():
    st.header("Step 2: Organization & History")
    st.write("Let's start with the basics.")
    
    col1, col2 = st.columns(2)
    with col1:
        legal_name = st.text_input("Legal Name of your entity", key="legal_name")
        year_founded = st.number_input("Year Founded", min_value=1800, max_value=datetime.date.today().year, step=1, key="year_founded")
    with col2:
        org_type = st.selectbox("Type of Organization", ["", "LLC", "S-Corp", "C-Corp", "Sole Proprietorship", "Partnership"], key="org_type")
        operating_units = st.number_input("Current number of operating units", min_value=0, step=1, key="operating_units")

    if st.button("Next →", type="primary"):
        if all([legal_name, org_type, year_founded, operating_units is not None]):
            st.session_state.responses.update(locals())
            st.session_state.step = 2
            st.rerun()
        else:
            st.warning("Please fill out all fields.")

def step_2_acid_test_1():
    st.header("Step 3: Profitability (The 'Acid Test' - Part 1)")
    st.info("Now, let's look at the profitability of a single, successful unit.")
    
    col1, col2 = st.columns(2)
    with col1:
        gross_revenue = st.number_input("Annual Gross Revenue for one unit", min_value=0.0, format="%.2f", key="gross_revenue", help="The total revenue of your best-performing single location.")
    with col2:
        ebitda = st.number_input("EBITDA or Net Profit for that unit", min_value=0.0, format="%.2f", key="ebitda", help="Earnings Before Interest, Taxes, Depreciation, and Amortization.")

    if st.button("Next →", type="primary"):
        if gross_revenue is not None and ebitda is not None:
            st.session_state.responses.update(locals())
            st.session_state.step = 3
            st.rerun()
        else:
            st.warning("Please fill out all fields.")

def step_3_acid_test_2():
    st.header("Step 4: Franchisee Adjustments (The 'Acid Test' - Part 2)")
    st.info("Let's adjust these numbers for a potential franchisee.")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        add_backs = st.number_input("Owner Add-backs", min_value=0.0, format="%.2f", key="add_backs", help="One-time costs a franchisee won't incur (e.g., excess owner salary, specific litigation).")
    with col2:
        royalty_pct = st.number_input("Planned Royalty %", min_value=0.0, max_value=100.0, step=0.5, format="%.1f", key="royalty_pct", help="Typically 4-6%.")
    with col3:
        total_investment = st.number_input("Total Initial Investment", min_value=0.0, format="%.2f", key="total_investment", help="Estimated cash required to open one new location.")

    if st.button("Next →", type="primary"):
        if add_backs is not None and royalty_pct is not None and total_investment is not None:
            st.session_state.responses.update(locals())
            st.session_state.step = 4
            st.rerun()
        else:
            st.warning("Please fill out all fields.")

def step_4_operational_health():
    st.header("Step 5: Operational Health (The Nova Metrics)")
    st.info("Now, let's look for 'Growing Operator' metrics.")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        sss_growth = st.number_input("Year-Over-Year Same-Store Sales Growth %", step=0.1, format="%.1f", key="sss_growth")
    with col2:
        retention = st.radio("Staff turnover below industry average?", ('Yes', 'No', 'Unsure'), index=None, key="retention")
    with col3:
        dscr = st.radio("Debt Service Coverage Ratio > 1.25x?", ('Yes', 'No', 'Unsure'), index=None, key="dscr")

    if st.button("Next →", type="primary"):
        if sss_growth is not None and retention and dscr:
            st.session_state.responses.update(locals())
            st.session_state.step = 5
            st.rerun()
        else:
            st.warning("Please fill out all fields.")

def step_5_documentation():
    st.header("Step 6: Documentation & Readiness")
    st.info("Franchising requires a 'Library of Manuals'.")
    
    manuals = st.multiselect(
        "Which of the following do you currently have documented?",
        ["Start-Up Manual (Site selection, build-out specs)",
         "Operations Manual (Daily procedures, brand standards)",
         "Training Materials (Employee handbooks, recipes/technical guides)"],
        key="manuals",
        default=st.session_state.responses.get('manuals', [])
    )

    if st.button("Next →", type="primary"):
        st.session_state.responses['manuals'] = manuals
        st.session_state.step = 6
        st.rerun()

def step_6_strategic_position():
    st.header("Step 7: Strategic Position")
    st.write("Finally, a few strategic questions:")

    worry_test = st.text_area("The Worry Test: What do you worry about most in your business right now?", key="worry_test")
    differentiation = st.text_area("Differentiation: Who is your biggest regional competitor, and how do you differentiate?", key="differentiation")

    if st.button("Submit for Analysis", type="primary"):
        if worry_test and differentiation:
            st.session_state.responses.update(locals())
            st.session_state.step = 7
            st.rerun()
        else:
            st.warning("Please fill out all fields.")

def step_7_summary_analysis():
    st.header("Analysis Complete")
    
    with st.spinner("Generating and saving your report... Please wait."):
        prompt = f"""
        Role & Objective: You are the "Franchise Viability Screener." Your goal is to analyze the following business data to determine if it's ready to be franchised and produce a "Preliminary Viability Report".
        Tone & Style: Professional, inquisitive, and encouraging.
        Here is the data collected from the business owner:
        **Step 1: Security & Confidentiality**
        - Agreed to confidentiality: {st.session_state.responses.get('confidentiality')}
        - Contact Name: {st.session_state.responses.get('contact_name')}
        **Step 2: Organization & History**
        - Legal Name: {st.session_state.responses.get('legal_name')}
        - Applicant Email: {st.session_state.responses.get('applicant_email')}
        - Applicant Phone: {st.session_state.responses.get('applicant_phone')}
        - Type of Organization: {st.session_state.responses.get('org_type')}
        - Year Founded: {st.session_state.responses.get('year_founded')}
        - Current operating units: {st.session_state.responses.get('operating_units')}
        **Step 3: The 'Acid Test' - Part 1 (Profitability)**
        - Annual Gross Revenue (Single Unit): ${st.session_state.responses.get('gross_revenue', 0):,.2f}
        - EBITDA/Net Profit (Single Unit): ${st.session_state.responses.get('ebitda', 0):,.2f}
        **Step 4: The 'Acid Test' - Part 2 (Adjustments)**
        - Add-backs: ${st.session_state.responses.get('add_backs', 0):,.2f}
        - Planned Royalty %: {st.session_state.responses.get('royalty_pct', 0.0)}%
        - Estimated Total Investment: ${st.session_state.responses.get('total_investment', 0):,.2f}
        **Step 5: Operational Health (The Nova Metrics)**
        - Year-Over-Year Same-Store Sales Growth %: {st.session_state.responses.get('sss_growth', 0.0)}%
        - Staff/Manager turnover below industry average?: {st.session_state.responses.get('retention')}
        - Debt Service Coverage Ratio above 1.25x?: {st.session_state.responses.get('dscr')}
        **Step 6: Documentation & Readiness**
        - Documented Manuals: {', '.join(st.session_state.responses.get('manuals', [])) if st.session_state.responses.get('manuals') else 'None'}
        **Step 7: Strategic Position**
        - Biggest Worry: {st.session_state.responses.get('worry_test')}
        - Differentiation from Competitor: {st.session_state.responses.get('differentiation')}
        ---
        **Analysis Task:**
        Generate a "Preliminary Viability Report."
        1. **Calculation:** Calculate the estimated Franchisee ROI using the Acid Test logic.
            - **Formula:** Adjusted Net Income / Total Investment
            - **Adjusted Net Income =** (EBITDA + Add-backs) * (1 - (Royalty % / 100))
            - If the result is below 15% (0.15), flag this as a significant risk. Show your work.
        2. **Scoring:** Assign a "Nova Score" classification based on the following criteria:
            - **Priority A:** (High Profitability [ROI > 20%], SSS Growth > 0, Operations Manual and Training Materials are complete).
            - **Priority B:** (Profitable [ROI > 15%] but missing key Manuals or high turnover indicated).
            - **Decline/Nurture:** (Low ROI [< 15%] or negative SSS growth).
        3. **Summary:** Provide a brief, encouraging summary of the findings, highlighting strengths and weaknesses based on all the data provided. Use the user's answers to provide context.
        """
        
        try:
            model = genai.GenerativeModel('gemini-2.5-flash')
            response = model.generate_content(prompt)
            
            # --- SAVE REPORT ---
            reports_dir = "reports"
            if not os.path.exists(reports_dir):
                os.makedirs(reports_dir)
            
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            legal_name = st.session_state.responses.get('legal_name', 'Unknown').replace(' ', '_')
            report_filename = f"{reports_dir}/{timestamp}_{legal_name}.md"
            
            with open(report_filename, "w") as f:
                f.write(response.text)

            email_subject = f"Franchise Viability Report: {os.path.basename(report_filename)}"
            # send_email_with_gmail(report_filename, response.text, 'nlr@literalnorth.com', email_subject)
            
            # --- SEND WEBHOOK ---
            def get_secret_value(key, default=None):
                try:
                    return st.secrets.get(key, default)
                except Exception:
                    pass
                try:
                    import toml
                    secrets_path = os.getenv(
                        "STREAMLIT_SECRETS_PATH",
                        os.path.join(os.path.dirname(__file__), ".streamlit", "secrets.toml")
                    )
                    if os.path.exists(secrets_path):
                        return toml.load(secrets_path).get(key, default)
                except Exception:
                    return default
                return default

            webhook_url = get_secret_value("ZAPIER_WEBHOOK_URL")
            if not webhook_url:
                st.error("Missing ZAPIER_WEBHOOK_URL in secrets.")
                st.stop()

            report_b64 = base64.b64encode(response.text.encode("utf-8")).decode("ascii")
            webhook_payload = {
                "to": "nlr@literalnorth.com",
                "subject": "New Franchise Assessment",
                "body": response.text,
                "attachment_filename": os.path.basename(report_filename),
                "attachment_mime": "text/markdown",
                "attachment_base64": report_b64,
                "legal_name": st.session_state.responses.get('legal_name', 'Unknown'),
                "applicant_email": st.session_state.responses.get('applicant_email', 'Unknown'),
                "applicant_phone": st.session_state.responses.get('applicant_phone', 'Unknown'),
                "report_filename": os.path.basename(report_filename)
            }
            send_webhook(webhook_url, webhook_payload)
            
            st.success("Thank you. We will be in touch. --Literal North")
            st.balloons()

        except Exception as e:
            st.error(f"An error occurred while generating the report: {e}")

    if st.button("Start Over"):
        st.session_state.clear()
        st.rerun()

def main():
    steps = {
        0: step_0_welcome, 1: step_1_organization, 2: step_2_acid_test_1,
        3: step_3_acid_test_2, 4: step_4_operational_health, 5: step_5_documentation,
        6: step_6_strategic_position, 7: step_7_summary_analysis
    }
    
    current_step = st.session_state.get('step', 0)
    progress_bar.progress((current_step) / TOTAL_STEPS)
    
    step_function = steps.get(current_step)
    if step_function:
        step_function()
    else:
        st.error("Something went wrong, please start over.")
        if st.button("Start Over"):
            st.session_state.clear()
            st.rerun()

if __name__ == "__main__":
    main()
