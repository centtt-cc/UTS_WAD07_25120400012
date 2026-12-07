<script setup>
import { ref, computed, onMounted } from 'vue'

// ---------------------------------------------------------
// Konfigurasi API & Ambang Batas (Threshold) Stok
// ---------------------------------------------------------
const API_BASE_URL = 'http://127.0.0.1:8000/api/barang'
const THRESHOLD_MENIPIS = 10 // 0 = Habis, 1-10 = Menipis, >10 = Aman

// ---------------------------------------------------------
// State Reaktif (Vue 3 Composition API)
// ---------------------------------------------------------
const barangList = ref([])
const isLoading = ref(false)
const errorMessage = ref('')
const statusFeedback = ref({ type: '', message: '' })

// Pencarian & Pengurutan
const searchQuery = ref('')
const sortOrder = ref('asc') // 'asc' (A-Z) | 'desc' (Z-A)

// State Form Tambah / Edit Barang
const showFormModal = ref(false)
const isEditing = ref(false)
const editingId = ref(null)
const isSubmitting = ref(false)
const formError = ref('')

const formData = ref({
  nama: '',
  kategori: '',
  jumlah_stok: 0,
  lokasi_gudang: ''
})

// ---------------------------------------------------------
// Helper Status Stok
// ---------------------------------------------------------
function getStockStatus(stok) {
  if (stok === 0) return 'Habis'
  if (stok <= THRESHOLD_MENIPIS) return 'Menipis'
  return 'Aman'
}

function showToast(type, message) {
  statusFeedback.value = { type, message }
  setTimeout(() => {
    if (statusFeedback.value.message === message) {
      statusFeedback.value = { type: '', message: '' }
    }
  }, 3500)
}

// ---------------------------------------------------------
// Computed: 4 Tile Ringkasan (Murni dari barangList dengan method native JS)
// ---------------------------------------------------------
const totalBarang = computed(() => barangList.value.length)

const stokMenipisDanHabis = computed(() => {
  return barangList.value.filter((item) => item.jumlah_stok <= THRESHOLD_MENIPIS).length
})

const jumlahKategori = computed(() => {
  const daftarKategori = barangList.value.map((item) => item.kategori.trim())
  return new Set(daftarKategori).size
})

const totalUnit = computed(() => {
  return barangList.value.reduce((total, item) => total + Number(item.jumlah_stok), 0)
})

// ---------------------------------------------------------
// Computed Berantai: Pencarian -> Pengurutan A-Z / Z-A
// ---------------------------------------------------------
const filteredBarang = computed(() => {
  const keyword = searchQuery.value.trim().toLowerCase()
  if (!keyword) return barangList.value

  return barangList.value.filter((item) => {
    const namaMatch = item.nama.toLowerCase().includes(keyword)
    const kategoriMatch = item.kategori.toLowerCase().includes(keyword)
    return namaMatch || kategoriMatch
  })
})

const sortedBarang = computed(() => {
  return [...filteredBarang.value].sort((a, b) => {
    const comparison = a.nama.localeCompare(b.nama, 'id', { sensitivity: 'base' })
    return sortOrder.value === 'asc' ? comparison : -comparison
  })
})

// ---------------------------------------------------------
// Fitur Bonus: Ringkasan Stok per Kategori (Bar CSS berbasis computed)
// ---------------------------------------------------------
const categoryStockSummary = computed(() => {
  const grouped = barangList.value.reduce((acc, item) => {
    const key = item.kategori
    if (!acc[key]) {
      acc[key] = { kategori: key, totalStok: 0, jumlahItem: 0 }
    }
    acc[key].totalStok += item.jumlah_stok
    acc[key].jumlahItem += 1
    return acc
  }, {})

  const list = Object.values(grouped).sort((a, b) => b.totalStok - a.totalStok)
  const maxStok = list.reduce((max, item) => (item.totalStok > max ? item.totalStok : max), 0)

  return list.map((item) => ({
    ...item,
    persenLebar: maxStok > 0 ? Math.round((item.totalStok / maxStok) * 100) : 0
  }))
})

