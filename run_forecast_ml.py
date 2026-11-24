import os
import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "retail_database.db")
FIG_DIR = os.path.join(BASE_DIR, "reports", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

print("--- Starting ML Sales Forecasting Baseline ---")
conn = sqlite3.connect(DB_PATH)
df = pd.read_sql_query("SELECT InvoiceDate, Revenue FROM transactions", conn)
conn.close()

df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
# Aggregate by week for rich temporal granularity (54 weeks)
weekly = df.set_index("InvoiceDate").resample("W-MON")["Revenue"].sum().reset_index()
weekly.columns = ["WeekDate", "Revenue"]
# Exclude incomplete final week if negligible
weekly = weekly.iloc[:-1].copy()

# Feature engineering: Lags and Rolling statistics
weekly["Lag_1"] = weekly["Revenue"].shift(1)
weekly["Lag_2"] = weekly["Revenue"].shift(2)
weekly["Lag_3"] = weekly["Revenue"].shift(3)
weekly["Rolling_Mean_4"] = weekly["Revenue"].shift(1).rolling(4).mean()
weekly["WeekOfYear"] = weekly["WeekDate"].dt.isocalendar().week
weekly = weekly.dropna().reset_index(drop=True)

# Train/Test Split (Chronological, last 10 weeks as test)
test_size = 10
train = weekly.iloc[:-test_size].copy()
test = weekly.iloc[-test_size:].copy()

features = ["Lag_1", "Lag_2", "Lag_3", "Rolling_Mean_4", "WeekOfYear"]
X_train, y_train = train[features], train["Revenue"]
X_test, y_test = test[features], test["Revenue"]

# 1. Naive Baseline (Persistence: Predict last week's revenue)
naive_pred = test["Lag_1"]
naive_mae = mean_absolute_error(y_test, naive_pred)
naive_rmse = root_mean_squared_error(y_test, naive_pred)
naive_mape = np.mean(np.abs((y_test - naive_pred) / y_test)) * 100

# 2. Linear Regression with Regularization (Ridge)
ridge = Ridge(alpha=1.0)
ridge.fit(X_train, y_train)
ridge_pred = ridge.predict(X_test)
ridge_mae = mean_absolute_error(y_test, ridge_pred)
ridge_rmse = root_mean_squared_error(y_test, ridge_pred)
ridge_mape = np.mean(np.abs((y_test - ridge_pred) / y_test)) * 100

# 3. Random Forest Regressor
rf = RandomForestRegressor(n_estimators=100, random_state=42)
rf.fit(X_train, y_train)
rf_pred = rf.predict(X_test)
rf_mae = mean_absolute_error(y_test, rf_pred)
rf_rmse = root_mean_squared_error(y_test, rf_pred)
rf_mape = np.mean(np.abs((y_test - rf_pred) / y_test)) * 100

results_df = pd.DataFrame([
    {"Model": "Naive Baseline (Persistence)", "MAE (£)": naive_mae, "RMSE (£)": naive_rmse, "MAPE (%)": naive_mape},
    {"Model": "Ridge Regression (Lagged Features)", "MAE (£)": ridge_mae, "RMSE (£)": ridge_rmse, "MAPE (%)": ridge_mape},
    {"Model": "Random Forest Regressor (ML)", "MAE (£)": rf_mae, "RMSE (£)": rf_rmse, "MAPE (%)": rf_mape}
])

print("\n--- ML Sales Forecast Evaluation Results ---")
print(results_df.round(2).to_string(index=False))

# Plot actual vs predicted
plt.figure(figsize=(11, 5))
plt.plot(test["WeekDate"], y_test, marker="o", label="Actual Revenue (£)", color="black", linewidth=2.5)
plt.plot(test["WeekDate"], naive_pred, marker="s", linestyle="--", label=f"Naive Baseline (MAE: £{naive_mae:,.0f})", color="#e74c3c")
plt.plot(test["WeekDate"], rf_pred, marker="^", linestyle="-.", label=f"Random Forest ML (MAE: £{rf_mae:,.0f})", color="#27ae60")
plt.title("Weekly Revenue Forecast: ML Model vs Naive Baseline (Holdout Test Period)", fontsize=13, weight="bold")
plt.xlabel("Week Date", fontsize=11)
plt.ylabel("Weekly Revenue (£)", fontsize=11)
plt.legend()
plt.tight_layout()
fig_path = os.path.join(FIG_DIR, "ml_forecast_comparison.png")
plt.savefig(fig_path, dpi=200)
plt.close()
print(f"Saved forecast visual comparison to: {fig_path}")

# Save results table to CSV
results_csv = os.path.join(BASE_DIR, "reports", "ml_forecast_metrics.csv")
results_df.to_csv(results_csv, index=False)
print("--- ML Sales Forecasting Baseline Completed Successfully ---")
