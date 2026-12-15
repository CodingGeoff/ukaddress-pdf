import { describe, expect, it } from 'vitest';
import {
  containsAustralianAddress,
  detectAustralianAddresses,
  isValidAustralianPostcode,
  normaliseState,
} from '../src/australian-addresses.js';
import { createUkReplacement } from '../src/uk-replacements.js';

describe('Australian postcode validation', () => {
  it.each([
    ['NSW', '2000', true],
    ['VIC', '3000', true],
    ['QLD', '4000', true],
    ['SA', '5000', true],
    ['WA', '6000', true],
    ['TAS', '7000', true],
    ['NT', '0800', true],
    ['ACT', '2600', true],
    ['New South Wales', '2000', true],
    ['NSW', '3000', false],
    ['VIC', '2000', false],
    ['NT', '800', false],
    ['ACT', '2000', false],
    ['XX', '2000', false],
    ['NSW', '20000', false],
  ])('%s %s -> %s', (state, postcode, expected) => {
    expect(isValidAustralianPostcode(state, postcode)).toBe(expected);
  });

  it('normalises abbreviations and full state names', () => {
    expect(normaliseState('vic')).toBe('VIC');
    expect(normaliseState('Western Australia')).toBe('WA');
    expect(normaliseState('unknown')).toBeNull();
  });
});

describe('Australian address detection', () => {
  it.each([
    ['12 Smith Street, Sydney NSW 2000', '12 Smith Street, Sydney NSW 2000'],
    ['Unit 5/123 Example Road, Melbourne VIC 3000', 'Unit 5/123 Example Road, Melbourne VIC 3000'],
    ['PO Box 123, Brisbane QLD 4000', 'PO Box 123, Brisbane QLD 4000'],
    ['GPO Box 456, Adelaide SA 5000, Australia', 'GPO Box 456, Adelaide SA 5000, Australia'],
    ['8 Ocean Parade, Perth WA 6000', '8 Ocean Parade, Perth WA 6000'],
    ['3 Battery Square, Hobart TAS 7000', '3 Battery Square, Hobart TAS 7000'],
    ['9 Mitchell Street, Darwin NT 0800', '9 Mitchell Street, Darwin NT 0800'],
    ['1 London Circuit, Canberra ACT 2600', '1 London Circuit, Canberra ACT 2600'],
    ['22 George Street, Sydney New South Wales 2000', '22 George Street, Sydney New South Wales 2000'],
  ])('detects %s', (input, expected) => {
    const matches = detectAustralianAddresses(input);
    expect(matches).toHaveLength(1);
    expect(matches[0].text).toBe(expected);
    expect(matches[0].confidence).toBeGreaterThanOrEqual(0.8);
  });

  it('detects a multiline postal address with exact offsets', () => {
    const text = 'Deliver to:\nUnit 5\n123 Example Road\nSydney NSW 2000\nAustralia\nThank you';
    const match = detectAustralianAddresses(text)[0];
    expect(match.text).toBe('Unit 5\n123 Example Road\nSydney NSW 2000\nAustralia');
    expect(text.slice(match.start, match.end)).toBe(match.text);
    expect(match.components).toMatchObject({
      suburb: 'Sydney',
      state: 'NSW',
      postcode: '2000',
      country: 'Australia',
    });
    expect(match.confidence).toBe(1);
  });

  it('detects a street and suburb on one line without a comma', () => {
    const match = detectAustralianAddresses('Send to 45 George Street Sydney NSW 2000 today')[0];
    expect(match.text).toBe('45 George Street Sydney NSW 2000');
    expect(match.components.street).toContain('45 George Street');
  });

  it('removes an address label from the result', () => {
    const match = detectAustralianAddresses('Address: 12 Smith Street, Sydney NSW 2000')[0];
    expect(match.text).toBe('12 Smith Street, Sydney NSW 2000');
  });

  it('finds multiple addresses in document order', () => {
    const text = 'Head office: 12 Smith Street, Sydney NSW 2000.\nWarehouse: PO Box 123, Brisbane QLD 4000.';
    const matches = detectAustralianAddresses(text);
    expect(matches.map((match) => match.components.state)).toEqual(['NSW', 'QLD']);
    expect(matches[0].end).toBeLessThan(matches[1].start);
  });

  it.each([
    '',
    'No postal address is present.',
    '12 Smith Street, Sydney NSW 3000',
    '12 Smith Street, Sydney XX 2000',
    '10 Downing Street, London SW1A 2AA',
    'Call 02 9374 4000 for information.',
    'The year 2000 was warm in NSW.',
  ])('rejects false positive: %s', (text) => {
    expect(detectAustralianAddresses(text)).toEqual([]);
  });

  it('supports confidence filtering and boolean checks', () => {
    expect(containsAustralianAddress('Sydney NSW 2000')).toBe(true);
    expect(containsAustralianAddress('Sydney NSW 2000', { minConfidence: 0.9 })).toBe(false);
    expect(detectAustralianAddresses('Sydney NSW 2000', { minConfidence: 0.8 })).toEqual([]);
  });

  it('throws for non-string input', () => {
    expect(() => detectAustralianAddresses(null)).toThrow(TypeError);
  });
});

describe('UK replacements', () => {
  it('is deterministic for the same source address', () => {
    const match = detectAustralianAddresses('12 Smith Street, Sydney NSW 2000')[0];
    expect(createUkReplacement(match, 0)).toBe(createUkReplacement(match, 0));
    expect(createUkReplacement(match, 0)).toContain('United Kingdom');
  });

  it('uses a custom replacement when supplied', () => {
    const match = detectAustralianAddresses('12 Smith Street, Sydney NSW 2000')[0];
    expect(createUkReplacement(match, 0, '10 Downing Street, London SW1A 2AA')).toBe(
      '10 Downing Street, London SW1A 2AA',
    );
  });
});
