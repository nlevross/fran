import os
import glob
import json
import google.generativeai as genai
from PIL import Image
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# Configuration
GEMINI_API_KEY = "AIzaSyB2LOyqurfDSOpTAdV06csWRrDw4gkmFMI"
SCREENSHOT_DIR = "/Users/nicolelevross/Desktop/fran screenshots"
genai.configure(api_key=GEMINI_API_KEY)

# Path to your Streamlit secrets or just extract them here if needed
SECRETS_FILE = "/Users/nicolelevross/franchise_viability_app/.streamlit/secrets.toml"

def get_google_creds():
    # Load from secrets manually for simplicity in this script
    import toml
    with open(SECRETS_FILE, "r") as f:
        config = toml.load(f)
    
    creds_info = config['gmail_creds']
    # If the private_key contains actual newlines as 
 string literals, fix them
    if "
" in creds_info['private_key']:
        creds_info['private_key'] = creds_info['private_key'].replace("
", "
")
    
    scopes = [
        'https://www.googleapis.com/auth/drive.file',
        'https://www.googleapis.com/auth/documents'
    ]
    # In some cases, impersonation is needed, but let's try direct first
    # If it fails, we'll need to share a folder with the service account email
    creds = service_account.Credentials.from_service_account_info(creds_info, scopes=scopes)
    return creds

def get_analysis(image_path):
    model = genai.GenerativeModel('gemini-2.5-flash')
    img = Image.open(image_path)
    prompt = """
    Analyze this screenshot from a business viability application.
    Provide:
    1. A lay person's description of what the image shows.
    2. A step-by-step guide on how to perform the action or process shown in the image.
    
    Format the response as:
    DESCRIPTION: [Description here]
    GUIDE:
    1. [Step 1]
    2. [Step 2]
    ...
    """
    response = model.generate_content([prompt, img])
    return response.text

def create_google_doc(creds, title, image_path, analysis_text):
    drive_service = build('drive', 'v3', credentials=creds)
    docs_service = build('docs', '1', credentials=creds)

    # 1. Create a blank Google Doc
    doc = docs_service.documents().create(body={'title': title}).execute()
    document_id = doc.get('documentId')
    print(f"Created Google Doc ID: {document_id}")

    # 2. Upload image to Drive (temporarily)
    file_metadata = {'name': os.path.basename(image_path), 'parents': []}
    media = MediaFileUpload(image_path, mimetype='image/png')
    image_file = drive_service.files().create(body=file_metadata, media_body=media, fields='id, webContentLink').execute()
    image_id = image_file.get('id')

    # 3. Make the image readable by anyone with the link (temporarily, or just the doc)
    # Actually, for the Docs API to insert, it needs to be accessible
    drive_service.permissions().create(fileId=image_id, body={'type': 'anyone', 'role': 'reader'}).execute()
    
    # Get the webContentLink which is a direct download link
    image_link = drive_service.files().get(fileId=image_id, fields='webContentLink').execute().get('webContentLink')

    # 4. Insert content into the Doc
    # Split description and guide
    parts = analysis_text.split("GUIDE:")
    description = parts[0].replace("DESCRIPTION:", "").strip()
    guide = parts[1].strip() if len(parts) > 1 else ""

    requests = [
        {
            'insertText': {
                'location': {'index': 1},
                'text': f"Description:
{description}

Step-by-Step Guide:
{guide}

"
            }
        },
        {
            'insertInlineImage': {
                'location': {'index': 1},
                'uri': image_link,
                'objectSize': {'width': {'magnitude': 500, 'unit': 'PT'}}
            }
        }
    ]

    docs_service.documents().batchUpdate(documentId=document_id, body={'requests': requests}).execute()

    # 5. Share doc with the user email
    user_email = "nlr@literalnorth.com"
    drive_service.permissions().create(fileId=document_id, body={'type': 'user', 'role': 'writer', 'emailAddress': user_email}).execute()
    
    return f"https://docs.google.com/document/d/{document_id}/edit"

def main():
    import toml # Ensure toml is available or install it
    screenshots = glob.glob(os.path.join(SCREENSHOT_DIR, "*.png"))
    creds = get_google_creds()
    
    for screenshot in screenshots:
        print(f"Processing {screenshot}...")
        try:
            analysis = get_analysis(screenshot)
            title = f"Guide: {os.path.basename(screenshot)}"
            doc_url = create_google_doc(creds, title, screenshot, analysis)
            print(f"Exported to Google Doc: {doc_url}")
        except Exception as e:
            print(f"Error processing {screenshot}: {e}")

if __name__ == "__main__":
    main()
