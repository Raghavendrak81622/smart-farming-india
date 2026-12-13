"""Compare crop-label classifiers using one split and one feature set."""

import os

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import scipy
import sklearn
import xgboost
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parents[1]
FEATURES = ("N", "P", "K", "temperature", "humidity", "ph")
LEGACY_FEATURES = ("ph", "temperature", "humidity", "N", "P", "K")
SEED = 112
METRICS = (
    ("holdout_accuracy", "Accuracy"),
    ("holdout_macro_precision", "Macro precision"),
    ("holdout_macro_recall", "Macro recall"),
    ("holdout_macro_f1", "Macro F1"),
    ("training_cv_mean_accuracy", "5-fold CV\naccuracy"),
)


def load_dataset():
    catalog = json.loads((ROOT / "sources/crops.json").read_text(encoding="utf-8"))
    supported = {crop["id"] for crop in catalog}
    with (ROOT / "Crop_recommendation.csv").open(encoding="utf-8-sig", newline="") as source:
        rows = [row for row in csv.DictReader(source) if row["label"] in supported]
    labels = sorted({row["label"] for row in rows})
    label_ids = {label: index for index, label in enumerate(labels)}
    features = np.array([[float(row[field]) for field in FEATURES] for row in rows])
    targets = np.array([label_ids[row["label"]] for row in rows])
    return features, targets, labels


def classifiers():
    return {
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        "KNN": make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5)),
        "Gaussian Naive Bayes": GaussianNB(),
        "Decision Tree": DecisionTreeClassifier(random_state=SEED),
        "SVM (RBF)": make_pipeline(StandardScaler(), SVC()),
        "Random Forest": RandomForestClassifier(
            n_estimators=140, min_samples_leaf=4, random_state=SEED, n_jobs=2
        ),
        "XGBoost": xgboost.XGBClassifier(
            n_estimators=140, tree_method="hist", random_state=SEED, n_jobs=2
        ),
    }