// ---------------------------------------------------------
// Komunikasi API dengan Fetch Native + async/await + try/catch
// ---------------------------------------------------------
async function fetchBarang() {
  isLoading.value = true
  errorMessage.value = ''

  try {
    const response = await fetch(API_BASE_URL)
    if (!response.ok) {
      throw new Error(`Server merespons dengan status ${response.status}`)
    }
    const data = await response.json()
    barangList.value = data
  } catch (err) {
    errorMessage.value =
      'Gagal terhubung ke backend FastAPI. Pastikan server berjalan di http://127.0.0.1:8000.'
    console.error('Error fetchBarang:', err)
  } finally {
    isLoading.value = false
  }
}

async function handleSubmitForm() {
  formError.value = ''

  const nama = formData.value.nama.trim()
  const kategori = formData.value.kategori.trim()
  const lokasi_gudang = formData.value.lokasi_gudang.trim()
  const parsedStok = Number(formData.value.jumlah_stok)

  if (!nama || !kategori || !lokasi_gudang) {
    formError.value = 'Semua field teks wajib diisi.'
    return
  }

  if (!Number.isInteger(parsedStok) || parsedStok < 0) {
    formError.value = 'Jumlah stok harus berupa bilangan bulat >= 0.'
    return
  }

  isSubmitting.value = true

  const payload = {
    nama,
    kategori,
    jumlah_stok: parsedStok,
    lokasi_gudang
  }

  try {
    const url = isEditing.value ? `${API_BASE_URL}/${editingId.value}` : API_BASE_URL
    const method = isEditing.value ? 'PUT' : 'POST'

    const response = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })

    if (!response.ok) {
      const errData = await response.json().catch(() => ({}))
      throw new Error(errData.detail || `Gagal menyimpan data (HTTP ${response.status})`)
    }

    closeModal()
    await fetchBarang()
    showToast(
      'success',
      isEditing.value ? `Barang "${nama}" berhasil diperbarui.` : `Barang "${nama}" berhasil ditambahkan.`
    )
  } catch (err) {
    formError.value = err.message || 'Terjadi kesalahan saat menyimpan data ke backend.'
  } finally {
    isSubmitting.value = false
  }
}

async function handleDeleteBarang(item) {
  const confirmed = window.confirm(`Yakin ingin menghapus "${item.nama}" dari inventaris?`)
  if (!confirmed) return

  try {
    const response = await fetch(`${API_BASE_URL}/${item.id}`, {
      method: 'DELETE'
    })
    if (!response.ok) {
      throw new Error(`Gagal menghapus barang (HTTP ${response.status})`)
    }
    await fetchBarang()
    showToast('success', `Barang "${item.nama}" telah dihapus.`)
  } catch (err) {
    errorMessage.value = err.message || 'Gagal menghapus data dari backend.'
  }
}

// ---------------------------------------------------------
// Kontrol UI (Modal & Sort)
// ---------------------------------------------------------
function toggleSortOrder() {
  sortOrder.value = sortOrder.value === 'asc' ? 'desc' : 'asc'
}

function openCreateModal() {
  isEditing.value = false
  editingId.value = null
  formError.value = ''
  formData.value = {
    nama: '',
    kategori: '',
    jumlah_stok: 0,
    lokasi_gudang: ''
  }
  showFormModal.value = true
}

function openEditModal(item) {
  isEditing.value = true
  editingId.value = item.id
  formError.value = ''
  formData.value = {
    nama: item.nama,
    kategori: item.kategori,
    jumlah_stok: item.jumlah_stok,
    lokasi_gudang: item.lokasi_gudang
  }
  showFormModal.value = true
}

function closeModal() {
  showFormModal.value = false
  formError.value = ''
}

onMounted(() => {
  fetchBarang()
})
</script>

