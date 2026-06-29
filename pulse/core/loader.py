"""
pulse.core.loader
==================
Responsible for loading any CSV into memory.

Two layers on purpose:
1. peek_csv_structure() -> pure Python (csv.DictReader, lists, dicts).
   No pandas. This is the fast, dependency-light first look at a file.
2. load_csv() / save_csv() -> pandas, for the real cleaning/analysis work.
"""
import csv
import os 
from typing import List, Dict, Any 

import pandas as pd
from pulse.utils.logger import get_logger

logger = get_logger(__name__)

def peek_csv_structure(path: str, sample_rows: int = 5) -> Dict[str,Any]:
    if not os.path.exists(path):
        raise FileNotFoundError(f"CSV not found at:{path}")

    sample: List[Dict[str,str]] = []
    with open(path,newline="",encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns  = reader.fieldnames or []
        row_count = 0
        for i , row in enumerate(reader):
            row_count += 1 
            if i < sample_rows:
                sample.append(dict(row))
    
    logger.info(f"Peeked{path}: {row_count} rows,{len(columns)} columns")
    return{
        "path": path,
        "columns": list(columns),
        "n_columns":len(columns),
        "row_count":row_count,
        "sample_rows":sample
    }

def load_csv(path:str) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(f"CSV not found at:{path}")
    df = pd.read_csv(path)
    logger.info(f"Loaded {path}-> shape={df.shape}")
    return df 

def save_csv(df: pd.DataFrame,path: str)-> None:
    os.makedirs(os.path.dirname(path),exist_ok=True)
    df.to_csv(path, index=False)
    logger.info(f"Saved dataset -> {path} (shape={df.shape})")