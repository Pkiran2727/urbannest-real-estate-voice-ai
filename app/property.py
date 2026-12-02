import os
import re
import hashlib
from pathlib import Path
from typing import Optional, List, Dict, Any
import sqlite3
import pandas as pd
from .db import connect, init_db
from .config import DB_PATH, QDRANT_PATH, DATA_DIR

COLLECTION_NAME = "urbannest_brochures"
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

def build_structured(data_dir: Optional[Path] = None, db_path: Optional[Path] = None) -> Dict[str, int]:
    if data_dir is None:
        data_dir = DATA_DIR
    data_dir = Path(data_dir)
    if db_path is None:
        db_path = DB_PATH
    db_path = Path(db_path)
    init_db(db_path)

    prop_dir = data_dir / "properties"
    pricing_dir = data_dir / "pricing"
    counts = {"projects": 0, "property_units": 0, "pricing_history": 0}

    with connect(db_path) as c:
        # 1. Projects
        p_csv = prop_dir / "projects.csv"
        if p_csv.exists():
            df_p = pd.read_csv(p_csv).fillna("")
            for _, r in df_p.iterrows():
                try:
                    price = float(str(r.get("base_price_lakh", "")).replace(",", "").replace("₹", ""))
                except Exception:
                    price = None
                c.execute('''
                INSERT INTO projects(project_id, project_name, location, city, property_type, configurations,
                                     possession, status, base_price_lakh, amenities, nearby, description)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(project_id) DO UPDATE SET
                  project_name=excluded.project_name, location=excluded.location, city=excluded.city,
                  property_type=excluded.property_type, configurations=excluded.configurations,
                  possession=excluded.possession, status=excluded.status, base_price_lakh=excluded.base_price_lakh,
                  amenities=excluded.amenities, nearby=excluded.nearby, description=excluded.description
                ''', (
                    str(r.get("project_id", "")).strip(),
                    str(r.get("project_name", "")).strip(),
                    str(r.get("location", "")).strip(),
                    str(r.get("city", "Hyderabad")).strip(),
                    str(r.get("property_types", "")).strip(),
                    str(r.get("property_types", "")).strip(),
                    str(r.get("possession", "")).strip(),
                    str(r.get("status", "")).strip(),
                    price,
                    str(r.get("amenities", "")).strip(),
                    str(r.get("nearby", "")).strip(),
                    str(r.get("description", "")).strip()
                ))
                counts["projects"] += 1

        # 2. Property Units
        u_csv = prop_dir / "property_units.csv"
        if u_csv.exists():
            df_u = pd.read_csv(u_csv).fillna("")
            for _, r in df_u.iterrows():
                try:
                    area = float(str(r.get("area_sqft", "")).replace(",", ""))
                except Exception:
                    area = None
                try:
                    price = float(str(r.get("indicative_price_lakh", r.get("base_price", ""))).replace(",", "").replace("₹", ""))
                except Exception:
                    price = None
                c.execute('''
                INSERT INTO property_units(unit_id, project_id, unit_type, floor, area_sqft, base_price, status)
                VALUES(?,?,?,?,?,?,?)
                ON CONFLICT(unit_id) DO UPDATE SET
                  project_id=excluded.project_id, unit_type=excluded.unit_type, floor=excluded.floor,
                  area_sqft=excluded.area_sqft, base_price=excluded.base_price, status=excluded.status
                ''', (
                    str(r.get("unit_id", "")).strip(),
                    str(r.get("project_id", "")).strip(),
                    str(r.get("unit_type", "")).strip(),
                    str(r.get("floor", "")).strip(),
                    area,
                    price,
                    str(r.get("availability", r.get("status", "AVAILABLE"))).strip()
                ))
                counts["property_units"] += 1

        # 3. Pricing History
        pr_csv = pricing_dir / "pricing_history.csv"
        if not pr_csv.exists():
            pr_csv = prop_dir / "pricing_history.csv"
        if pr_csv.exists():
            df_pr = pd.read_csv(pr_csv).fillna("")
            for i, r in df_pr.iterrows():
                pr_id = str(r.get("price_record_id", r.get("pricing_id", f"PR-{i:05d}"))).strip()
                try:
                    price = float(str(r.get("indicative_base_price_lakh", r.get("price", ""))).replace(",", "").replace("₹", ""))
                except Exception:
                    price = None
                c.execute('''
                INSERT INTO pricing_history(pricing_id, project_id, unit_type, effective_date, price, currency)
                VALUES(?,?,?,?,?,?)
                ON CONFLICT(pricing_id) DO UPDATE SET
                  project_id=excluded.project_id, unit_type=excluded.unit_type,
                  effective_date=excluded.effective_date, price=excluded.price, currency=excluded.currency
                ''', (
                    pr_id,
                    str(r.get("project_id", "")).strip(),
                    str(r.get("unit_type", "Standard")).strip(),
                    str(r.get("effective_date", "")).strip(),
                    price,
                    str(r.get("currency", "INR (Lakhs)")).strip()
                ))
                counts["pricing_history"] += 1

        c.commit()
    return counts

