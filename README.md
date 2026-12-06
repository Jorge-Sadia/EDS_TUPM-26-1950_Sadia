# Peak Shaving Discharge Analytics in Residential Smart Grids (GRD-04)

*Author:* Jorge Sadia (TUPM-26-1950)  
*Course:* Computer Programming 1 — Final Project (A.Y. 2026–2027)  
*Instructor:* Engr. Gilfred Allen M. Madrigal  
*Assigned Topic ID:* GRD-04 (Pillar 10: Smart Grid and Power Telemetry — Peak Shaving Discharge)

## Dataset Provenance & Unique Filter
- *Source:* Home Energy Management System (HEMS) Smart-Grid Telemetry Dataset (HEMS_dataset.csv, Kaggle / UCI Machine Learning Repository, 145,384 15-minute intervals).
- *Required Variables & Units:* total_demand_kW (kW), battery_discharge_power_kW (kW), battery_charge_power_kW (kW), battery_soc_kWh (kWh), grid_import_kW (kW), tou_price_per_kWh (INR/kWh), hour_of_day (0–23), is_weekend (0/1).
- *Unique Filter Rule:* Filtered to house_id == 1, weekday schedules (is_weekend == 0), and evening peak hours (hour_of_day 17–22), retaining *1,032* observations (0 missing, 0 duplicates).

## Local Setup & Launch Instructions
1. Clone the repository and enter the directory:
   
   git clone https://github.com
   cd EDS_TUPM-26-1950_Sadia
   
2. Create and activate a virtual environment:
   
   python -m venv .venv
   .venv\Scripts\activate
   
3. Install dependencies and launch the Flask app:
   
   pip install -r requirements.txt
   python app.py
   
4. Open http://127.0.0.1:5000, click *Sign Up* to create a researcher account, and *Sign In* to view the protected Research Dashboard, static graphs, and interactive Plotly animations.