from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import sqlite3
import os
import json

app = FastAPI(title="ISL Sense API")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database setup
DB_PATH = "detections.db"

def init_db():
    """Initialize SQLite database"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            word TEXT NOT NULL,
            confidence REAL NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

# Initialize database on startup
init_db()

class DetectionRequest(BaseModel):
    word: str
    confidence: float

class DetectionResponse(BaseModel):
    id: int
    word: str
    confidence: float
    timestamp: str

class StatsResponse(BaseModel):
    total_detections: int
    unique_gestures: int

@app.get("/")
def root():
    return {"message": "ISL Sense API is running"}

@app.post("/api/detections", response_model=DetectionResponse)
def create_detection(detection: DetectionRequest):
    """Store a new gesture detection"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        timestamp = datetime.now().isoformat()
        cursor.execute(
            "INSERT INTO detections (word, confidence, timestamp) VALUES (?, ?, ?)",
            (detection.word, detection.confidence, timestamp)
        )
        conn.commit()
        detection_id = cursor.lastrowid
        conn.close()
        
        return DetectionResponse(
            id=detection_id,
            word=detection.word,
            confidence=detection.confidence,
            timestamp=timestamp
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/history")
def get_history(limit: int = 5):
    """Get recent detection history"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, word, confidence, timestamp FROM detections ORDER BY timestamp DESC LIMIT ?",
            (limit,)
        )
        rows = cursor.fetchall()
        conn.close()
        
        history = [
            {
                "id": row[0],
                "word": row[1],
                "confidence": row[2],
                "timestamp": row[3]
            }
            for row in rows
        ]
        return history
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/stats", response_model=StatsResponse)
def get_stats():
    """Get detection statistics"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Total detections
        cursor.execute("SELECT COUNT(*) FROM detections")
        total_detections = cursor.fetchone()[0]
        
        # Unique gestures
        cursor.execute("SELECT COUNT(DISTINCT word) FROM detections")
        unique_gestures = cursor.fetchone()[0]
        
        conn.close()
        
        return StatsResponse(
            total_detections=total_detections,
            unique_gestures=unique_gestures
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    print("Starting ISL Sense Backend Server...")
    print("API will be available at http://localhost:8000")
    print("Frontend should connect to http://localhost:8000/api")
    uvicorn.run(app, host="0.0.0.0", port=8000)
