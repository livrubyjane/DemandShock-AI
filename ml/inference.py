"""Inference service: loads artifacts ONCE and answers predict / explain / alerts / history / what-if.

Serving model:
  * features.parquet already holds, for every (product, city, date), features built ONLY from earlier days
    (+ calendar/festival/planned-sale info and the target day's planned price/discount).
  * Dates up to 2025-12-30 are BACKTESTS (actual sales exist; train/val rows are in-sample, test rows are held out).
  * 2025-12-31 is the one true forecast day (horizon 1); price/discount are carried forward from 2025-12-30.
No training happens here. ALL DATA IS SIMULATED.
"""
import json
from datetime import date as Date
import numpy as np
import pandas as pd
import xgboost
from .config import PROCESSED, MODELS, KEYS
from .data import load_products, load_cities
from .explain import ShapExplainer
from .shock import BASELINE_FEATURES, ShockThresholds, classify, deviation
from .intervals import apply_range
from .narrative import build_analysis
from .config import load_sim_config

EPOCH = pd.Timestamp("2000-01-01")
MIN_HISTORY = 28


class ServiceError(Exception):
    status = 400


class UnknownItem(ServiceError):
    status = 404


class UnknownStore(ServiceError):
    status = 404


class DateUnavailable(ServiceError):
    status = 404


class BadRequest(ServiceError):
    status = 422


def _f(v, nd=2):
    v = float(v)
    return None if not np.isfinite(v) else round(v, nd)


