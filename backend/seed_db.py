import sqlite3
from pathlib import Path
DB = Path("data/mediassist.db")
DB.parent.mkdir(parents=True, exist_ok=True)
con = sqlite3.connect(DB)
cur = con.cursor()
cur.executescript("""
DROP TABLE IF EXISTS claims;
DROP TABLE IF EXISTS maintenance_tickets;
CREATE TABLE claims(
  claim_id TEXT PRIMARY KEY,
  patient_id TEXT,
  patient_name TEXT,
  department TEXT,
  claim_type TEXT,
  diagnosis_code TEXT,
  insurer TEXT,
  claimed_amount REAL,
  approved_amount REAL,
  status TEXT,
  submitted_date TEXT,
  resolved_date TEXT
);
CREATE TABLE maintenance_tickets(
  ticket_id TEXT PRIMARY KEY,
  equipment_name TEXT,
  equipment_id TEXT,
  category TEXT,
  campus TEXT,
  issue_type TEXT,
  fault_code TEXT,
  raised_by TEXT,
  raised_date TEXT,
  resolved_date TEXT,
  status TEXT,
  resolution_note TEXT
);
""")
claims = [
("CLM-2024-1000","PAT-51347","Kavya Pillai","nephrology","reimbursement","N17.9","New India Assurance",72700,None,"pending","2024-01-26",None),
("CLM-2024-1001","PAT-75435","Kavya Das","cardiology","cashless","I21.4","Bajaj Allianz",129900,None,"pending","2024-04-21",None),
("CLM-2024-1002","PAT-57447","Pari Naidu","neurology","cashless","I63.9","United India",91000,83200,"approved","2024-12-19","2024-12-28"),
("CLM-2024-1010","PAT-69177","Krishna Menon","orthopaedics","cashless","S72.0","Bajaj Allianz",212100,None,"escalated","2024-08-17",None),
("CLM-2024-1016","PAT-73653","Ramesh Nair","orthopaedics","reimbursement","M17.0","New India Assurance",188200,None,"escalated","2024-03-14",None),
("CLM-2024-1021","PAT-69929","Lakshmi Bose","general_medicine","reimbursement","A09","New India Assurance",20700,18000,"approved","2024-05-13","2024-05-25"),
("CLM-2024-1023","PAT-81200","Riya Acharya","cardiology","reimbursement","I50.0","Bajaj Allianz",102200,None,"rejected","2024-05-06","2024-05-25"),
("CLM-2024-1051","PAT-70952","Navya Mehta","cardiology","cashless","I21.4","HDFC Ergo",113700,None,"pending","2024-10-07",None),
]
tickets = [
("TKT-2024-2000","SterilPro 3000","EQ-HC-3588","sterilisation","MediAssist Hyderabad Central","preventive_maintenance",None,"Arjun Desai","2024-11-18",None,"in_progress",None),
("TKT-2024-2001","DriveFlow IP-200","EQ-HC-8484","infusion","MediAssist Hyderabad Central","sensor_failure","F-05","Riya Nair","2024-11-14","2024-11-26","resolved","Firmware/drug library updated, verified"),
("TKT-2024-2003","RadiPro MX-150","EQ-BOC-1803","radiology","MediAssist Bengaluru Onco Centre","sensor_failure","F-09","Naveen Chowdary","2024-01-19",None,"escalated",None),
("TKT-2024-2010","BM-500 Monitor","EQ-S-5295","monitoring","MediAssist Secunderabad","sensor_failure","E-12","Karthik Shetty","2024-11-24",None,"escalated",None),
("TKT-2024-2018","DriveFlow IP-200","EQ-PS-4475","infusion","MediAssist Pune Speciality","fault_reported","F-01","Naveen Sharma","2024-08-03",None,"open",None),
("TKT-2024-2029","DriveFlow IP-200","EQ-PS-2494","infusion","MediAssist Pune Speciality","preventive_maintenance",None,"Sai Reddy","2024-03-22","2024-03-30","resolved","Sensor recalibrated, within tolerance"),
]
cur.executemany("INSERT INTO claims VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", claims)
cur.executemany("INSERT INTO maintenance_tickets VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", tickets)
con.commit()
con.close()
print(f"Seeded {DB}")
