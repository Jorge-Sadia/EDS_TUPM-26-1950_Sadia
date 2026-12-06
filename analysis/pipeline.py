import json, os, time
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import plotly.express as px

REQUIRED_COLS = [
    'house_id', 'timestamp', 'hour_of_day', 'is_weekend',
    'total_demand_kW', 'battery_soc_kWh', 'battery_charge_power_kW',
    'battery_discharge_power_kW', 'grid_import_kW', 'tou_price_per_kWh'
]

def load_and_standardize(csv_path="data/HEMS_dataset.csv"):
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Dataset not found at {csv_path}")
    df = pd.read_csv(csv_path)
    missing_cols = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    raw_rows = len(df)
    df['timestamp'] = pd.to_datetime(df['timestamp'], dayfirst=True, errors='coerce')
    for col in ['total_demand_kW', 'battery_soc_kWh', 'battery_charge_power_kW', 'battery_discharge_power_kW', 'grid_import_kW', 'tou_price_per_kWh']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    return df, raw_rows

def filter_and_clean(df):
    sub = df[(df['house_id'] == 1) & (df['is_weekend'] == 0) & (df['hour_of_day'].between(17, 22))].copy()
    filtered_rows = len(sub)
    before_na = len(sub)
    sub = sub.dropna(subset=REQUIRED_COLS)
    missing_dropped = before_na - len(sub)
    before_dup = len(sub)
    sub = sub.drop_duplicates(subset=['house_id', 'timestamp'])
    dups_dropped = before_dup - len(sub)
    if len(sub) < 10:
        raise ValueError("Insufficient observations remaining after filtering.")
    sub['operating_mode'] = np.where(sub['battery_discharge_power_kW'] > 0, 'Active Discharge', 'Standby / Charge')
    keep_cols = ['house_id', 'timestamp', 'hour_of_day', 'total_demand_kW', 'battery_discharge_power_kW', 'battery_charge_power_kW', 'battery_soc_kWh', 'grid_import_kW', 'tou_price_per_kWh', 'operating_mode']
    return sub[keep_cols].reset_index(drop=True), filtered_rows, missing_dropped, dups_dropped

def compute_statistics(sub):
    variables = [
        ('total_demand_kW', 'Total Demand (kW)'),
        ('battery_discharge_power_kW', 'Battery Discharge Power (kW)'),
        ('battery_soc_kWh', 'Battery SoC (kWh)'),
        ('grid_import_kW', 'Grid Import Power (kW)')
    ]
    rows = []
    for col, label in variables:
        arr = sub[col].to_numpy(dtype=float)
        q25, q75 = np.percentile(arr, [25, 75])
        iqr = q75 - q25
        outliers = int(np.sum((arr < q25 - 1.5 * iqr) | (arr > q75 + 1.5 * iqr)))
        rows.append({
            'Variable': label, 'Count': len(arr),
            'Mean': round(float(np.mean(arr)), 4),
            'Median': round(float(np.median(arr)), 4),
            'Sample_SD': round(float(np.std(arr, ddof=1)), 4),
            'Variance': round(float(np.var(arr, ddof=1)), 4),
            'IQR': round(float(iqr), 4),
            'Skewness': round(float(stats.skew(arr, bias=False)), 4),
            'Outliers_IQR': outliers
        })
    r_val, p_val = stats.pearsonr(sub['total_demand_kW'].to_numpy(), sub['battery_discharge_power_kW'].to_numpy())
    grp = sub.groupby('operating_mode')[['total_demand_kW', 'battery_discharge_power_kW', 'battery_soc_kWh', 'grid_import_kW']].agg(['count', 'mean', 'median', 'std']).round(4)
    return pd.DataFrame(rows), grp, round(float(r_val), 4), round(float(p_val), 6)