<template>
  <div class="app-wrapper">
    <!-- Header -->
    <header class="app-header">
      <div class="header-content">
        <div>
          <span class="header-tag">UTS Web Application Development • Soal B</span>
          <h1>Dashboard Inventaris Gudang</h1>
          <p class="header-subtitle">
            Monitoring stok barang real-time berbasis Vue 3 Composition API &amp; FastAPI
          </p>
        </div>
        <button class="btn btn-outline" @click="fetchBarang" :disabled="isLoading">
          {{ isLoading ? 'Memuat...' : 'Muat Ulang Data' }}
        </button>
      </div>
    </header>

    <main class="container">
      <!-- Notifikasi Toast -->
      <div
        v-if="statusFeedback.message"
        class="toast-banner"
        :class="statusFeedback.type === 'success' ? 'toast-success' : 'toast-error'"
        role="status"
      >
        {{ statusFeedback.message }}
      </div>

      <!-- 4 Tile Ringkasan (Dihitung dengan computed) -->
      <section class="summary-grid" aria-label="Ringkasan Statistik Inventaris">
        <article class="summary-card">
          <span class="summary-label">Total Barang</span>
          <strong class="summary-value">{{ totalBarang }}</strong>
          <span class="summary-note">Jenis item terdaftar</span>
        </article>

        <article class="summary-card summary-card-warning">
          <span class="summary-label">Stok Menipis + Habis</span>
          <strong class="summary-value">{{ stokMenipisDanHabis }}</strong>
          <span class="summary-note">Stok &le; {{ THRESHOLD_MENIPIS }} unit</span>
        </article>

        <article class="summary-card">
          <span class="summary-label">Jumlah Kategori</span>
          <strong class="summary-value">{{ jumlahKategori }}</strong>
          <span class="summary-note">Kategori unik</span>
        </article>

        <article class="summary-card summary-card-accent">
          <span class="summary-label">Total Unit</span>
          <strong class="summary-value">{{ totalUnit.toLocaleString('id-ID') }}</strong>
          <span class="summary-note">Akumulasi seluruh stok</span>
        </article>
      </section>

      <!-- Toolbar: Pencarian, Urutkan A-Z/Z-A, Tambah Barang -->
      <section class="toolbar" aria-label="Kontrol Daftar Barang">
        <div class="search-box">
          <input
            v-model="searchQuery"
            type="search"
            placeholder="Cari berdasarkan nama atau kategori barang..."
            aria-label="Cari barang berdasarkan nama atau kategori"
          />
        </div>

        <div class="toolbar-actions">
          <button class="btn btn-secondary" @click="toggleSortOrder" type="button">
            Urutkan Nama: {{ sortOrder === 'asc' ? 'A → Z' : 'Z → A' }}
          </button>

          <button class="btn btn-primary" @click="openCreateModal" type="button">
            + Tambah Barang
          </button>
        </div>
      </section>

      <!-- Status 1: Loading -->
      <section v-if="isLoading" class="state-box state-loading" role="status">
        <div class="spinner"></div>
        <p>Mengambil data inventaris dari server...</p>
      </section>

      <!-- Status 2: Error -->
      <section v-else-if="errorMessage" class="state-box state-error" role="alert">
        <h2>Koneksi Backend Bermasalah</h2>
        <p>{{ errorMessage }}</p>
        <button class="btn btn-primary" @click="fetchBarang" type="button">Coba Lagi</button>
      </section>

      <!-- Status 3: Kosong (Tidak ada data atau hasil pencarian nihil) -->
      <section v-else-if="sortedBarang.length === 0" class="state-box state-empty">
        <h2>Data Tidak Ditemukan</h2>
        <p v-if="searchQuery.trim()">
          Tidak ada barang yang cocok dengan kata kunci "<strong>{{ searchQuery }}</strong>".
        </p>
        <p v-else>Belum ada data barang di inventaris. Tambahkan barang pertama Anda.</p>
        <button
          v-if="searchQuery.trim()"
          class="btn btn-secondary"
          @click="searchQuery = ''"
          type="button"
        >
          Reset Pencarian
        </button>
      </section>

      <!-- Status 4: Berhasil (Daftar Barang) -->
      <section v-else class="inventory-section">
        <div class="section-header">
          <h2>Daftar Barang Inventaris</h2>
          <span class="result-count">
            Menampilkan {{ sortedBarang.length }} dari {{ totalBarang }} barang
          </span>
        </div>

        <div class="table-container">
          <table class="inventory-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Nama Barang</th>
                <th>Kategori</th>
                <th>Stok</th>
                <th>Status</th>
                <th>Lokasi Gudang</th>
                <th class="col-actions">Aksi</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in sortedBarang" :key="item.id">
                <td data-label="ID">#{{ item.id }}</td>
                <td data-label="Nama Barang" class="cell-name">{{ item.nama }}</td>
                <td data-label="Kategori">
                  <span class="category-pill">{{ item.kategori }}</span>
                </td>
                <td data-label="Stok" class="cell-stock">{{ item.jumlah_stok }} unit</td>
                <td data-label="Status">
                  <span
                    class="status-badge"
                    :class="{
                      'badge-habis': item.jumlah_stok === 0,
                      'badge-menipis': item.jumlah_stok > 0 && item.jumlah_stok <= THRESHOLD_MENIPIS,
                      'badge-aman': item.jumlah_stok > THRESHOLD_MENIPIS
                    }"
                  >
                    {{ getStockStatus(item.jumlah_stok) }}
                  </span>
                </td>
                <td data-label="Lokasi Gudang">{{ item.lokasi_gudang }}</td>
                <td data-label="Aksi" class="cell-actions">
                  <button
                    class="btn btn-sm btn-edit"
                    @click="openEditModal(item)"
                    type="button"
                  >
                    Edit
                  </button>
                  <button
                    class="btn btn-sm btn-danger"
                    @click="handleDeleteBarang(item)"
                    type="button"
                  >
                    Hapus
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- Fitur Bonus: Visualisasi Ringkasan Stok per Kategori (Murni CSS Bar + Computed) -->
      <section
        v-if="!isLoading && !errorMessage && categoryStockSummary.length > 0"
        class="chart-section"
        aria-label="Ringkasan Stok per Kategori"
      >
        <div class="section-header">
          <h2>Ringkasan Stok per Kategori</h2>
          <span class="result-count">Total unit per kategori (berbasis CSS)</span>
        </div>

        <div class="bar-list">
          <div v-for="cat in categoryStockSummary" :key="cat.kategori" class="bar-item">
            <div class="bar-meta">
              <span class="bar-name">{{ cat.kategori }} ({{ cat.jumlahItem }} barang)</span>
              <strong class="bar-value">{{ cat.totalStok }} unit</strong>
            </div>
            <div class="bar-track">
              <div class="bar-fill" :style="{ width: cat.persenLebar + '%' }"></div>
            </div>
          </div>
        </div>
      </section>
    </main>

    <!-- Modal Form Tambah / Edit Barang -->
    <div v-if="showFormModal" class="modal-backdrop" @click.self="closeModal">
      <div class="modal-card" role="dialog" aria-modal="true">
        <div class="modal-header">
          <h2>{{ isEditing ? 'Edit Data Barang' : 'Tambah Barang Baru' }}</h2>
          <button class="btn-close" @click="closeModal" aria-label="Tutup modal" type="button">
            &times;
          </button>
        </div>

        <form @submit.prevent="handleSubmitForm" class="modal-form">
          <div v-if="formError" class="form-error">{{ formError }}</div>

          <div class="form-group">
            <label for="nama">Nama Barang</label>
            <input
              id="nama"
              v-model="formData.nama"
              type="text"
              placeholder="Contoh: Scanner Barcode Wireless"
              required
            />
          </div>

          <div class="form-group">
            <label for="kategori">Kategori</label>
            <input
              id="kategori"
              v-model="formData.kategori"
              type="text"
              placeholder="Contoh: Elektronik"
              required
            />
          </div>

          <div class="form-group">
            <label for="jumlah_stok">Jumlah Stok (Unit)</label>
            <input
              id="jumlah_stok"
              v-model.number="formData.jumlah_stok"
              type="number"
              min="0"
              step="1"
              required
            />
          </div>

          <div class="form-group">
            <label for="lokasi_gudang">Lokasi Gudang</label>
            <input
              id="lokasi_gudang"
              v-model="formData.lokasi_gudang"
              type="text"
              placeholder="Contoh: Gudang A - Rak 03"
              required
            />
          </div>

          <div class="modal-footer">
            <button class="btn btn-secondary" type="button" @click="closeModal">Batal</button>
            <button class="btn btn-primary" type="submit" :disabled="isSubmitting">
              {{ isSubmitting ? 'Menyimpan...' : isEditing ? 'Simpan Perubahan' : 'Tambah Barang' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>
