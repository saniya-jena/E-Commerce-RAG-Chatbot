"""Normalized data access and semantic retrieval shared by API routes."""
from __future__ import annotations
from functools import lru_cache
from typing import Any, Optional
import logging
import time
import numpy as np
import pandas as pd
from ..config import Settings

logger = logging.getLogger(__name__)
PRODUCT_FIELDS = ["Product_ID", "Product_Title", "Description", "Category", "Price", "Rating", "Similarity"]
ORDER_FIELDS = ["Order_ID", "Customer_Id", "Product", "Order_DateTime", "Sales", "Shipping_Cost", "Order_Priority"]

def _records(frame: pd.DataFrame, fields: list[str]) -> list[dict[str, Any]]:
    return frame.reindex(columns=fields).where(pd.notna(frame), None).to_dict("records")

class CommerceService:
    def __init__(self, settings: Settings):
        from sentence_transformers import SentenceTransformer
        self.products = self._products(pd.read_csv(settings.PRODUCT_DATA_PATH))
        self.orders = self._orders(pd.read_csv(settings.ORDER_DATA_PATH))
        # The application ships/runs with a locally cached model. Avoid Hub
        # retries on every startup when offline; fail clearly if it is absent.
        self.model = SentenceTransformer(settings.EMBEDDING_MODEL, local_files_only=True)
        self.embedding_cache_path = settings.PROCESSED_DATA_DIR / "semantic_embeddings.npz"
        self.embeddings = self._load_or_create_embeddings(settings)

    def _load_or_create_embeddings(self, settings: Settings) -> np.ndarray:
        """Reuse embeddings only when they match the current normalized product set."""
        source_mtime = settings.PRODUCT_DATA_PATH.stat().st_mtime_ns
        try:
            cached = np.load(self.embedding_cache_path, allow_pickle=False)
            if (cached["count"].item() == len(self.products) and cached["source_mtime"].item() == source_mtime
                    and cached["model"].item() == settings.EMBEDDING_MODEL):
                logger.info("Loaded cached product embeddings")
                return cached["embeddings"]
        except (FileNotFoundError, KeyError, ValueError, OSError):
            pass
        text = (self.products["Product_Title"] + " " + self.products["Description"] + " " + self.products["Category"]).tolist()
        started = time.perf_counter()
        embeddings = self.model.encode(text, batch_size=128, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
        self.embedding_cache_path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(self.embedding_cache_path, embeddings=embeddings, count=len(self.products), source_mtime=source_mtime, model=settings.EMBEDDING_MODEL)
        logger.info("Created product embedding cache in %.2fs", time.perf_counter() - started)
        return embeddings

    @staticmethod
    def _products(frame: pd.DataFrame) -> pd.DataFrame:
        aliases = {"title": "Product_Title", "description": "Description", "main_category": "Category", "price": "Price", "average_rating": "Rating", "parent_asin": "Product_ID"}
        frame = frame.rename(columns={old: new for old, new in aliases.items() if old in frame and new not in frame})
        if "Product_ID" not in frame: frame["Product_ID"] = range(1, len(frame) + 1)
        for col in ["Product_Title", "Description", "Category"]: frame[col] = frame.get(col, "").fillna("").astype(str)
        for col in ["Price", "Rating"]: frame[col] = pd.to_numeric(frame.get(col), errors="coerce")
        return frame.dropna(subset=["Price", "Rating"]).query("Price > 0 and Rating >= 0 and Rating <= 5").reset_index(drop=True)

    @staticmethod
    def _orders(frame: pd.DataFrame) -> pd.DataFrame:
        if "Order_ID" not in frame: frame["Order_ID"] = range(1, len(frame) + 1)
        if "Order_DateTime" not in frame: frame["Order_DateTime"] = frame.get("Order_Date", "").astype(str) + " " + frame.get("Time", "").astype(str)
        frame["Order_DateTime"] = pd.to_datetime(frame["Order_DateTime"], errors="coerce")
        for col in ["Customer_Id", "Sales", "Shipping_Cost"]: frame[col] = pd.to_numeric(frame.get(col), errors="coerce")
        for col in ["Product", "Order_Priority"]: frame[col] = frame.get(col, "").fillna("").astype(str)
        return frame.dropna(subset=["Customer_Id", "Sales", "Shipping_Cost", "Order_DateTime"]).sort_values("Order_DateTime", ascending=False)

    def products_to_records(self, frame: pd.DataFrame): return _records(frame, PRODUCT_FIELDS)
    def orders_to_records(self, frame: pd.DataFrame):
        records = _records(frame, ORDER_FIELDS)
        for record in records: record["Order_DateTime"] = record["Order_DateTime"].isoformat()
        return records

    def filter_products(self, frame, category: Optional[str], min_rating: Optional[float], max_price: Optional[float]):
        if category: frame = frame[frame["Category"].str.contains(category, case=False, regex=False, na=False)]
        if min_rating is not None: frame = frame[frame["Rating"] >= min_rating]
        if max_price is not None: frame = frame[frame["Price"] <= max_price]
        return frame

    def semantic_search(self, query, category, min_rating, max_price, sort_by, sort_order, limit):
        started = time.perf_counter()
        result = self.products.copy()
        result["Similarity"] = np.dot(self.embeddings, self.model.encode(query, convert_to_numpy=True, normalize_embeddings=True))
        result = self.filter_products(result, category, min_rating, max_price)
        result = result.sort_values("Similarity" if sort_by == "relevance" else {"price":"Price","rating":"Rating","title":"Product_Title"}[sort_by], ascending=sort_order == "asc" if sort_by != "relevance" else False)
        records = self.products_to_records(result.head(limit))
        logger.info("Semantic search completed in %.3fs", time.perf_counter() - started)
        return records

@lru_cache
def get_service() -> CommerceService: return CommerceService(Settings())
