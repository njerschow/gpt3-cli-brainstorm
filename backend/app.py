"""
Photo Search Webapp - Backend API
Uses CLIP model for semantic image search by text or reference image.
"""

import os
import uuid
import json
import shutil
from pathlib import Path
from typing import Optional, List
from datetime import datetime

import numpy as np
from PIL import Image
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
import torch
from sentence_transformers import SentenceTransformer

# Initialize FastAPI app
app = FastAPI(title="Photo Search", description="Semantic photo search using CLIP")

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Paths
BASE_DIR = Path(__file__).parent.parent
UPLOADS_DIR = BASE_DIR / "uploads"
DATA_FILE = BASE_DIR / "photo_data.json"
EMBEDDINGS_FILE = BASE_DIR / "embeddings.npy"

# Ensure uploads directory exists
UPLOADS_DIR.mkdir(exist_ok=True)

# Initialize CLIP model (using sentence-transformers for easier API)
print("Loading CLIP model...")
model = SentenceTransformer("clip-ViT-B-32")
print("CLIP model loaded!")


class PhotoData(BaseModel):
    """Photo metadata structure"""
    id: str
    filename: str
    original_name: str
    upload_date: str


class SearchResult(BaseModel):
    """Search result structure"""
    id: str
    filename: str
    original_name: str
    score: float


def load_photo_data() -> dict:
    """Load photo metadata from JSON file"""
    if DATA_FILE.exists():
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {"photos": []}


def save_photo_data(data: dict):
    """Save photo metadata to JSON file"""
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


def load_embeddings() -> Optional[np.ndarray]:
    """Load embeddings from numpy file"""
    if EMBEDDINGS_FILE.exists():
        return np.load(EMBEDDINGS_FILE)
    return None


def save_embeddings(embeddings: np.ndarray):
    """Save embeddings to numpy file"""
    np.save(EMBEDDINGS_FILE, embeddings)


def get_image_embedding(image: Image.Image) -> np.ndarray:
    """Generate CLIP embedding for an image"""
    embedding = model.encode(image, convert_to_numpy=True)
    return embedding / np.linalg.norm(embedding)  # Normalize


