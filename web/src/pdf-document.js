import { GlobalWorkerOptions, getDocument } from 'pdfjs-dist/legacy/build/pdf.mjs';
import workerUrl from 'pdfjs-dist/legacy/build/pdf.worker.min.mjs?url';
import { PDFDocument, StandardFonts, rgb } from 'pdf-lib';
import { detectAustralianAddresses } from './australian-addresses.js';
import { createUkReplacement } from './uk-replacements.js';

GlobalWorkerOptions.workerSrc = workerUrl;

function unionRects(rects) {
  const left = Math.min(...rects.map((rect) => rect.x));
  const top = Math.min(...rects.map((rect) => rect.y));
  const right = Math.max(...rects.map((rect) => rect.x + rect.width));
  const bottom = Math.max(...rects.map((rect) => rect.y + rect.height));
  return { x: left, y: top, width: right - left, height: bottom - top };
}

function itemRect(item, viewport) {
  const height = Math.abs(item.transform[3]) || item.height || 10;
  const width = item.width || Math.max(1, item.str.length * height * 0.45);
  const transformed = viewport.convertToViewportRectangle([
    item.transform[4],
    item.transform[5],
    item.transform[4] + width,
    item.transform[5] + height,
  ]);
  const left = Math.min(transformed[0], transformed[2]);
  const top = Math.min(transformed[1], transformed[3]);
  return {
    x: left,
    y: top,
    width: Math.abs(transformed[2] - transformed[0]),
    height: Math.abs(transformed[3] - transformed[1]),
  };
}

function groupLines(items) {
  const sorted = items
    .map((item) => ({ item, rect: item.rect }))
    .sort((left, right) => (
      (left.rect.y + left.rect.height / 2) - (right.rect.y + right.rect.height / 2)
      || left.rect.x - right.rect.x
    ));
  const groups = [];
  for (const entry of sorted) {
    const center = entry.rect.y + entry.rect.height / 2;
    const current = groups.at(-1);
    const tolerance = Math.max(2, entry.rect.height * 0.45);
    if (current && Math.abs(center - current.center) <= tolerance) {
      current.entries.push(entry);
      current.center = current.entries.reduce(
        (sum, item) => sum + item.rect.y + item.rect.height / 2,
        0,
      ) / current.entries.length;
    } else {
      groups.push({ center, entries: [entry] });
    }
  }
  return groups.map((group) => group.entries.sort((left, right) => left.rect.x - right.rect.x));
}

function buildLine(entries) {
  let text = '';
  const characters = [];
  let previousEnd = null;
  let previousHeight = null;
  for (const { item, rect } of entries) {
    const gap = previousEnd === null ? 0 : rect.x - previousEnd;
    const needsSpace = previousEnd !== null
      && gap > Math.max(1.2, Math.min(previousHeight, rect.height) * 0.12)
      && !/\s$/.test(text)
      && !/^\s/.test(item.str);
    if (needsSpace) {
      text += ' ';
      characters.push(null);
    }
    for (let index = 0; index < item.str.length; index += 1) {
      text += item.str[index];
      characters.push({ item, rect, characterIndex: index });
    }
    previousEnd = rect.x + rect.width;
    previousHeight = rect.height;
  }
  const rects = entries.map((entry) => entry.rect);
  return {
    text,
    characters,
    rect: unionRects(rects),
    fontSize: Math.max(...rects.map((rect) => rect.height)) * 0.78,
  };
}

export function rectForCharacterRange(line, start, end) {
  const selected = line.characters.slice(start, end).filter(Boolean);
  if (!selected.length) return { ...line.rect };
  const ranges = new Map();
  for (const character of selected) {
    const current = ranges.get(character.item) ?? {
      item: character.item,
      rect: character.rect,
      minimum: character.characterIndex,
      maximum: character.characterIndex,
    };
    current.minimum = Math.min(current.minimum, character.characterIndex);
    current.maximum = Math.max(current.maximum, character.characterIndex);
    ranges.set(character.item, current);
  }
  const rects = [...ranges.values()].map(({ item, rect, minimum, maximum }) => {
    const itemLength = Math.max(1, item.str.length);
    const x = rect.x + rect.width * (minimum / itemLength);
    const right = rect.x + rect.width * ((maximum + 1) / itemLength);
    return { x, y: rect.y, width: right - x, height: rect.height };
  });
  return unionRects(rects);
}

