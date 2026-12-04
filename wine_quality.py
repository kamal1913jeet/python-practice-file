import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
import streamlit as st

st.set_page_config(page_title="Wine K-Means GUI & Predictor", layout="wide")
st.title("🍷 Wine K-Means Clustering & User Input Predictor")
st.caption("Predicts which chemical cluster (`0`, `1`, or `2`) a custom wine sample belongs to based on distance to trained centroids.")

# 1. Load & prepare dataset
df = pd.read_csv("wine-clustering.csv").drop_duplicates().copy()
feature_cols = df.select_dtypes(include=np.number).columns.tolist()
for col in feature_cols:
    if df[col].isnull().sum() > 0:
        df[col] = df[col].fillna(df[col].median())

# Sidebar controls
st.sidebar.header("Model Settings")
k_value = st.sidebar.slider("Number of Clusters (K)", min_value=2, max_value=8, value=3)

scaler = StandardScaler()
X_scaled = scaler.fit_transform(df[feature_cols])

model = KMeans(n_clusters=k_value, n_init=20, random_state=42)
df["Cluster"] = model.fit_predict(X_scaled)
sil_score = silhouette_score(X_scaled, df["Cluster"])

pca = PCA(n_components=2, random_state=42)
coords = pca.fit_transform(X_scaled)
df["PC1"] = coords[:, 0]
df["PC2"] = coords[:, 1]

# Top KPIs
m1, m2, m3 = st.columns(3)
m1.metric("Dataset Rows", len(df))
m2.metric("Active Clusters (K)", k_value)
m3.metric("Silhouette Score", f"{sil_score:.4f}")

tab_pred, tab_profiles, tab_plots = st.tabs([
    "🎯 User Input Prediction",
    "📋 Cluster Profiles",
    "📊 Cluster Visualizations",
])

# --- TAB 1: USER INPUT PREDICTION ---
with tab_pred:
    st.subheader("Enter Custom Chemical Values to Predict Cluster")

    preset = st.selectbox(
        "Quick-fill preset values:",
        ["Dataset Median", "High Alcohol & Proline Sample", "High Color & Malic Acid Sample"],
    )

    defaults = df[feature_cols].median().to_dict()
    if preset == "High Alcohol & Proline Sample":
        defaults.update({"Alcohol": 13.8, "Proline": 1120.0, "Flavanoids": 3.1, "Color_Intensity": 5.5})
    elif preset == "High Color & Malic Acid Sample":
        defaults.update({"Alcohol": 13.1, "Malic_Acid": 3.4, "Color_Intensity": 7.5, "Flavanoids": 0.8})

    user_input = {}
    cols_grid = st.columns(3)
    for idx, col in enumerate(feature_cols):
        col_min = float(df[col].min())
        col_max = float(df[col].max())
        step_val = round((col_max - col_min) / 100.0, 4) if (col_max - col_min) < 10 else 0.5
        init_val = float(np.clip(defaults[col], col_min, col_max))
        with cols_grid[idx % 3]:
            user_input[col] = st.number_input(
                col,
                min_value=round(col_min * 0.8, 2),
                max_value=round(col_max * 1.2, 2),
                value=round(init_val, 2),
                step=max(step_val, 0.01),
                key=f"input_{col}",
            )

    if st.button("Predict Cluster", type="primary"):
        input_df = pd.DataFrame([user_input])[feature_cols]
        input_scaled = scaler.transform(input_df)
        pred_cluster = int(model.predict(input_scaled)[0])

        # Distance from scaled sample to each scaled cluster centroid
        distances = np.linalg.norm(model.cluster_centers_ - input_scaled[0], axis=1)
        dist_df = pd.DataFrame({
            "Cluster": [f"Cluster {i}" for i in range(k_value)],
            "Centroid Distance (Scaled)": np.round(distances, 3),
            "Members in Dataset": [int((df["Cluster"] == i).sum()) for i in range(k_value)],
        }).sort_values("Centroid Distance (Scaled)")

        st.success(f"Predicted Cluster: **Cluster {pred_cluster}** (Distance to centroid: `{distances[pred_cluster]:.3f}`)")

        c_left, c_right = st.columns(2)
        with c_left:
            st.markdown("**Distance to All Cluster Centers**")
            st.dataframe(dist_df, use_container_width=True, hide_index=True)

            st.markdown("**Assigned Cluster Mean Profile**")
            cluster_mean = df[df["Cluster"] == pred_cluster][feature_cols].mean().round(2)
            st.dataframe(cluster_mean.rename("Cluster Mean"), use_container_width=True)

        with c_right:
            st.markdown("**Sample Position on PCA Map**")
            user_pc = pca.transform(input_scaled)[0]
            fig, ax = plt.subplots(figsize=(6, 4.5))
            sns.scatterplot(data=df, x="PC1", y="PC2", hue="Cluster", palette="Set1", alpha=0.65, s=45, ax=ax)
            ax.scatter(
                user_pc[0], user_pc[1],
                color="black", marker="*", s=260, edgecolors="yellow", linewidths=1.2,
                label="Your Input Sample", zorder=5,
            )
            ax.set_title("Your Sample vs. Existing Clusters")
            ax.legend()
            st.pyplot(fig)
            plt.close(fig)

# --- TAB 2: CLUSTER PROFILES ---
with tab_profiles:
    st.subheader("Cluster Sizes & Mean Feature Values")
    st.write("Cluster counts:", df["Cluster"].value_counts().sort_index().to_dict())
    st.dataframe(df.groupby("Cluster")[feature_cols].mean().round(2).T, use_container_width=True)

# --- TAB 3: VISUALIZATIONS ---
with tab_plots:
    col_x, col_y = st.columns(2)
    x_feat = col_x.selectbox("X-Axis Feature", feature_cols, index=feature_cols.index("Alcohol") if "Alcohol" in feature_cols else 0)
    y_feat = col_y.selectbox("Y-Axis Feature", feature_cols, index=feature_cols.index("Proline") if "Proline" in feature_cols else 1)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    sns.scatterplot(data=df, x="PC1", y="PC2", hue="Cluster", palette="Set1", s=55, ax=axes[0])
    axes[0].set_title(f"PCA Projection (K={k_value})")

    sns.scatterplot(data=df, x=x_feat, y=y_feat, hue="Cluster", palette="Set1", s=55, ax=axes[1])
    axes[1].set_title(f"{x_feat} vs. {y_feat} by Cluster")

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
