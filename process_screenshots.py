import os
import glob
import google.generativeai as genai
from fpdf import FPDF
from PIL import Image

# Configuration
GEMINI_API_KEY = "AIzaSyB2LOyqurfDSOpTAdV06csWRrDw4gkmFMI"
SCREENSHOT_DIR = "/Users/nicolelevross/Desktop/fran screenshots"
genai.configure(api_key=GEMINI_API_KEY)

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
    
    IMPORTANT: Please use ONLY plain standard ASCII text characters in your response. No special characters or emojis.
    """
    response = model.generate_content([prompt, img])
    return response.text.encode('ascii', 'ignore').decode('ascii')

def create_pdf(image_path, analysis_text, output_pdf_path):
    pdf = FPDF()
    pdf.add_page()
    
    # 1. Add Screenshot at the top
    # Get image dimensions
    with Image.open(image_path) as img:
        width, height = img.size
    
    # Calculate scaled dimensions to fit page width (leaving margins)
    # A4 width is 210mm
    page_width = 190 # 210mm - 20mm margins
    scale = page_width / width
    scaled_height = height * scale
    
    # Ensure image doesn't exceed page height
    if scaled_height > 150: # Limit height to half page roughly
        scaled_height = 150
        page_width = width * (scaled_height / height)
    
    pdf.image(image_path, x=10, y=10, w=page_width)
    
    # Move cursor below the image
    pdf.set_y(10 + scaled_height + 10)
    
    # 2. Add Description
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "Description", ln=True)
    pdf.set_font("Helvetica", size=12)
    
    try:
        parts = analysis_text.split("GUIDE:")
        description_part = parts[0].replace("DESCRIPTION:", "").strip()
        pdf.multi_cell(0, 8, description_part)
        
        # 3. Add Guide
        pdf.ln(5)
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 10, "Step-by-Step Guide", ln=True)
        pdf.set_font("Helvetica", size=12)
        
        if len(parts) > 1:
            guide_part = parts[1].strip()
            pdf.multi_cell(0, 8, guide_part)
        else:
            pdf.multi_cell(0, 8, "Guide not found in analysis.")
    except Exception as e:
         pdf.multi_cell(0, 8, f"Error parsing analysis text: {e}\n\nRaw text:\n{analysis_text}")
    
    pdf.output(output_pdf_path)

def main():
    screenshots = glob.glob(os.path.join(SCREENSHOT_DIR, "*.png"))
    for screenshot in screenshots:
        print(f"Processing {screenshot}...")
        try:
            analysis = get_analysis(screenshot)
            pdf_filename = os.path.splitext(os.path.basename(screenshot))[0] + ".pdf"
            output_path = os.path.join(SCREENSHOT_DIR, pdf_filename)
            create_pdf(screenshot, analysis, output_path)
            print(f"Created {output_path}")
        except Exception as e:
            print(f"Error processing {screenshot}: {e}")

if __name__ == "__main__":
    main()