def build_vector_kb(data_dir: Optional[Path] = None, qdrant_dir: Optional[Path] = None) -> Dict[str, Any]:
    if data_dir is None:
        data_dir = DATA_DIR
    data_dir = Path(data_dir)
    if qdrant_dir is None:
        qdrant_dir = QDRANT_PATH
    qdrant_dir = Path(qdrant_dir)
    qdrant_dir.mkdir(parents=True, exist_ok=True)

    brochure_dir = data_dir / "documents" / "brochures"
    pdfs = sorted(brochure_dir.glob("*.pdf")) if brochure_dir.exists() else []
    chunks = []
    errors = []

    try:
        import fitz
    except ImportError:
        return {"error": "PyMuPDF (fitz) is not installed"}

    for pdf in pdfs:
        try:
            doc = fitz.open(pdf)
            project_id = pdf.stem.split("_")[0]
            project_name = pdf.stem.replace("_", " ").replace("-", " ")
            for page_no, page in enumerate(doc, 1):
                text = page.get_text()
                clean_text = re.sub(r"\s+", " ", text).strip()
                if not clean_text:
                    continue
                words = clean_text.split()
                start = 0
                while start < len(words):
                    end = min(start + 180, len(words))
                    chunk_text = " ".join(words[start:end])
                    chunks.append({
                        "text": chunk_text,
                        "project_id": project_id,
                        "project_name": project_name,
                        "source_file": pdf.name,
                        "page": page_no
                    })
                    if end == len(words):
                        break
                    start = max(start + 1, end - 35)
        except Exception as e:
            errors.append(f"{pdf.name}: {e}")

    indexed = 0
    if chunks:
        from sentence_transformers import SentenceTransformer
        from qdrant_client import QdrantClient
        from qdrant_client.models import Distance, VectorParams, PointStruct

        model = SentenceTransformer(EMBEDDING_MODEL_NAME)
        texts = [c["text"] for c in chunks]
        vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)

        client = QdrantClient(path=str(qdrant_dir))
        try:
            if client.collection_exists(COLLECTION_NAME):
                client.delete_collection(COLLECTION_NAME)
            client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(size=int(vectors.shape[1]), distance=Distance.COSINE)
            )
            points = []
            for item, vec in zip(chunks, vectors):
                uid_hash = hashlib.sha256(f"{item['source_file']}_{item['page']}_{item['text'][:40]}".encode()).hexdigest()[:15]
                pid = int(uid_hash, 16)
                points.append(PointStruct(id=pid, vector=vec.tolist(), payload=item))
            for i in range(0, len(points), 64):
                client.upsert(collection_name=COLLECTION_NAME, points=points[i:i+64], wait=True)
            indexed = len(points)
        finally:
            client.close()

    return {
        "pdf_files": len(pdfs),
        "document_chunks": len(chunks),
        "indexed_chunks": indexed,
        "errors": errors
    }