def get_text_embedding(text: str) -> np.ndarray:
    """Generate CLIP embedding for text"""
    embedding = model.encode(text, convert_to_numpy=True)
    return embedding / np.linalg.norm(embedding)  # Normalize


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Calculate cosine similarity between two vectors"""
    return float(np.dot(a, b))


@app.get("/")
async def root():
    """Redirect to frontend"""
    return FileResponse(BASE_DIR / "frontend" / "index.html")


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "model": "clip-ViT-B-32"}


@app.post("/api/upload")
async def upload_photo(file: UploadFile = File(...)):
    """Upload a photo and generate its embedding"""
    # Validate file type
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    # Generate unique ID and filename
    photo_id = str(uuid.uuid4())
    ext = Path(file.filename).suffix.lower() if file.filename else ".jpg"
    if ext not in [".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"]:
        ext = ".jpg"
    new_filename = f"{photo_id}{ext}"
    file_path = UPLOADS_DIR / new_filename

    # Save uploaded file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Generate embedding
    try:
        image = Image.open(file_path).convert("RGB")
        embedding = get_image_embedding(image)
    except Exception as e:
        # Clean up on failure
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Failed to process image: {str(e)}")

    # Load existing data
    data = load_photo_data()
    embeddings = load_embeddings()

    # Add new photo metadata
    photo_info = {
        "id": photo_id,
        "filename": new_filename,
        "original_name": file.filename or "unknown",
        "upload_date": datetime.now().isoformat()
    }
    data["photos"].append(photo_info)

    # Add new embedding
    if embeddings is None:
        embeddings = embedding.reshape(1, -1)
    else:
        embeddings = np.vstack([embeddings, embedding])

    # Save updated data
    save_photo_data(data)
    save_embeddings(embeddings)

    return {"message": "Photo uploaded successfully", "photo": photo_info}


@app.post("/api/upload-batch")
async def upload_photos_batch(files: List[UploadFile] = File(...)):
    """Upload multiple photos at once"""
    results = []
    errors = []

    for file in files:
        try:
            # Validate file type
            if not file.content_type or not file.content_type.startswith("image/"):
                errors.append({"filename": file.filename, "error": "Not an image file"})
                continue

            # Generate unique ID and filename
            photo_id = str(uuid.uuid4())
            ext = Path(file.filename).suffix.lower() if file.filename else ".jpg"
            if ext not in [".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"]:
                ext = ".jpg"
            new_filename = f"{photo_id}{ext}"
            file_path = UPLOADS_DIR / new_filename

            # Save uploaded file
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            # Generate embedding
            image = Image.open(file_path).convert("RGB")
            embedding = get_image_embedding(image)

            # Load existing data
            data = load_photo_data()
            embeddings = load_embeddings()

            # Add new photo metadata
            photo_info = {
                "id": photo_id,
                "filename": new_filename,
                "original_name": file.filename or "unknown",
                "upload_date": datetime.now().isoformat()
            }
            data["photos"].append(photo_info)

            # Add new embedding
            if embeddings is None:
                embeddings = embedding.reshape(1, -1)
            else:
                embeddings = np.vstack([embeddings, embedding])

            # Save updated data
            save_photo_data(data)
            save_embeddings(embeddings)

            results.append(photo_info)

        except Exception as e:
            errors.append({"filename": file.filename, "error": str(e)})

    return {
        "uploaded": len(results),
        "failed": len(errors),
        "photos": results,
        "errors": errors
    }


@app.get("/api/photos")
async def list_photos():
    """List all uploaded photos"""
    data = load_photo_data()
    return {"photos": data["photos"], "total": len(data["photos"])}


@app.get("/api/photos/{photo_id}")
async def get_photo(photo_id: str):
    """Get a specific photo by ID"""
    data = load_photo_data()
    for photo in data["photos"]:
        if photo["id"] == photo_id:
            file_path = UPLOADS_DIR / photo["filename"]
            if file_path.exists():
                return FileResponse(file_path)
    raise HTTPException(status_code=404, detail="Photo not found")


@app.delete("/api/photos/{photo_id}")
async def delete_photo(photo_id: str):
    """Delete a photo by ID"""
    data = load_photo_data()
    embeddings = load_embeddings()

    # Find photo index
    photo_index = None
    for i, photo in enumerate(data["photos"]):
        if photo["id"] == photo_id:
            photo_index = i
            break

    if photo_index is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    # Delete file
    photo = data["photos"][photo_index]
    file_path = UPLOADS_DIR / photo["filename"]
    file_path.unlink(missing_ok=True)

    # Remove from data
    data["photos"].pop(photo_index)

    # Remove embedding
    if embeddings is not None and len(embeddings) > photo_index:
        embeddings = np.delete(embeddings, photo_index, axis=0)
        if len(embeddings) > 0:
            save_embeddings(embeddings)
        else:
            EMBEDDINGS_FILE.unlink(missing_ok=True)

    save_photo_data(data)

    return {"message": "Photo deleted successfully"}


@app.post("/api/search/text")
async def search_by_text(query: str = Form(...), limit: int = Form(20)):
    """Search photos by text description"""
    data = load_photo_data()
    embeddings = load_embeddings()

    if not data["photos"] or embeddings is None:
        return {"results": [], "query": query}

    # Generate text embedding
    query_embedding = get_text_embedding(query)

    # Calculate similarities
    similarities = np.dot(embeddings, query_embedding)

    # Get top results
    top_indices = np.argsort(similarities)[::-1][:limit]

    results = []
    for idx in top_indices:
        if idx < len(data["photos"]):
            photo = data["photos"][idx]
            results.append({
                "id": photo["id"],
                "filename": photo["filename"],
                "original_name": photo["original_name"],
                "score": float(similarities[idx])
            })

    return {"results": results, "query": query}


@app.post("/api/search/image")
async def search_by_image(file: UploadFile = File(...), limit: int = Form(20)):
    """Search for similar photos using a reference image"""
    # Validate file type
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    data = load_photo_data()
    embeddings = load_embeddings()

    if not data["photos"] or embeddings is None:
        return {"results": [], "message": "No photos in database"}

    # Read and process image
    try:
        image = Image.open(file.file).convert("RGB")
        query_embedding = get_image_embedding(image)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to process image: {str(e)}")

    # Calculate similarities
    similarities = np.dot(embeddings, query_embedding)

    # Get top results
    top_indices = np.argsort(similarities)[::-1][:limit]

    results = []
    for idx in top_indices:
        if idx < len(data["photos"]):
            photo = data["photos"][idx]
            results.append({
                "id": photo["id"],
                "filename": photo["filename"],
                "original_name": photo["original_name"],
                "score": float(similarities[idx])
            })

    return {"results": results}


@app.post("/api/search/photo/{photo_id}")
async def search_similar_to_photo(photo_id: str, limit: int = 20):
    """Find photos similar to an existing photo in the database"""
    data = load_photo_data()
    embeddings = load_embeddings()

    if not data["photos"] or embeddings is None:
        return {"results": []}

    # Find the photo index
    photo_index = None
    for i, photo in enumerate(data["photos"]):
        if photo["id"] == photo_id:
            photo_index = i
            break

    if photo_index is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    # Get the embedding for this photo
    query_embedding = embeddings[photo_index]

    # Calculate similarities
    similarities = np.dot(embeddings, query_embedding)

    # Get top results (excluding the query photo itself)
    top_indices = np.argsort(similarities)[::-1]

    results = []
    for idx in top_indices:
        if idx < len(data["photos"]) and idx != photo_index:
            photo = data["photos"][idx]
            results.append({
                "id": photo["id"],
                "filename": photo["filename"],
                "original_name": photo["original_name"],
                "score": float(similarities[idx])
            })
            if len(results) >= limit:
                break

    return {"results": results, "source_photo": data["photos"][photo_index]}


# Mount static files
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "frontend")), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
