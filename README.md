# ⚡ Oman Electricity Market – Spot Market Data Pipeline & Dashboard

## 📌 Overview
This project implements an automated data pipeline and interactive dashboard for analyzing spot market data from the Oman Electricity Market (OEMO).  
It addresses challenges related to manual data downloads, fragmented datasets, and lack of continuous analytics.

The solution automates ingestion, cleaning, storage, and visualization of electricity market price data using **Python**, **Delta Lake**, and **Streamlit**.

---

## 🎯 Objectives
- Automate ingestion of historical and market price datasets
- Standardize and clean raw OEMO data
- Store processed data in scalable, ACID-compliant Delta tables
- Visualize pricing trends, comparisons, and deviations via an interactive dashboard

---

## 📊 Data Sources
Data is sourced from the official OEMO Market Data portal:

- Ex-Ante Aggregate Pool Price
- Ex-Post Indicative Aggregate Pool Price
- Ex-Post Confirmed Aggregate Pool Price
- Ex-Ante System Marginal Price (SMP)
- Ex-Post Indicative SMP
- Ex-Post Confirmed SMP

> Note: Some datasets are subject to OEMO portal availability.  
> The pipeline is designed to be extensible when additional datasets become accessible.

---

## 🏗️ Architecture

**Pipeline Flow:**

---

## 🧹 Data Processing
- Automatic header detection
- Timestamp construction and normalization (GMT+4 – Asia/Muscat)
- Forward-fill handling of missing values
- Standardized column naming
- Deduplication based on timestamps
- ACID-compliant storage using Delta Lake

---

## 📈 Dashboard Features
Built using **Streamlit**, the dashboard provides:

- 📌 Dataset selection (Ex-Ante / Ex-Post Indicative / Ex-Post Confirmed)
- 📅 Date range filtering
- 📊 KPI summary cards (avg / min / max / volatility)
- 🔄 Aggregate Pool Price vs SMP comparison
- 📉 Ex-Ante vs Ex-Post price deviation analysis
- 📈 Rolling average trend smoothing
- ⬇️ CSV export functionality

---

## 🚀 How to Run

### 1️⃣ Install dependencies

pip install -r requirements.txt


