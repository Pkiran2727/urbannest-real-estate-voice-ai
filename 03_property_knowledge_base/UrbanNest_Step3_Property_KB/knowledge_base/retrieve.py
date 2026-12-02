from pathlib import Path
import sqlite3
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from .build import MODEL,COLLECTION

def search(qdrant_dir:Path,query:str,limit:int=5):
    model=SentenceTransformer(MODEL); vector=model.encode(query,normalize_embeddings=True).tolist()
    client=QdrantClient(path=str(qdrant_dir))
    try:
        result=client.query_points(collection_name=COLLECTION,query=vector,limit=limit,with_payload=True)
        return [{"score":p.score,**(p.payload or {})} for p in result.points]
    finally: client.close()

def project_facts(db_path:Path,name:str):
    with sqlite3.connect(db_path) as c:
        c.row_factory=sqlite3.Row
        p=c.execute("SELECT * FROM projects WHERE lower(project_name)=lower(?) OR lower(project_id)=lower(?)",(name,name)).fetchone()
        if not p: return {"error":f"No project found: {name}"}
        pid=p["project_id"]
        units=c.execute("SELECT unit_type,status,COUNT(*) AS count FROM property_units WHERE project_id=? GROUP BY unit_type,status",(pid,)).fetchall()
        prices=c.execute("""SELECT unit_type,price,currency,effective_date FROM pricing_history WHERE project_id=? AND effective_date=(SELECT MAX(effective_date) FROM pricing_history WHERE project_id=?)""",(pid,pid)).fetchall()
        return {"project":dict(p),"unit_summary":[dict(x) for x in units],"latest_price_rows":[dict(x) for x in prices],"source":"SQLite"}
