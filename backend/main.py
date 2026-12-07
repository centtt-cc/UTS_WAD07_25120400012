from contextlib import asynccontextmanager
import json
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, StrictInt, field_validator


# ---------------------------------------------------------
# Skema Pydantic (Validasi Request & Response)
# ---------------------------------------------------------
class BarangBase(BaseModel):
    nama: str = Field(..., min_length=1, max_length=120, description="Nama barang inventaris", examples=["Monitor LED 24 Inch"])
    kategori: str = Field(..., min_length=1, max_length=80, description="Kategori barang", examples=["Elektronik"])
    jumlah_stok: StrictInt = Field(..., ge=0, description="Jumlah stok barang (harus integer >= 0, tidak boleh string)", examples=[15])
    lokasi_gudang: str = Field(..., min_length=1, max_length=100, description="Lokasi penyimpanan di gudang", examples=["Gudang A - Rak 01"])

    @field_validator("nama", "kategori", "lokasi_gudang")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field teks tidak boleh kosong atau hanya berisi spasi.")
        return cleaned


class BarangCreate(BarangBase):
    """Skema payload untuk menambahkan barang baru."""
    pass


class BarangUpdate(BaseModel):
    """Skema payload untuk memperbarui data barang (mendukung update parsial maupun penuh)."""
    nama: Optional[str] = Field(None, min_length=1, max_length=120, description="Nama barang baru")
    kategori: Optional[str] = Field(None, min_length=1, max_length=80, description="Kategori barang baru")
    jumlah_stok: Optional[StrictInt] = Field(None, ge=0, description="Jumlah stok terbaru (integer >= 0)")
    lokasi_gudang: Optional[str] = Field(None, min_length=1, max_length=100, description="Lokasi gudang terbaru")

    @field_validator("nama", "kategori", "lokasi_gudang")
    @classmethod
    def must_not_be_blank_if_provided(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field teks tidak boleh kosong atau hanya berisi spasi.")
        return cleaned


class BarangResponse(BarangBase):
    """Skema respons untuk satu entitas barang."""
    id: int = Field(..., description="ID unik barang", examples=[1])


class DeleteResponse(BaseModel):
    message: str
    deleted_id: int


# ---------------------------------------------------------
# Penyimpanan In-Memory & Seed Awal dari JSON
# ---------------------------------------------------------
SEED_FILE = Path(__file__).parent / "seed_data.json"
inventaris_db: List[dict] = []


def load_seed_data() -> None:
    """Memuat data seed dari file JSON ke dalam list Python in-memory."""
    global inventaris_db
    if not SEED_FILE.exists():
        inventaris_db = []
        return
    with SEED_FILE.open("r", encoding="utf-8") as f:
        raw_data = json.load(f)
    # Validasi tiap item seed menggunakan skema Pydantic
    inventaris_db = [BarangResponse(**item).model_dump() for item in raw_data]


def get_next_id() -> int:
    """Menghasilkan ID integer berikutnya secara inkremental."""
    if not inventaris_db:
        return 1
    return max(item["id"] for item in inventaris_db) + 1


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_seed_data()
    yield


# ---------------------------------------------------------
# Inisialisasi FastAPI & Konfigurasi CORS
# ---------------------------------------------------------
app = FastAPI(
    title="API Dashboard Inventaris (UTS Soal B)",
    description=(
        "REST API berbasis FastAPI untuk manajemen inventaris barang gudang. "
        "Data disimpan secara in-memory dan di-seed dari file `seed_data.json` saat server dijalankan."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------
# Endpoints REST API
# ---------------------------------------------------------
@app.get(
    "/",
    tags=["Health Check"],
    summary="Cek status server API",
    description="Endpoint sederhana untuk memastikan server FastAPI aktif dan siap menerima request.",
)
def read_root():
    return {
        "status": "ok",
        "message": "API Dashboard Inventaris berjalan. Buka /docs untuk dokumentasi OpenAPI.",
        "total_items": len(inventaris_db),
    }


@app.get(
    "/api/barang",
    response_model=List[BarangResponse],
    tags=["Inventaris Barang"],
    summary="Ambil semua data barang",
    description="Mengembalikan seluruh daftar barang inventaris yang tersimpan saat ini di memori server.",
)
def get_all_barang():
    return inventaris_db


@app.get(
    "/api/barang/{barang_id}",
    response_model=BarangResponse,
    tags=["Inventaris Barang"],
    summary="Ambil detail satu barang berdasarkan ID",
    description="Mengembalikan satu data barang sesuai ID yang diminta, atau 404 jika tidak ditemukan.",
    responses={404: {"description": "Barang tidak ditemukan"}},
)
def get_barang_by_id(barang_id: int):
    for item in inventaris_db:
        if item["id"] == barang_id:
            return item
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Barang dengan ID {barang_id} tidak ditemukan.",
    )


@app.post(
    "/api/barang",
    response_model=BarangResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Inventaris Barang"],
    summary="Tambah barang baru",
    description=(
        "Menambahkan satu barang baru ke daftar inventaris in-memory. "
        "Field `jumlah_stok` wajib berupa integer >= 0."
    ),
)
def create_barang(payload: BarangCreate):
    new_item = {
        "id": get_next_id(),
        **payload.model_dump(),
    }
    inventaris_db.append(new_item)
    return new_item


@app.put(
    "/api/barang/{barang_id}",
    response_model=BarangResponse,
    tags=["Inventaris Barang"],
    summary="Perbarui data barang (fitur bonus)",
    description="Memperbarui seluruh atau sebagian informasi barang (nama, kategori, jumlah_stok, lokasi_gudang) berdasarkan ID.",
    responses={404: {"description": "Barang tidak ditemukan"}},
)
def update_barang(barang_id: int, payload: BarangUpdate):
    for index, item in enumerate(inventaris_db):
        if item["id"] == barang_id:
            updated_fields = payload.model_dump(exclude_unset=True)
            updated_item = {**item, **updated_fields}
            inventaris_db[index] = updated_item
            return updated_item
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Barang dengan ID {barang_id} tidak ditemukan.",
    )


@app.patch(
    "/api/barang/{barang_id}",
    response_model=BarangResponse,
    tags=["Inventaris Barang"],
    summary="Perbarui sebagian data barang / stok (fitur bonus)",
    description="Endpoint alternatif PATCH untuk mengubah field tertentu seperti `jumlah_stok`.",
    responses={404: {"description": "Barang tidak ditemukan"}},
)
def patch_barang(barang_id: int, payload: BarangUpdate):
    return update_barang(barang_id, payload)


@app.delete(
    "/api/barang/{barang_id}",
    response_model=DeleteResponse,
    tags=["Inventaris Barang"],
    summary="Hapus barang berdasarkan ID",
    description="Menghapus satu barang dari daftar inventaris berdasarkan ID yang diberikan.",
    responses={404: {"description": "Barang tidak ditemukan"}},
)
def delete_barang(barang_id: int):
    for index, item in enumerate(inventaris_db):
        if item["id"] == barang_id:
            inventaris_db.pop(index)
            return {"message": f"Barang '{item['nama']}' berhasil dihapus.", "deleted_id": barang_id}
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Barang dengan ID {barang_id} tidak ditemukan.",
    )
