# Smart Retail Inventory Assistant

## Project Overview

Smart Retail Inventory Assistant is a Python-based application that combines demand forecasting and inventory analytics to help retailers make better inventory management decisions.

The application analyses historical sales data, forecasts future demand, identifies potential inventory risks and generates replenishment recommendations.

The project uses the M5 Forecasting dataset for sales analysis and simulated inventory data for demonstrating inventory management functionality.

## Key Features

- Historical sales data analysis and visualisation.
- SKU-level demand segmentation.
- Demand forecasting using statistical and time-series models.
- Forecast performance evaluation and model selection.
- Inventory risk assessment.
- Replenishment quantity recommendations.
- Prioritisation of inventory-related actions.
- Interactive dashboard developed using Streamlit.
- CSV upload and basic data validation.

## Technologies Used

- Python
- Pandas
- NumPy
- Statsmodels
- Scikit-learn
- Matplotlib
- Streamlit

## Dataset

The project uses the M5 Forecasting dataset, which contains historical retail sales information.

For the initial prototype:
- 100 SKUs from the CA_1 store are selected.
- Historical daily sales data is used for demand forecasting.
- Inventory levels and supplier lead times are simulated.

## Project Setup

Clone the repository:

```bash
git clone <your-github-repository-url>
```

Navigate to the project directory:

```bash
cd smart-retail-inventory-assistant
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Running the Application

Run the Streamlit application:

```bash
streamlit run app_final.py
```

Upload the sales CSV and inventory CSV files through the application.

After successful validation, run the complete analysis to generate demand forecasts, inventory risk assessments and replenishment recommendations.

## Input Data Format

### Sales CSV

Required columns:

- date
- sku_id
- sales_qty

Optional column:

- store_id

### Inventory CSV

Required columns:

- sku_id
- on_hand_qty
- lead_time_days

Optional columns:

- store_id
- on_order_qty
- backorder_qty

## Project Outputs

The application generates:

- Demand segmentation results.
- Forecasting model performance metrics.
- Future demand forecasts.
- Inventory risk assessments.
- Replenishment recommendations.
- Prioritised inventory action queue.

## Important Note

The current project is a prototype developed for academic and internship purposes.

The inventory and supplier lead-time information used in the initial demonstration is simulated. The recommendations should be treated as decision-support outputs and not as actual purchase orders.

## Future Scope

The project can be further enhanced by incorporating:

- Actual retailer inventory data.
- Advanced intermittent-demand forecasting models.
- Improved inventory optimisation techniques.
- Multi-store inventory analysis.
- Cloud deployment and additional decision-support capabilities.

## Author

Md Wazir Ali

Autumn Internship Project  
IDEAS – Institute of Data Engineering, Analytics and Science Foundation  
ISI Kolkata
