const API_URL = 'http://127.0.0.1:5000/api';

let medicines = [];
let selectedMedicine1 = null;
let selectedMedicine2 = null;

window.addEventListener('DOMContentLoaded', () => {
    loadMedicines();
    showMainMenu();
});

async function loadMedicines() {
    try {
        const response = await fetch(`${API_URL}/medicines`);
        const data = await response.json();
        
        if (data.success) {
            medicines = data.medicines;
            console.log(`✅ ${data.count} ilaç yüklendi`);
        }
    } catch (error) {
        console.error('❌ İlaçlar yüklenemedi:', error);
    }
}

function showMainMenu() {
    hideAllSections();
    // Demo section'ı da temizle
    const demoSection = document.getElementById('demoSection');
    if (demoSection) demoSection.remove();
    
    document.getElementById('mainMenu').style.display = 'block';
}

function showMedicineSelection() {
    hideAllSections();
    
    const section = document.getElementById('medicineListSection');
    section.style.display = 'block';
    
    // İlaç listesini göster
    displayMedicineList('medicineList1', 1);
    displayMedicineList('medicineList2', 2);
}

function displayMedicineList(containerId, selectNumber) {
    const container = document.getElementById(containerId);
    container.innerHTML = '';
    
    if (medicines.length === 0) {
        container.innerHTML = '<p class="loading">Hiç ilaç bulunamadı</p>';
        return;
    }
    
    medicines.forEach(medicine => {
        if (!medicine.kub_downloaded) return; // Sadece PDF'i olanlar
        
        const item = document.createElement('div');
        item.className = 'medicine-item';
        item.onclick = () => selectMedicine(medicine, selectNumber);
        
        item.innerHTML = `
            <h3>${medicine.name}</h3>
            <p style="opacity: 0.8; font-size: 0.9em; margin-top: 5px;">
                ${medicine.active_ingredient || 'Etken madde bilgisi yok'}
            </p>
            <p style="opacity: 0.6; font-size: 0.8em;">
                ${medicine.company || 'Firma bilgisi yok'}
            </p>
        `;
        
        container.appendChild(item);
    });
}

function selectMedicine(medicine, selectNumber) {
    if (selectNumber === 1) {
        selectedMedicine1 = medicine;
        document.getElementById('selected1').textContent = medicine.name;
        document.getElementById('selected1').style.display = 'block';
    } else {
        selectedMedicine2 = medicine;
        document.getElementById('selected2').textContent = medicine.name;
        document.getElementById('selected2').style.display = 'block';
    }
    
    // İki ilaç da seçilmişse analiz butonunu aktif et
    if (selectedMedicine1 && selectedMedicine2) {
        document.getElementById('analyzeButton').disabled = false;
        document.getElementById('analyzeButton').style.opacity = '1';
    }
}

async function analyzeInteraction() {
    if (!selectedMedicine1 || !selectedMedicine2) {
        alert('Lütfen iki ilaç seçin!');
        return;
    }
    
    // Loading göster
    document.getElementById('loadingSpinner').style.display = 'block';
    document.getElementById('analysisResult').style.display = 'none';
    
    try {
        const response = await fetch(`${API_URL}/check-interaction`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                medicine1: selectedMedicine1.name,
                medicine2: selectedMedicine2.name
            })
        });
        
        const data = await response.json();
        
        document.getElementById('loadingSpinner').style.display = 'none';
        
        if (data.success) {
            displayInteractionResult(data);
        } else {
            alert('Hata: ' + data.error);
        }
        
    } catch (error) {
        document.getElementById('loadingSpinner').style.display = 'none';
        alert('Analiz hatası: ' + error.message);
    }
}