export async function extractPageLayout(page) {
  const viewport = page.getViewport({ scale: 1 });
  const content = await page.getTextContent();
  const items = content.items
    .filter((item) => item.str && item.str.trim())
    .map((item) => ({ ...item, rect: itemRect(item, viewport) }));
  const lines = groupLines(items).map(buildLine);
  let offset = 0;
  for (const line of lines) {
    line.start = offset;
    line.end = offset + line.text.length;
    offset = line.end + 1;
  }
  return {
    width: viewport.width,
    height: viewport.height,
    lines,
    text: lines.map((line) => line.text).join('\n'),
  };
}

export function locateMatches(layout, pageNumber) {
  return detectAustralianAddresses(layout.text).map((match) => {
    const rects = layout.lines
      .filter((line) => match.start < line.end && match.end > line.start)
      .map((line) => {
        const localStart = Math.max(0, match.start - line.start);
        const localEnd = Math.min(line.text.length, match.end - line.start);
        const rect = rectForCharacterRange(line, localStart, localEnd);
        return {
          x: Math.max(0, rect.x - 1.5),
          y: Math.max(0, rect.y - 1.5),
          width: rect.width + 3,
          height: rect.height + 3,
        };
      });
    return { ...match, pageNumber, rects };
  });
}

export async function inspectPdf(arrayBuffer, { onProgress = () => {} } = {}) {
  const task = getDocument({ data: new Uint8Array(arrayBuffer), isEvalSupported: false });
  const pdf = await task.promise;
  const pages = [];
  const matches = [];
  for (let pageNumber = 1; pageNumber <= pdf.numPages; pageNumber += 1) {
    onProgress({ phase: 'inspect', page: pageNumber, pages: pdf.numPages });
    const page = await pdf.getPage(pageNumber);
    const layout = await extractPageLayout(page);
    pages.push({ pageNumber, ...layout });
    matches.push(...locateMatches(layout, pageNumber));
  }
  return { pdf, pages, matches };
}

export async function renderPagePreview(inspection, pageNumber, canvas, maxWidth = 900) {
  const page = await inspection.pdf.getPage(pageNumber);
  const base = page.getViewport({ scale: 1 });
  const scale = Math.min(1.5, maxWidth / base.width);
  const viewport = page.getViewport({ scale });
  const context = canvas.getContext('2d');
  canvas.width = Math.floor(viewport.width);
  canvas.height = Math.floor(viewport.height);
  await page.render({ canvasContext: context, viewport, canvas }).promise;
  for (const match of inspection.matches.filter((item) => item.pageNumber === pageNumber)) {
    for (const rect of match.rects) {
      context.fillStyle = 'rgba(239, 68, 68, 0.16)';
      context.strokeStyle = 'rgba(220, 38, 38, 0.9)';
      context.lineWidth = 1.5;
      context.fillRect(rect.x * scale, rect.y * scale, rect.width * scale, rect.height * scale);
      context.strokeRect(rect.x * scale, rect.y * scale, rect.width * scale, rect.height * scale);
    }
  }
}

function canvasBytes(canvas) {
  return new Promise((resolve, reject) => {
    canvas.toBlob(async (blob) => {
      if (!blob) reject(new Error('无法渲染 PDF 页面'));
      else resolve(new Uint8Array(await blob.arrayBuffer()));
    }, 'image/png');
  });
}

function wrapText(text, font, size, maxWidth) {
  const words = text.split(/\s+/).filter(Boolean);
  const lines = [];
  let current = '';
  for (const word of words) {
    const candidate = current ? `${current} ${word}` : word;
    if (current && font.widthOfTextAtSize(candidate, size) > maxWidth) {
      lines.push(current);
      current = word;
    } else {
      current = candidate;
    }
  }
  if (current) lines.push(current);
  return lines;
}

