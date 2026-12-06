"""SHAP explanations (shap.TreeExplainer) for the XGBoost demand model.

The model uses a Poisson objective (log link), so exact SHAP values live in LOG space:
    prediction = exp(base_log + sum_i shap_log_i)
For display in units/day we rescale all contributions of one prediction by a single positive factor
    s = (prediction - exp(base_log)) / sum_i shap_log_i  (= mean slope of exp between base and output)
so that  base_units + sum_i units_i = prediction  exactly, with signs preserved. This is a presentation
convention; the exact attributions are the log-space values. SHAP attributes model output; it is NOT causal.
The saved model contains only trees up to the best early-stopping iteration, so predict() and SHAP agree.
XGBoost's native TreeSHAP (pred_contribs) is used as an independent cross-check.
"""
import json
import numpy as np
import pandas as pd
import shap
import xgboost
from .config import PROCESSED, MODELS

NOTE = ("SHAP attributes model output; it does not establish causality. Values are computed in log space "
        "(Poisson model: prediction = base x product of feature multipliers); unit contributions rescale the log "
        "values by one positive factor so that base + contributions = prediction.")


class ShapExplainer:
    def __init__(self, model: xgboost.XGBRegressor, feature_cols: list[str]):
        self.cols = feature_cols
        self.model = model
        self.booster = model.get_booster()
        self.explainer = shap.TreeExplainer(self.booster)
        # Base value (log space) taken from XGBoost's own bias term: shap's expected_value differs by ~0.014 for
        # this Poisson model (base_score handling), which would break exact additivity. SHAP values are identical.
        self.base_log = None

    def _bias(self, X: pd.DataFrame) -> float:
        return float(self.booster.predict(xgboost.DMatrix(X[self.cols].head(1)), pred_contribs=True)[0, -1])

    def shap_log(self, X: pd.DataFrame) -> np.ndarray:
        if self.base_log is None:
            self.base_log = self._bias(X)
        return np.asarray(self.explainer.shap_values(X[self.cols]))

    def crosscheck_native(self, X: pd.DataFrame) -> float:
        """Max abs difference (log space) between shap.TreeExplainer and XGBoost native pred_contribs."""
        c = self.booster.predict(xgboost.DMatrix(X[self.cols]), pred_contribs=True)
        return float(np.abs(c[:, :-1] - self.shap_log(X)).max())

    @staticmethod
    def to_units(base_log: float, sv: np.ndarray) -> np.ndarray:
        tot = sv.sum(axis=1, keepdims=True)
        pred = np.exp(base_log + tot)
        base = np.exp(base_log)
        with np.errstate(divide="ignore", invalid="ignore"):
            scale = np.where(np.abs(tot) > 1e-9, (pred - base) / tot, base)  # limit of the slope as tot->0 is exp(base)
        return sv * scale

    def explain_row(self, X: pd.DataFrame, top_k: int | None = None) -> dict:
        sv = self.shap_log(X)
        units = self.to_units(self.base_log, sv)[0]
        pred = float(np.exp(self.base_log + sv[0].sum()))
        feats = [{"feature": c, "value": _num(X.iloc[0][c]), "shap_value": float(u), "shap_log_value": float(l),
                  "multiplier": float(np.exp(l))} for c, u, l in zip(self.cols, units, sv[0])]
        feats.sort(key=lambda d: abs(d["shap_value"]), reverse=True)
        if top_k:
            feats = feats[:top_k]
        return {"base_value": float(np.exp(self.base_log)), "base_value_log": self.base_log, "prediction": pred,
                "features": feats, "output_scale": "log (Poisson link); shap_value rescaled to units/day",
                "explanation_note": NOTE}


def _num(v):
    v = float(v)
    return None if np.isnan(v) else round(v, 4)


def build_global(n_sample: int = 4000, seed: int = 20240101) -> dict:
    model = xgboost.XGBRegressor(); model.load_model(MODELS / "xgb_demand.json")
    cols = json.load(open(MODELS / "features.json"))
    f = pd.read_parquet(PROCESSED / "features.parquet")
    f = f[(f.split == "val") & f.has_full_history].sample(n_sample, random_state=seed)
    ex = ShapExplainer(model, cols)
    sv = ex.shap_log(f)
    units = ex.to_units(ex.base_log, sv)
    pred = np.exp(ex.base_log + sv.sum(axis=1))
    err = float(np.abs(pred - model.predict(f[cols])).max())
    xcheck = ex.crosscheck_native(f.head(300))
    imp = sorted(({"feature": c, "mean_abs_shap": float(np.abs(units[:, i]).mean()),
                   "mean_abs_shap_log": float(np.abs(sv[:, i]).mean())} for i, c in enumerate(cols)),
                 key=lambda d: d["mean_abs_shap"], reverse=True)
    out = {"sample": {"split": "val", "n": int(len(f)), "seed": seed, "filter": "has_full_history"},
           "additivity_max_abs_error_vs_model_predict": err, "max_abs_log_diff_vs_native_treeshap": xcheck, "base_value_units": float(np.exp(ex.base_log)),
           "features": imp, "note": NOTE}
    (MODELS / "shap_global.json").write_text(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    o = build_global()
    print("additivity max err (units):", o["additivity_max_abs_error_vs_model_predict"], "| vs native TreeSHAP (log):", o["max_abs_log_diff_vs_native_treeshap"])
    for d in o["features"][:12]:
        print(f"{d['feature']:22s} {d['mean_abs_shap']:.3f} (log {d['mean_abs_shap_log']:.3f})")
