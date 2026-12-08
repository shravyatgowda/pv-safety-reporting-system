"""Build SIMPLIFIED E2B(R3)-style XML for cases and validate mandatory fields.

IMPORTANT: this is an educational approximation. It does NOT implement the
official ICH E2B(R3) HL7 schema and must not be used for real submissions.
It demonstrates structured-field validation logic only.
"""
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "pv.db"
OUT = ROOT / "output" / "reports"
XML_DIR = ROOT / "data" / "processed" / "xml_samples"

REQUIRED_PATHS = [  # simplified analogues of E2B(R3) mandatory elements
    "safetyreport/receiptdate", "safetyreport/serious",
    "safetyreport/primarysourcecountry", "patient/age", "patient/sex",
    "reaction/reactionmeddracode", "drug/medicinalproduct",
]

def case_to_xml(case, events, product):
    root = ET.Element("ichicsr")
    sr = ET.SubElement(root, "safetyreport")
    ET.SubElement(sr, "id").text = case["case_id"]
    for tag, key in [("receiptdate", "receipt_date"), ("serious", "seriousness"),
                     ("primarysourcecountry", "reporter_country")]:
        v = case[key]
        if pd.notna(v): ET.SubElement(sr, tag).text = str(v)
    p = ET.SubElement(root, "patient")
    if pd.notna(case["patient_age"]): ET.SubElement(p, "age").text = str(int(case["patient_age"]))
    if pd.notna(case["patient_sex"]): ET.SubElement(p, "sex").text = case["patient_sex"]
    for e in events.itertuples():
        r = ET.SubElement(root, "reaction")
        ET.SubElement(r, "reactionmeddracode").text = str(e.llt_code)
    d = ET.SubElement(root, "drug")
    if product: ET.SubElement(d, "medicinalproduct").text = product
    return root

def validate_xml(root, valid_llt):
    errs = []
    for path in REQUIRED_PATHS:
        if root.find(f".//{path.split('/')[-1]}") is None:
            errs.append(f"missing element: {path}")
    for el in root.iter("reactionmeddracode"):
        if int(el.text) not in valid_llt:
            errs.append(f"invalid dictionary code: {el.text}")
    return errs

def main():
    XML_DIR.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    case = pd.read_sql("SELECT * FROM ae_case", con)
    ev = pd.read_sql("SELECT * FROM ae_event", con)
    prod = dict(pd.read_sql("SELECT product_id, product_name FROM product", con).values)
    valid = set(pd.read_sql("SELECT llt_code FROM meddra_mock", con)["llt_code"])
    results, written = [], 0
    for c in case.to_dict("records"):
        events = ev[ev["case_id"] == c["case_id"]]
        root = case_to_xml(c, events, prod.get(c["product_id"]))
        errs = validate_xml(root, valid)
        results.append({"case_id": c["case_id"], "xml_valid": not errs, "errors": "; ".join(errs)})
        if written < 25:
            ET.indent(root); ET.ElementTree(root).write(XML_DIR / f"{c['case_id']}.xml",
                                                         encoding="utf-8", xml_declaration=True)
            written += 1
    df = pd.DataFrame(results); df.to_csv(OUT / "xml_validation_results.csv", index=False)
    print(f"XML validated: {len(df)} cases, {int(df.xml_valid.sum())} valid, "
          f"{int((~df.xml_valid).sum())} failed")

if __name__ == "__main__":
    main()