def plot_model_comparison(results, holdout_size):
    names = [result["model"] for result in results]
    scores = np.array([[100 * result[key] for key, _ in METRICS] for result in results])
    scale_min = int(scores.min() // 5) * 5
    best_scores = scores.max(axis=0)
    fig, axis = plt.subplots(figsize=(10.8, 4.6), layout="constrained")
    fig.suptitle("Fieldwise model comparison", fontsize=17, fontweight="bold")
    axis.set_title(
        f"Holdout metrics use the same {holdout_size} rows. CV uses training data only.",
        fontsize=10, color="#35495a", pad=14,
    )
    heatmap = axis.imshow(scores, cmap="Blues", vmin=scale_min, vmax=100, aspect="auto")
    fig.colorbar(heatmap, ax=axis, label="Score (%)", pad=0.025, shrink=0.88)
    axis.set_xticks(range(len(METRICS)), [label for _, label in METRICS])
    axis.set_yticks(range(len(names)), names)
    axis.xaxis.tick_top()
    axis.tick_params(axis="both", which="both", length=0, pad=8)
    axis.set_xticks(np.arange(-0.5, len(METRICS), 1), minor=True)
    axis.set_yticks(np.arange(-0.5, len(names), 1), minor=True)
    axis.grid(which="minor", color="white", linewidth=1.5)
    axis.spines[:].set_visible(False)
    for (row, column), score in np.ndenumerate(scores):
        is_best = score == best_scores[column]
        color = "white" if heatmap.norm(score) > 0.62 else "#102b42"
        axis.text(column, row, f"{score:.2f}%", ha="center", va="center",
                  color=color, fontweight="bold" if is_best else "normal")
        if is_best:
            axis.add_patch(Rectangle((column - 0.477, row - 0.477), 0.954, 0.954,
                                     facecolor="none", edgecolor="#102b42", linewidth=1.4))
    axis.set_xlabel("Outlined cells mark the highest score for each metric.", labelpad=10)
    fig.savefig(ROOT / "docs/model-comparison.png", dpi=170)
    plt.close(fig)


def plot_benchmark_bars(results, holdout_size):
    names = [result["model"] for result in results]
    rows = np.arange(len(names))
    fig, axes = plt.subplots(1, len(METRICS), figsize=(13, 4.7), sharey=True)
    fig.subplots_adjust(left=0.18, right=0.974, top=0.77, bottom=0.13, wspace=0.21)
    fig.suptitle("Crop classifier benchmark", fontsize=19, fontweight="bold", y=0.98)
    fig.text(0.5, 0.88,
             f"First four metrics use the same {holdout_size} holdout rows. Cross-validation uses training rows.",
             ha="center", fontsize=10, color="#405368")
    for index, (axis, (key, title)) in enumerate(zip(axes, METRICS, strict=True)):
        scores = [100 * result[key] for result in results]
        best = max(scores)
        colors = ["#176848" if score == best else "#d9e7f2" for score in scores]
        bars = axis.barh(rows, scores, height=0.67, color=colors)
        axis.set_title(title.replace("\n", " "), fontsize=10.5, fontweight="bold", pad=9)
        axis.set_xlim(0, 100)
        axis.set_xticks([0, 50, 100], ["0%", "50%", "100%"])
        axis.grid(axis="x", color="#d9dfe5", linewidth=0.6)
        axis.set_axisbelow(True)
        axis.tick_params(axis="y", length=0, labelleft=index == 0)
        axis.tick_params(axis="x", length=0, labelsize=9)
        axis.spines[:].set_visible(False)
        for bar, score in zip(bars, scores, strict=True):
            winner = score == best
            axis.text(score - 3, bar.get_y() + bar.get_height() / 2, f"{score:.2f}%",
                      ha="right", va="center", fontsize=9,
                      color="white" if winner else "#153047",
                      fontweight="bold" if winner else "normal")
    axes[0].set_yticks(rows, names, fontsize=11)
    axes[0].invert_yaxis()
    fig.text(0.5, 0.035, "Green marks the highest score in each metric.",
             ha="center", fontsize=10, color="#405368")
    fig.savefig(ROOT / "docs/model-comparison-bars.png", dpi=170)
    plt.close(fig)


def plot_xgboost_confusion(matrix, labels):
    crop_names = {
        "blackgram": "Black gram",
        "mungbean": "Green gram",
        "pigeonpeas": "Pigeon pea",
    }
    names = [crop_names.get(label, label.capitalize()) for label in labels]
    fig, axis = plt.subplots(figsize=(8.7, 7.3), layout="constrained")
    heatmap = axis.imshow(matrix, cmap="Blues", vmin=0)
    fig.colorbar(heatmap, ax=axis, shrink=0.78, label="Holdout rows")
    axis.set_title("XGBoost confusion matrix", loc="left", fontweight="bold", pad=14)
    axis.set_xticks(range(len(names)), names, rotation=45, ha="right")
    axis.set_yticks(range(len(names)), names)
    axis.set_xlabel("Predicted crop label")
    axis.set_ylabel("Actual CSV crop label")
    for (row, column), count in np.ndenumerate(matrix):
        if count:
            color = "white" if count > matrix.max() / 2 else "#182b3b"
            axis.text(column, row, str(count), ha="center", va="center", color=color)
    fig.savefig(ROOT / "docs/xgboost-confusion-matrix.png", dpi=170)
    plt.close(fig)


def main():
    X, y, labels = load_dataset()
    X_train, X_holdout, y_train, y_holdout = train_test_split(
        X, y, test_size=0.2, random_state=SEED, stratify=y
    )
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    models = classifiers()
    results = []
    for name, classifier in models.items():
        cv_accuracy = cross_val_score(classifier, X_train, y_train, cv=folds, scoring="accuracy")
        classifier.fit(X_train, y_train)
        predicted = classifier.predict(X_holdout)
        precision, recall, f1, _ = precision_recall_fscore_support(
            y_holdout, predicted, average="macro", zero_division=0
        )
        results.append({
            "model": name,
            "holdout_accuracy": accuracy_score(y_holdout, predicted),
            "holdout_correct": int(np.count_nonzero(y_holdout == predicted)),
            "holdout_macro_precision": precision,
            "holdout_macro_recall": recall,
            "holdout_macro_f1": f1,
            "training_cv_mean_accuracy": float(cv_accuracy.mean()),
            "training_cv_fold_accuracies": cv_accuracy.tolist(),
        })
        print(f"{name}: {results[-1]['holdout_accuracy']:.2%} holdout accuracy", flush=True)
    results.sort(key=lambda result: result["holdout_accuracy"], reverse=True)
    xgboost_predictions = models["XGBoost"].predict(X_holdout)
    xgboost_matrix = confusion_matrix(y_holdout, xgboost_predictions, labels=range(len(labels)))
    legacy_order = [FEATURES.index(field) for field in LEGACY_FEATURES]
    legacy_forest = models["Random Forest"].fit(X_train[:, legacy_order], y_train)
    legacy_accuracy = legacy_forest.score(X_holdout[:, legacy_order], y_holdout)
    report = {
        "dataset": "Crop_recommendation.csv",
        "labels": labels,
        "features": list(FEATURES),
        "random_seed": SEED,
        "training_rows": len(y_train),
        "holdout_rows": len(y_holdout),
        "versions": {"numpy": np.__version__, "scipy": scipy.__version__, "scikit-learn": sklearn.__version__,
                     "xgboost": xgboost.__version__, "matplotlib": matplotlib.__version__},
        "results": results,
        "xgboost_confusion_matrix": {
            "labels": labels,
            "counts_actual_by_predicted": xgboost_matrix.tolist(),
        },
        "random_forest_column_order_check": {
            "features": list(LEGACY_FEATURES),
            "holdout_accuracy": legacy_accuracy,
            "holdout_correct": round(legacy_accuracy * len(y_holdout)),
        },
    }
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/model_comparison.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    plot_model_comparison(results, len(y_holdout))
    plot_benchmark_bars(results, len(y_holdout))
    plot_xgboost_confusion(xgboost_matrix, labels)


if __name__ == "__main__":
    main()
