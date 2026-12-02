from pathlib import Path
import sqlite3, json, hashlib, re
import pandas as pd
import fitz
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

MODEL="sentence-transformers/all-MiniLM-L6-v2"
COLLECTION="urbannest_brochures"

def read_csv(p):
    return pd.read_csv(p,dtype=str).fillna("") if p.exists() else pd.DataFrame()

def pick(d,*keys,default=""):
    for k in keys:
        if k in d and str(d[k]).strip(): return str(d[k]).strip()
    return default

def number(v):
    try: return float(str(v).replace(",","").replace("₹","").strip())
    except: return None

def build(data_dir:Path, db_path:Path, qdrant_dir:Path):
    if not data_dir.exists(): raise FileNotFoundError(data_dir)
    db_path.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(db_path) as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS projects(project_id TEXT PRIMARY KEY,project_name TEXT,location TEXT,property_type TEXT,configurations TEXT,description TEXT);
        CREATE TABLE IF NOT EXISTS property_units(unit_id TEXT PRIMARY KEY,project_id TEXT,unit_type TEXT,floor TEXT,area_sqft REAL,base_price REAL,status TEXT);
        CREATE TABLE IF NOT EXISTS pricing_history(pricing_id TEXT PRIMARY KEY,project_id TEXT,unit_type TEXT,effective_date TEXT,price REAL,currency TEXT);
        CREATE INDEX IF NOT EXISTS idx_units_project ON property_units(project_id);
        CREATE INDEX IF NOT EXISTS idx_prices_project_date ON pricing_history(project_id,effective_date);
        """)
        prop=data_dir/"properties"
        counts={}
        for filename,table,key,fields in [
          ("projects.csv","projects","project_id",["project_name","location","property_type","configurations","description"]),
          ("property_units.csv","property_units","unit_id",["project_id","unit_type","floor","area_sqft","base_price","status"]),
          ("pricing_history.csv","pricing_history","pricing_id",["project_id","unit_type","effective_date","price","currency"])]:
            df=read_csv(prop/filename); counts[table]=0
            for i,(_,row) in enumerate(df.iterrows(),1):
                d=row.to_dict()
                aliases={
                  "project_id":["project_id","Project ID"],"unit_id":["unit_id","Unit ID"],"pricing_id":["pricing_id","price_id","Pricing ID"],
                  "project_name":["project_name","Project Name","name"],"location":["location","Location"],
                  "property_type":["property_type","Property Type"],"configurations":["configurations","configuration","BHK"],
                  "description":["description","Description"],"unit_type":["unit_type","configuration","BHK"],
                  "floor":["floor","Floor"],"area_sqft":["area_sqft","Area Sqft","area"],"base_price":["base_price","Base Price"],
                  "status":["status","Status","availability"],"effective_date":["effective_date","Effective Date","date"],
                  "price":["price","Price","base_price"],"currency":["currency","Currency"]}
                values={}
                for field in [key]+fields:
                    values[field]=pick(d,*aliases.get(field,[field]),default=(f"PRICE-{i:05d}" if field=="pricing_id" else ""))
                if not values[key]: continue
                if "area_sqft" in values: values["area_sqft"]=number(values["area_sqft"])
                if "base_price" in values: values["base_price"]=number(values["base_price"])
                if "price" in values: values["price"]=number(values["price"])
                cols=[key]+fields
                sql=f"INSERT INTO {table}({','.join(cols)}) VALUES({','.join(['?']*len(cols))}) ON CONFLICT({key}) DO UPDATE SET "+",".join(f"{x}=excluded.{x}" for x in fields)
                c.execute(sql,[values[x] for x in cols]); counts[table]+=1
        c.commit()

    brochure_dir=data_dir/"documents"/"brochures"
    pdfs=sorted(brochure_dir.glob("*.pdf")) if brochure_dir.exists() else []
    chunks=[]; errors=[]
    for pdf in pdfs:
        try:
            doc=fitz.open(pdf)
            project=pdf.stem.replace("_"," ").replace("-"," ")
            for page_no,page in enumerate(doc,1):
                words=re.sub(r"\\s+"," ",page.get_text()).strip().split()
                start=0
                while start<len(words):
                    end=min(start+180,len(words))
                    txt=" ".join(words[start:end])
                    chunks.append({"text":txt,"project_name":project,"source_file":pdf.name,"page":page_no})
                    if end==len(words): break
                    start=max(start+1,end-35)
        except Exception as e: errors.append(f"{pdf.name}: {e}")
    indexed=0
    if chunks:
        model=SentenceTransformer(MODEL)
        vectors=model.encode([x["text"] for x in chunks],normalize_embeddings=True,show_progress_bar=True)
        qdrant_dir.mkdir(parents=True,exist_ok=True)
        client=QdrantClient(path=str(qdrant_dir))
        try:
            if client.collection_exists(COLLECTION): client.delete_collection(COLLECTION)
            client.create_collection(COLLECTION,vectors_config=VectorParams(size=int(vectors.shape[1]),distance=Distance.COSINE))
            points=[]
            for x,v in zip(chunks,vectors):
                pid=int(hashlib.sha256((x["source_file"]+str(x["page"])+x["text"]).encode()).hexdigest()[:15],16)
                points.append(PointStruct(id=pid,vector=v.tolist(),payload=x))
            for i in range(0,len(points),128): client.upsert(COLLECTION,points[i:i+128],wait=True)
            indexed=len(points)
        finally: client.close()
    report={"structured_rows":counts,"pdf_files":len(pdfs),"document_chunks":len(chunks),"indexed_chunks":indexed,"errors":errors}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/property_kb_report.json").write_text(json.dumps(report,indent=2))
    return report
