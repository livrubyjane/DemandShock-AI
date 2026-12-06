# Indian Retail Repository Comparison — DemandShock AI

**Date:** 2026-12-06  
**Purpose:** Evaluate two candidate GitHub repositories for potential reuse in DemandShock AI as an Indian retail/e-commerce demand forecasting and demand-shock monitoring platform.  
**Scope:** Inspection of repository metadata, READMEs, SQL schemas, Python source files, and notebooks without cloning, installing dependencies, or training models.

---

## Candidate Repositories Evaluated

1. **Repo 1:** [`irfan-mohamed/demand-intelligence-system`](https://github.com/irfan-mohamed/demand-intelligence-system)
2. **Repo 2:** [`AnishaRavichandran/Demand-Forecasting-of-Sales`](https://github.com/AnishaRavichandran/Demand-Forecasting-of-Sales)

---

## Executive Summary & Comparison Table

| Dimension | Repo 1: `irfan-mohamed/demand-intelligence-system` | Repo 2: `AnishaRavichandran/Demand-Forecasting-of-Sales` |
| :--- | :--- | :--- |
| **Indian Retail Context** | **Likely Indian e-grocery / quick-commerce schema** (`city_name`, `procured_quantity`, `total_weighted_landing_price`, INR-scale average price `87.17`, max discount `1500.00`). Source company/dataset origin is not cited. | **Likely Indian e-commerce marketplace schema** (`cms_vertical`, `darwin_tier`, `gmv`, INR `price_bucket` `0-100` / `300-500` / `500+`). Explicitly described as proprietary extracts (2020–2024). |
| **Dataset Included in Repo?** | **No.** `data/` is absent from the Git tree despite `README.md` listing `data/raw/products.csv`. Raw tables (`32,226` products, `46,706,387` sales rows) are missing. | **No.** Proprietary extracts (~56.1M + ~71.7M = ~127.8M rows) are explicitly excluded; notebooks reference local `Downloads/` paths. |
| **Product Names & Brands** | **In raw schema only** (`product_name`, `brand_name`, `manufacturer_name`, `l0/l1/l2_category`), **not in the repo**. Training features only use integer IDs (`product_id`, `l1_category_id`, `l2_category_id`). | **Dropped during preprocessing.** Raw files had `display_name` and `brand`, but `groupby()` aggregates only by category hierarchy (`analytic_*`, `cms_vertical`) and `price_bucket`. |
| **Forecasting Granularity** | **Product × Day** (national aggregate; `city_name` is excluded from `core_layer.sales_daily` and `ml_features`). | **Category Vertical × Price Bucket × Month** (monthly aggregation; ARIMA uses total monthly orders across all categories). |
| **Forecasting Algorithms** | **LightGBM Regressor** (3 quantile models: Q10, Q50, Q90 on `log1p(total_quantity)`) + category-level log-log `LinearRegression` for price elasticity + ABC-XYZ heuristic decision engine. | Notebook experiments: Linear Regression (raw, Ridge, PCA), Random Forest, XGBoost, LSTM (3-month window), and ARIMA(1,0,1). |
| **Trained Model Files Present?** | **Yes** (`models/demand_forecaster_q10.pkl`, `q50.pkl`, `q90.pkl`, `elasticity_model.pkl`). | **No.** Zero saved model artifacts in the repository. |
| **Usable Out of the Box?** | **No.** Inference in `api/main.py` queries a live PostgreSQL database (`feature_layer.ml_features`) that does not exist without the missing dataset; pickle files rely on unpinned Python 3.14 / `lightgbm` versions and integer `product_id`s with no product lookup table. | **No.** No artifacts, no data, no Python modules, and no API layer. |
| **Evaluation & Metrics** | Chronological 30-day holdout (`LightGBM Q50`): **MAE = 14.01**, **RMSE = 97.06**, **MAPE = 40.59%** (`models/demand_evaluation.csv`). No baseline comparison; elasticity `R²` measured in-sample. | Chronological 2024 test split (monthly `orders`): **LR+PCA** (`RMSE 18,258.79`, `MAE 2,364.25`, `R² 0.91`), **RF** (`MAE 2,238.34`, `R² 0.90`), **LSTM** (`R² 0.85`), **XGBoost** (`R² 0.70`). |
| **FastAPI Compatibility** | Has `api/main.py` (FastAPI + Pydantic), but routes (`/forecast/{product_id}`, `/recommendation/{product_id}`) and PostgreSQL dependency conflict with `API_CONTRACT.md` (`item_id`, `store_id`, `target_date`). | **None.** Jupyter notebooks only. |
| **SHAP & Demand Shock Ready?** | LightGBM supports `shap.TreeExplainer`, **but** has no SHAP code, no seasonal baseline, and no shock classification. | **No.** Best model was PCA + Linear Regression; XGBoost underperformed; no SHAP, baseline, or shock logic. |
| **License** | **None** (no `LICENSE` file; no explicit reuse rights). | **None** (no `LICENSE` file; no explicit reuse rights). |

---

## Detailed Evaluation

### 1. `irfan-mohamed/demand-intelligence-system`

#### 1.1 Dataset Source & Authenticity (Real vs. Synthetic)
- Neither `README.md` nor `notebooks/eda_on_raw_data.ipynb` discloses the public source or vendor of the dataset, and **no data files are committed** to the repository (`data/` does not exist in the Git tree).
- From `notebooks/eda_on_raw_data.ipynb` and `sql/01_staging/01_create_stage.sql`, the underlying schema contains:
  - `products.csv`: `32,226` rows (`product_id`, `product_name`, `unit`, `product_type`, `brand_name`, `manufacturer_name`, `l0_category`, `l1_category`, `l2_category`, and category IDs).
  - `sales.csv`: `46,706,387` transaction rows (`date_`, `city_name`, `order_id`, `cart_id`, `dim_customer_key`, `product_id`, `procured_quantity`, `unit_selling_price`, `total_discount_amount`, `total_weighted_landing_price`).
- The column naming (`procured_quantity`, `total_weighted_landing_price`, `city_name`, `l0/l1/l2_category`) and price scale (mean `unit_selling_price` = `87.17`, max `total_discount_amount` = `1500.00`) strongly resemble an Indian quick-commerce / e-grocery transaction extract, though actual sample rows (`product_name`, `brand_name`, `city_name`, date span) cannot be verified because raw data is absent and `sales.csv` EDA in the notebook relies on embedded screenshots.

#### 1.2 Product Names, Brands, Categories, Dates & Sales Quantities
- The **expected raw schema** includes `product_name`, `brand_name` (`30,788` non-null of `32,226`), `manufacturer_name` (`29,810` non-null), 3-level categories, `date_`, and `procured_quantity`.
- However, **none of that metadata is present in the repo**, and `sql/02_core/02_create_core.sql` aggregates sales to `(sale_date, product_id)` (dropping city/store grain for forecasting). `src/models/demand_forecaster.py` trains only on numeric IDs (`product_id`, `l1_category_id`, `l2_category_id`), not product names or brands.

#### 1.3 Forecasting Algorithms & Implementation
- **Demand forecaster (`src/models/demand_forecaster.py`)**: Trains three `lightgbm.LGBMRegressor` models (`objective="quantile"`, `alpha` in `{0.10, 0.50, 0.90}`) on `np.log1p(total_quantity)` with 17 features (`day_of_week`, `month`, `is_weekend`, `week_of_year`, `qty_lag1`, `qty_lag7`, `rolling_mean_7`, `rolling_std_7`, `avg_selling_price`, `discount_rate`, `has_discount`, `price_change_pct`, `product_avg_qty`, `product_id`, `l1_category_id`, `l2_category_id`, `product_age_days`).
- **Price elasticity (`src/models/elasticity_model.py`)**: Fits one `sklearn.linear_model.LinearRegression` per `l1_category_id` (`194` category models) on `log1p(total_quantity)` vs `log1p(avg_selling_price)`.
- **Decision engine (`src/decision_engine/decision_engine.py`)**: Computes safety stock, reorder point (`LEAD_TIME_DAYS = 5`), and urgency using ABC-XYZ multipliers.

#### 1.4 Trained Model Files & Usability
- **Committed artifacts** in `models/`: `demand_forecaster_q10.pkl` (3.54 MB), `demand_forecaster_q50.pkl` (3.63 MB), `demand_forecaster_q90.pkl` (3.59 MB), `elasticity_model.pkl` (109 KB), `demand_evaluation.csv`, and `elasticity_summary.csv`.
- **Why they are not directly usable**:
  1. `api/main.py` calls `get_latest_features(product_id)` which queries PostgreSQL (`feature_layer.ml_features`)—there is no standalone inference path without PostgreSQL and the missing dataset.
  2. Without `products.csv` and `sales.csv`, there is **no mapping from integer `product_id` to product names, brands, or categories**, and **no historical sales** to compute seasonal baselines, `/history`, or `/metadata`.
  3. Artifacts are raw Python `pickle` dumps (`__pycache__` indicates Python 3.14) with unpinned versions in `requirement.txt`, creating deserialization fragility.

#### 1.5 Dataset Availability
- **Unavailable.** Both `products.csv` and `sales.csv` (46.7M rows) must be supplied externally, and `run_pipeline.py` has the staging/core SQL scripts commented out.

#### 1.6 Evaluation Methodology & Reported Metrics
- **Split**: Last 30 days (`sale_date > max - 30 days`) held out as test data; no separate validation split and no seasonal-naive baseline.
- **Metrics (`models/demand_evaluation.csv`)**: `LightGBM Q50` achieved **MAE = 14.01**, **RMSE = 97.06**, **MAPE = 40.59%** (zero actuals replaced with `1` in MAPE denominator).
- **Methodological & code caveats**:
  - `avg_selling_price`, `discount_rate`, `has_discount`, and `price_change_pct` in `ml_features` come from the target date `sd` itself rather than lagged/pre-date inputs (though `total_quantity` lags/rollings properly use `1 PRECEDING`).
  - `feature_layer.abc_xyz` is computed across all dates (full-period leakage if used in `decision_engine.py`).
  - `elasticity_model.py` computes `R²` on the training set itself (mean `0.6530`, min `0.1207`, max `0.8996`).
  - `decision_engine.py` uses f-string SQL interpolation (`WHERE product_id = {product_id}`) and returns a Python `set` (`{"No Data For The Product ..."}`) on missing products.

#### 1.7 Dependencies, License & Architecture Compatibility
- **License**: **No `LICENSE` file** in the repository.
- **Dependencies (`requirement.txt`, unpinned)**: `fastapi`, `uvicorn`, `pydantic`, `numpy`, `pandas`, `scikit-learn`, `lightgbm`, `psycopg2-binary` (note: `config/config.py` imports `dotenv`, which is omitted from `requirement.txt`).
- **Compatibility with DemandShock AI**:
  - *Matches*: Python, FastAPI, Pydantic, tree-based forecasting (LightGBM supports `shap.TreeExplainer`, though our [ML_DESIGN.md](file:///d:/AIML%20EL/docs/ML_DESIGN.md) specifies XGBoost).
  - *Conflicts*: Hard PostgreSQL runtime coupling (vs. our deferred DB in [ML_BACKEND_PRD.md](file:///d:/AIML%20EL/docs/ML_BACKEND_PRD.md)), product-only grain (vs. `item_id` × `store_id` × `target_date`), incompatible routes/schemas relative to [API_CONTRACT.md](file:///d:/AIML%20EL/docs/API_CONTRACT.md), and no shock detection or SHAP modules.

#### 1.8 Reusable vs. Requires Modification
- **Reusable as reference**: Clean separation of `sql/`, `src/models/`, `src/decision_engine/`, `api/main.py`; SQL lag/rolling patterns; LightGBM quantile wrapper pattern.
- **Must be replaced or built new**: Dataset sourcing, feature/metadata pipeline (no PostgreSQL requirement unless opted into), `API_CONTRACT.md` endpoints, seasonal baseline, demand-shock classifier, SHAP explainability, and product-store grain support.

---

### 2. `AnishaRavichandran/Demand-Forecasting-of-Sales`

#### 2.1 Dataset Source & Authenticity (Real vs. Synthetic)
- Uses two proprietary online marketplace extracts (`dataset1.csv`: `56,118,563` rows; `dataset2csv.csv`: `71,731,038` rows; total ~127.8M rows, 2020–2024).
- Columns (`cms_vertical`, `darwin_tier`, `analytic_business_unit`, `analytic_super_category`, `analytic_category`, `analytic_vertical`, `price_bucket` in INR tiers `0-100` to `500+`, `gmv`, `display_name`, `seller_city`) match an Indian e-commerce marketplace schema. `README.md` explicitly states: *"The data is proprietary and is not included in this repository."*

#### 2.2 Product Names, Brands, Categories, Dates & Sales Quantities
- Raw extracts contained `display_name`, `brand`, `seller_id`, `seller_city`, `orders`, `units`, `gmv`, and `unit_creation_month` / `unit_creation_year`.
- **Crucially**, `DM-Data Collection and Preprocessing.ipynb` drops `display_name`, `brand`, `seller_id`, and `seller_city` immediately via `groupby()` and converts time to **monthly** (`YYYY-MM-01`). Thus the modeling pipeline operates only on **monthly category-vertical × price-bucket aggregates** (`~570k` final rows), with no SKU names, brands, stores, or daily dates.

#### 2.3 Forecasting Algorithms & Implementation
- Implemented purely across three Jupyter notebooks (no `.py` modules or inference scripts):
  - Linear Regression (raw, `StandardScaler` + `PCA(n_components=2)`, Ridge)
  - `RandomForestRegressor` (`n_estimators=100`)
  - `XGBRegressor` (`max_depth=3`, `learning_rate=0.10`, `n_estimators=300`)
  - Keras LSTM (3-month sequence window)
  - `ARIMA(1,0,1)` on total monthly orders summed across the entire marketplace
- ML models use only 6 features (`orders_lag_1`, `units_lag_1`, `gmv_lag_1`, `orders_ma_3`, `units_ma_3`, `gmv_ma_3`) to predict `orders`.

#### 2.4 Trained Model Files & Usability
- **None.** No `.pkl`, `.joblib`, `.json`, or `.h5` files exist in the repository.

#### 2.5 Dataset Availability
- **Unavailable.** Raw and intermediate CSVs (`dataset1.csv`, `dataset2csv.csv`, `processed_sales_data (1).csv`, `final_sales_data.csv`) are proprietary and absent.

#### 2.6 Evaluation Methodology & Reported Metrics
- Chronological split: `date < 2024-01-01` (train) vs `date >= 2024-01-01` (test).
- Reported 2024 test metrics on monthly segment `orders`:
  - **Linear Regression (PCA)**: RMSE = `18,258.79`, MAE = `2,364.25`, R² = `0.91` (`0.9111` in notebook output)
  - **Random Forest**: RMSE = `19,653.84`, MAE = `2,238.34`, R² = `0.90`
  - **LSTM**: RMSE = `24,118.21`, MAE = `3,991.56`, R² = `0.85`
  - **XGBoost**: RMSE = `33,661.77`, MAE = `2,697.07`, R² = `0.70`
  - **ARIMA(1,0,1)** (global monthly totals only): RMSE = `23,386,667.47`, MAE = `14,590,219.89`, R² = `-0.4`, MAPE = `11.99%`, SMAPE = `13.36%`
- Caveats: Very high MAPE (`190%`–`3749%` on segment models due to small/near-zero actuals); `README.md` notes models *"struggled with extreme sales spikes"* and lack external/calendar/price-change features. (Note: an unshifted `rolling(3)` bug in the first notebook was caught and fixed with `.shift(1)` in the third notebook.)

#### 2.7 Dependencies, License & Architecture Compatibility
- **License**: **No `LICENSE` file**.
- **Dependencies**: No `requirements.txt` (notebooks import `pandas`, `numpy`, `scikit-learn`, `xgboost`, `statsmodels`, `tensorflow`/`keras`, `matplotlib`, `seaborn`).
- **Compatibility**: **Not compatible.** No Python modules, no FastAPI service, no saved models, monthly category-level (not daily SKU-level) predictions, and no demand-shock or SHAP support.

#### 2.8 Reusable vs. Requires Modification
- Nothing is directly reusable as code or artifacts; only standard notebook ideas (e.g., verifying chronological monotonicity before splitting) could be referenced.

---

## Major Shared Limitations

1. **Missing Datasets in Both Repositories:** Neither repository contains the raw or processed sales data required to inspect real product names/brands, verify model predictions, compute historical baselines, or serve `/metadata` and `/history`.
2. **No Open-Source Licenses:** Neither repository has a `LICENSE` file, meaning reuse of code or `.pkl` weights is legally ambiguous without author permission.
3. **Granularity & Schema Mismatch:** DemandShock AI's [API_CONTRACT.md](file:///d:/AIML%20EL/docs/API_CONTRACT.md) and [ML_DESIGN.md](file:///d:/AIML%20EL/docs/ML_DESIGN.md) expect daily `item_id` × `store_id` forecasts, a separate seasonal baseline, demand-shock classification, and SHAP explanations—none of which exist out of the box in either repository.

---

## Recommendation

**Conclusion: Neither repository is suitable for direct reuse as DemandShock AI's forecasting engine or dataset source.**

- **`AnishaRavichandran/Demand-Forecasting-of-Sales` should be ruled out** (proprietary missing dataset, no saved models, no API, monthly-only category-level grain, drops product names and brands).
- **`irfan-mohamed/demand-intelligence-system` is structurally much better** (FastAPI + LightGBM + SQL feature design), **but its `.pkl` models cannot be reused safely or meaningfully** without the missing `products.csv` and `sales.csv` (or PostgreSQL dump), because you cannot resolve `product_id` to product names/brands, cannot generate baselines/history, and cannot reproduce or explain predictions cleanly.

### Suggested Next Step (Awaiting Your Approval)

Since reusing either repo's trained models is blocked by missing proprietary datasets, choose how you want to proceed before any implementation starts:

1. **Option A — Keep Walmart M5 (per current `/docs`) + Localized Display Mapping (Lowest risk, fastest):**  
   Build our clean `ml/` XGBoost + SHAP + shock pipeline on an M5 subset (`data/raw/`), and use `GET /metadata`'s `label` field to display readable product/store names while transparently disclosing that the underlying historical sales come from Walmart M5.
2. **Option B — Source a Real Public Indian Retail Daily Dataset First + Build Cleanly:**  
   Find and verify a publicly downloadable Indian retail/grocery daily time-series dataset (with `date`, `product_name`/`brand`, `store`/`city`, `quantity`, and ideally `price` over 1.5+ years), update `/docs` to match its schema, and adapt architectural patterns (e.g., quantile forecasting or FastAPI structure) cleanly in our own `ml/` and `backend/` modules.

**Please confirm how you would like to proceed.** No project files other than this report have been created or modified.
