"""Image crop API — extract the top photo from composite images."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, Field

from cropper import crop_top_photo, decode_base64_image, encode_base64_image

OPENAPI_DESCRIPTION = """
API untuk crop gambar komposit (foto + teks) dan mengembalikan hasil dalam **base64**.

## Alur
1. Kirim gambar komposit sebagai string base64
2. API mendeteksi kotak foto di bagian atas (tanpa blok teks di bawah)
3. Hasil crop dikembalikan sebagai base64 PNG

## Endpoint lain
- **Swagger UI:** `/docs`
- **ReDoc:** `/redoc`
- **Test UI:** `/ui`
"""

app = FastAPI(
    title="Image Crop API",
    description=OPENAPI_DESCRIPTION,
    version="1.0.0",
    contact={"name": "Image Crop API"},
    license_info={"name": "MIT"},
    openapi_tags=[
        {
            "name": "crop",
            "description": "Operasi crop gambar komposit ke base64.",
        },
        {
            "name": "ui",
            "description": "Antarmuka web untuk testing API.",
        },
    ],
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)


class CropRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "image": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
                }
            ]
        }
    )

    image: str = Field(
        ...,
        description="Gambar input dalam format base64. Mendukung prefix data-URI (`data:image/png;base64,...`).",
        examples=["iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="],
    )


class CropResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "image": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
                }
            ]
        }
    )

    image: str = Field(
        ...,
        description="Gambar hasil crop dalam format base64 (PNG).",
        examples=["iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="],
    )


class ErrorResponse(BaseModel):
    detail: str = Field(..., description="Pesan error.", examples=["Failed to crop image: Invalid base64"])


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.get("/swagger", include_in_schema=False)
def swagger_redirect() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.post(
    "/crop",
    response_model=CropResponse,
    tags=["crop"],
    summary="Crop gambar komposit",
    description=(
        "Menerima gambar komposit (foto di atas + teks di bawah) sebagai base64, "
        "lalu mengembalikan hanya bagian foto di kotak gambar sebagai base64 PNG."
    ),
    responses={
        200: {
            "description": "Crop berhasil",
            "content": {"application/json": {"example": {"image": "<base64_png>"}}},
        },
        400: {
            "description": "Request tidak valid atau gagal diproses",
            "model": ErrorResponse,
        },
    },
)
def crop_image(body: CropRequest) -> CropResponse:
    try:
        source = decode_base64_image(body.image)
        cropped = crop_top_photo(source)
        return CropResponse(image=encode_base64_image(cropped))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to crop image: {exc}") from exc


@app.get(
    "/ui",
    response_class=HTMLResponse,
    tags=["ui"],
    summary="Test UI",
    description="Halaman web untuk upload gambar, test endpoint `/crop`, dan melihat hasil crop.",
)
def ui() -> str:
    return """<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Image Crop API — Test UI</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: system-ui, -apple-system, sans-serif;
      background: #0f1117;
      color: #e4e4e7;
      min-height: 100vh;
      padding: 2rem;
    }
    h1 { font-size: 1.5rem; margin-bottom: 0.25rem; }
    .subtitle { color: #71717a; margin-bottom: 2rem; font-size: 0.9rem; }
    .grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 1.5rem;
      max-width: 1100px;
    }
    @media (max-width: 768px) { .grid { grid-template-columns: 1fr; } }
    .panel {
      background: #18181b;
      border: 1px solid #27272a;
      border-radius: 12px;
      padding: 1.25rem;
    }
    .panel h2 {
      font-size: 0.85rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: #a1a1aa;
      margin-bottom: 1rem;
    }
    .dropzone {
      border: 2px dashed #3f3f46;
      border-radius: 8px;
      padding: 2rem;
      text-align: center;
      cursor: pointer;
      transition: border-color 0.2s;
      margin-bottom: 1rem;
    }
    .dropzone:hover, .dropzone.dragover { border-color: #6366f1; }
    .dropzone input { display: none; }
    .preview {
      width: 100%;
      max-height: 400px;
      object-fit: contain;
      border-radius: 8px;
      background: #09090b;
      display: none;
    }
    .preview.visible { display: block; }
    textarea {
      width: 100%;
      height: 80px;
      background: #09090b;
      border: 1px solid #3f3f46;
      border-radius: 8px;
      color: #e4e4e7;
      padding: 0.75rem;
      font-family: monospace;
      font-size: 0.75rem;
      resize: vertical;
      margin-bottom: 1rem;
    }
    button {
      width: 100%;
      padding: 0.75rem;
      background: #6366f1;
      color: white;
      border: none;
      border-radius: 8px;
      font-size: 1rem;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.2s;
    }
    button:hover { background: #4f46e5; }
    button:disabled { background: #3f3f46; cursor: not-allowed; }
    .status {
      margin-top: 1rem;
      padding: 0.75rem;
      border-radius: 8px;
      font-size: 0.85rem;
      display: none;
    }
    .status.error { display: block; background: #450a0a; color: #fca5a5; }
    .status.success { display: block; background: #052e16; color: #86efac; }
    .placeholder {
      color: #52525b;
      text-align: center;
      padding: 3rem 1rem;
      font-size: 0.9rem;
    }
    .actions { display: flex; gap: 0.5rem; margin-top: 0.75rem; }
    .actions button { flex: 1; }
    .actions button.secondary {
      background: #27272a;
      font-size: 0.85rem;
    }
    .actions button.secondary:hover { background: #3f3f46; }
  </style>
</head>
<body>
  <h1>Image Crop API</h1>
  <p class="subtitle">Upload gambar komposit → ambil bagian foto di atas → hasil base64</p>

  <div class="grid">
    <div class="panel">
      <h2>Input</h2>
      <label class="dropzone" id="dropzone">
        <input type="file" id="fileInput" accept="image/*">
        <p>Klik atau drag & drop gambar di sini</p>
        <p style="color:#52525b;font-size:0.8rem;margin-top:0.5rem">PNG, JPG, WEBP</p>
      </label>
      <img id="inputPreview" class="preview" alt="Input preview">
      <textarea id="base64Input" placeholder="Atau paste base64 di sini..."></textarea>
      <button id="cropBtn" disabled>Crop Gambar</button>
      <div id="status" class="status"></div>
    </div>

    <div class="panel">
      <h2>Output (Cropped)</h2>
      <div id="outputPlaceholder" class="placeholder">Hasil crop akan muncul di sini</div>
      <img id="outputPreview" class="preview" alt="Output preview">
      <textarea id="base64Output" placeholder="Base64 hasil crop..." readonly style="display:none;margin-top:1rem"></textarea>
      <div class="actions" id="outputActions" style="display:none">
        <button class="secondary" id="copyBtn">Copy Base64</button>
        <button class="secondary" id="downloadBtn">Download PNG</button>
      </div>
    </div>
  </div>

  <script>
    const fileInput = document.getElementById('fileInput');
    const dropzone = document.getElementById('dropzone');
    const inputPreview = document.getElementById('inputPreview');
    const outputPreview = document.getElementById('outputPreview');
    const base64Input = document.getElementById('base64Input');
    const base64Output = document.getElementById('base64Output');
    const cropBtn = document.getElementById('cropBtn');
    const status = document.getElementById('status');
    const outputPlaceholder = document.getElementById('outputPlaceholder');
    const outputActions = document.getElementById('outputActions');
    const copyBtn = document.getElementById('copyBtn');
    const downloadBtn = document.getElementById('downloadBtn');

    let currentBase64 = '';

    function setStatus(msg, type) {
      status.textContent = msg;
      status.className = 'status ' + type;
    }

    function clearStatus() {
      status.className = 'status';
    }

    function loadImage(b64) {
      currentBase64 = b64.replace(/^data:image\\/\\w+;base64,/, '');
      inputPreview.src = 'data:image/png;base64,' + currentBase64;
      inputPreview.classList.add('visible');
      base64Input.value = currentBase64.slice(0, 200) + (currentBase64.length > 200 ? '...' : '');
      cropBtn.disabled = false;
      clearStatus();
    }

    fileInput.addEventListener('change', (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => loadImage(reader.result);
      reader.readAsDataURL(file);
    });

    dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('dragover'); });
    dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
    dropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropzone.classList.remove('dragover');
      const file = e.dataTransfer.files[0];
      if (file && file.type.startsWith('image/')) {
        const reader = new FileReader();
        reader.onload = () => loadImage(reader.result);
        reader.readAsDataURL(file);
      }
    });

    base64Input.addEventListener('input', () => {
      const val = base64Input.value.trim();
      if (val.length > 100) {
        currentBase64 = val.replace(/^data:image\\/\\w+;base64,/, '');
        inputPreview.src = 'data:image/png;base64,' + currentBase64;
        inputPreview.classList.add('visible');
        cropBtn.disabled = false;
      }
    });

    cropBtn.addEventListener('click', async () => {
      cropBtn.disabled = true;
      clearStatus();
      try {
        const res = await fetch('/crop', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ image: currentBase64 }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Crop failed');

        base64Output.value = data.image;
        outputPreview.src = 'data:image/png;base64,' + data.image;
        outputPreview.classList.add('visible');
        outputPlaceholder.style.display = 'none';
        base64Output.style.display = 'block';
        outputActions.style.display = 'flex';
        setStatus('Crop berhasil!', 'success');
      } catch (err) {
        setStatus(err.message, 'error');
      } finally {
        cropBtn.disabled = !currentBase64;
      }
    });

    copyBtn.addEventListener('click', () => {
      navigator.clipboard.writeText(base64Output.value);
      setStatus('Base64 disalin ke clipboard', 'success');
    });

    downloadBtn.addEventListener('click', () => {
      const a = document.createElement('a');
      a.href = 'data:image/png;base64,' + base64Output.value;
      a.download = 'cropped.png';
      a.click();
    });
  </script>
</body>
</html>"""


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
