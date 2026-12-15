import './styles.css';
import { inspectPdf, renderPagePreview, replacePdf } from './pdf-document.js';
import { createUkReplacement } from './uk-replacements.js';
import { createSamplePdf } from './sample-pdf.js';

const elements = Object.fromEntries([
  'drop-zone', 'pdf-input', 'select-file', 'sample-file', 'file-panel', 'file-name',
  'file-details', 'reset-button', 'progress', 'progress-bar', 'status-message', 'results',
  'match-count', 'page-count', 'selected-count', 'match-list', 'empty-state',
  'preview-label', 'previous-page', 'next-page', 'preview-canvas', 'replace-section',
  'custom-address', 'process-button', 'download-link',
].map((id) => [id, document.getElementById(id)]));

const state = {
  inspection: null,
  fileName: '',
  fileSize: 0,
  currentPage: 1,
  previewVersion: 0,
  outputUrl: null,
  busy: false,
};

function formatBytes(bytes) {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
}

function setStatus(message, type = '') {
  elements['status-message'].textContent = message;
  elements['status-message'].className = `status-message ${type}`.trim();
}

function setProgress(visible, fraction = 0) {
  elements.progress.hidden = !visible;
  elements['progress-bar'].style.width = `${Math.round(fraction * 100)}%`;
}

function customAddress() {
  const mode = document.querySelector('input[name="replacement-mode"]:checked').value;
  return mode === 'custom' ? elements['custom-address'].value : '';
}

function saveBlob(bytes, fileName) {
  const blob = new Blob([bytes], { type: 'application/pdf' });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = fileName;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  return url;
}

function updateSelectedCount() {
  if (!state.inspection) return;
  const selected = state.inspection.matches.filter((match) => match.included !== false).length;
  elements['selected-count'].textContent = String(selected);
  elements['process-button'].disabled = state.busy || selected === 0;
}

function renderMatches() {
  const { matches } = state.inspection;
  elements['match-list'].replaceChildren();
  elements['match-count'].textContent = String(matches.length);
  elements['page-count'].textContent = String(state.inspection.pdf.numPages);
  elements['empty-state'].hidden = matches.length > 0;
  elements['replace-section'].hidden = matches.length === 0;

  matches.forEach((match, index) => {
    match.included = match.included !== false;
    const card = document.createElement('article');
    card.className = `match-card${match.included ? '' : ' excluded'}`;
    const checkbox = document.createElement('input');
    checkbox.type = 'checkbox';
    checkbox.checked = match.included;
    checkbox.setAttribute('aria-label', `替换第 ${match.pageNumber} 页的地址 ${index + 1}`);
    checkbox.addEventListener('change', () => {
      match.included = checkbox.checked;
      card.classList.toggle('excluded', !checkbox.checked);
      updateSelectedCount();
    });

    const content = document.createElement('div');
    const topline = document.createElement('div');
    topline.className = 'match-topline';
    const page = document.createElement('span');
    page.className = 'page-badge';
    page.textContent = `第 ${match.pageNumber} 页`;
    const confidence = document.createElement('span');
    confidence.className = 'confidence';
    confidence.textContent = `置信度 ${Math.round(match.confidence * 100)}%`;
    topline.append(page, confidence);
    const original = document.createElement('p');
    original.className = 'address-original';
    original.textContent = match.text;
    const replacement = document.createElement('div');
    replacement.className = 'replacement-preview';
    replacement.dataset.replacementIndex = String(index);
    replacement.textContent = createUkReplacement(match, index, customAddress());
    content.append(topline, original, replacement);
    card.append(checkbox, content);
    elements['match-list'].append(card);
  });
  updateSelectedCount();
}

function refreshReplacementPreviews() {
  if (!state.inspection) return;
  state.inspection.matches.forEach((match, index) => {
    const preview = document.querySelector(`[data-replacement-index="${index}"]`);
    if (preview) preview.textContent = createUkReplacement(match, index, customAddress());
  });
}

async function renderPreview() {
  if (!state.inspection) return;
  const version = ++state.previewVersion;
  const pageNumber = state.currentPage;
  elements['preview-label'].textContent = `第 ${pageNumber} / ${state.inspection.pdf.numPages} 页`;
  elements['previous-page'].disabled = pageNumber <= 1;
  elements['next-page'].disabled = pageNumber >= state.inspection.pdf.numPages;
  await renderPagePreview(
    state.inspection,
    pageNumber,
    elements['preview-canvas'],
    elements['preview-canvas'].parentElement.clientWidth || 500,
  );
  if (version !== state.previewVersion) return;
}

