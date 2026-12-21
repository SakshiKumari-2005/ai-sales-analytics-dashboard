# PulseBI: AI-Powered Sales Analytics Dashboard

An interactive business intelligence dashboard built with **Python and Streamlit** that turns raw sales data into actionable insights. It tracks key business metrics, forecasts future sales, segments customers and generates automated business insights.

##Screenshots
<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/82c640ba-a294-412c-8ee4-ea43056f0182" />
<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/c1c63a99-c7d1-474b-a1b2-3ae9ad52280e" />
<img width="1449" height="873" alt="image" src="https://github.com/user-attachments/assets/85835eef-90d7-4e9a-8212-ab04a08a2030" />
<img width="1492" height="923" alt="image" src="https://github.com/user-attachments/assets/e4accdf2-3bfd-459e-9cbd-daa0c341997e" />




## Features

- **Overview Dashboard:** KPIs for revenue, profit, orders, customers, average order value, profit margin and sales growth
- **Sales Analysis:** revenue and profit trends over time
- **Product Performance:** category and product-wise analysis
- **Customer Analytics:** customer segmentation using K-Means clustering
- **Regional Analysis:** region-wise sales performance
- **Sales Forecasting:** machine learning based sales forecast
- **Business Insights:** automatically generated insights from the data
- **Dataset Management:** upload your own CSV, auto-detect columns and clean messy data
- Interactive filters (date range, category, region, segment, payment method)
- Light and Dark mode
- Export data to Excel, SQLite and a PDF executive report

## Tech Stack

Python, Pandas, NumPy, Streamlit, Plotly, Scikit-learn, SQLite

## Project Structure

```
ai-sales-analytics-dashboard/
├── app.py              # Main Streamlit app
├── requirements.txt    # Dependencies
├── data/               # Sample dataset and database
├── src/                # Core logic (analytics, ML models, charts, insights)
├── views/              # Dashboard pages
└── tests/              # Pipeline tests
```

## How to Run

1. Clone the repository
```bash
git clone https://github.com/SakshiKumari-2005/ai-sales-analytics-dashboard.git
cd ai-sales-analytics-dashboard
```

2. Install dependencies
```bash
pip install -r requirements.txt
```

3. Run the app
```bash
python -m streamlit run app.py
```

The app opens at `http://localhost:8501`.

## Author

**Sakshi Kumari**
B.Tech CSE (Data Science), SGT University
GitHub: [SakshiKumari-2005](https://github.com/SakshiKumari-2005)
