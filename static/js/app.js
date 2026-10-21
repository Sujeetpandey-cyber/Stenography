/**
 * StegoVault - Modern Frontend Client Engine
 */

document.addEventListener('DOMContentLoaded', () => {
    // State Store
    const state = {
        encodeFile: null,
        encodeMeta: null,
        decodeFile: null,
    };

    // DOM Elements - Navigation
    const tabEncodeBtn = document.getElementById('tabEncodeBtn');
    const tabDecodeBtn = document.getElementById('tabDecodeBtn');
    const encodeSection = document.getElementById('encodeSection');
    const decodeSection = document.getElementById('decodeSection');

    // DOM Elements - Encode
    const encodeDropzone = document.getElementById('encodeDropzone');
    const encodeFileInput = document.getElementById('encodeFileInput');
    const encodeEmptyState = document.getElementById('encodeEmptyState');
    const encodePreviewState = document.getElementById('encodePreviewState');
    const encodePreviewImg = document.getElementById('encodePreviewImg');
    const changeCarrierBtn = document.getElementById('changeCarrierBtn');
    const useSampleCarrierBtn = document.getElementById('useSampleCarrierBtn');
    
    const encodeMetaGrid = document.getElementById('encodeMetaGrid');
    const metaDim = document.getElementById('metaDim');
    const metaFmt = document.getElementById('metaFmt');
    const metaChannels = document.getElementById('metaChannels');
    const metaUsable = document.getElementById('metaUsable');

    const capacityStat = document.getElementById('capacityStat');
    const capacityProgressBar = document.getElementById('capacityProgressBar');
    const capacityWarning = document.getElementById('capacityWarning');

    const secretMessageInput = document.getElementById('secretMessageInput');
    const messageBytesCount = document.getElementById('messageBytesCount');
    const clearMessageBtn = document.getElementById('clearMessageBtn');

    const enablePasswordCheck = document.getElementById('enablePasswordCheck');
    const passwordFields = document.getElementById('passwordFields');
    const encodePasswordInput = document.getElementById('encodePasswordInput');
    const toggleEncodePwBtn = document.getElementById('toggleEncodePwBtn');

    const radioPills = document.querySelectorAll('.radio-pill');
    const btnRunEncode = document.getElementById('btnRunEncode');

    const encodeResultCard = document.getElementById('encodeResultCard');
    const encodeResultSummary = document.getElementById('encodeResultSummary');
    const downloadStegoLink = document.getElementById('downloadStegoLink');
    const resultStegoPreview = document.getElementById('resultStegoPreview');
    const resultDiffPreview = document.getElementById('resultDiffPreview');

    // DOM Elements - Decode
    const decodeDropzone = document.getElementById('decodeDropzone');
    const decodeFileInput = document.getElementById('decodeFileInput');
    const decodeEmptyState = document.getElementById('decodeEmptyState');
    const decodePreviewState = document.getElementById('decodePreviewState');
    const decodePreviewImg = document.getElementById('decodePreviewImg');
    const changeDecodeImgBtn = document.getElementById('changeDecodeImgBtn');

    const decodePasswordInput = document.getElementById('decodePasswordInput');
    const toggleDecodePwBtn = document.getElementById('toggleDecodePwBtn');
    const btnRunDecode = document.getElementById('btnRunDecode');

    const recoveredContainer = document.getElementById('recoveredContainer');
    const decodePlaceholder = document.getElementById('decodePlaceholder');
    const recoveredMessageOutput = document.getElementById('recoveredMessageOutput');
    const copyDecodedBtn = document.getElementById('copyDecodedBtn');
    const downloadDecodedBtn = document.getElementById('downloadDecodedBtn');
    const decodeStatsBox = document.getElementById('decodeStatsBox');
    const decodeBytesStat = document.getElementById('decodeBytesStat');

    const toastContainer = document.getElementById('toastContainer');

    // -------------------------------------------------------------------------
    // Toast Notification Utility
    // -------------------------------------------------------------------------
    function showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        
        const icon = type === 'success' ? '✓' : (type === 'error' ? '⚠️' : 'ℹ️');
        toast.innerHTML = `<span>${icon}</span> <span>${message}</span>`;
        
        toastContainer.appendChild(toast);
        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transform = 'translateY(10px)';
            setTimeout(() => toast.remove(), 300);
        }, 4000);
    }

    // -------------------------------------------------------------------------
    // Tab Navigation
    // -------------------------------------------------------------------------
    function switchTab(targetTab) {
        if (targetTab === 'encode') {
            tabEncodeBtn.classList.add('active');
            tabDecodeBtn.classList.remove('active');
            encodeSection.classList.add('active');
            decodeSection.classList.remove('active');
        } else {
            tabDecodeBtn.classList.add('active');
            tabEncodeBtn.classList.remove('active');
            decodeSection.classList.add('active');
            encodeSection.classList.remove('active');
        }
    }

    tabEncodeBtn.addEventListener('click', () => switchTab('encode'));
    tabDecodeBtn.addEventListener('click', () => switchTab('decode'));

    // -------------------------------------------------------------------------
    // Password Toggle Utility
    // -------------------------------------------------------------------------
    function setupPasswordToggle(inputEl, btnEl) {
        btnEl.addEventListener('click', () => {
            const isPassword = inputEl.type === 'password';
            inputEl.type = isPassword ? 'text' : 'password';
            btnEl.textContent = isPassword ? '🙈' : '👁️';
        });
    }
    setupPasswordToggle(encodePasswordInput, toggleEncodePwBtn);
    setupPasswordToggle(decodePasswordInput, toggleDecodePwBtn);

    enablePasswordCheck.addEventListener('change', () => {
        passwordFields.classList.toggle('hidden', !enablePasswordCheck.checked);
        updateCapacityDisplay();
    });

    // Radio Pills Selection
    radioPills.forEach(pill => {
        pill.addEventListener('click', () => {
            radioPills.forEach(p => p.classList.remove('active'));
            pill.classList.add('active');
            pill.querySelector('input').checked = true;
        });
    });

    // -------------------------------------------------------------------------
    // Encode: File Dropzone & Inspection
    // -------------------------------------------------------------------------
    function setupDropzone(dropzoneEl, fileInputEl, onFileSelected) {
        dropzoneEl.addEventListener('click', () => fileInputEl.click());

        dropzoneEl.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropzoneEl.classList.add('drag-over');
        });

        dropzoneEl.addEventListener('dragleave', () => {
            dropzoneEl.classList.remove('drag-over');
        });

        dropzoneEl.addEventListener('drop', (e) => {
            e.preventDefault();
            dropzoneEl.classList.remove('drag-over');
            if (e.dataTransfer.files && e.dataTransfer.files[0]) {
                onFileSelected(e.dataTransfer.files[0]);
            }
        });

        fileInputEl.addEventListener('change', (e) => {
            if (e.target.files && e.target.files[0]) {
                onFileSelected(e.target.files[0]);
            }
        });
    }

    setupDropzone(encodeDropzone, encodeFileInput, (file) => handleCarrierFile(file));

    changeCarrierBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        encodeFileInput.click();
    });

    async function handleCarrierFile(file) {
        const ext = file.name.split('.').pop().toLowerCase();
        if (!['png', 'bmp'].includes(ext)) {
            showToast('Unsupported file format. Please upload a PNG or BMP image.', 'error');
            return;
        }

        const formData = new FormData();
        formData.append('image', file);

        try {
            showToast('Analyzing image capacity...', 'info');
            const res = await fetch('/api/inspect', { method: 'POST', body: formData });
            const data = await res.json();

            if (!res.ok || !data.success) {
                showToast(data.error || 'Failed to inspect image.', 'error');
                return;
            }

            state.encodeFile = file;
            state.encodeMeta = data.meta;

            // Render Preview
            encodePreviewImg.src = data.preview_url;
            encodeEmptyState.classList.add('hidden');
            encodePreviewState.classList.remove('hidden');

            // Render Metadata
            metaDim.textContent = `${data.meta.width} × ${data.meta.height} px`;
            metaFmt.textContent = data.meta.format;
            metaChannels.textContent = `${(data.meta.width * data.meta.height * 3).toLocaleString()} RGB channels`;
            metaUsable.textContent = `${data.meta.usable_capacity.toLocaleString()} bytes`;
            encodeMetaGrid.classList.remove('hidden');

            updateCapacityDisplay();
            showToast(`Carrier loaded: ${file.name}`, 'success');
        } catch (err) {
            showToast('Server error while reading image.', 'error');
        }
    }

    // "Use Sample Image" Button
    useSampleCarrierBtn.addEventListener('click', async () => {
        try {
            showToast('Loading sample carrier image...', 'info');
            const res = await fetch('/api/sample/carrier_sample.png');
            const blob = await res.blob();
            const file = new File([blob], 'carrier_sample.png', { type: 'image/png' });
            handleCarrierFile(file);
        } catch (err) {
            showToast('Could not fetch sample image.', 'error');
        }
    });

    // -------------------------------------------------------------------------
    // Capacity Live Calculations
    // -------------------------------------------------------------------------
    function getMessageBytes() {
        const text = secretMessageInput.value;
        return new TextEncoder().encode(text).length;
    }

    function updateCapacityDisplay() {
        const msgBytes = getMessageBytes();
        messageBytesCount.textContent = `${msgBytes.toLocaleString()} UTF-8 bytes`;

        if (!state.encodeMeta) {
            capacityStat.textContent = '0 / 0 bytes (0%)';
            capacityProgressBar.style.width = '0%';
            capacityWarning.classList.add('hidden');
            return;
        }

        const isEncrypted = enablePasswordCheck.checked;
        const usableCapacity = isEncrypted 
            ? state.encodeMeta.usable_capacity_encrypted 
            : state.encodeMeta.usable_capacity;

        const percent = usableCapacity > 0 ? (msgBytes / usableCapacity * 100) : 0;
        const clampedPercent = Math.min(100, percent).toFixed(1);

        capacityStat.textContent = `${msgBytes.toLocaleString()} / ${usableCapacity.toLocaleString()} bytes (${clampedPercent}%)`;
        capacityProgressBar.style.width = `${Math.min(100, percent)}%`;

        if (msgBytes > usableCapacity) {
            capacityProgressBar.className = 'progress-bar danger';
            capacityWarning.classList.remove('hidden');
            capacityWarning.textContent = `⚠️ Message exceeds capacity by ${(msgBytes - usableCapacity).toLocaleString()} bytes!`;
        } else if (percent > 85) {
            capacityProgressBar.className = 'progress-bar warning';
            capacityWarning.classList.add('hidden');
        } else {
            capacityProgressBar.className = 'progress-bar';
            capacityWarning.classList.add('hidden');
        }
    }

    secretMessageInput.addEventListener('input', updateCapacityDisplay);
    clearMessageBtn.addEventListener('click', () => {
        secretMessageInput.value = '';
        updateCapacityDisplay();
    });

    // -------------------------------------------------------------------------
    // Encode Action Execution
    // -------------------------------------------------------------------------
    btnRunEncode.addEventListener('click', async () => {
        if (!state.encodeFile) {
            showToast('Please select a carrier image first.', 'error');
            return;
        }

        const message = secretMessageInput.value.trim();
        if (!message) {
            showToast('Please enter a secret message to conceal.', 'error');
            return;
        }

        const isEncrypted = enablePasswordCheck.checked;
        const password = encodePasswordInput.value.trim();

        if (isEncrypted && !password) {
            showToast('Please enter an encryption password.', 'error');
            return;
        }

        const usableCapacity = isEncrypted 
            ? state.encodeMeta.usable_capacity_encrypted 
            : state.encodeMeta.usable_capacity;

        if (getMessageBytes() > usableCapacity) {
            showToast('Message payload exceeds carrier capacity!', 'error');
            return;
        }

        const selectedFormat = document.querySelector('input[name="outputFormat"]:checked').value;

        const formData = new FormData();
        formData.append('image', state.encodeFile);
        formData.append('message', message);
        formData.append('format', selectedFormat);
        if (isEncrypted) {
            formData.append('password', password);
        }

        btnRunEncode.disabled = true;
        btnRunEncode.innerHTML = '<span>Embedding payload...</span>';

        try {
            const res = await fetch('/api/encode', { method: 'POST', body: formData });
            const data = await res.json();

            if (!res.ok || !data.success) {
                showToast(data.error || 'Encoding failed.', 'error');
                return;
            }

            // Display Results
            resultStegoPreview.src = data.data_url;
            downloadStegoLink.href = data.data_url;
            downloadStegoLink.download = data.filename;

            if (data.diff_url) {
                resultDiffPreview.src = data.diff_url;
            }

            encodeResultSummary.textContent = `Embedded ${data.stats.message_bytes.toLocaleString()} bytes into ${data.stats.format} image (${data.stats.capacity_percent}% of total raw bits). ${data.stats.is_encrypted ? 'Encrypted with AES-256-GCM.' : 'Unencrypted.'}`;
            encodeResultCard.classList.remove('hidden');
            encodeResultCard.scrollIntoView({ behavior: 'smooth' });

            showToast('Stego-image generated successfully!', 'success');
        } catch (err) {
            showToast('An unexpected network or server error occurred.', 'error');
        } finally {
            btnRunEncode.disabled = false;
            btnRunEncode.innerHTML = `
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
                </svg>
                <span>Embed Secret & Generate Stego-Image</span>
            `;
        }
    });

    // -------------------------------------------------------------------------
    // Decode: File Dropzone & Execution
    // -------------------------------------------------------------------------
    setupDropzone(decodeDropzone, decodeFileInput, (file) => {
        state.decodeFile = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            decodePreviewImg.src = e.target.result;
            decodeEmptyState.classList.add('hidden');
            decodePreviewState.classList.remove('hidden');
        };
        reader.readAsDataURL(file);
        showToast(`Selected: ${file.name}`, 'info');
    });

    changeDecodeImgBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        decodeFileInput.click();
    });

    btnRunDecode.addEventListener('click', async () => {
        if (!state.decodeFile) {
            showToast('Please select a stego-image to decode.', 'error');
            return;
        }

        const password = decodePasswordInput.value.trim();

        const formData = new FormData();
        formData.append('image', state.decodeFile);
        if (password) {
            formData.append('password', password);
        }

        btnRunDecode.disabled = true;
        btnRunDecode.innerHTML = '<span>Extracting bits...</span>';

        try {
            const res = await fetch('/api/decode', { method: 'POST', body: formData });
            const data = await res.json();

            if (!res.ok || !data.success) {
                showToast(data.error || 'Decoding failed.', 'error');
                return;
            }

            // Display message
            decodePlaceholder.classList.add('hidden');
            recoveredMessageOutput.classList.remove('hidden');
            recoveredMessageOutput.value = data.message;

            copyDecodedBtn.disabled = false;
            downloadDecodedBtn.disabled = false;

            decodeBytesStat.textContent = `${data.stats.byte_length.toLocaleString()} bytes (${data.stats.char_length} chars)`;
            decodeStatsBox.classList.remove('hidden');

            showToast('Hidden payload recovered and verified!', 'success');
        } catch (err) {
            showToast('Failed to recover message from image.', 'error');
        } finally {
            btnRunDecode.disabled = false;
            btnRunDecode.innerHTML = `
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <circle cx="11" cy="11" r="8"></circle>
                    <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
                    <line x1="11" y1="8" x2="11" y2="14"></line>
                    <line x1="8" y1="11" x2="14" y2="11"></line>
                </svg>
                <span>Extract & Recover Hidden Text</span>
            `;
        }
    });

    // Copy to clipboard
    copyDecodedBtn.addEventListener('click', () => {
        const text = recoveredMessageOutput.value;
        if (!text) return;
        navigator.clipboard.writeText(text).then(() => {
            showToast('Copied message to clipboard!', 'success');
        });
    });

    // Download as .txt
    downloadDecodedBtn.addEventListener('click', () => {
        const text = recoveredMessageOutput.value;
        if (!text) return;
        const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'recovered_secret.txt';
        a.click();
        URL.revokeObjectURL(url);
    });
});