async function handleFile(file) {
  if (!file) return;
  if (state.busy) return;
  if (!file.name.toLowerCase().endsWith('.pdf') && file.type !== 'application/pdf') {
    setStatus('请选择 PDF 文件。', 'error');
    return;
  }
  if (file.size > 30 * 1024 * 1024) {
    setStatus('文件超过 30 MB，请选择较小的 PDF。', 'error');
    return;
  }
  state.busy = true;
  state.fileName = file.name;
  state.fileSize = file.size;
  state.currentPage = 1;
  if (state.outputUrl) URL.revokeObjectURL(state.outputUrl);
  state.outputUrl = null;
  elements['download-link'].hidden = true;
  elements['file-panel'].hidden = false;
  elements['file-name'].textContent = file.name;
  elements['file-details'].textContent = `${formatBytes(file.size)} · 正在读取…`;
  elements.results.hidden = true;
  elements['replace-section'].hidden = true;
  setProgress(true, 0.05);
  setStatus('正在本地分析 PDF，不会上传文件。');

  try {
    if (state.inspection) await state.inspection.pdf.destroy();
    const buffer = await file.arrayBuffer();
    state.inspection = await inspectPdf(buffer, {
      onProgress: ({ page, pages }) => {
        setProgress(true, page / pages * 0.9);
        elements['file-details'].textContent = `${formatBytes(file.size)} · 正在分析第 ${page}/${pages} 页`;
      },
    });
    elements['file-details'].textContent = `${formatBytes(file.size)} · ${state.inspection.pdf.numPages} 页`;
    elements.results.hidden = false;
    renderMatches();
    await renderPreview();
    const count = state.inspection.matches.length;
    setStatus(count ? `检测完成：找到 ${count} 处澳洲地址，请逐项确认。` : '分析完成，但没有找到带州名和有效邮编的澳洲地址。', count ? 'success' : '');
    setProgress(true, 1);
    window.setTimeout(() => setProgress(false), 400);
  } catch (error) {
    console.error(error);
    state.inspection = null;
    elements.results.hidden = true;
    elements['replace-section'].hidden = true;
    elements['file-details'].textContent = `${formatBytes(file.size)} · 读取失败`;
    setStatus(`无法读取 PDF：${error.message}`, 'error');
    setProgress(false);
  } finally {
    state.busy = false;
    updateSelectedCount();
    elements['pdf-input'].value = '';
  }
}

async function processPdf() {
  if (!state.inspection || state.busy) return;
  const selected = state.inspection.matches.filter((match) => match.included !== false);
  if (!selected.length) return;
  if (document.querySelector('input[name="replacement-mode"]:checked').value === 'custom'
    && !elements['custom-address'].value.trim()) {
    setStatus('请输入自定义英国地址。', 'error');
    elements['custom-address'].focus();
    return;
  }
  state.busy = true;
  elements['process-button'].disabled = true;
  setProgress(true, 0.02);
  setStatus('正在栅格化页面并写入英国地址…');
  try {
    const bytes = await replacePdf(state.inspection, {
      customAddress: customAddress(),
      onProgress: ({ page, pages }) => {
        setProgress(true, page / pages * 0.95);
        setStatus(`正在处理第 ${page}/${pages} 页…`);
      },
    });
    if (state.outputUrl) URL.revokeObjectURL(state.outputUrl);
    const baseName = state.fileName.replace(/\.pdf$/i, '');
    state.outputUrl = saveBlob(bytes, `${baseName}-uk-address.pdf`);
    elements['download-link'].href = state.outputUrl;
    elements['download-link'].download = `${baseName}-uk-address.pdf`;
    elements['download-link'].hidden = false;
    setProgress(true, 1);
    setStatus(`完成：已替换 ${selected.length} 处地址，下载已开始。`, 'success');
  } catch (error) {
    console.error(error);
    setStatus(`生成失败：${error.message}`, 'error');
  } finally {
    state.busy = false;
    updateSelectedCount();
    window.setTimeout(() => setProgress(false), 500);
  }
}

async function reset() {
  if (state.inspection) await state.inspection.pdf.destroy();
  state.inspection = null;
  state.currentPage = 1;
  if (state.outputUrl) URL.revokeObjectURL(state.outputUrl);
  state.outputUrl = null;
  elements['file-panel'].hidden = true;
  elements.results.hidden = true;
  elements['replace-section'].hidden = true;
  elements['download-link'].hidden = true;
  setProgress(false);
  setStatus('');
}

elements['select-file'].addEventListener('click', (event) => {
  event.stopPropagation();
  elements['pdf-input'].click();
});
elements['drop-zone'].addEventListener('click', (event) => {
  if (event.target.id !== 'sample-file') elements['pdf-input'].click();
});
elements['drop-zone'].addEventListener('keydown', (event) => {
  if (event.target !== elements['drop-zone']) return;
  if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault();
    elements['pdf-input'].click();
  }
});
elements['pdf-input'].addEventListener('change', () => handleFile(elements['pdf-input'].files[0]));
for (const eventName of ['dragenter', 'dragover']) {
  elements['drop-zone'].addEventListener(eventName, (event) => {
    event.preventDefault();
    elements['drop-zone'].classList.add('dragging');
  });
}
for (const eventName of ['dragleave', 'drop']) {
  elements['drop-zone'].addEventListener(eventName, (event) => {
    event.preventDefault();
    elements['drop-zone'].classList.remove('dragging');
  });
}
elements['drop-zone'].addEventListener('drop', (event) => handleFile(event.dataTransfer.files[0]));
elements['sample-file'].addEventListener('click', async (event) => {
  event.stopPropagation();
  const bytes = await createSamplePdf();
  const url = saveBlob(bytes, 'australian-address-sample.pdf');
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  setStatus('测试 PDF 已下载，可重新上传它来验证完整流程。', 'success');
});
elements['reset-button'].addEventListener('click', reset);
elements['previous-page'].addEventListener('click', async () => {
  if (state.currentPage > 1) {
    state.currentPage -= 1;
    await renderPreview();
  }
});
elements['next-page'].addEventListener('click', async () => {
  if (state.inspection && state.currentPage < state.inspection.pdf.numPages) {
    state.currentPage += 1;
    await renderPreview();
  }
});
document.querySelectorAll('input[name="replacement-mode"]').forEach((radio) => {
  radio.addEventListener('change', () => {
    elements['custom-address'].disabled = radio.value !== 'custom' || !radio.checked;
    refreshReplacementPreviews();
  });
});
elements['custom-address'].addEventListener('input', refreshReplacementPreviews);
elements['process-button'].addEventListener('click', processPdf);