function displayInteractionResult(data) {
    const resultDiv = document.getElementById('analysisResult');
    const interaction = data.interaction;
    
    // Risk seviyesine göre renk ve emoji
    const riskConfig = {
        'minor': { emoji: '🟢', text: 'YEŞİL (Güvenli)', color: '#28a745', description: 'Bu ilaçlar güvenle birlikte kullanılabilir' },
        'moderate': { emoji: '🟡', text: 'SARI (Moderate)', color: '#ffc107', description: 'Dikkatli kullanım gerektirir' },
        'major': { emoji: '🔴', text: 'KIRMIZI (Major)', color: '#dc3545', description: 'Bu ilaçların birlikte kullanılması tehlikelidir' },
        'contraindicated': { emoji: '⛔', text: 'KONTRENDİKE', color: '#6c757d', description: 'Bu ilaçlar kesinlikle birlikte kullanılmamalıdır' }
    };
    
    const config = riskConfig[interaction.risk_level] || riskConfig['minor'];
    
    let html = `
        <div class="interaction-header" style="background: ${config.color}">
            <div style="font-size: 3em">${config.emoji}</div>
            <h2 style="color: white; margin: 10px 0;">${config.text}</h2>
            <p style="color: white; opacity: 0.95;">${config.description}</p>
        </div>
        
        <div class="interaction-details">
            <div class="medicine-pair">
                <div class="medicine-card">
                    <h3>${data.medicine1.name}</h3>
                    <p><strong>Etken Madde:</strong> ${data.medicine1.active_ingredient}</p>
                    <p><strong>Firma:</strong> ${data.medicine1.company}</p>
                </div>
                <div class="vs">⚡</div>
                <div class="medicine-card">
                    <h3>${data.medicine2.name}</h3>
                    <p><strong>Etken Madde:</strong> ${data.medicine2.active_ingredient}</p>
                    <p><strong>Firma:</strong> ${data.medicine2.company}</p>
                </div>
            </div>
    `;
    
    if (interaction.mechanism) {
        html += `
            <div class="result-section">
                <h4>⚙️ Etkileşim Mekanizması</h4>
                <p>${interaction.mechanism}</p>
            </div>
        `;
    }
    
    if (interaction.clinical_outcome) {
        html += `
            <div class="result-section">
                <h4>🏥 Klinik Sonuç</h4>
                <p>${interaction.clinical_outcome}</p>
            </div>
        `;
    }
    
    if (interaction.action) {
        html += `
            <div class="result-section">
                <h4>💊 Önerilen Aksiyon</h4>
                <p>${interaction.action}</p>
            </div>
        `;
    }
    
    if (interaction.references && interaction.references.length > 0) {
        html += `
            <div class="result-section">
                <h4>📚 Referanslar</h4>
                <ul>
                    ${interaction.references.map(ref => `<li>${ref}</li>`).join('')}
                </ul>
            </div>
        `;
    }
    
    html += `</div>`;
    
    document.getElementById('analysisContent').innerHTML = html;
    resultDiv.style.display = 'block';
    resultDiv.scrollIntoView({ behavior: 'smooth' });
}

function resetSelection() {
    selectedMedicine1 = null;
    selectedMedicine2 = null;
    document.getElementById('selected1').style.display = 'none';
    document.getElementById('selected2').style.display = 'none';
    document.getElementById('analyzeButton').disabled = true;
    document.getElementById('analyzeButton').style.opacity = '0.5';
    document.getElementById('analysisResult').style.display = 'none';
    
    showMedicineSelection();
}

function hideAllSections() {
    document.getElementById('mainMenu').style.display = 'none';
    document.getElementById('medicineListSection').style.display = 'none';
    document.getElementById('pdfUploadSection').style.display = 'none';
}

let pdfFile1 = null;
let pdfFile2 = null;

function showPdfUpload() {
    hideAllSections();
    document.getElementById('pdfUploadSection').style.display = 'block';
    
    // Reset
    pdfFile1 = null;
    pdfFile2 = null;
    document.getElementById('fileName1').textContent = '';
    document.getElementById('fileName2').textContent = '';
    document.getElementById('uploadArea1').classList.remove('active');
    document.getElementById('uploadArea2').classList.remove('active');
    document.getElementById('analyzePdfButton').disabled = true;
    document.getElementById('analyzePdfButton').style.opacity = '0.5';
    document.getElementById('analysisResultPdf').style.display = 'none';
}

