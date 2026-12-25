from recomart_pipeline.src.train import recommend_for_user

print(recommend_for_user(visitorid=50734, top_k=5))

# import sqlite3
# import pandas as pd
# from fastapi import FastAPI, Query
# from recomart_pipeline.src.config import settings
#
# app = FastAPI(title="Recommendation Runtime API")
#
#
# def load_recommendations():
#     recs_path = settings.models_dir / "user_recommendations.csv"
#     if not recs_path.exists():
#         raise FileNotFoundError(
#             f"Recommendations file not found. Run training first: {recs_path}"
#         )
#     return pd.read_csv(recs_path)
#
#
# def get_popular_items(top_k=10):
#     db_path = settings.project_dir / "data" / "warehouse" / "recommendation_features.db"
#
#     if db_path.exists():
#         conn = sqlite3.connect(db_path)
#         try:
#             query = """
#             SELECT itemid, interaction_count, popularity_score
#             FROM items
#             ORDER BY interaction_count DESC
#             LIMIT ?
#             """
#             popular_df = pd.read_sql_query(query, conn, params=[top_k])
#             conn.close()
#             return popular_df.to_dict(orient="records")
#         except Exception:
#             conn.close()
#
#     return []
#
#
# recs_df = load_recommendations()
#
#
# @app.get("/")
# def home():
#     return {
#         "message": "Recommendation API is running",
#         "endpoints": {
#             "docs": "/docs",
#             "health": "/health",
#             "recommend_example": "/recommend?visitorid=50734&top_k=5"
#         }
#     }
#
#
# @app.get("/health")
# def health():
#     return {"status": "ok"}
#
#
# @app.get("/recommend")
# def recommend(visitorid: int = Query(...), top_k: int = Query(10, ge=1, le=50)):
#     user_recs = (
#         recs_df[recs_df["visitorid"] == visitorid]
#         .sort_values("rank")
#         .head(top_k)
#         .to_dict(orient="records")
#     )
#
#     if not user_recs:
#         return {
#             "visitorid": visitorid,
#             "recommendations": get_popular_items(top_k=top_k),
#             "fallback": True,
#             "message": "No personalized recommendations found. Returned popular items."
#         }
#
#     return {
#         "visitorid": visitorid,
#         "recommendations": user_recs,
#         "fallback": False
#     }
#
#
# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run("recomendation:app", host="127.0.0.1", port=8000, reload=True)