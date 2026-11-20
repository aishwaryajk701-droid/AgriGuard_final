"""Location- and hazard-aware Indian agricultural scheme recommender (LangChain + Chroma)."""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.config import settings
from app.services.government_scheme_service import GovernmentSchemeService

logger = logging.getLogger(__name__)

FLOOD_HAZARD = "Flood"


class SchemeRAGService:
    _vectorstore = None
    _indexed = False

    @classmethod
    def recommend_for_location(
        cls,
        state_name: Optional[str],
        district_name: Optional[str],
        hazards: List[str],
        flood_percentage: Optional[float] = None,
        earthquake_alert: bool = False,
    ) -> Dict[str, Any]:
        threshold = settings.FLOOD_RELIEF_THRESHOLD_PCT
        flood_high = flood_percentage is not None and flood_percentage > threshold
        active_hazards = [h for h in hazards if h]
        if flood_high and FLOOD_HAZARD not in [h.lower().capitalize() for h in active_hazards]:
            active_hazards.append("Flood")
        if earthquake_alert and "Earthquake" not in active_hazards:
            active_hazards.append("Earthquake")

        rainfall_alert = "Extreme Rainfall" in active_hazards
        show_relief = flood_high or earthquake_alert or rainfall_alert
        structured = []
        seen = set()
        for hazard in active_hazards:
            if not state_name:
                matching_schemes = [
                    scheme
                    for scheme in GovernmentSchemeService.get_all_schemes(hazard=hazard)
                    if (scheme.get("scope") or "").upper() == "CENTRAL"
                ]
            else:
                matching_schemes = GovernmentSchemeService.get_all_schemes(
                    state=state_name,
                    district=district_name,
                    hazard=hazard,
                )
            for scheme in matching_schemes:
                code = scheme.get("scheme_code")
                if code in seen:
                    continue
                seen.add(code)
                structured.append(scheme)

        # Retrieval may rank relevant candidates, but only the authoritative structured
        # state/hazard filters can make a scheme eligible for this response.
        rag_hits = cls._rag_query(state_name, district_name, active_hazards)
        rag_order = {
            hit.get("scheme_code"): index
            for index, hit in enumerate(rag_hits)
            if hit.get("scheme_code") in seen
        }
        structured.sort(
            key=lambda scheme: rag_order.get(scheme.get("scheme_code"), len(rag_order))
        )

        apply_targets = [
            s
            for s in structured
            if show_relief
            and any(
                any(h.lower() in (anom or "").lower() for h in active_hazards)
                for anom in s.get("applicable_anomalies", [])
            )
        ]

        return {
            "show_apply_relief_button": show_relief,
            "flood_threshold_pct": threshold,
            "flood_percentage": flood_percentage,
            "earthquake_alert": earthquake_alert,
            "state_name": state_name,
            "district_name": district_name,
            "hazards": active_hazards,
            "schemes": structured,
            "apply_schemes": apply_targets,
            "rag_engine": "langchain+chromadb" if cls._vectorstore is not None else "structured_filter",
        }

    @classmethod
    def _rag_query(
        cls,
        state_name: Optional[str],
        district_name: Optional[str],
        hazards: List[str],
    ) -> List[Dict[str, Any]]:
        if os.getenv("AGRIGUARD_ENABLE_CHROMA", "true").lower() not in ("1", "true", "yes"):
            return []
        store = cls._get_vectorstore()
        if store is None:
            return []
        query = (
            f"Indian agricultural disaster relief and crop insurance schemes for "
            f"{', '.join(hazards) or 'natural hazard'} in {district_name or ''} {state_name or 'India'}. "
            f"Include PMFBY, SDRF, NDRF and applicable state disaster relief."
        )
        try:
            docs = store.similarity_search(query, k=8)
            hits = []
            for doc in docs:
                meta = doc.metadata or {}
                hits.append(
                    {
                        "scheme_code": meta.get("scheme_code"),
                        "scheme_name": meta.get("scheme_name"),
                        "snippet": (doc.page_content or "")[:400],
                    }
                )
            return hits
        except Exception as exc:
            logger.info("Chroma scheme query skipped: %s", exc)
            return []

    @classmethod
    def _get_vectorstore(cls):
        if cls._vectorstore is not None:
            return cls._vectorstore
        try:
            from langchain_core.documents import Document
            from langchain_community.vectorstores import Chroma
            from langchain_community.embeddings import HuggingFaceEmbeddings
        except Exception as exc:
            logger.info("LangChain/Chroma not available: %s", exc)
            return None

        persist_dir = Path(settings.CHROMA_SCHEMES_DIR)
        persist_dir.mkdir(parents=True, exist_ok=True)
        try:
            embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
            documents = []
            for scheme in GovernmentSchemeService.SCHEMES_DATABASE:
                text = (
                    f"Scheme: {scheme.get('scheme_name')} ({scheme.get('scheme_code')}). "
                    f"Scope: {scheme.get('scope')}. State: {scheme.get('state')}. "
                    f"Hazards: {', '.join(scheme.get('applicable_anomalies') or [])}. "
                    f"Districts: {', '.join(scheme.get('applicable_districts') or [])}. "
                    f"Summary: {scheme.get('summary')}. Why relevant: {scheme.get('why_relevant')}. "
                    f"Portal: {scheme.get('official_portal_url')}."
                )
                documents.append(
                    Document(
                        page_content=text,
                        metadata={
                            "scheme_code": scheme.get("scheme_code") or "",
                            "scheme_name": scheme.get("scheme_name") or "",
                            "state": scheme.get("state") or "",
                        },
                    )
                )
            cls._vectorstore = Chroma.from_documents(
                documents=documents,
                embedding=embeddings,
                persist_directory=str(persist_dir),
                collection_name="agriguard_schemes",
            )
            cls._indexed = True
            return cls._vectorstore
        except Exception as exc:
            logger.info("Could not build Chroma scheme index: %s", exc)
            return None