function handleFileSelect(fileNumber) {
    const fileInput = document.getElementById(`pdfFile${fileNumber}`);
    const file = fileInput.files[0];
    
    if (file && file.type === 'application/pdf') {
        if (fileNumber === 1) {
            pdfFile1 = file;
            document.getElementById('fileName1').textContent = file.name;
            document.getElementById('uploadArea1').classList.add('active');
        } else {
            pdfFile2 = file;
            document.getElementById('fileName2').textContent = file.name;
            document.getElementById('uploadArea2').classList.add('active');
        }
        
        // Her iki PDF de yüklendiyse analiz butonunu aktif et
        if (pdfFile1 && pdfFile2) {
            document.getElementById('analyzePdfButton').disabled = false;
            document.getElementById('analyzePdfButton').style.opacity = '1';
        }
    } else {
        alert('Lütfen geçerli bir PDF dosyası seçin!');
    }
}

async function analyzePdfInteraction() {
    if (!pdfFile1 || !pdfFile2) {
        alert('Lütfen her iki PDF dosyasını da yükleyin!');
        return;
    }
    
    // Loading göster
    document.getElementById('loadingSpinnerPdf').style.display = 'block';
    document.getElementById('analysisResultPdf').style.display = 'none';
    
    try {
        // FormData ile PDF'leri gönder
        const formData = new FormData();
        formData.append('pdf1', pdfFile1);
        formData.append('pdf2', pdfFile2);
        
        const response = await fetch(`${API_URL}/check-interaction-pdf`, {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.error) {
            alert('Hata: ' + data.error);
            document.getElementById('loadingSpinnerPdf').style.display = 'none';
            return;
        }
        
        // Sonuçları göster (aynı displayResult fonksiyonunu kullan ama farklı container'da)
        displayPdfResult(data);
        
    } catch (error) {
        alert('Analiz sırasında bir hata oluştu: ' + error.message);
        document.getElementById('loadingSpinnerPdf').style.display = 'none';
    }
}

function displayPdfResult(data) {
    document.getElementById('loadingSpinnerPdf').style.display = 'none';
    
    const interaction = data.interaction;
    const riskLevel = interaction.risk_level;
    
    // Risk seviyesine göre renk ve başlık
    const riskConfig = {
        'minor': { color: '#10b981', bg: '#d1fae5', title: 'YEŞİL (Güvenli)', icon: '✅' },
        'moderate': { color: '#f59e0b', bg: '#fef3c7', title: 'SARI (Dikkat)', icon: '⚠️' },
        'major': { color: '#ef4444', bg: '#fee2e2', title: 'KIRMIZI (Tehlikeli)', icon: '🔴' },
        'contraindicated': { color: '#dc2626', bg: '#fecaca', title: 'KONTRENDİKE', icon: '🚫' }
    };
    
    const config = riskConfig[riskLevel] || riskConfig['minor'];
    
    let html = `
        <div style="background: ${config.bg}; border-left: 5px solid ${config.color}; padding: 20px; border-radius: 10px; margin-bottom: 20px;">
            <h2 style="color: ${config.color}; margin-bottom: 10px;">${config.icon} ${config.title}</h2>
            <p style="color: #666;">${interaction.interaction_exists ? 'Bu ilaçlar arasında etkileşim tespit edildi' : 'Etkileşim bulunmadı'}</p>
        </div>
    `;
    
    // İlaç bilgileri
    html += `
        <div class="medicine-pair">
            <div class="medicine-card">
                <h3>📄 İlaç 1</h3>
                <p><strong>Dosya:</strong> ${pdfFile1.name}</p>
            </div>
            <div class="vs">⚡</div>
            <div class="medicine-card">
                <h3>📄 İlaç 2</h3>
                <p><strong>Dosya:</strong> ${pdfFile2.name}</p>
            </div>
        </div>
    `;
    
    // Detaylar
    html += `
        <div class="interaction-details">
            <div class="detail-section">
                <h3>⚙️ Etkileşim Mekanizması</h3>
                <p>${interaction.mechanism || 'Bilgi yok'}</p>
            </div>
            
            <div class="detail-section">
                <h3>📋 Klinik Sonuç</h3>
                <p>${interaction.clinical_outcome || 'Bilgi yok'}</p>
            </div>
            
            <div class="detail-section">
                <h3>💊 Önerilen Aksiyon</h3>
                <p>${interaction.action || 'Bilgi yok'}</p>
            </div>
        </div>
    `;
    
    if (interaction.references && interaction.references.length > 0) {
        html += `
            <div class="references">
                <h3>📚 Referanslar</h3>
                <ul>
                    ${interaction.references.map(ref => `<li>${ref}</li>`).join('')}
                </ul>
            </div>
        `;
    }
    
    html += `
        <button onclick="showPdfUpload()" class="retry-button">
            🔄 Yeni Analiz Yap
        </button>
    `;
    
    document.getElementById('analysisContentPdf').innerHTML = html;
    document.getElementById('analysisResultPdf').style.display = 'block';
    document.getElementById('analysisResultPdf').scrollIntoView({ behavior: 'smooth' });
}

async function showDemoExamples() {
    try {
        const response = await fetch(`${API_URL}/demo-interactions`);
        const data = await response.json();
        
        if (data.success) {
            let html = '<div style="max-width: 900px; margin: 0 auto;">';
            html += '<h2>📚 Demo Etkileşim Örnekleri</h2>';
            html += '<p style="color: #666; margin-bottom: 30px;">Bilinen ilaç etkileşimi senaryoları ve risk seviyeleri</p>';
            
            data.demo_examples.forEach((example, index) => {
                const colors = {
                    'red': '#ef4444',
                    'yellow': '#f59e0b',
                    'green': '#10b981'
                };
                const color = colors[example.color] || '#6b7280';
                
                html += `
                    <div style="background: white; border-left: 5px solid ${color}; padding: 20px; margin-bottom: 20px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                        <div style="display: flex; align-items: center; margin-bottom: 15px;">
                            <span style="background: ${color}; color: white; padding: 5px 15px; border-radius: 20px; font-weight: bold; text-transform: uppercase; font-size: 12px;">
                                ${example.risk_level}
                            </span>
                        </div>
                        
                        <div style="display: grid; grid-template-columns: 1fr auto 1fr; gap: 15px; align-items: center; margin-bottom: 15px;">
                            <div style="background: #f3f4f6; padding: 15px; border-radius: 8px;">
                                <strong>${example.medicine1}</strong>
                            </div>
                            <div style="font-size: 24px;">⚡</div>
                            <div style="background: #f3f4f6; padding: 15px; border-radius: 8px;">
                                <strong>${example.medicine2}</strong>
                            </div>
                        </div>
                        
                        <div style="background: #f9fafb; padding: 15px; border-radius: 8px; margin-bottom: 10px;">
                            <strong>⚙️ Mekanizma:</strong><br>
                            ${example.mechanism}
                        </div>
                        
                        <div style="background: #f9fafb; padding: 15px; border-radius: 8px; margin-bottom: 10px;">
                            <strong>📋 Klinik Sonuç:</strong><br>
                            ${example.clinical_outcome}
                        </div>
                        
                        <div style="background: #fef3c7; padding: 15px; border-radius: 8px;">
                            <strong>💡 Önerilen Aksiyon:</strong><br>
                            ${example.action}
                        </div>
                        
                        ${example.test_note ? `<div style="color: #6b7280; margin-top: 10px; font-size: 0.9em; font-style: italic;">ℹ️ ${example.test_note}</div>` : ''}
                    </div>
                `;
            });
            
            if (data.note) {
                html += `<div style="background: #e0e7ff; padding: 20px; border-radius: 8px; margin-top: 20px;">
                    <strong>📝 Not:</strong> ${data.note}
                </div>`;
            }
            
            html += '<button onclick="showMainMenu()" style="margin-top: 30px; padding: 15px 30px; background: #4f46e5; color: white; border: none; border-radius: 8px; cursor: pointer; font-size: 16px; font-weight: 600;">← Ana Menüye Dön</button>';
            html += '</div>';
            
            hideAllSections();
            const container = document.querySelector('.container main');
            const demoSection = document.createElement('div');
            demoSection.id = 'demoSection';
            demoSection.innerHTML = html;
            container.appendChild(demoSection);
        }
    } catch (error) {
        alert('Demo örnekler yüklenemedi: ' + error.message);
    }
}