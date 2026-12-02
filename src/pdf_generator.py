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
def  insert_answer(page, x, y, value, font_size=12):
    if value is None or value == "":
        return
    page.insert_text((x,y), str(value), fontsize=font_size, color=(0, 0, 1))

# Finds an answer using possible field names
def get_answer(answers, *field_names):
    for field in field_names:
        value = answers.get(field)

        if value is not None and value != "":
            return value

    return ""

# Finds a printed label and inserts the answer next to it
def fill_text_field(page, label, value, max_width=100):

    if value is None or value == "":
        return

    locations = page.search_for(label)

    if not locations:
        print("Label not found:", label)
        return

    location = locations[0]

    font_size = 12

    # Reduces the font size for longer answers
    while pymupdf.get_text_length(
        str(value), fontsize=font_size
    ) > max_width and font_size > 5:
        font_size -= 0.25

    insert_answer(
        page,
        location.x1 + 3,
        location.y1 - 3,
        value,
        font_size
    )

# Populates information shared across all four forms
def fill_common_fields(report, inspection):

    page = report[0]
    answers = inspection["answers"]

    fill_text_field(
        page, "Date of Inspection:",
        format_date(get_answer( answers, 
            "date_of_inspection",
            "_date_of_inspection")), 80
    )

    fill_text_field(
        page, "Project/BMP Name:",
        answers.get("bmp_name"), 110
    )

    fill_text_field(
        page, "Plan/BMP # if applicable:",
        get_answer(
            answers, "planbmp_if_applicable",
            "planbmp_number_if_applicable"
        ), 65
    )

    fill_text_field(
        page, "Date BMP Placed into Service:",
        format_date(
            answers.get("date_bmp_placed_into_service")
        ), 100
    )

    fill_text_field(
        page, "Site Address:",
        answers.get("site_address"), 280
    )

    fill_text_field(
        page, "Verification Inspector:",
        get_answer(
            answers, "verification_inspector",
            "_verification_inspector"
        ), 130
    )

    fill_text_field(
        page, "Inspector Credential(s):",
        answers.get("inspector_credentials"), 160
    )

    fill_text_field(
        page, "Photo #s Taken at Site:",
        answers.get("photo_s_taken_at_site"), 130
    )

# Marks a checkbox next to a printed option
def mark_checkbox(page, label, clip=None, offset=11):

    locations = page.search_for(label, clip=clip)

    if not locations:
        print("Checkbox not found:", label)
        return

    location = locations[0]

    # Finds the center of the checkbox
    x = location.x0 - offset
    y = (location.y0 + location.y1) / 2 - 3

    # Draws a blue X inside the checkbox
    page.draw_line( (x - 3, y - 4),
        (x + 3, y + 4), color=(0, 0, 1), width=1.2
    )

    page.draw_line( (x - 3, y + 4), (x + 3, y - 4), 
                   color=(0, 0, 1), width=1.2
    )

# Populates the common inspection checkboxes
def fill_common_checkboxes(report, inspection):

    page = report[0]
    answers = inspection["answers"]

    # Type of inspection
    inspection_type = answers.get("type_of_inspection")

    if inspection_type:
        if inspection_type.startswith("Verification 1"):
            mark_checkbox(page, "Verification 1")

        elif inspection_type.startswith("Verification Re"):
            mark_checkbox(page, "Verification Re-Inspection")

    # BMP type
    bmp_type = answers.get("bmp_type")

    bmp_options = [
        "Stormwater Retrofit",
        "New LID Practice",
        "Old Stormwater Practice",
        "Homeowner BMP"
    ]

    if bmp_type in bmp_options:
        mark_checkbox(page, bmp_type)

    # Whether the BMP is still present
    still_present = answers.get("is_bmp_still_present")

    locations = page.search_for("Is BMP Still Present?")

    if locations and still_present in ["Yes", "No"]:

        location = locations[0]

        # Restricts the search to the correct row
        area = pymupdf.Rect(
            location.x1,
            location.y0 - 5,
            page.rect.width,
            location.y1 + 5
        )

        mark_checkbox(
            page, still_present.upper(), clip=area
        )

# Marks the final verification result

def fill_final_verification(report, inpsection):
    page = report[-1]
    answers = inspection["answers"]

    verification = answers.get("fina;_bmp_verification")

    if not verification: 
        return
    if verification.startswith("BMP is functioning"):
        mark_checkbox(page, "BMP is functioning properly", offset=15)
    elif verification.startswith("BMP requires corrective"):
        mark_checkbox(page, "BMP requires corrective", offset=15)
    elif verification.startswith("BMP recommended"):
        mark_checkbox(page, "BMP recommended to be downgraded", offset=15)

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
    fill_common_checkboxes(report, inspection)
    fill_final_verification(report, inspection)
    
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    
    output_path = OUTPUT_FOLDER / "test_filled.pdf"
    
    report.save(output_path)
    report.close()

    print("PDF generated successfully!")
    print("Saved to: ", output_path)