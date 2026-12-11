"""Swipe Vault Manager: stores and retrieves winning ad copy for agent inspiration."""
import uuid
from typing import List, Dict, Any
from warehouse.db_client import warehouse

class SwipeVaultManager:
    @staticmethod
    def add_swipe(brand: str, niche: str, hook: str, full_copy: str, format_type: str = "static", notes: str = "") -> str:
        """Adds a winning swipe file ad into the knowledge warehouse."""
        swipe_id = f"sw_{uuid.uuid4().hex[:8]}"
        query = """
        INSERT INTO swipe_vault (swipe_id, brand, niche, hook, full_copy, format, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        warehouse.execute(query, (swipe_id, brand, niche, hook, full_copy, format_type, notes))
        return swipe_id

    @staticmethod
    def search_swipes(query_text: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Searches swipe vault for relevant inspiration hooks and copy."""
        query = """
        SELECT brand, niche, hook, full_copy, format, notes
        FROM swipe_vault
        WHERE lower(hook) LIKE ? OR lower(niche) LIKE ?
        LIMIT ?
        """
        wildcard = f"%{query_text.lower()}%"
        df = warehouse.query_df(query, (wildcard, wildcard, limit))
        return df.to_dict(orient="records")

    @staticmethod
    def list_swipes(limit: int = 25) -> List[Dict[str, Any]]:
        """Lists all stored swipe vault entries."""
        df = warehouse.query_df(
            "SELECT swipe_id, brand, niche, hook, full_copy, format, notes FROM swipe_vault ORDER BY added_at DESC LIMIT ?",
            (limit,)
        )
        return df.to_dict(orient="records")

    @staticmethod
    def populate_default_swipes() -> None:
        """Seeds the vault idempotently with tested high-converting reference hooks."""
        existing = warehouse.query_df("SELECT COUNT(*) AS cnt FROM swipe_vault")
        if int(existing.iloc[0]["cnt"]) > 0:
            return
        defaults = [
            ("Idea Browser", "SaaS", "Stop guessing which idea to build.", "Every idea is scored on demand, pain, and timing.", "static"),
            ("Cursor", "Developer Tools", "Finally understand the code nobody wrote down.", "AI that sees your entire repo context instantly.", "static"),
            ("David Protein", "DTC", "Built on science, backed by doctors.", "28g protein with zero filler ingredients.", "ugc_video"),
            ("Late Checkout", "Agency", "Your product is getting a second user.", "Turn your support tickets into your next product roadmap.", "static")
        ]
        for brand, niche, hook, copy, fmt in defaults:
            try:
                SwipeVaultManager.add_swipe(brand, niche, hook, copy, fmt)
            except Exception:
                pass

swipe_vault = SwipeVaultManager()
swipe_vault.populate_default_swipes()

