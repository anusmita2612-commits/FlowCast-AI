from __future__ import annotations

import json
import hashlib
import random
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.tree import DecisionTreeRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import confusion_matrix, f1_score, mean_absolute_error, mean_squared_error, precision_recall_curve, roc_auc_score, roc_curve
from sklearn.preprocessing import StandardScaler
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from xgboost import XGBRegressor

from pipeline.graph import build_graph

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "traffic_sensor_log.csv"
MODEL_DIR = PROJECT_ROOT / "models"
REPORT_PATH = PROJECT_ROOT / "reports" / "model_benchmark.md"
TRAIN_END = pd.Timestamp("2025-03-31 23:30:00")
TEST_START = pd.Timestamp("2025-05-01 00:00:00")
WINDOW = 12
SEED = 17

FEATURE_COLUMNS = ["traffic_volume", "avg_speed", "occupancy", "vc_ratio", "hour_sin", "hour_cos", "dow_sin", "dow_cos"]
CONGESTION_LABELS = ["Free-flow", "Moderate", "Heavy", "Severe"]


class SequenceModel(nn.Module):
    def __init__(self, feature_count: int, hidden_size: int = 32, adjacency: np.ndarray | None = None):
        super().__init__()
        self.graph = adjacency is not None
        if adjacency is not None:
            normalized_adjacency = np.asarray(adjacency, dtype=np.float32).copy()
            np.fill_diagonal(normalized_adjacency, 0.0)
            degree = normalized_adjacency.sum(axis=1, keepdims=True)
            normalized_adjacency /= np.where(degree == 0.0, 1.0, degree)
            adjacency_tensor = torch.as_tensor(normalized_adjacency, dtype=torch.float32)
        else:
            adjacency_tensor = torch.empty(0)
        self.register_buffer("adjacency", adjacency_tensor)
        self.encoder = nn.GRU(feature_count * (2 if self.graph else 1), hidden_size, batch_first=True)
        self.volume_head = nn.Linear(hidden_size, 1)
        self.congestion_head = nn.Linear(hidden_size, len(CONGESTION_LABELS))
        self.accident_head = nn.Linear(hidden_size, 1)

    def forward(self, inputs: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        batch, steps, roads, features = inputs.shape
        if self.graph:
            neighbor_features = torch.einsum("ij,btjf->btif", self.adjacency, inputs)
            inputs = torch.cat([inputs, neighbor_features], dim=-1)
        encoded, _ = self.encoder(inputs.permute(0, 2, 1, 3).reshape(batch * roads, steps, -1))
        final = encoded[:, -1]
        volume = self.volume_head(final).reshape(batch, roads)
        congestion = self.congestion_head(final).reshape(batch, roads, len(CONGESTION_LABELS))
        accident = self.accident_head(final).reshape(batch, roads)
        return volume, congestion, accident


def _prepare_data(path: Path = RAW_PATH) -> dict[str, Any]:
    raw = pd.read_csv(path)
    raw["timestamp"] = pd.to_datetime(raw["date"].astype(str) + " " + raw["time"].astype(str), errors="coerce")
    raw = raw.dropna(subset=["timestamp", "road_id"]).drop_duplicates(["road_id", "timestamp"], keep="last")
    roads = raw[["road_id", "road_name", "latitude", "longitude", "road_capacity"]].drop_duplicates("road_id").sort_values("road_id").reset_index(drop=True)
    timestamps = pd.date_range(raw["timestamp"].min().ceil("30min"), raw["timestamp"].max().floor("30min"), freq="30min")
    volume = np.full((len(timestamps), len(roads)), np.nan, dtype=np.float32)
    speed = np.full_like(volume, np.nan)
    occupancy = np.full_like(volume, np.nan)
    capacity = np.empty(len(roads), dtype=np.float32)
    accident = np.full((len(timestamps), len(roads)), np.nan, dtype=np.float32)
    congestion = np.full((len(timestamps), len(roads)), "", dtype=object)

    for road_index, road in roads.iterrows():
        segment = raw.loc[raw["road_id"] == road["road_id"]].set_index("timestamp").sort_index()
        aligned = segment.reindex(timestamps)
        volume[:, road_index] = pd.to_numeric(aligned["traffic_volume"], errors="coerce").to_numpy(dtype=np.float32)
        speed[:, road_index] = pd.to_numeric(aligned["avg_speed"], errors="coerce").to_numpy(dtype=np.float32)
        occupancy[:, road_index] = pd.to_numeric(aligned["occupancy"], errors="coerce").to_numpy(dtype=np.float32)
        accident[:, road_index] = pd.to_numeric(aligned["accident_count"], errors="coerce").to_numpy(dtype=np.float32)
        congestion[:, road_index] = aligned["congestion_level"].fillna("").astype(str).to_numpy()
        capacity[road_index] = float(road["road_capacity"])

    # Inputs are causal: only carry the most recent past observation forward.
    for values in (volume, speed, occupancy):
        for road_index in range(values.shape[1]):
            values[:, road_index] = pd.Series(values[:, road_index]).ffill().to_numpy(dtype=np.float32)
    volume = np.where(np.isfinite(volume), volume, 0.0).astype(np.float32)
    speed = np.where(np.isfinite(speed), speed, 0.0).astype(np.float32)
    occupancy = np.where(np.isfinite(occupancy), occupancy, 0.0).astype(np.float32)
    vc_ratio = volume / np.maximum(capacity[None, :] / 2.0, 1.0)

    hour = timestamps.hour.to_numpy(dtype=np.float32)[:, None]
    weekday = timestamps.dayofweek.to_numpy(dtype=np.float32)[:, None]
    hour_sin = np.broadcast_to(np.sin(2 * np.pi * hour / 24), volume.shape)
    hour_cos = np.broadcast_to(np.cos(2 * np.pi * hour / 24), volume.shape)
    dow_sin = np.broadcast_to(np.sin(2 * np.pi * weekday / 7), volume.shape)
    dow_cos = np.broadcast_to(np.cos(2 * np.pi * weekday / 7), volume.shape)
    features = np.stack([volume, speed, occupancy, vc_ratio, hour_sin, hour_cos, dow_sin, dow_cos], axis=-1)

    next_volume = np.roll(volume, -1, axis=0)
    next_accident = np.roll(accident, -1, axis=0)
    next_congestion = np.roll(congestion, -1, axis=0)
    next_time = timestamps + pd.Timedelta(minutes=30)
    observed_volume = raw.pivot_table(
        index="timestamp", columns="road_id", values="traffic_volume", aggfunc="last"
    ).reindex(index=timestamps, columns=roads["road_id"].tolist()).to_numpy(dtype=float)
    target_valid = np.isfinite(np.roll(observed_volume, -1, axis=0))
    target_valid[-1, :] = False
    accident_valid = np.isfinite(next_accident)
    accident_target = (np.nan_to_num(next_accident, nan=0.0) > 0).astype(np.float32)
    accident_valid[-1, :] = False
    congestion_map = {label: index for index, label in enumerate(CONGESTION_LABELS)}
    congestion_target = np.vectorize(lambda label: congestion_map.get(str(label).strip(), -1), otypes=[np.int64])(next_congestion)
    congestion_valid = congestion_target >= 0
    congestion_target = np.maximum(congestion_target, 0)
    congestion_valid[-1, :] = False
    return {
        "roads": roads,
        "timestamps": timestamps,
        "features": features,
        "volume_target": next_volume.astype(np.float32),
        "congestion_target": congestion_target,
        "accident_target": accident_target,
        "volume_valid": target_valid,
        "congestion_valid": congestion_valid,
        "accident_valid": accident_valid,
        "target_timestamps": next_time,
    }


def _metrics(actual: np.ndarray, predicted: np.ndarray, congestion_actual: np.ndarray, congestion_predicted: np.ndarray, accident_actual: np.ndarray, accident_score: np.ndarray) -> dict[str, float | int | None]:
    volume_mask = np.isfinite(actual)
    volume_actual = actual[volume_mask]
    volume_predicted = predicted[volume_mask]
    positive_actual = volume_actual > 0
    mape = float(np.mean(np.abs((volume_actual[positive_actual] - volume_predicted[positive_actual]) / volume_actual[positive_actual])) * 100.0) if positive_actual.any() else None
    congestion_mask = congestion_actual >= 0
    accident_mask = np.isfinite(accident_actual)
    auc: float | None = None
    if accident_mask.any() and np.unique(accident_actual[accident_mask]).size == 2:
        auc = float(roc_auc_score(accident_actual[accident_mask], accident_score[accident_mask]))
    return {
        "volume_samples": int(volume_mask.sum()),
        "volume_rmse": float(mean_squared_error(volume_actual, volume_predicted) ** 0.5),
        "volume_mae": float(mean_absolute_error(volume_actual, volume_predicted)),
        "volume_mape_pct": mape,
        "congestion_samples": int(congestion_mask.sum()),
        "congestion_macro_f1": float(f1_score(congestion_actual[congestion_mask], congestion_predicted[congestion_mask], labels=range(4), average="macro", zero_division=0)) if congestion_mask.any() else None,
        "accident_samples": int(accident_mask.sum()),
        "accident_positives": int(accident_actual[accident_mask].sum()),
        "accident_roc_auc": auc,
    }


def _evaluation_details(
    congestion_actual: np.ndarray,
    congestion_predicted: np.ndarray,
    accident_actual: np.ndarray,
    accident_score: np.ndarray,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "congestion_labels": CONGESTION_LABELS,
        "congestion_confusion_matrix": confusion_matrix(congestion_actual, congestion_predicted, labels=range(4)).tolist() if len(congestion_actual) else [],
        "accident_confusion_matrix_at_0_5": confusion_matrix(accident_actual, accident_score >= 0.5, labels=[0, 1]).tolist() if len(accident_actual) else [],
        "accident_roc_curve": {"fpr": [], "tpr": []},
        "accident_precision_recall_curve": {"recall": [], "precision": []},
    }
    if len(accident_actual) and np.unique(accident_actual).size == 2:
        false_positive_rate, true_positive_rate, _ = roc_curve(accident_actual, accident_score)
        precision, recall, _ = precision_recall_curve(accident_actual, accident_score)
        roc_indices = np.linspace(0, len(false_positive_rate) - 1, min(500, len(false_positive_rate)), dtype=int)
        pr_indices = np.linspace(0, len(recall) - 1, min(500, len(recall)), dtype=int)
        result["accident_roc_curve"] = {"fpr": false_positive_rate[roc_indices].tolist(), "tpr": true_positive_rate[roc_indices].tolist()}
        result["accident_precision_recall_curve"] = {"recall": recall[pr_indices].tolist(), "precision": precision[pr_indices].tolist()}
    return result


def _fit_neural(model: SequenceModel, train_x: np.ndarray, train_y: dict[str, np.ndarray], valid_x: np.ndarray, epochs: int = 24, artifact_path: Path | None = None) -> dict[str, np.ndarray]:
    torch.manual_seed(SEED)
    torch.set_num_threads(2)
    model.train()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.003)
    x_tensor = torch.from_numpy(train_x)
    volume_values = train_y["volume"][train_y["volume_mask"]]
    volume_mean = float(volume_values.mean())
    volume_scale = max(float(volume_values.std()), 1.0)
    y_volume = torch.from_numpy((train_y["volume"] - volume_mean) / volume_scale)
    y_congestion = torch.from_numpy(train_y["congestion"])
    y_accident = torch.from_numpy(train_y["accident"])
    v_mask = torch.from_numpy(train_y["volume_mask"])
    c_mask = torch.from_numpy(train_y["congestion_mask"])
    a_mask = torch.from_numpy(train_y["accident_mask"])
    loader = DataLoader(TensorDataset(x_tensor, y_volume, y_congestion, y_accident, v_mask, c_mask, a_mask), batch_size=64, shuffle=True)
    positive = float(y_accident[a_mask].sum())
    negative = max(float(a_mask.sum()) - positive, 1.0)
    positive_weight = torch.tensor(min(negative / max(positive, 1.0), 30.0))

    for _ in range(epochs):
        for batch in loader:
            inputs, volume, congestion, accident, vm, cm, am = batch
            predicted_volume, predicted_congestion, predicted_accident = model(inputs)
            volume_loss = ((predicted_volume - volume).square() * vm).sum() / vm.sum().clamp_min(1)
            congestion_loss = nn.functional.cross_entropy(predicted_congestion[cm], congestion[cm]) if cm.any() else volume_loss * 0
            accident_loss_all = nn.functional.binary_cross_entropy_with_logits(predicted_accident, accident, reduction="none", pos_weight=positive_weight)
            accident_loss = (accident_loss_all * am).sum() / am.sum().clamp_min(1)
            loss = volume_loss + congestion_loss + accident_loss
            optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

    model.eval()
    with torch.no_grad():
        predictions = [model(torch.from_numpy(valid_x[start : start + 64])) for start in range(0, len(valid_x), 64)]
    if artifact_path is not None:
        torch.save({"state_dict": model.state_dict(), "volume_mean": volume_mean, "volume_scale": volume_scale}, artifact_path)
    return {
        "volume": torch.cat([item[0] for item in predictions]).numpy() * volume_scale + volume_mean,
        "congestion": torch.cat([item[1] for item in predictions]).argmax(dim=-1).numpy(),
        "accident": torch.cat([item[2] for item in predictions]).sigmoid().numpy(),
        "volume_mean": np.asarray(volume_mean),
        "volume_scale": np.asarray(volume_scale),
    }


