/**
 * Photo Search - Frontend Application
 * Handles photo uploads, text search, and image similarity search
 */

const API_BASE = '';

// State
let currentPhotoId = null;
let searchImageFile = null;

// DOM Elements
const tabs = document.querySelectorAll('.tab');
const tabContents = document.querySelectorAll('.tab-content');

// Search elements
const textSearchForm = document.getElementById('text-search-form');
const searchQuery = document.getElementById('search-query');
const searchDropZone = document.getElementById('search-drop-zone');
const searchImageInput = document.getElementById('search-image-input');
const searchPreview = document.getElementById('search-preview');
const searchByImageBtn = document.getElementById('search-by-image-btn');
const searchResults = document.getElementById('search-results');
const resultsInfo = document.getElementById('results-info');
const resultsGrid = document.getElementById('results-grid');

// Upload elements
const uploadDropZone = document.getElementById('upload-drop-zone');
const uploadInput = document.getElementById('upload-input');
const uploadProgress = document.getElementById('upload-progress');
const progressFill = document.getElementById('progress-fill');
const uploadStatus = document.getElementById('upload-status');
const uploadResults = document.getElementById('upload-results');

// Gallery elements
const galleryGrid = document.getElementById('gallery-grid');
const photoCount = document.getElementById('photo-count');
const emptyGallery = document.getElementById('empty-gallery');

// Modal elements
const modal = document.getElementById('photo-modal');
const modalImage = document.getElementById('modal-image');
const modalTitle = document.getElementById('modal-title');
const modalClose = document.getElementById('modal-close');
const findSimilarBtn = document.getElementById('find-similar-btn');
const deletePhotoBtn = document.getElementById('delete-photo-btn');

// Tab switching
tabs.forEach(tab => {
    tab.addEventListener('click', () => {
        const tabId = tab.dataset.tab;

        tabs.forEach(t => t.classList.remove('active'));
        tabContents.forEach(tc => tc.classList.remove('active'));

        tab.classList.add('active');
        document.getElementById(tabId).classList.add('active');

        if (tabId === 'gallery') {
            loadGallery();
        }
    });
});

// Text search
textSearchForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const query = searchQuery.value.trim();
    if (!query) return;

    await performTextSearch(query);
});

