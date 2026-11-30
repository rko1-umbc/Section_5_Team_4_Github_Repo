
from arcgis.gis import GIS
from getpass import getpass
from pathlib import Path
import json


# Retrieves one completed inspection for PDF generation
def get_inspection_for_pdf(gis, form_id, object_id):

    # Finds the Survey123 form
    form = gis.content.get(form_id)

    if form is None or form.type != "Form":
        raise ValueError("Survey123 form not found.")

    # Finds the feature service containing submitted answers
    services = form.related_items("Survey2Service", "forward")

    if not services:
        raise ValueError("No survey results service found.")

    service = services[0]

    # Finds the layer or table containing submissions
    layers = list(service.layers)

    if not layers:
        layers = list(service.tables)

    if not layers:
        raise ValueError("No survey response layer found.")

    layer = layers[0]

    # Retrieves the selected inspection with all available fields
    results = layer.query(
        object_ids=[str(object_id)],
        out_fields="*",
        return_geometry=False,
        as_df=False
    )

    if not results.features:
        raise ValueError("Inspection record not found.")

    # Gets all submitted answers
    answers = results.features[0].attributes

    # Gets readable field labels for Javier
    field_labels = {
        field["name"]: field.get("alias", field["name"])
        for field in layer.properties.fields
    }

    # Organizes the inspection information for PDF generation
    inspection = {
        "form_type": form.title,
        "form_id": form.id,
        "object_id": object_id,
        "answers": answers,
        "field_labels": field_labels
    }

    return inspection


# Tests the retrieval function using one submitted inspection
if __name__ == "__main__":

    username = input("ArcGIS username: ")
    password = getpass("ArcGIS password: ")

    # Connects to ArcGIS Online
    gis = GIS("https://www.arcgis.com", username, password)

    # Asks which inspection to retrieve
    form_id = input("Survey123 Form Item ID: ").strip()
    object_id = int(input("Inspection ObjectID: "))

    inspection = get_inspection_for_pdf(
        gis, form_id, object_id
    )

    # Saves a JSON example for Javier
    output_folder = (
        Path(__file__).resolve().parent.parent / "data" / "pdf_inputs"
    )
    output_folder.mkdir(parents=True, exist_ok=True)

    output_path = output_folder / f"{form_id}_{object_id}.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(inspection, file, indent=4, default=str)

    print("\nInspection retrieved successfully!")
    print("Form:", inspection["form_type"])
    print("Fields retrieved:", len(inspection["answers"]))
    print("Saved to:", output_path)