def run_benchmark(path: Path = RAW_PATH, epochs: int = 12) -> dict[str, Any]:
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    data = _prepare_data(path)
    timestamps = data["timestamps"]
    target_timestamps = data["target_timestamps"]
    train_rows = np.asarray(target_timestamps <= TRAIN_END)
    test_rows = np.asarray(target_timestamps >= TEST_START)
    features = data["features"]
    scaler = StandardScaler().fit(features[np.asarray(timestamps <= TRAIN_END)].reshape(-1, features.shape[-1]))
    scaled = scaler.transform(features.reshape(-1, features.shape[-1])).reshape(features.shape).astype(np.float32)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(scaler, MODEL_DIR / "feature_scaler.joblib")

    classical_x = scaled[:-1].reshape(-1, scaled.shape[-1])
    target_volume = data["volume_target"][:-1].reshape(-1)
    target_congestion = data["congestion_target"][:-1].reshape(-1)
    target_accident = data["accident_target"][:-1].reshape(-1)
    volume_mask = data["volume_valid"][:-1].reshape(-1) & np.repeat(train_rows[:-1], len(data["roads"]))
    congestion_mask = data["congestion_valid"][:-1].reshape(-1) & np.repeat(train_rows[:-1], len(data["roads"]))
    accident_mask = data["accident_valid"][:-1].reshape(-1) & np.repeat(train_rows[:-1], len(data["roads"]))
    test_flat_mask = np.repeat(test_rows[:-1], len(data["roads"]))
    test_congestion_mask = test_flat_mask & data["congestion_valid"][:-1].reshape(-1)
    test_accident_mask = test_flat_mask & data["accident_valid"][:-1].reshape(-1)

    models: dict[str, dict[str, Any]] = {}
    evaluation_details: dict[str, dict[str, Any]] = {}
    training_indices = np.flatnonzero(volume_mask)
    if len(training_indices) > 50000:
        training_indices = np.random.default_rng(SEED).choice(training_indices, 50000, replace=False)
    volume_model = HistGradientBoostingRegressor(max_iter=100, max_leaf_nodes=15, l2_regularization=1.0, random_state=SEED)
    volume_model.fit(classical_x[training_indices], target_volume[training_indices])
    test_volume_mask = test_flat_mask & data["volume_valid"][:-1].reshape(-1)
    pred_volume = volume_model.predict(classical_x)
    congestion_model = HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=15, l2_regularization=1.0, random_state=SEED)
    congestion_model.fit(classical_x[congestion_mask], target_congestion[congestion_mask])
    accident_model = HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=15, l2_regularization=1.0, random_state=SEED)
    accident_model.fit(classical_x[accident_mask], target_accident[accident_mask].astype(int))
    linear_model = LinearRegression().fit(classical_x[training_indices], target_volume[training_indices])
    decision_tree = DecisionTreeRegressor(max_depth=14, min_samples_leaf=8, random_state=SEED).fit(classical_x[training_indices], target_volume[training_indices])
    random_forest = RandomForestRegressor(n_estimators=100, max_depth=18, min_samples_leaf=4, max_features=0.8, n_jobs=2, random_state=SEED).fit(classical_x[training_indices], target_volume[training_indices])
    xgboost_model = XGBRegressor(n_estimators=250, max_depth=7, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, reg_lambda=2.0, objective="reg:squarederror", tree_method="hist", n_jobs=2, random_state=SEED)
    xgboost_model.fit(classical_x[training_indices], target_volume[training_indices], verbose=False)
    persistence_prediction = classical_x[:, 0] * scaler.scale_[0] + scaler.mean_[0]
    hist_accident_scores = accident_model.predict_proba(classical_x[test_accident_mask])[:, 1]
    hist_congestion_predictions = congestion_model.predict(classical_x[test_congestion_mask])
    models["hist_gradient_boosting"] = _metrics(
        target_volume[test_volume_mask], pred_volume[test_volume_mask],
        target_congestion[test_congestion_mask], hist_congestion_predictions,
        target_accident[test_accident_mask], hist_accident_scores,
    )
    evaluation_details["hist_gradient_boosting"] = _evaluation_details(target_congestion[test_congestion_mask], hist_congestion_predictions, target_accident[test_accident_mask], hist_accident_scores)
    models["linear_regression"] = _metrics(
        target_volume[test_volume_mask], linear_model.predict(classical_x[test_volume_mask]),
        np.array([], dtype=int), np.array([], dtype=int), np.array([], dtype=int), np.array([], dtype=float),
    )
    models["persistence"] = _metrics(
        target_volume[test_volume_mask], persistence_prediction[test_volume_mask],
        np.array([], dtype=int), np.array([], dtype=int), np.array([], dtype=int), np.array([], dtype=float),
    )
    models["decision_tree"] = _metrics(target_volume[test_volume_mask], decision_tree.predict(classical_x[test_volume_mask]), np.array([], dtype=int), np.array([], dtype=int), np.array([], dtype=int), np.array([], dtype=float))
    models["random_forest"] = _metrics(target_volume[test_volume_mask], random_forest.predict(classical_x[test_volume_mask]), np.array([], dtype=int), np.array([], dtype=int), np.array([], dtype=int), np.array([], dtype=float))
    models["xgboost"] = _metrics(target_volume[test_volume_mask], xgboost_model.predict(classical_x[test_volume_mask]), np.array([], dtype=int), np.array([], dtype=int), np.array([], dtype=int), np.array([], dtype=float))
    classical_models = {"volume": volume_model, "congestion": congestion_model, "accident": accident_model, "linear_volume": linear_model, "decision_tree": decision_tree, "random_forest": random_forest, "xgboost": xgboost_model}
    joblib.dump(classical_models, MODEL_DIR / "classical_models.joblib")

    input_windows = np.stack([scaled[index - WINDOW : index] for index in range(WINDOW, len(timestamps))]).astype(np.float32)
    neural_train_rows = train_rows[WINDOW - 1 : -1]
    neural_test_rows = test_rows[WINDOW - 1 : -1]
    yvolume = data["volume_target"][WINDOW - 1 : -1]
    ycongestion = data["congestion_target"][WINDOW - 1 : -1]
    yaccident = data["accident_target"][WINDOW - 1 : -1]
    yv_mask = data["volume_valid"][WINDOW - 1 : -1]
    yc_mask = data["congestion_valid"][WINDOW - 1 : -1]
    ya_mask = data["accident_valid"][WINDOW - 1 : -1]
    train_indices = np.flatnonzero(neural_train_rows)
    test_indices = np.flatnonzero(neural_test_rows)
    if len(train_indices) > 7000:
        train_indices = np.random.default_rng(SEED).choice(train_indices, 7000, replace=False)
    neural_train_x = input_windows[train_indices]
    neural_train_y = {
        "volume": yvolume[train_indices], "congestion": ycongestion[train_indices], "accident": yaccident[train_indices],
        "volume_mask": yv_mask[train_indices], "congestion_mask": yc_mask[train_indices], "accident_mask": ya_mask[train_indices],
    }
    neural_test_x = input_windows[test_indices]
    test_y_volume = yvolume[test_indices]
    test_y_congestion = ycongestion[test_indices]
    test_y_accident = yaccident[test_indices]
    test_yv_mask = yv_mask[test_indices]
    test_yc_mask = yc_mask[test_indices]
    test_ya_mask = ya_mask[test_indices]

    gru_model = SequenceModel(len(FEATURE_COLUMNS))
    gru = _fit_neural(gru_model, neural_train_x, neural_train_y, neural_test_x, epochs, MODEL_DIR / "gru.pt")
    models["gru"] = _metrics(test_y_volume[test_yv_mask], gru["volume"][test_yv_mask], test_y_congestion[test_yc_mask], gru["congestion"][test_yc_mask], test_y_accident[test_ya_mask], gru["accident"][test_ya_mask])
    evaluation_details["gru"] = _evaluation_details(test_y_congestion[test_yc_mask], gru["congestion"][test_yc_mask], test_y_accident[test_ya_mask], gru["accident"][test_ya_mask])

    adjacency, graph_roads, _ = build_graph(data["roads"], k=3, radius_km=2.5)
    graph_ids = graph_roads["road_id"].tolist()
    road_order = [data["roads"].index[data["roads"]["road_id"] == road_id][0] for road_id in graph_ids]
    graph_model = SequenceModel(len(FEATURE_COLUMNS), adjacency=adjacency.astype(np.float32))
    graph_train_y = {key: value[:, road_order] for key, value in neural_train_y.items()}
    graph_test_y_volume = test_y_volume[:, road_order]
    graph_test_y_congestion = test_y_congestion[:, road_order]
    graph_test_y_accident = test_y_accident[:, road_order]
    graph_test_yv_mask = test_yv_mask[:, road_order]
    graph_test_yc_mask = test_yc_mask[:, road_order]
    graph_test_ya_mask = test_ya_mask[:, road_order]
    graph_pred = _fit_neural(graph_model, neural_train_x[:, :, road_order], graph_train_y, neural_test_x[:, :, road_order], epochs, MODEL_DIR / "diffusion_gru.pt")
    models["diffusion_gru"] = _metrics(graph_test_y_volume[graph_test_yv_mask], graph_pred["volume"][graph_test_yv_mask], graph_test_y_congestion[graph_test_yc_mask], graph_pred["congestion"][graph_test_yc_mask], graph_test_y_accident[graph_test_ya_mask], graph_pred["accident"][graph_test_ya_mask])
    evaluation_details["diffusion_gru"] = _evaluation_details(graph_test_y_congestion[graph_test_yc_mask], graph_pred["congestion"][graph_test_yc_mask], graph_test_y_accident[graph_test_ya_mask], graph_pred["accident"][graph_test_ya_mask])

    graph_model.eval()
    with torch.no_grad():
        live_volume_scaled, _, live_accident_logits = graph_model(torch.from_numpy(scaled[-WINDOW:, road_order][None, ...]))
    live_volume = live_volume_scaled.numpy()[0] * float(graph_pred["volume_scale"]) + float(graph_pred["volume_mean"])
    live_classical = volume_model.predict(scaled[-1])
    gru_model.eval()
    with torch.no_grad():
        live_gru_scaled = gru_model(torch.from_numpy(scaled[-WINDOW:, :, :][None, ...]))[0].numpy()[0]
    live_gru_mean = float(np.mean(yvolume[train_indices][neural_train_y["volume_mask"]]))
    live_gru_scale = max(float(np.std(yvolume[train_indices][neural_train_y["volume_mask"]])), 1.0)
    live_gru_volume = live_gru_scaled * live_gru_scale + live_gru_mean
    live_predictions: dict[str, object] = {
        "model_version": "diffusion-gru-seed17-v1",
        "horizon_min": 30,
        "origin_timestamp": timestamps[-1].isoformat(),
        "input_window_start": timestamps[-WINDOW].isoformat(),
        "roads": {},
    }
    for graph_position, road_position in enumerate(road_order):
        road_id = str(data["roads"].iloc[road_position]["road_id"])
        model_values = np.array([live_classical[road_position], live_gru_volume[road_position], live_volume[graph_position]], dtype=float)
        live_predictions["roads"][road_id] = {
            "observed_volume": float(features[-1, road_position, 0]),
            "forecast_volume": float(live_volume[graph_position]),
            "ensemble_spread": float(np.std(model_values)),
            "confidence": float(1.0 / (1.0 + np.std(model_values) / max(abs(float(np.mean(model_values))), 1.0))),
            "accident_score": float(torch.sigmoid(live_accident_logits[0, graph_position]).item()),
        }
    (MODEL_DIR / "live_predictions.json").write_text(json.dumps(live_predictions, indent=2), encoding="utf-8")

    graph_volume_original = np.empty_like(graph_pred["volume"])
    graph_volume_original[:, road_order] = graph_pred["volume"]
    test_feature_indices = np.flatnonzero(test_volume_mask)
    if len(test_feature_indices) > 5000:
        test_feature_indices = np.random.default_rng(SEED).choice(test_feature_indices, 5000, replace=False)
    importance_x = classical_x[test_feature_indices].copy()
    importance_y = target_volume[test_feature_indices]
    baseline_rmse = float(mean_squared_error(importance_y, volume_model.predict(importance_x)) ** 0.5)
    feature_importance: dict[str, float] = {}
    rng = np.random.default_rng(SEED)
    for feature_index, feature_name in enumerate(FEATURE_COLUMNS):
        permuted = importance_x.copy()
        permuted[:, feature_index] = rng.permutation(permuted[:, feature_index])
        permuted_rmse = float(mean_squared_error(importance_y, volume_model.predict(permuted)) ** 0.5)
        feature_importance[feature_name] = round(max(0.0, permuted_rmse - baseline_rmse), 5)
    (MODEL_DIR / "feature_importance.json").write_text(json.dumps(feature_importance, indent=2), encoding="utf-8")

    forecast_rows: list[dict[str, object]] = []
    for test_output_index, window_index in enumerate(test_indices):
        target_index = int(window_index + WINDOW - 1)
        if target_index >= len(timestamps) - 1:
            continue
        for road_index, road_id in enumerate(data["roads"]["road_id"].tolist()):
            if not data["volume_valid"][target_index, road_index]:
                continue
            model_values = [
                float(pred_volume.reshape(-1, len(data["roads"]))[target_index, road_index]),
                float(gru["volume"][test_output_index, road_index]),
                float(graph_volume_original[test_output_index, road_index]),
            ]
            forecast_rows.append({
                "timestamp": timestamps[target_index + 1].isoformat(),
                "road_id": road_id,
                "actual_volume": float(data["volume_target"][target_index, road_index]),
                "hist_gradient_boosting": model_values[0],
                "gru": model_values[1],
                "diffusion_gru": model_values[2],
                "ensemble_mean": float(np.mean(model_values)),
                "ensemble_spread": float(np.std(model_values)),
            })
    pd.DataFrame(forecast_rows).to_csv(MODEL_DIR / "test_forecasts.csv", index=False)

    result: dict[str, Any] = {
        "seed": SEED,
        "training_window": f"{timestamps.min().date()} through {TRAIN_END.date()}",
        "test_window": f"{TEST_START.date()} through {timestamps.max().date()}",
        "forecast_horizon_minutes": 30,
        "roads": len(data["roads"]),
        "metrics": models,
        "evaluation_details": evaluation_details,
        "feature_importance": feature_importance,
        "test_forecast_rows": len(forecast_rows),
    }
    primary = models["diffusion_gru"]
    best_classical_name = min(("hist_gradient_boosting", "linear_regression", "persistence", "decision_tree", "random_forest", "xgboost"), key=lambda name: models[name]["volume_rmse"])
    best_classical_rmse = models[best_classical_name]["volume_rmse"]
    graph_rmse_improvement = (best_classical_rmse - primary["volume_rmse"]) / best_classical_rmse * 100.0
    result["acceptance"] = {
        "volume_mape_pass": primary["volume_mape_pct"] <= 12.0,
        "congestion_macro_f1_pass": primary["congestion_macro_f1"] >= 0.8,
        "accident_roc_auc_pass": primary["accident_roc_auc"] is not None and primary["accident_roc_auc"] >= 0.75,
        "beats_best_classical_rmse": primary["volume_rmse"] < best_classical_rmse,
        "best_classical_volume_rmse": best_classical_rmse,
        "best_classical_model": best_classical_name,
        "diffusion_gru_volume_rmse_improvement_pct": graph_rmse_improvement,
        "test_accident_prevalence_pct": primary["accident_positives"] / primary["accident_samples"] * 100.0,
    }
    (MODEL_DIR / "benchmark_results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    for model_name, metrics in models.items():
        artifact_name = "diffusion_gru.pt" if model_name == "diffusion_gru" else "gru.pt" if model_name == "gru" else "classical_models.joblib"
        artifact_path = MODEL_DIR / artifact_name
        artifact_hash = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
        hyperparameters = {
            "hist_gradient_boosting": "max_iter=100, max_leaf_nodes=15, l2=1.0",
            "linear_regression": "sklearn LinearRegression, ordinary least squares",
            "persistence": "last observed traffic volume",
            "decision_tree": "max_depth=14, min_samples_leaf=8",
            "random_forest": "100 trees, max_depth=18, min_samples_leaf=4, max_features=0.8",
            "xgboost": "250 trees, max_depth=7, learning_rate=0.05, subsample=0.8, colsample=0.8, lambda=2.0",
            "gru": "1-layer GRU, hidden_size=32, Adam lr=0.003, 24 epochs, batch_size=64",
            "diffusion_gru": "row-normalized graph diffusion + 1-layer GRU, hidden_size=32, Adam lr=0.003, 24 epochs, batch_size=64",
        }[model_name]
        card = [
            f"# {model_name} model card", "",
            f"Training window: {result['training_window']}",
            f"Test window: {result['test_window']}",
            f"Forecast horizon: {result['forecast_horizon_minutes']} minutes",
            f"Seed: {SEED}",
            f"Features: {', '.join(FEATURE_COLUMNS)}",
            f"Hyperparameters: {hyperparameters}",
            f"Artifact: {artifact_name}",
            f"Artifact SHA-256: {artifact_hash}",
            "",
            "## Held-out metrics", "",
            f"- Volume RMSE: {metrics['volume_rmse']:.3f}",
            f"- Volume MAPE: {metrics['volume_mape_pct']:.2f}%" if metrics['volume_mape_pct'] is not None else "- Volume MAPE: N/A",
            f"- Congestion macro-F1: {metrics['congestion_macro_f1']:.3f}" if metrics['congestion_macro_f1'] is not None else "- Congestion macro-F1: N/A",
            f"- Accident ROC-AUC: {metrics['accident_roc_auc']:.3f}" if metrics['accident_roc_auc'] is not None else "- Accident ROC-AUC: N/A",
        ]
        (MODEL_DIR / f"{model_name}_card.md").write_text("\n".join(card) + "\n", encoding="utf-8")
    lines = [
        "# Model benchmark results", "",
        f"Training window: {result['training_window']}; untouched test window: {result['test_window']}; horizon: 30 minutes.",
        "Predictors use only observations at or before the forecast origin. Scalers were fit on the training period. Congestion uses the recorded next-step label; accident target is next-step accident_count > 0.",
        "", "| Model | Volume RMSE | Volume MAPE % | Congestion macro-F1 | Accident ROC-AUC |", "| --- | ---: | ---: | ---: | ---: |",
    ]
    for model_name, metrics in models.items():
        mape_value = f"{metrics['volume_mape_pct']:.2f}" if metrics["volume_mape_pct"] is not None else "N/A"
        congestion_value = f"{metrics['congestion_macro_f1']:.3f}" if metrics["congestion_macro_f1"] is not None else "N/A"
        accident_value = f"{metrics['accident_roc_auc']:.3f}" if metrics["accident_roc_auc"] is not None else "N/A"
        lines.append(f"| {model_name} | {metrics['volume_rmse']:.3f} | {mape_value} | {congestion_value} | {accident_value} |")
    lines.extend([
        "",
        "## Acceptance against the primary diffusion-GRU",
        f"- Volume MAPE <= 12%: {'PASS' if result['acceptance']['volume_mape_pass'] else 'FAIL'} ({primary['volume_mape_pct']:.2f}%).",
        f"- Congestion macro-F1 >= 0.80: {'PASS' if result['acceptance']['congestion_macro_f1_pass'] else 'FAIL'} ({primary['congestion_macro_f1']:.3f}).",
        f"- Accident ROC-AUC >= 0.75: {'PASS' if result['acceptance']['accident_roc_auc_pass'] else 'FAIL'} ({primary['accident_roc_auc']:.3f}).",
        f"- Beats best classical volume RMSE: {'PASS' if result['acceptance']['beats_best_classical_rmse'] else 'FAIL'} ({primary['volume_rmse']:.3f} vs {best_classical_rmse:.3f} from {best_classical_name}; {graph_rmse_improvement:.2f}% improvement).",
        f"- Held-out accident prevalence: {result['acceptance']['test_accident_prevalence_pct']:.3f}% ({primary['accident_positives']} of {primary['accident_samples']} labels).",
        "",
        "Acceptance targets are reported as measured; missing/undefined scores are not imputed.",
    ])
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