async function performTextSearch(query) {
    resultsGrid.innerHTML = '<div class="loading"></div>';
    searchResults.hidden = false;
    resultsInfo.textContent = `Searching for "${query}"...`;

    try {
        const formData = new FormData();
        formData.append('query', query);

        const response = await fetch(`${API_BASE}/api/search/text`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();
        displayResults(data.results, `Found ${data.results.length} results for "${query}"`);
    } catch (error) {
        console.error('Search error:', error);
        resultsInfo.textContent = 'Search failed. Please try again.';
        resultsGrid.innerHTML = '';
    }
}

// Image search drop zone
setupDropZone(searchDropZone, searchImageInput, handleSearchImageSelect);

function handleSearchImageSelect(files) {
    if (files.length === 0) return;

    const file = files[0];
    if (!file.type.startsWith('image/')) {
        alert('Please select an image file');
        return;
    }

    searchImageFile = file;

    const reader = new FileReader();
    reader.onload = (e) => {
        searchPreview.src = e.target.result;
        searchPreview.hidden = false;
        searchDropZone.querySelector('.drop-content').hidden = true;
        searchByImageBtn.disabled = false;
    };
    reader.readAsDataURL(file);
}

searchByImageBtn.addEventListener('click', async () => {
    if (!searchImageFile) return;

    resultsGrid.innerHTML = '<div class="loading"></div>';
    searchResults.hidden = false;
    resultsInfo.textContent = 'Searching for similar images...';

    try {
        const formData = new FormData();
        formData.append('file', searchImageFile);

        const response = await fetch(`${API_BASE}/api/search/image`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();
        displayResults(data.results, `Found ${data.results.length} similar images`);
    } catch (error) {
        console.error('Image search error:', error);
        resultsInfo.textContent = 'Search failed. Please try again.';
        resultsGrid.innerHTML = '';
    }
});

// Display search results
function displayResults(results, info) {
    resultsInfo.textContent = info;
    resultsGrid.innerHTML = '';

    if (results.length === 0) {
        resultsGrid.innerHTML = '<p style="color: var(--text-muted);">No matching photos found.</p>';
        return;
    }

    results.forEach(photo => {
        const card = createPhotoCard(photo, true);
        resultsGrid.appendChild(card);
    });
}

// Upload drop zone
setupDropZone(uploadDropZone, uploadInput, handleUploadFiles);

async function handleUploadFiles(files) {
    if (files.length === 0) return;

    // Filter to only images
    const imageFiles = Array.from(files).filter(f => f.type.startsWith('image/'));
    if (imageFiles.length === 0) {
        alert('Please select image files');
        return;
    }

    uploadProgress.hidden = false;
    uploadResults.hidden = true;
    progressFill.style.width = '0%';
    uploadStatus.textContent = `Uploading ${imageFiles.length} photos...`;

    let uploaded = 0;
    let failed = 0;

    for (let i = 0; i < imageFiles.length; i++) {
        try {
            const formData = new FormData();
            formData.append('file', imageFiles[i]);

            const response = await fetch(`${API_BASE}/api/upload`, {
                method: 'POST',
                body: formData
            });

            if (response.ok) {
                uploaded++;
            } else {
                failed++;
            }
        } catch (error) {
            console.error('Upload error:', error);
            failed++;
        }

        const progress = ((i + 1) / imageFiles.length) * 100;
        progressFill.style.width = `${progress}%`;
        uploadStatus.textContent = `Uploading... ${i + 1}/${imageFiles.length}`;
    }

    uploadStatus.textContent = 'Upload complete!';
    uploadResults.hidden = false;
    uploadResults.innerHTML = `Successfully uploaded ${uploaded} photo${uploaded !== 1 ? 's' : ''}` +
        (failed > 0 ? `. ${failed} failed.` : '');

    // Reset after a delay
    setTimeout(() => {
        uploadProgress.hidden = true;
        progressFill.style.width = '0%';
    }, 2000);
}

// Gallery
async function loadGallery() {
    galleryGrid.innerHTML = '<div class="loading"></div>';
    emptyGallery.hidden = true;

    try {
        const response = await fetch(`${API_BASE}/api/photos`);
        const data = await response.json();

        photoCount.textContent = `${data.total} photos`;
        galleryGrid.innerHTML = '';

        if (data.photos.length === 0) {
            emptyGallery.hidden = false;
            return;
        }

        // Reverse to show newest first
        data.photos.reverse().forEach(photo => {
            const card = createPhotoCard(photo);
            galleryGrid.appendChild(card);
        });
    } catch (error) {
        console.error('Failed to load gallery:', error);
        galleryGrid.innerHTML = '<p style="color: var(--text-muted);">Failed to load photos.</p>';
    }
}

// Create photo card element
function createPhotoCard(photo, showScore = false) {
    const card = document.createElement('div');
    card.className = 'photo-card';
    card.dataset.id = photo.id;

    const img = document.createElement('img');
    img.src = `/uploads/${photo.filename}`;
    img.alt = photo.original_name;
    img.loading = 'lazy';
    card.appendChild(img);

    if (showScore && photo.score !== undefined) {
        const score = document.createElement('div');
        score.className = 'score-badge';
        score.textContent = `${Math.round(photo.score * 100)}%`;
        card.appendChild(score);
    }

    const name = document.createElement('div');
    name.className = 'photo-name';
    name.textContent = photo.original_name;
    card.appendChild(name);

    card.addEventListener('click', () => openModal(photo));

    return card;
}

// Modal
function openModal(photo) {
    currentPhotoId = photo.id;
    modalImage.src = `/uploads/${photo.filename}`;
    modalTitle.textContent = photo.original_name;
    modal.hidden = false;
    document.body.style.overflow = 'hidden';
}

function closeModal() {
    modal.hidden = true;
    document.body.style.overflow = '';
    currentPhotoId = null;
}

modalClose.addEventListener('click', closeModal);
modal.addEventListener('click', (e) => {
    if (e.target === modal) closeModal();
});

document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !modal.hidden) {
        closeModal();
    }
});

findSimilarBtn.addEventListener('click', async () => {
    if (!currentPhotoId) return;

    closeModal();

    // Switch to search tab
    tabs.forEach(t => t.classList.remove('active'));
    tabContents.forEach(tc => tc.classList.remove('active'));
    document.querySelector('[data-tab="search"]').classList.add('active');
    document.getElementById('search').classList.add('active');

    // Perform similar search
    resultsGrid.innerHTML = '<div class="loading"></div>';
    searchResults.hidden = false;
    resultsInfo.textContent = 'Finding similar photos...';

    try {
        const response = await fetch(`${API_BASE}/api/search/photo/${currentPhotoId}`, {
            method: 'POST'
        });

        const data = await response.json();
        displayResults(data.results, `Found ${data.results.length} similar photos`);
    } catch (error) {
        console.error('Similar search error:', error);
        resultsInfo.textContent = 'Search failed. Please try again.';
        resultsGrid.innerHTML = '';
    }
});

deletePhotoBtn.addEventListener('click', async () => {
    if (!currentPhotoId) return;

    if (!confirm('Are you sure you want to delete this photo?')) return;

    try {
        const response = await fetch(`${API_BASE}/api/photos/${currentPhotoId}`, {
            method: 'DELETE'
        });

        if (response.ok) {
            closeModal();
            loadGallery();
        } else {
            alert('Failed to delete photo');
        }
    } catch (error) {
        console.error('Delete error:', error);
        alert('Failed to delete photo');
    }
});

// Utility: Setup drop zone
function setupDropZone(dropZone, fileInput, handler) {
    dropZone.addEventListener('click', () => fileInput.click());

    fileInput.addEventListener('change', (e) => {
        handler(e.target.files);
        fileInput.value = '';
    });

    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('dragover');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        handler(e.dataTransfer.files);
    });
}

// Initial load
loadGallery();
