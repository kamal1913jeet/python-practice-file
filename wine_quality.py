import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

# 1. Load dataset and check basic info
df = pd.read_csv("wine-clustering.csv")
print("Shape:", df.shape)
print("Missing values per column:\n", df.isnull().sum())
print("\nSummary stats:\n", df.describe().T[["mean", "std", "min", "max"]].round(2))

# Fill any missing values if present and drop duplicates
df = df.drop_duplicates().copy()
for col in df.select_dtypes(include=np.number).columns:
    if df[col].isnull().sum() > 0:
        df[col] = df[col].fillna(df[col].median())

# 2. Scale features (essential for distance-based K-Means)
scaler = StandardScaler()
X_scaled = scaler.fit_transform(df)

# 3. Find best K using Elbow (inertia) and Silhouette Score
inertias = []
sil_scores = []
k_values = range(2, 9)

for k in k_values:
    km = KMeans(n_clusters=k, n_init=20, random_state=42)
    labels = km.fit_predict(X_scaled)
    inertias.append(km.inertia_)
    sil_scores.append(silhouette_score(X_scaled, labels))
    print(f"K={k} -> Inertia: {km.inertia_:.2f}, Silhouette Score: {sil_scores[-1]:.4f}")

best_k = k_values[int(np.argmax(sil_scores))]
print(f"\nBest K selected by Silhouette Score: {best_k}")

# 4. Fit final K-Means model and attach cluster labels
model = KMeans(n_clusters=best_k, n_init=20, random_state=42)
df["Cluster"] = model.fit_predict(X_scaled)

print("\nSamples per cluster:\n", df["Cluster"].value_counts().sort_index())
print("\nMean feature values by cluster:\n", df.groupby("Cluster").mean().round(2).T)

# 5. Reduce to 2D with PCA for plotting and save results
pca = PCA(n_components=2, random_state=42)
coords = pca.fit_transform(X_scaled)

fig, axes = plt.subplots(1, 2, figsize=(13, 5))

axes[0].plot(list(k_values), inertias, marker="o")
axes[0].axvline(best_k, color="red", linestyle="--", label=f"Best K={best_k}")
axes[0].set_title("Elbow Method (Inertia)")
axes[0].set_xlabel("Number of Clusters (K)")
axes[0].set_ylabel("Inertia")
axes[0].legend()

sns.scatterplot(x=coords[:, 0], y=coords[:, 1], hue=df["Cluster"], palette="Set1", s=60, ax=axes[1])
axes[1].set_title(f"K-Means Clusters (K={best_k})")
axes[1].set_xlabel("PC1")
axes[1].set_ylabel("PC2")

plt.tight_layout()
plt.savefig("wine_clusters.png", dpi=200)
plt.show()

df.to_csv("wine_clustered_output.csv", index=False)
print("Saved 'wine_clustered_output.csv' and 'wine_clusters.png'.")
