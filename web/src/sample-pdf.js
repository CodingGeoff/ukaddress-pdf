import { PDFDocument, StandardFonts, rgb } from 'pdf-lib';

export async function createSamplePdf() {
  const pdf = await PDFDocument.create();
  const font = await pdf.embedFont(StandardFonts.Helvetica);
  const bold = await pdf.embedFont(StandardFonts.HelveticaBold);

  const first = pdf.addPage([595.28, 841.89]);
  first.drawText('AUSTRALIAN ADDRESS TEST', { x: 64, y: 760, size: 20, font: bold, color: rgb(0.08, 0.16, 0.28) });
  first.drawText('Customer: Example Trading Pty Ltd', { x: 64, y: 710, size: 12, font });
  first.drawText('Unit 5', { x: 64, y: 674, size: 12, font });
  first.drawText('123 Example Road', { x: 64, y: 654, size: 12, font });
  first.drawText('Sydney NSW 2000', { x: 64, y: 634, size: 12, font });
  first.drawText('Australia', { x: 64, y: 614, size: 12, font });
  first.drawText('This sample is generated locally for testing.', { x: 64, y: 560, size: 10, font });

  const second = pdf.addPage([595.28, 841.89]);
  second.drawText('POSTAL ADDRESS', { x: 64, y: 760, size: 20, font: bold, color: rgb(0.08, 0.16, 0.28) });
  second.drawText('Postal: PO Box 123, Brisbane QLD 4000', { x: 64, y: 700, size: 12, font });
  second.drawText('ABN 00 000 000 000', { x: 64, y: 660, size: 10, font });

  const third = pdf.addPage([595.28, 841.89]);
  third.drawText('CONTROL PAGE', { x: 64, y: 760, size: 20, font: bold, color: rgb(0.08, 0.16, 0.28) });
  third.drawText('This page intentionally contains no postal address.', { x: 64, y: 700, size: 12, font });
  third.drawText('10 Downing Street, London SW1A 2AA is already a UK address.', { x: 64, y: 680, size: 12, font });

  pdf.setTitle('Australian address detection sample');
  return pdf.save();
}
