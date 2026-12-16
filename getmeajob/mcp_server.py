from __future__ import annotations

import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .config import data_dir
from .store import Store


def create_mcp_server(storage_path: Path | None = None) -> FastMCP:
    store = Store(storage_path or data_dir() / "getmeajob.sqlite3")
    server = FastMCP("GetMeAJob")

    @server.tool()
    def list_offers() -> str:
        """List saved job offers and their evaluations for the local owner."""
        return json.dumps(store.list_offers(), ensure_ascii=False)

    @server.tool()
    def get_offer(offer_id: str) -> str:
        """Read one saved job offer and its latest evaluation."""
        return json.dumps(store.get_offer(offer_id), ensure_ascii=False)

    @server.tool()
    def get_candidate_profile() -> str:
        """Read verified candidate facts extracted from the owner's CV."""
        return json.dumps(store.get_setting("candidate_profile"), ensure_ascii=False)

    @server.tool()
    def get_search_profile() -> str:
        """Read the owner's desired roles, remote work and salary thresholds."""
        return json.dumps(store.get_setting("search_profile"), ensure_ascii=False)

    @server.tool()
    def get_application_preferences() -> str:
        """Read the owner's private instructions, saved answers and PL/EN CV paths for approved job applications."""
        return json.dumps(store.application_preferences(), ensure_ascii=False)

    @server.tool()
    def update_application_preferences(
        instructions: str | None = None,
        resume_path_pl: str | None = None,
        resume_path_en: str | None = None,
    ) -> str:
        """Update preferences only at the owner's request. Instructions replace the full text. Omitted fields are preserved; an empty string clears a field."""
        changes = {
            key: value for key, value in {
                "instructions": instructions,
                "resume_path_pl": resume_path_pl,
                "resume_path_en": resume_path_en,
            }.items() if value is not None
        }
        store.update_application_preferences(changes)
        return json.dumps({"ok": True}, ensure_ascii=False)

    @server.tool()
    def get_approved_applications() -> str:
        """Read only approved applications, with a local CV path selected by offer language. Also read get_application_preferences before filling forms."""
        approved = [item for item in store.applications() if item["status"] == "approved"]
        preferences = store.application_preferences()
        default_resume = store.get_setting("resume_path")
        result = []
        for item in approved:
            offer = store.get_offer(item["offer_id"])
            if offer is None:
                continue
            resume = preferences.get(f"resume_path_{offer['description_language']}") or default_resume
            result.append({
                "application": item,
                "offer": offer,
                "resume_path": resume,
            })
        return json.dumps(result, ensure_ascii=False)

    @server.tool()
    def mark_application_submitted(offer_id: str, confirmation: str = "", notes: str = "") -> str:
        """Record a real submission only after the recruitment site confirms it; the offer must already be owner-approved. Confirmation text is optional."""
        store.mark_submitted(offer_id, confirmation, notes)
        return json.dumps({"ok": True, "offer_id": offer_id}, ensure_ascii=False)

    return server
