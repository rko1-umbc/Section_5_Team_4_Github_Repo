import json
import pymupdf
from pathlib import Path
from datetime import datetime, timezone
# from pdf_data import get_inspection_for_pdf

# Defining the folders from the project
PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = PROJECT_ROOT / 'template' / "bmp_checklist.pdf"
OUTPUT_FOLDER = PROJECT_ROOT / "data" / "pdf_reports"

# Mapping the each survey to the corresponing page in the sample
# PDF page starts at 0
TEMPLATE_PAGES = {
    "54ff349cc179453c8761e145054cad4b": [0, 1, 2],
    "49995e091e2742b7b88b82ad45dfcdfa": [3, 4],
    "3b5a0f28ff6f4d21a0ce09b526949166": [5, 6],
    "38bea31ea7804534bcdb597138940c50": [7, 8]
}
# Extracting the correct checklist from the original PDF
def get_template(form_id):
    if form_id not in TEMPLATE_PAGES:
        raise ValueError("Unknown inspection form.")
    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError("PDF checklist template not found.")

    pages = TEMPLATE_PAGES[form_id]

    with pymupdf.open(TEMPLATE_PATH) as original:
        report = pymupdf.open()

        for page_number in pages:
            report.insert_pdf(original, from_page=page_number,
                              to_page=page_number)

    return report

# Converting the ArcGIS timestamps into readable dates
def format_date(value):
    if value is None:
        return ""

    # Converting from milliseconds to seconds
    if isinstance(value,(int, float)):
        date = datetime.fromtimestamp(value / 1000, tz=timezone.utc)
        return date.strftime("%m/%d/%Y")
    
    return str(value)

# Inserting text into the PDF page
def  insert_answer(page, x, y, value, font_size=9):
    if value is None or value == "":
        return
    page.insert_text((x,y), str(value), fontsize=font_size, color=(0, 0, 1))

# Populating the common inspection information
def fill_common_fields(report, inspection):
    page = report[0]
    answers = inspection["answers"]

    insert_answer(page, 140, 102, 
                  format_date(answers.get("date_of_inspection")))

    insert_answer( page, 360, 102, answers.get("bmp_name"),
        font_size=7)

    insert_answer( page, 638, 102,
        answers.get("planbmp_if_applicable"))





##################### Main ############################

# Temporarily tests PDF template extraction
if __name__ == "__main__":

    # Store the keys of the report from the user input
    form_id = input("Survey123 Form Item ID: ").strip()
    object_id = input("Inspection ObjectID: ").strip()

    # 
    json_path = (PROJECT_ROOT / "data" / "pdf_inputs" / f"{form_id}_{object_id}.json")

    with open(json_path, "r", encoding="utf-8") as file:
        inspection = json.load(file)
    
    report = get_template(form_id)
    
    fill_common_fields(report, inspection)
    
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    
    output_path = OUTPUT_FOLDER / "test_filled.pdf"
    
    report.save(output_path)
    report.close()

    print("PDF generated successfully!")
    print("Saved to: ", output_path)