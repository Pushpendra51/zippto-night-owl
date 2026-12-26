# Zippto Night Owl
### Are Late-Night Orders Making or Losing Money?

An AI-assisted Business Intelligence and Unit Economics Analytics Platform that investigates whether late-night food delivery operations are profitable, identifies the drivers of profitability, and provides data-driven recommendations for business decisions.

## 📌 Project Overview

Zippto Night Owl analyzes late-night food delivery operations between **12:00 AM and 4:00 AM IST** to evaluate their financial performance compared with daytime operations.

The project combines data cleaning, SQL analytics, unit economics, experiment evaluation, and an interactive Streamlit dashboard to help business stakeholders make informed decisions.

## 🎯 Business Objectives

- Evaluate the profitability of late-night orders.
- Compare night and day order performance.
- Analyze revenue, discounts, refunds, rider costs, and packaging costs.
- Identify cities with poor late-night contribution margins.
- Evaluate the impact of free-delivery experiments.
- Recommend strategies to improve profitability.

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Analysis | Pandas, NumPy |
| Database & Queries | SQL |
| Visualization | Plotly |
| Dashboard | Streamlit |
| Statistical Analysis | Python statistical libraries |
| Version Control | Git & GitHub |

## 📊 Key Findings

- Late-night orders accounted for **16.89%** of delivered orders after launch.
- Night contribution margin after allocated store costs was **-₹24.36 per order**.
- Daytime contribution margin was **₹94.88 per order**.
- Hyderabad had the most negative late-night contribution per order at **-₹54.67**.
- Late-night repeat customer rate was **85.72%**.
- The free-delivery experiment increased night orders per assigned user by **14.85%**, but reduced contribution per user.

**Business takeaway:** Increasing late-night order volume alone does not guarantee profitability. Targeted promotions, minimum basket thresholds, and city-level cost optimization should be evaluated.

## 📈 Interactive Dashboard

Explore the interactive Streamlit dashboard:

👉 https://zippto-night-0wl.streamlit.app/

Dashboard sections include:
- Overview
- Unit Economics
- City Performance
- Experiment Analysis
- Order-Level Exploration and CSV Export

## 📄 Final Project Report

The complete project report includes data cleaning methodology, unit economics, 12 business questions, experiment analysis, dashboard documentation, CFO recommendations, AI judgment, and SQL queries.

👉 [View Final Project Report (PDF)](reports/Zippto_Night_Owl_Report.pdf)

## 📁 Project Structure

```text
Zippto-Night-Owl/
│
├── dashboard/
│   └── app.py
│
├── data/
│   ├── raw/
│   └── processed/
│
├── reports/
│   ├── Zippto_Night_Owl_Report.pdf
│   ├── ai_judgment.md
│   ├── business_answers.md
│   ├── cfo_decision_memo.md
│   ├── cleaning_report.json
│   └── data_quality_audit.json
│
├── sql/
├── src/
├── requirements.txt
└── README.md
```

## ⚙️ Run Locally

**1. Clone the repository**

```bash
git clone https://github.com/Pushpendra51/zippto-night-owl.git
cd zippto-night-owl
```

**2. Create a virtual environment**

```bash
python -m venv .venv
```

**3. Activate the environment**

Windows:

```bash
.venv\Scripts\activate
```

**4. Install dependencies**

```bash
pip install -r requirements.txt
```

**5. Run the dashboard**

```bash
streamlit run dashboard/app.py
```

Open the local URL displayed in your terminal.

*Note: The required project data files must be available in their expected locations.*

## 👨‍💻 Author

**Pushpendra**  
B.Tech Computer Science and Engineering

GitHub: [Pushpendra51](https://github.com/Pushpendra51)

Portfolio: [Personal Portfolio](https://pushpendraportfolio.vercel.app/)

---

⭐ If you find this project interesting, consider starring the repository.

**Project:** Zippto Night Owl – AI-Assisted Business Intelligence and Unit Economics Analytics Platform.