const API_URL = 'http://127.0.0.1:5000/api';

let medicines = [];
let selectedMedicine = null;
let currentView = 'menu'; // menu, list, pdf, details

// Sayfa yüklendiğinde
window.addEventListener('DOMContentLoaded', () => {
    // İlaçları yükle (arka planda)
    loadMedicines();
    
    // PDF upload event listeners
    setupPdfUpload();
    
    // Ana menüyü göster
    showMainMenu();
});

// İlaçları API'den yükle
async function loadMedicines() {
    try {
        const response = await fetch(`${API_URL}/medicines`);
        if (!response.ok) {
            throw new Error('İlaçlar yüklenemedi');
        }
        
        medicines = await response.json();
        displayMedicineList();
    } catch (error) {
        console.error('Hata:', error);
        document.getElementById('medicineListContainer').innerHTML = 
            '<p class="error">⚠️ İlaçlar yüklenirken hata oluştu. Backend sunucusunun çalıştığından emin olun.</p>';
    }
}

// İlaç listesini göster
function displayMedicineList() {
    const container = document.getElementById('medicineListContainer');
    
    if (medicines.length === 0) {
        container.innerHTML = '<p class="loading">Hiç ilaç bulunamadı.</p>';
        return;
    }
    
    container.innerHTML = '';
    
    medicines.forEach(medicine => {
        const item = document.createElement('div');
        item.className = 'medicine-item';
        item.onclick = () => selectMedicine(medicine);
        
        item.innerHTML = `
            <h3>${medicine.name}</h3>
            <p style="opacity: 0.9; font-size: 0.9em; margin-top: 5px;">
                ${medicine.active_ingredients.length} etken madde
            </p>
        `;
        
        container.appendChild(item);
    });
}

// İlaç seçildiğinde detayları göster
function selectMedicine(medicine) {
    selectedMedicine = medicine;
    
    // İlaç adını göster
    document.getElementById('medicineName').textContent = medicine.name;
    
    // Etken maddeleri tabloya ekle
    const activeIngredientsBody = document.getElementById('activeIngredientsBody');
    activeIngredientsBody.innerHTML = '';
    
    medicine.active_ingredients.forEach((ingredient, index) => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${index + 1}</td>
            <td>${ingredient}</td>
        `;
        activeIngredientsBody.appendChild(row);
    });
    
    // Etkileşen ilaçları tabloya ekle
    const interactionsBody = document.getElementById('interactionsBody');
    interactionsBody.innerHTML = '';
    
    medicine.interactions.forEach((interaction, index) => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${index + 1}</td>
            <td>${interaction}</td>
        `;
        interactionsBody.appendChild(row);
    });
    
    // Detay panelini göster, listeyi gizle
    hideAllSections();
    document.getElementById('medicineDetails').style.display = 'block';
    currentView = 'details';
    
    // Yukarı kaydır
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Navigasyon fonksiyonları
function showMainMenu() {
    hideAllSections();
    document.getElementById('mainMenu').style.display = 'block';
    currentView = 'menu';
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function showMedicineList() {
    hideAllSections();
    document.getElementById('medicineListSection').style.display = 'block';
    currentView = 'list';
    
    // İlaçlar yüklenmemişse yükle
    if (medicines.length === 0) {
        loadMedicines();
    }
    
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function showPdfUpload() {
    hideAllSections();
    document.getElementById('pdfUploadSection').style.display = 'block';
    currentView = 'pdf';
    
    // Önceki sonuçları temizle
    document.getElementById('analysisResult').style.display = 'none';
    document.getElementById('pdfFile').value = '';
    
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function backToList() {
    selectedMedicine = null;
    hideAllSections();
    document.getElementById('medicineListSection').style.display = 'block';
    currentView = 'list';
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function hideAllSections() {
    document.getElementById('mainMenu').style.display = 'none';
    document.getElementById('medicineListSection').style.display = 'none';
    document.getElementById('pdfUploadSection').style.display = 'none';
    document.getElementById('medicineDetails').style.display = 'none';
}

// PDF Upload Fonksiyonları
function setupPdfUpload() {
    const fileInput = document.getElementById('pdfFile');
    const uploadArea = document.getElementById('uploadArea');
    
    // Dosya seçildiğinde
    fileInput.addEventListener('change', handleFileSelect);
    
    // Drag & Drop
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            fileInput.files = files;
            handleFileSelect();
        }
    });
}

async function handleFileSelect() {
    const fileInput = document.getElementById('pdfFile');
    const file = fileInput.files[0];
    
    if (!file) return;
    
    if (file.type !== 'application/pdf') {
        alert('Lütfen sadece PDF dosyası seçin!');
        return;
    }
    
    // Loading göster
    document.getElementById('loadingSpinner').style.display = 'block';
    document.getElementById('analysisResult').style.display = 'none';
    
    // FormData oluştur
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch(`${API_URL}/analyze-pdf`, {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        // Loading gizle
        document.getElementById('loadingSpinner').style.display = 'none';
        
        if (data.success) {
            displayAnalysisResults(data.analysis);
        } else {
            alert('Hata: ' + (data.error || 'Bilinmeyen hata'));
        }
        
    } catch (error) {
        console.error('Hata:', error);
        document.getElementById('loadingSpinner').style.display = 'none';
        alert('Analiz sırasında hata oluştu: ' + error.message);
    }
}

function displayAnalysisResults(analysis) {
    const resultDiv = document.getElementById('analysisResult');
    const contentDiv = document.getElementById('analysisContent');
    
    let html = '';
    
    // Hata varsa göster
    if (analysis.error) {
        html = `<div class="error">${analysis.error}</div>`;
    }
    
    // Etken Maddeler
    if (analysis.active_ingredients && analysis.active_ingredients.length > 0) {
        html += `
            <div class="result-section">
                <h4>📋 Etken Maddeler</h4>
                <div class="result-list">
                    <ul>
                        ${analysis.active_ingredients.map(item => `<li>${item}</li>`).join('')}
                    </ul>
                </div>
            </div>
        `;
    }
    
    // İlaç Etkileşimleri
    if (analysis.drug_interactions && analysis.drug_interactions.length > 0) {
        html += `
            <div class="result-section">
                <h4>⚠️ İlaç Etkileşimleri</h4>
                <div class="result-list">
                    <ul>
                        ${analysis.drug_interactions.map(item => `<li>${item}</li>`).join('')}
                    </ul>
                </div>
            </div>
        `;
    }
    
    // Kontrendikasyonlar
    if (analysis.contraindications && analysis.contraindications.length > 0) {
        html += `
            <div class="result-section">
                <h4>🚫 Kontrendikasyonlar</h4>
                <div class="result-list">
                    <ul>
                        ${analysis.contraindications.map(item => `<li>${item}</li>`).join('')}
                    </ul>
                </div>
            </div>
        `;
    }
    
    contentDiv.innerHTML = html;
    resultDiv.style.display = 'block';
    
    // Sonuçlara kaydır
    resultDiv.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Seçimi temizle ve listeye dön (eski fonksiyon, backToList ile değiştirildi)
function clearSelection() {
    backToList();
}
