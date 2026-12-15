import { readFile } from 'node:fs/promises';
import { test, expect } from '@playwright/test';
import { getDocument } from 'pdfjs-dist/legacy/build/pdf.mjs';
import { PDFDocument, StandardFonts } from 'pdf-lib';
import { createSamplePdf } from '../src/sample-pdf.js';

async function uploadSample(page) {
  const bytes = await createSamplePdf();
  await page.locator('#pdf-input').setInputFiles({
    name: 'australian-address-sample.pdf',
    mimeType: 'application/pdf',
    buffer: Buffer.from(bytes),
  });
  await expect(page.locator('#match-count')).toHaveText('2');
  await expect(page.locator('.match-card')).toHaveCount(2);
}

async function downloadProcessedPdf(page) {
  const downloadEvent = page.waitForEvent('download', { timeout: 120_000 });
  await page.locator('#process-button').click();
  const download = await downloadEvent;
  expect(download.suggestedFilename()).toBe('australian-address-sample-uk-address.pdf');
  const path = await download.path();
  return readFile(path);
}

async function readPdf(bytes) {
  const standardFontDataUrl = new URL('../node_modules/pdfjs-dist/standard_fonts/', import.meta.url).pathname;
  const task = getDocument({ data: new Uint8Array(bytes), isEvalSupported: false, standardFontDataUrl });
  const pdf = await task.promise;
  const pages = [];
  for (let pageNumber = 1; pageNumber <= pdf.numPages; pageNumber += 1) {
    const page = await pdf.getPage(pageNumber);
    const content = await page.getTextContent();
    pages.push(content.items.map((item) => item.str).join(' ').replace(/\s+/g, ' ').trim());
  }
  const result = { pages: pdf.numPages, text: pages.join('\n') };
  await pdf.destroy();
  return result;
}

test('uploads, detects, replaces and verifies the generated PDF', async ({ page }) => {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto('./');
  await expect(page.getByRole('heading', { name: /把 PDF 里的澳洲地址/ })).toBeVisible();
  await uploadSample(page);

  await expect(page.locator('.address-original').nth(0)).toContainText('123 Example Road');
  await expect(page.locator('.address-original').nth(0)).toContainText('Sydney NSW 2000');
  await expect(page.locator('.address-original').nth(1)).toContainText('PO Box 123, Brisbane QLD 4000');
  await expect(page.locator('#selected-count')).toHaveText('2');
  await page.locator('#next-page').click();
  await expect(page.locator('#preview-label')).toHaveText('第 2 / 3 页');
  const expectedReplacements = await page.locator('.replacement-preview').allTextContents();

  const output = await downloadProcessedPdf(page);
  await expect(page.locator('#status-message')).toContainText('已替换 2 处地址');
  await expect(page.locator('#download-link')).toBeVisible();
  const result = await readPdf(output);
  expect(result.pages).toBe(3);
  expect(result.text).not.toContain('Sydney NSW 2000');
  expect(result.text).not.toContain('Brisbane QLD 4000');
  expect(result.text).not.toContain('Example Trading Pty Ltd');
  for (const replacement of expectedReplacements) expect(result.text).toContain(replacement);
  expect(result.text.match(/United Kingdom/g)).toHaveLength(2);
  expect(errors).toEqual([]);
});

test('supports a custom UK address and excluding a match', async ({ page }) => {
  await page.goto('./');
  await uploadSample(page);
  await page.locator('input[value="custom"]').check();
  await page.locator('#custom-address').fill('10 Downing Street, London SW1A 2AA, United Kingdom');
  await expect(page.locator('.replacement-preview').nth(0)).toHaveText(
    '10 Downing Street, London SW1A 2AA, United Kingdom',
  );
  await page.locator('.match-card input[type="checkbox"]').nth(1).uncheck();
  await expect(page.locator('#selected-count')).toHaveText('1');

  const output = await downloadProcessedPdf(page);
  const result = await readPdf(output);
  expect(result.text).toContain('10 Downing Street, London SW1A 2AA, United Kingdom');
  expect(result.text.match(/United Kingdom/g)).toHaveLength(1);
  await expect(page.locator('#status-message')).toContainText('已替换 1 处地址');
});

test('shows an empty state for a PDF without Australian addresses', async ({ page }) => {
  const pdf = await PDFDocument.create();
  const font = await pdf.embedFont(StandardFonts.Helvetica);
  const documentPage = pdf.addPage([595, 842]);
  documentPage.drawText('10 Downing Street, London SW1A 2AA', { x: 60, y: 700, size: 12, font });
  const bytes = await pdf.save();
  await page.goto('./');
  await page.locator('#pdf-input').setInputFiles({
    name: 'uk-only.pdf',
    mimeType: 'application/pdf',
    buffer: Buffer.from(bytes),
  });
  await expect(page.locator('#empty-state')).toBeVisible();
  await expect(page.locator('#match-count')).toHaveText('0');
  await expect(page.locator('#replace-section')).toBeHidden();
});