def generate_visualizations(sub):
    os.makedirs("outputs/static", exist_ok=True)
    os.makedirs("outputs/animations", exist_ok=True)

    plt.figure(figsize=(7, 4.5))
    for mode, color in [('Active Discharge', '#10b981'), ('Standby / Charge', '#0284c7')]:
        m_df = sub[sub['operating_mode'] == mode]
        plt.scatter(m_df['total_demand_kW'], m_df['battery_discharge_power_kW'], alpha=0.5, label=mode, color=color, s=16)
    plt.title("GRD-04: Total Demand vs. Battery Discharge Power (House 1 Peak)")
    plt.xlabel("Total Household Demand (kW)")
    plt.ylabel("Battery Discharge Power (kW)")
    plt.legend()
    plt.tight_layout()
    plt.savefig("outputs/static/fig1_scatter.png", dpi=150)
    plt.close()

    plt.figure(figsize=(7, 4.5))
    modes = ['Active Discharge', 'Standby / Charge']
    box_data = [sub[sub['operating_mode'] == m]['total_demand_kW'].to_numpy() for m in modes if len(sub[sub['operating_mode'] == m]) > 0]
    box_labels = [m for m in modes if len(sub[sub['operating_mode'] == m]) > 0]
    plt.boxplot(box_data, tick_labels=box_labels)
    plt.title("GRD-04: Household Demand Distribution by Battery Operating Mode")
    plt.ylabel("Total Household Demand (kW)")
    plt.tight_layout()
    plt.savefig("outputs/static/fig2_boxplot.png", dpi=150)
    plt.close()

    plt.figure(figsize=(7, 4.5))
    plt.hist(sub['battery_soc_kWh'].to_numpy(), bins=25, color='#0ea5e9', edgecolor='black', alpha=0.8)
    plt.title("GRD-04: Distribution of Battery State of Charge (kWh)")
    plt.xlabel("Battery State of Charge (kWh)")
    plt.ylabel("Frequency (15-min Intervals)")
    plt.tight_layout()
    plt.savefig("outputs/static/fig3_hist.png", dpi=150)
    plt.close()

    sample_anim = sub.head(1500).sort_values('hour_of_day')
    fig1 = px.scatter(
        sample_anim, x='total_demand_kW', y='battery_discharge_power_kW', color='operating_mode',
        animation_frame='hour_of_day', range_x=[0, sub['total_demand_kW'].max() * 1.05],
        range_y=[-0.2, sub['battery_discharge_power_kW'].max() * 1.1],
        title="Animation 1: Household Demand vs. Battery Discharge Across Peak Hours (17-22)"
    )
    fig1.write_html("outputs/animations/anim1_hourly.html", include_plotlyjs='cdn')

    fig2 = px.histogram(
        sample_anim, x='battery_soc_kWh', color='operating_mode', animation_frame='operating_mode',
        nbins=20, range_x=[0, sub['battery_soc_kWh'].max() * 1.05],
        title="Animation 2: Battery State of Charge (kWh) by Operating Mode"
    )
    fig2.write_html("outputs/animations/anim2_modes.html", include_plotlyjs='cdn')

def run_full_pipeline():
    t0 = time.perf_counter()
    df_std, raw_rows = load_and_standardize("data/HEMS_dataset.csv")
    sub, filtered_rows, missing_dropped, dups_dropped = filter_and_clean(df_std)
    stats_df, grp_df, r_val, p_val = compute_statistics(sub)
    generate_visualizations(sub)
    os.makedirs("outputs/tables", exist_ok=True)
    sub.to_csv("data/cleaned_grd04_subset.csv", index=False)
    stats_df.to_csv("outputs/tables/descriptive_stats.csv", index=False)
    grp_df.to_csv("outputs/tables/group_comparison.csv")
    summary = {
        "raw_rows": int(raw_rows), "filtered_rows": int(filtered_rows), "final_rows": int(len(sub)),
        "missing_dropped": int(missing_dropped), "dups_dropped": int(dups_dropped),
        "pearson_r": r_val, "pearson_p": p_val, "runtime_sec": round(time.perf_counter() - t0, 3)
    }
    with open("outputs/tables/summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return summary, stats_df, grp_df, sub