def list_all_projects(db_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    with connect(db_path) as c:
        rows = c.execute("SELECT * FROM projects ORDER BY project_name").fetchall()
        return [dict(r) for r in rows]

def get_project_facts(name_or_id: str, db_path: Optional[Path] = None) -> Dict[str, Any]:
    with connect(db_path) as c:
        query = "%" + name_or_id.strip() + "%"
        p = c.execute('''
        SELECT * FROM projects 
        WHERE lower(project_name) LIKE lower(?) OR lower(project_id) = lower(?) OR lower(location) LIKE lower(?)
        LIMIT 1
        ''', (query, name_or_id.strip(), query)).fetchone()
        if not p:
            # Fallback check
            p = c.execute("SELECT * FROM projects ORDER BY project_id LIMIT 1").fetchone()
            if not p:
                return {"error": "No project records found in database"}
        pid = p["project_id"]
        units = c.execute('''
        SELECT unit_type, status, COUNT(*) as count, MIN(base_price) as min_price, MAX(base_price) as max_price
        FROM property_units WHERE project_id=? GROUP BY unit_type, status
        ''', (pid,)).fetchall()
        
        prices = c.execute('''
        SELECT unit_type, price, currency, effective_date 
        FROM pricing_history WHERE project_id=? 
        ORDER BY effective_date DESC LIMIT 5
        ''', (pid,)).fetchall()

        available_units = c.execute('''
        SELECT unit_id, unit_type, floor, area_sqft, base_price, status 
        FROM property_units WHERE project_id=? AND status='AVAILABLE'
        ORDER BY floor LIMIT 5
        ''', (pid,)).fetchall()

        return {
            "project": dict(p),
            "units_summary": [dict(u) for u in units],
            "recent_pricing": [dict(pr) for pr in prices],
            "available_samples": [dict(au) for au in available_units],
            "source": "SQLite (Ground Truth)"
        }

def check_property_availability(project_name: str, bhk: Optional[str] = None, db_path: Optional[Path] = None) -> Dict[str, Any]:
    facts = get_project_facts(project_name, db_path)
    if "error" in facts:
        return facts
    pid = facts["project"]["project_id"]
    with connect(db_path) as c:
        if bhk:
            bhk_query = f"%{bhk.strip()}%"
            units = c.execute('''
            SELECT unit_id, unit_type, floor, area_sqft, base_price, status 
            FROM property_units 
            WHERE project_id=? AND lower(unit_type) LIKE lower(?) AND status='AVAILABLE'
            ''', (pid, bhk_query)).fetchall()
        else:
            units = c.execute('''
            SELECT unit_id, unit_type, floor, area_sqft, base_price, status 
            FROM property_units 
            WHERE project_id=? AND status='AVAILABLE'
            ''', (pid,)).fetchall()
        return {
            "project_name": facts["project"]["project_name"],
            "location": facts["project"]["location"],
            "requested_bhk": bhk,
            "available_count": len(units),
            "available_units": [dict(u) for u in units[:6]],
            "source": "SQLite (Ground Truth)"
        }

def search_brochures(query: str, limit: int = 3, qdrant_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    if qdrant_dir is None:
        qdrant_dir = QDRANT_PATH
    qdrant_dir = Path(qdrant_dir)
    try:
        from sentence_transformers import SentenceTransformer
        from qdrant_client import QdrantClient
        if not qdrant_dir.exists():
            return [{"info": "Brochure index directory not yet initialized"}]
        client = QdrantClient(path=str(qdrant_dir))
        try:
            if not client.collection_exists(COLLECTION_NAME):
                return [{"info": "Brochure collection not built yet"}]
            model = SentenceTransformer(EMBEDDING_MODEL_NAME)
            vec = model.encode(query, normalize_embeddings=True).tolist()
            result = client.query_points(collection_name=COLLECTION_NAME, query=vec, limit=limit, with_payload=True)
            return [p.payload or {} for p in result.points]
        finally:
            client.close()
    except Exception as e:
        return [{"warning": f"Brochure retrieval fallback: {e}"}]