function fitReplacement(text, font, initialSize, maxWidth, maxLines) {
  let size = initialSize;
  let lines = wrapText(text, font, size, maxWidth);
  while ((lines.length > maxLines || lines.some((line) => font.widthOfTextAtSize(line, size) > maxWidth))
    && size > 4.5) {
    size = Math.max(4.5, size - 0.25);
    lines = wrapText(text, font, size, maxWidth);
  }
  if (lines.length > maxLines) {
    const retained = lines.slice(0, maxLines - 1);
    const remainder = lines.slice(maxLines - 1).join(' ');
    const remainderWidth = font.widthOfTextAtSize(remainder, size);
    if (remainderWidth > maxWidth) size = Math.max(3, size * maxWidth / remainderWidth);
    lines = [...retained, remainder];
  }
  return { lines, size };
}

function drawReplacement(page, match, replacement, font, pageHeight) {
  const block = unionRects(match.rects);
  const initialSize = Math.min(11, Math.max(6, block.height / match.rects.length * 0.68));
  const { lines, size } = fitReplacement(
    replacement,
    font,
    initialSize,
    Math.max(20, block.width - 4),
    match.rects.length,
  );
  const lineHeight = Math.max(size * 1.08, block.height / match.rects.length);
  lines.forEach((line, index) => {
    const top = block.y + index * lineHeight + Math.max(0, (lineHeight - size) / 2);
    page.drawText(line, {
      x: block.x + 2,
      y: pageHeight - top - size * 0.82,
      size,
      font,
      color: rgb(0.08, 0.12, 0.18),
    });
  });
}

export async function replacePdf(inspection, {
  customAddress = '',
  onProgress = () => {},
} = {}) {
  const selectedMatches = inspection.matches.filter((match) => match.included !== false);
  if (!selectedMatches.length) throw new Error('没有可替换的澳洲地址');
  const output = await PDFDocument.create();
  const font = await output.embedFont(StandardFonts.Helvetica);
  const replacements = new Map(inspection.matches.map((match, index) => [
    match,
    createUkReplacement(match, index, customAddress),
  ]));
  output.setTitle('UK address replacement');
  output.setSubject('Australian addresses replaced with synthetic UK examples');
  output.setCreator('ukaddress local PDF tool');

  for (let pageNumber = 1; pageNumber <= inspection.pdf.numPages; pageNumber += 1) {
    onProgress({ phase: 'replace', page: pageNumber, pages: inspection.pdf.numPages });
    const sourcePage = await inspection.pdf.getPage(pageNumber);
    const base = sourcePage.getViewport({ scale: 1 });
    const renderScale = Math.max(1, Math.min(2, 2200 / Math.max(base.width, base.height)));
    const viewport = sourcePage.getViewport({ scale: renderScale });
    const canvas = document.createElement('canvas');
    canvas.width = Math.floor(viewport.width);
    canvas.height = Math.floor(viewport.height);
    const context = canvas.getContext('2d', { alpha: false });
    await sourcePage.render({ canvasContext: context, viewport, canvas }).promise;
    const image = await output.embedPng(await canvasBytes(canvas));
    const page = output.addPage([base.width, base.height]);
    page.drawImage(image, { x: 0, y: 0, width: base.width, height: base.height });

    const pageMatches = selectedMatches.filter((match) => match.pageNumber === pageNumber);
    for (const match of pageMatches) {
      for (const rect of match.rects) {
        page.drawRectangle({
          x: rect.x,
          y: base.height - rect.y - rect.height,
          width: rect.width,
          height: rect.height,
          color: rgb(1, 1, 1),
          borderWidth: 0,
        });
      }
    }
    pageMatches.forEach((match) => {
      drawReplacement(page, match, replacements.get(match), font, base.height);
    });
    canvas.width = 0;
    canvas.height = 0;
  }
  return output.save();
}
