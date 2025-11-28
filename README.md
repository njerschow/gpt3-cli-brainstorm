# Photo Search

A semantic photo search webapp that lets you upload photos and find them using natural language descriptions or by uploading a reference image.

## Features

- **Upload Photos**: Drag and drop or select multiple photos to upload
- **Search by Description**: Find photos using natural language (e.g., "sunset at the beach", "dog playing in snow")
- **Search by Image**: Upload a reference image to find similar photos in your collection
- **Find Similar**: Click on any photo to find other similar photos
- **Gallery View**: Browse all your uploaded photos

## How It Works

This app uses OpenAI's CLIP (Contrastive Language-Image Pre-training) model to create embeddings for both images and text. When you search:

1. **Text Search**: Your query is converted to an embedding and compared against all photo embeddings
2. **Image Search**: The reference image is converted to an embedding and compared against all photo embeddings

The similarity scores determine which photos are most relevant to your search.

## Requirements

- Python 3.9+
- ~2GB disk space for the CLIP model

## Installation

1. Clone this repository:
```bash
git clone https://github.com/njerschow/gpt3-cli-brainstorm.git
cd gpt3-cli-brainstorm
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the App

Start the server:
```bash
python backend/app.py
```

Or with uvicorn directly:
```bash
uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
```

Open your browser to [http://localhost:8000](http://localhost:8000)

## Usage

### Uploading Photos

1. Click the "Upload" tab
2. Drag and drop photos onto the upload area, or click to select files
3. Wait for the upload to complete (each photo is processed with CLIP)

### Searching Photos

**By Text:**
1. Click the "Search" tab
2. Enter a description (e.g., "people at a party", "mountain landscape")
3. Click "Search" to see matching photos

**By Image:**
1. Click the "Search" tab
2. Drop a reference image into the image search area
3. Click "Find Similar Photos"

**Find Similar:**
1. Click on any photo in the gallery or search results
2. Click "Find Similar" to see photos similar to that one

## Project Structure

```
photo-search/
├── backend/
│   └── app.py          # FastAPI backend with CLIP
├── frontend/
│   ├── index.html      # Main HTML page
│   ├── styles.css      # Styling
│   └── app.js          # Frontend JavaScript
├── uploads/            # Uploaded photos directory
├── requirements.txt    # Python dependencies
└── README.md
```

## API Endpoints

- `POST /api/upload` - Upload a single photo
- `POST /api/upload-batch` - Upload multiple photos
- `GET /api/photos` - List all photos
- `GET /api/photos/{id}` - Get a specific photo
- `DELETE /api/photos/{id}` - Delete a photo
- `POST /api/search/text` - Search by text description
- `POST /api/search/image` - Search by reference image
- `POST /api/search/photo/{id}` - Find similar to existing photo

## Tech Stack

- **Backend**: Python, FastAPI
- **ML Model**: CLIP (via sentence-transformers)
- **Frontend**: Vanilla HTML, CSS, JavaScript
- **Storage**: File system + JSON + NumPy arrays

## Performance Notes

- First startup takes a minute to download and load the CLIP model (~400MB)
- Each photo upload takes 1-3 seconds to process (depending on your hardware)
- Searches are instant (just vector similarity calculations)
- Works well with thousands of photos