class DemandService:
    def __init__(self):
        self.cols = json.load(open(MODELS / "features.json"))
        self.bcols = json.load(open(MODELS / "baseline_features.json"))
        self.metrics = json.load(open(MODELS / "metrics.json"))
        self.model_version = self.metrics["model_version"]
        t = json.load(open(MODELS / "thresholds.json"))
        self.thr = ShockThresholds(**{k: t[k] for k in ShockThresholds.__dataclass_fields__})
        self.model = xgboost.XGBRegressor(); self.model.load_model(MODELS / "xgb_demand.json")
        self.bmodel = xgboost.XGBRegressor(); self.bmodel.load_model(MODELS / "xgb_baseline.json")
        self.explainer = ShapExplainer(self.model, self.cols)
        self.global_shap = json.load(open(MODELS / "shap_global.json")) if (MODELS / "shap_global.json").exists() else None
        # forecast ranges + accuracy summary (python3 -m ml.intervals); optional so older setups still start
        self.intervals = json.load(open(MODELS / "intervals.json")) if (MODELS / "intervals.json").exists() else None

        need = list(dict.fromkeys(self.cols + self.bcols + ["date", "split", "units_sold", "has_full_history",
                                                            "discount_pct", "selling_price"]))
        f = pd.read_parquet(PROCESSED / "features.parquet", columns=need)
        f = f.sort_values(["product_id", "city_id", "date"]).reset_index(drop=True)
        self.f = f
        self.day = (f["date"] - EPOCH).dt.days.values.astype(np.int32)
        grp = f.groupby(["product_id", "city_id"], sort=True)
        first = grp.head(1)
        self.series = {(int(p), int(c)): (int(i), int(n), int(d)) for p, c, i, n, d in zip(
            first.product_id, first.city_id, first.index, grp.size().values, self.day[first.index])}
        real = f[f.split != "future"]
        self.latest_data_date = real["date"].max().date()
        self.max_target = f["date"].max().date()
        self.min_date = f["date"].min().date()
        self.products = load_products().set_index("product_id")
        self.cities = load_cities().set_index("city_id")
        fk = list(load_sim_config()["festival_calendar"].items())
        self.fest_names = {i: v["name"] for i, (k, v) in enumerate(fk, start=1)}

    # ------------------------------------------------------------------ helpers
    def _ids(self, item_id: str, store_id: str) -> tuple[int, int]:
        try:
            pid = int(item_id)
        except (TypeError, ValueError):
            raise UnknownItem(f"Unknown item_id '{item_id}'.")
        if pid not in self.products.index:
            raise UnknownItem(f"Unknown item_id '{item_id}'. Valid ids are 1-{len(self.products)}.")
        try:
            cid = int(store_id)
        except (TypeError, ValueError):
            raise UnknownStore(f"Unknown store_id '{store_id}'.")
        if cid not in self.cities.index:
            raise UnknownStore(f"Unknown store_id '{store_id}'. Valid ids are 1-{len(self.cities)}.")
        return pid, cid

    def _row(self, pid: int, cid: int, d: Date) -> int:
        if (pid, cid) not in self.series:
            raise DateUnavailable(f"No data for item {pid} in store {cid}.")
        start, n, first_day = self.series[(pid, cid)]
        k = int((pd.Timestamp(d) - EPOCH).days) - first_day
        if d > self.max_target:
            raise DateUnavailable(f"target_date {d} is beyond the supported horizon: the latest forecastable date is "
                                  f"{self.max_target} (1 day after the last observed date {self.latest_data_date}).")
        if k < 0 or k >= n:
            raise DateUnavailable(f"No data for this item/store on {d} (series starts "
                                  f"{(EPOCH + pd.Timedelta(days=first_day)).date()}).")
        if k < MIN_HISTORY:
            raise DateUnavailable(f"Not enough history on {d}: forecasts need >= {MIN_HISTORY} prior days of sales "
                                  f"(first forecastable date for this series: "
                                  f"{(EPOCH + pd.Timedelta(days=first_day + MIN_HISTORY)).date()}).")
        return start + k

    def _score(self, X: pd.DataFrame) -> pd.DataFrame:
        fc = self.model.predict(X[self.cols]); bs = self.bmodel.predict(X[self.bcols])
        cover = X["inv_cover_days"].values
        dev, z = deviation(fc, bs)
        lab = classify(fc, bs, self.thr, cover)
        return pd.DataFrame({"forecast": fc, "baseline": bs, "dev_pct": dev, "z": z, "label": lab,
                             "stock_constrained": cover < self.thr.stock_cover_min}, index=X.index)

    def _meta(self, pid, cid):
        p, c = self.products.loc[pid], self.cities.loc[cid]
        return p, c

    # ----------------------------------------------------------------- endpoints
    def health(self) -> dict:
        return {"status": "ok", "model_loaded": True, "model_version": self.model_version,
                "latest_data_date": str(self.latest_data_date)}

    def _range(self, pred):
        """(lower, upper) likely range for forecasts, or (None, None) if intervals.json was not built."""
        if not self.intervals:
            return None, None
        lo, hi = apply_range(pred, self.intervals["ratios"])
        return np.round(lo, 1), np.round(hi, 1)

    def _analysis(self, X, s, pid: int, cid: int, d: Date, lo, hi, actual) -> dict:
        r = X.iloc[0]
        return build_analysis(
            product=str(self.products.loc[pid, "product_name"]), city=str(self.cities.loc[cid, "city_name"]), d=d,
            forecast=float(s.forecast), baseline=float(s.baseline), label=str(s.label), dev_pct=float(s.dev_pct),
            lower=lo, upper=hi, actual=actual, is_backtest=bool(str(r["split"]) != "future"),
            r={k: r[k] for k in ("discount_pct", "discount_roll_7", "sale_event_active", "fest_intensity", "fest_id",
                                 "fest_days_to_peak", "inv_cover_days", "lag_stockout_1", "roll_mean_7",
                                 "roll_mean_28", "roll_mean_56", "wd_mean_4w")},
            fest_names=self.fest_names)

    def accuracy(self) -> dict | None:
        iv = self.intervals
        if not iv:
            return None
        a = iv["accuracy_test"]
        return {"period": "test (Oct-Dec 2025, held out)", "range_coverage_pct": round(iv["coverage_test"] * 100, 1),
                "range_target_pct": 80.0,
                "wape_pct": {"product_city_day": round(a["product_city_day_wape"] * 100, 1),
                             "product_city_week": round(a["product_city_week_wape"] * 100, 1),
                             "city_category_day": round(a["city_category_day_wape"] * 100, 1),
                             "city_day": round(a["city_day_wape"] * 100, 1),
                             "network_day": round(a["network_day_wape"] * 100, 1)},
                "mae_improvement_vs_naive_pct": round(a["mae_improvement_vs_naive_pct"], 1),
                "note": "WAPE = total absolute error / total actual sales. Error shrinks when forecasts are added up "
                        "because day-to-day randomness cancels out."}

    def metadata(self) -> dict:
        prods = [{"item_id": str(i), "label": f"{r.product_name} — {r.brand}",
                  "category": f"{r.domain} / {r.category}", "domain": r.domain}
                 for i, r in self.products.iterrows()]
        stores = [{"store_id": str(i), "label": f"{r.city_name} ({r.city_tier})", "city_name": r.city_name}
                  for i, r in self.cities.iterrows()]
        return {"products": prods, "stores": stores, "supported_horizons": [1],
                "latest_data_date": str(self.latest_data_date), "max_target_date": str(self.max_target),
                "min_target_date": str((pd.Timestamp(self.min_date) + pd.Timedelta(days=MIN_HISTORY)).date()),
                "data_is_simulated": True, "accuracy": self.accuracy(),
                "disclosure": "All data is simulated. Brand names are real-market labels only."}

    def predict(self, item_id: str, store_id: str, d: Date) -> dict:
        pid, cid = self._ids(item_id, store_id)
        i = self._row(pid, cid, d)
        X = self.f.iloc[[i]]
        s = self._score(X).iloc[0]
        split = str(X["split"].iloc[0])
        actual = None if split == "future" else _f(X["units_sold"].iloc[0], 0)
        lo, hi = self._range(np.array([s.forecast]))
        return {"item_id": str(pid), "store_id": str(cid), "target_date": str(d),
                "predicted_units": _f(s.forecast),
                "lower_units": None if lo is None else float(lo[0]), "upper_units": None if hi is None else float(hi[0]), "baseline_units": _f(s.baseline),
                "deviation_units": _f(s.forecast - s.baseline), "deviation_pct": _f(s.dev_pct, 1),
                "shock_label": s.label, "threshold_rule": self.thr.rule_text(), "model_version": self.model_version,
                "z_score": _f(s.z), "data_split": split, "is_backtest": split != "future", "actual_units": actual,
                "stock_constrained": bool(s.stock_constrained), "simulated_data": True,
                "analysis": self._analysis(X, s, pid, cid, d, None if lo is None else float(lo[0]),
                                           None if hi is None else float(hi[0]), actual)}

    def explain(self, item_id: str, store_id: str, d: Date, top_k: int | None = 15) -> dict:
        pid, cid = self._ids(item_id, store_id)
        i = self._row(pid, cid, d)
        X = self.f.iloc[[i]]
        e = self.explainer.explain_row(X)
        sc = self._score(X).iloc[0]
        lo, hi = self._range(np.array([sc.forecast]))
        act = None if str(X["split"].iloc[0]) == "future" else _f(X["units_sold"].iloc[0], 0)
        analysis = self._analysis(X, sc, pid, cid, d, None if lo is None else float(lo[0]),
                                  None if hi is None else float(hi[0]), act)
        feats = e["features"]
        if top_k and len(feats) > top_k:
            rest = feats[top_k:]
            feats = feats[:top_k] + [{"feature": f"other ({len(rest)} features)", "value": None,
                                      "shap_value": float(sum(r["shap_value"] for r in rest)),
                                      "shap_log_value": float(sum(r["shap_log_value"] for r in rest)),
                                      "multiplier": float(np.exp(sum(r["shap_log_value"] for r in rest)))}]
        for r in feats:
            r["shap_value"] = round(r["shap_value"], 4); r["shap_log_value"] = round(r["shap_log_value"], 4)
            r["multiplier"] = round(r["multiplier"], 4)
        e.update({"features": feats, "base_value": round(e["base_value"], 4), "prediction": round(e["prediction"], 4),
                  "item_id": str(pid), "store_id": str(cid), "target_date": str(d), "simulated_data": True,
                  "analysis": analysis})
        return e

    def global_importance(self, top_k: int = 15) -> dict:
        if not self.global_shap:
            raise ServiceError("Global SHAP artifact not found; run `python -m ml.explain`.")
        g = self.global_shap
        return {"features": g["features"][:top_k], "sample": g["sample"], "note": g["note"],
                "base_value_units": g["base_value_units"]}

    def alerts(self, target_date: Date | None = None, store_id: str | None = None, category: str | None = None,
               shock_label: str | None = None, limit: int = 200) -> dict:
        d = target_date or self.max_target
        if d > self.max_target or d < pd.Timestamp(self.min_date).date() + pd.Timedelta(days=MIN_HISTORY):
            raise DateUnavailable(f"target_date {d} is outside the supported range "
                                  f"({self.metadata()['min_target_date']} to {self.max_target}).")
        dn = int((pd.Timestamp(d) - EPOCH).days)
        m = (self.day == dn) & self.f["has_full_history"].values
        if store_id:
            _, cid = self._ids("1", store_id)
            m &= self.f["city_id"].values == cid
        if category:
            pids = self.products[(self.products.domain == category) | (self.products.category == category) |
                                 ((self.products.domain + " / " + self.products.category) == category)].index
            if len(pids) == 0:
                raise BadRequest(f"Unknown category '{category}'.")
            m &= self.f["product_id"].isin(pids).values
        X = self.f[m]
        s = self._score(X)
        out = pd.concat([X[["product_id", "city_id"]], s], axis=1)
        # true counts over ALL scored series (before the alert list is filtered / truncated)
        label_counts = {k: int(v) for k, v in out.label.value_counts().items()}
        cat = (self.products["domain"] + " / " + self.products["category"])
        cc = out.assign(category=out.product_id.map(cat),
                        grp=np.where(out.label.str.endswith("SPIKE"), "spikes",
                                     np.where(out.label.str.endswith("DROP"), "drops", "normal")))
        category_counts = [{"category": k, **{g: int(n) for g, n in sub.grp.value_counts().items()}}
                           for k, sub in cc.groupby("category")]
        for c in category_counts:
            for g in ("spikes", "drops", "normal"):
                c.setdefault(g, 0)
        out = out[out.label != "NORMAL"] if not shock_label else out[out.label == shock_label]
        out = out.assign(az=out.z.abs()).sort_values("az", ascending=False).head(limit)
        items = [{"item_id": str(int(r.product_id)), "store_id": str(int(r.city_id)), "target_date": str(d),
                  "predicted_units": _f(r.forecast), "baseline_units": _f(r.baseline), "deviation_pct": _f(r.dev_pct, 1),
                  "shock_label": r.label, "z_score": _f(r.z)} for r in out.itertuples()]
        return {"items": items, "target_date": str(d), "total_scored": int(m.sum()), "returned": len(items),
                "label_counts": label_counts, "category_counts": category_counts,
                "is_backtest": bool(d <= self.latest_data_date), "simulated_data": True,
                "threshold_rule": self.thr.rule_text()}

    def history(self, item_id: str, store_id: str, start: Date, end: Date) -> dict:
        pid, cid = self._ids(item_id, store_id)
        if end < start:
            raise BadRequest("end_date must be on or after start_date.")
        if (pid, cid) not in self.series:
            raise DateUnavailable("No data for this item/store.")
        i0, n, fd = self.series[(pid, cid)]
        a = max(int((pd.Timestamp(start) - EPOCH).days) - fd, 0)
        b = min(int((pd.Timestamp(end) - EPOCH).days) - fd, n - 1)
        if b < a:
            raise DateUnavailable("No data in the requested range for this item/store.")
        X = self.f.iloc[i0 + a: i0 + b + 1]
        ok = X["has_full_history"].values
        pred = np.full(len(X), np.nan)
        if ok.any():
            pred[ok] = self.model.predict(X.loc[ok, self.cols])
        lo, hi = self._range(np.nan_to_num(pred, nan=0.0))
        pts = [{"date": str(dt.date()), "actual_units": None if sp == "future" else _f(u, 0),
                "predicted_units": _f(p), "data_split": sp,
                "lower_units": None if (lo is None or np.isnan(p)) else float(lo[k]),
                "upper_units": None if (hi is None or np.isnan(p)) else float(hi[k])}
               for k, (dt, u, p, sp) in enumerate(zip(X["date"], X["units_sold"], pred, X["split"]))]
        return {"points": pts, "simulated_data": True,
                "note": "Predicted values on train/val dates are in-sample; only 'test' dates are held-out backtests."}

    def aggregate(self, store_id: str | None = None, domain: str | None = None,
                  start: Date | None = None, end: Date | None = None) -> dict:
        """Daily totals (forecast vs actual) summed over all products, optionally for one city and/or product domain."""
        end = end or self.max_target
        start = start or (pd.Timestamp(end) - pd.Timedelta(days=29)).date()
        if end < start:
            raise BadRequest("end_date must be on or after start_date.")
        if (end - start).days > 90:
            raise BadRequest("The window can be at most 91 days.")
        d0, d1 = (pd.Timestamp(start) - EPOCH).days, (pd.Timestamp(end) - EPOCH).days
        m = (self.day >= d0) & (self.day <= d1) & self.f["has_full_history"].values
        scope = []
        if store_id:
            _, cid = self._ids("1", store_id)
            m &= self.f["city_id"].values == cid
            scope.append(str(self.cities.loc[cid, "city_name"]))
        if domain:
            pids = self.products[self.products.domain == domain].index
            if len(pids) == 0:
                raise BadRequest(f"Unknown domain '{domain}'.")
            m &= self.f["product_id"].isin(pids).values
            scope.append(domain)
        X = self.f[m]
        if X.empty:
            raise DateUnavailable("No data in the requested range.")
        df = pd.DataFrame({"date": X["date"].values, "actual": X["units_sold"].values,
                           "pred": self.model.predict(X[self.cols]), "split": X["split"].values})
        g = df.groupby("date").agg(actual=("actual", lambda s: s.sum(min_count=1)), pred=("pred", "sum"),
                                   split=("split", "first"), series=("pred", "size")).reset_index()
        pts = [{"date": str(r.date.date()), "actual_units": _f(r.actual, 0) if pd.notna(r.actual) else None,
                "predicted_units": _f(r.pred, 0), "data_split": str(r.split)} for r in g.itertuples()]
        done = g.dropna(subset=["actual"])
        wape = float((done.pred - done.actual).abs().sum() / done.actual.sum() * 100) if len(done) else None
        return {"points": pts, "scope": " / ".join(scope) if scope else "All stores, all products",
                "series_count": int(g.series.max()), "wape_pct": None if wape is None else round(wape, 1),
                "simulated_data": True,
                "note": "Totals add up every product in scope. Rows before 2025-07 were used for training (in-sample)."}

    def highlights(self) -> dict:
        """Business snapshot for the Overview tiles: last day's sales, best-selling category, low-stock count."""
        last = (pd.Timestamp(self.latest_data_date) - EPOCH).days
        prev = last - 1
        full = self.f["has_full_history"].values
        out = {"last_date": str(self.latest_data_date), "forecast_date": str(self.max_target)}
        la = self.f[(self.day == last)]
        out["last_day_units"] = _f(la["units_sold"].sum(), 0)
        out["previous_day_units"] = _f(self.f[self.day == prev]["units_sold"].sum(), 0)
        cat = (self.products["domain"] + " / " + self.products["category"])
        by = la.groupby(la["product_id"].map(cat))["units_sold"].sum().sort_values(ascending=False)
        if len(by):
            out["top_category"] = str(by.index[0])
            out["top_category_units"] = _f(by.iloc[0], 0)
            out["top_category_share_pct"] = round(float(by.iloc[0] / by.sum() * 100), 1)
        fut = self.f[(self.day == last + 1) & full]
        cover = fut["inv_cover_days"].astype(float)
        out["low_stock_count"] = int((cover < 1).sum())
        out["series_count"] = int(len(fut))
        return out

    # --------------------------------------------------------------------- what-if
    def what_if(self, item_id: str, store_id: str, d: Date, overrides: dict) -> dict:
        pid, cid = self._ids(item_id, store_id)
        i = self._row(pid, cid, d)
        X = self.f.iloc[[i]].copy()
        base_disc = float(X["discount_pct"].iloc[0]); base_sale = int(X["sale_event_active"].iloc[0])
        base_price = float(X["selling_price"].iloc[0])
        unknown = set(overrides) - {"discount_pct", "sale_event_active"}
        if unknown:
            raise BadRequest(f"Unsupported override(s): {sorted(unknown)}. Supported: discount_pct, sale_event_active.")
        disc = float(overrides.get("discount_pct", base_disc)); sale = int(overrides.get("sale_event_active", base_sale))
        if not (0 <= disc <= 70):
            raise BadRequest("discount_pct must be between 0 and 70.")
        if sale not in (0, 1):
            raise BadRequest("sale_event_active must be 0 or 1.")
        list_price = base_price / max(1 - base_disc / 100.0, 1e-6)
        new_price = round(list_price * (1 - disc / 100.0), 2)
        base_s = self._score(X).iloc[0]
        Y = X.copy()
        Y["discount_pct"] = disc; Y["selling_price"] = new_price; Y["sale_event_active"] = sale
        Y["price_to_base_log"] = np.log1p(new_price) - X["base_price_log"].iloc[0]
        Y["discount_change"] = disc - X["lag_discount_1"].iloc[0]
        Y["price_change_pct"] = (new_price - X["lag_price_1"].iloc[0]) / max(X["lag_price_1"].iloc[0], 0.01)
        sc = self._score(Y).iloc[0]
        delta = sc.forecast - base_s.forecast
        return {"item_id": str(pid), "store_id": str(cid), "target_date": str(d),
                "baseline_prediction": _f(base_s.forecast), "scenario_prediction": _f(sc.forecast),
                "delta_units": _f(delta), "delta_pct": _f(delta / max(base_s.forecast, 1e-6) * 100, 1),
                "baseline_shock_label": base_s.label, "scenario_shock_label": sc.label,
                "supported_features": [
                    {"key": "discount_pct", "label": "Discount (%)", "type": "number", "min": 0, "max": 70, "step": 1,
                     "unit": "%", "baseline_value": round(base_disc, 1)},
                    {"key": "sale_event_active", "label": "Planned sale event active", "type": "boolean",
                     "baseline_value": base_sale}],
                "unsupported_features": [
                    {"key": "festival_timing", "label": "Festival calendar", "reason": "Fixed calendar input; not a decision variable."},
                    {"key": "lag_features", "label": "Recent sales history", "reason": "Observed history cannot be changed."},
                    {"key": "inventory", "label": "Inventory / stock", "reason": "Lagged context; the model does not simulate replenishment."}],
                "scenario_note": ("This is what the model predicts with your changes. It is not a causal estimate: it uses patterns "
                                  "learned from simulated data and does not prove that a discount would cause this change in sales."),
                "scenario_price": new_price, "simulated_data": True}
