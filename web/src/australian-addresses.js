export const STATE_NAMES = Object.freeze({
  NSW: 'New South Wales',
  VIC: 'Victoria',
  QLD: 'Queensland',
  SA: 'South Australia',
  WA: 'Western Australia',
  TAS: 'Tasmania',
  NT: 'Northern Territory',
  ACT: 'Australian Capital Territory',
});

const STATE_ALIASES = new Map(
  Object.entries(STATE_NAMES).flatMap(([abbreviation, name]) => [
    [abbreviation.toLowerCase(), abbreviation],
    [name.toLowerCase(), abbreviation],
  ]),
);

const STATE_PATTERN = [
  'New South Wales',
  'Victoria',
  'Queensland',
  'South Australia',
  'Western Australia',
  'Tasmania',
  'Northern Territory',
  'Australian Capital Territory',
  'NSW',
  'VIC',
  'QLD',
  'SA',
  'WA',
  'TAS',
  'NT',
  'ACT',
].join('|');

const STATE_POSTCODE_PATTERN = new RegExp(
  `\\b(${STATE_PATTERN})\\s*,?\\s+(\\d{4})\\b`,
  'gi',
);

const PREMISE_PATTERN = new RegExp(
  String.raw`(?:^|[,;:\n]\s*|\b(?:address|postal address|delivery address|mailing address|ship to|send to|to)\s*[:\-]?\s*)((?:(?:unit|flat|apartment|apt|suite|shop|level|lvl|floor|room)\s+[\w\-/]+(?:\s*[,/]\s*)?)?\s*\d+[a-zA-Z]?(?:\s*[-/]\s*\d+[a-zA-Z]?)?\s+[A-Za-z0-9][A-Za-z0-9 .'\-/&]*?\s(?:street|st|road|rd|avenue|ave|lane|ln|drive|dr|court|ct|place|pl|parade|pde|terrace|tce|crescent|cres|close|cl|boulevard|blvd|highway|hwy|way|circuit|cct|grove|gr|square|sq|esplanade|esp|promenade|prom|mews|row|walk|rise|chase|loop|gardens|gdns)\b\.?|(?:p\.?\s?o\.?\s?box|gpo box|locked bag|private bag)\s+\d+)`,
  'gi',
);

const STREET_LINE_PATTERN = new RegExp(
  String.raw`^(?:(?:unit|flat|apartment|apt|suite|shop|level|lvl|floor|room)\s+[\w\-/]+(?:\s*[,/]\s*)?)?\s*\d+[a-zA-Z]?(?:\s*[-/]\s*\d+[a-zA-Z]?)?\s+\S.*(?:street|st\.?|road|rd\.?|avenue|ave\.?|lane|ln\.?|drive|dr\.?|court|ct\.?|place|pl\.?|parade|pde\.?|terrace|tce\.?|crescent|cres\.?|close|cl\.?|boulevard|blvd\.?|highway|hwy\.?|way|circuit|cct\.?|grove|gr\.?|square|sq\.?|esplanade|esp\.?|promenade|prom\.?|mews|row|walk|rise|chase|loop|gardens|gdns\.?)$`,
  'i',
);

const BOX_LINE_PATTERN = /^(?:p\.?\s?o\.?\s?box|gpo box|locked bag|private bag)\s+\d+$/i;
const UNIT_LINE_PATTERN = /^(?:unit|flat|apartment|apt|suite|shop|level|lvl|floor|room)\s+[\w\-/]+$/i;
const COUNTRY_LINE_PATTERN = /^(?:australia|commonwealth of australia)\.?$/i;
const LABEL_PATTERN = /^(?:address|postal address|delivery address|mailing address|billing address|shipping address|ship to|send to|to)\s*[:\-]?\s*/i;
const TRAILING_LABEL_PATTERN = /(?:^|[\s,;:])(?:address|postal address|delivery address|mailing address|billing address|shipping address|ship to|send to)\s*[:\-]?\s*$/i;

const POSTCODE_RANGES = Object.freeze({
  NSW: [[1000, 1999], [2000, 2599], [2619, 2899], [2921, 2999]],
  ACT: [[200, 299], [2600, 2618], [2900, 2920]],
  VIC: [[3000, 3999], [8000, 8999]],
  QLD: [[4000, 4999], [9000, 9999]],
  SA: [[5000, 5999]],
  WA: [[6000, 6999]],
  TAS: [[7000, 7999]],
  NT: [[800, 999]],
});

export function normaliseState(value) {
  return STATE_ALIASES.get(String(value).trim().toLowerCase()) ?? null;
}

export function isValidAustralianPostcode(state, postcode) {
  const abbreviation = normaliseState(state);
  const digits = String(postcode).trim();
  if (!abbreviation || !/^\d{4}$/.test(digits)) return false;
  const numeric = Number(digits);
  return POSTCODE_RANGES[abbreviation].some(([minimum, maximum]) => (
    numeric >= minimum && numeric <= maximum
  ));
}

function splitLines(text) {
  const lines = [];
  let start = 0;
  for (let index = 0; index <= text.length; index += 1) {
    if (index !== text.length && text[index] !== '\n') continue;
    const rawEnd = index;
    const contentEnd = text[rawEnd - 1] === '\r' ? rawEnd - 1 : rawEnd;
    lines.push({ start, end: contentEnd, rawEnd, text: text.slice(start, contentEnd) });
    start = index + 1;
  }
  return lines;
}

function lineIndexAt(lines, offset) {
  let low = 0;
  let high = lines.length - 1;
  while (low <= high) {
    const middle = Math.floor((low + high) / 2);
    if (offset < lines[middle].start) high = middle - 1;
    else if (offset > lines[middle].rawEnd) low = middle + 1;
    else return middle;
  }
  return Math.max(0, Math.min(lines.length - 1, low));
}

function trimRange(text, start, end) {
  let trimmedStart = start;
  let trimmedEnd = end;
  while (trimmedStart < trimmedEnd && /[\s,;:\-]/.test(text[trimmedStart])) trimmedStart += 1;
  while (trimmedEnd > trimmedStart && /[\s,;:\-]/.test(text[trimmedEnd - 1])) trimmedEnd -= 1;
  return [trimmedStart, trimmedEnd];
}

function lastPremiseInPrefix(prefix) {
  let latest = null;
  for (const match of prefix.matchAll(PREMISE_PATTERN)) {
    latest = match;
  }
  if (!latest) return null;
  const whole = latest[0];
  const captured = latest[1];
  return {
    start: latest.index + whole.lastIndexOf(captured),
    text: captured,
  };
}

function cleanSuburb(value) {
  return value
    .replace(TRAILING_LABEL_PATTERN, '')
    .replace(/^[,;\s]+|[,;\s]+$/g, '')
    .trim();
}

function detectOnAnchor(text, lines, anchor) {
  const state = normaliseState(anchor[1]);
  const postcode = anchor[2];
  if (!state || !isValidAustralianPostcode(state, postcode)) return null;

  const anchorStart = anchor.index;
  const anchorEnd = anchorStart + anchor[0].length;
  const lineIndex = lineIndexAt(lines, anchorStart);
  const line = lines[lineIndex];
  const prefix = text.slice(line.start, anchorStart);
  const premise = lastPremiseInPrefix(prefix);
  let start;
  let street = premise?.text ?? null;
  let premiseLineIndex = lineIndex;

  if (premise) {
    start = line.start + premise.start;
  } else {
    let suburbStart = line.start;
    const label = prefix.match(LABEL_PATTERN);
    if (label) suburbStart += label[0].length;
    const lastComma = prefix.lastIndexOf(',');
    if (lastComma >= 0) suburbStart = line.start + lastComma + 1;
    start = suburbStart;

    const previousIndex = lineIndex - 1;
    if (previousIndex >= 0) {
      const previous = lines[previousIndex];
      const previousText = previous.text.trim();
      const previousWithoutLabel = previousText.replace(LABEL_PATTERN, '');
      if (STREET_LINE_PATTERN.test(previousWithoutLabel) || BOX_LINE_PATTERN.test(previousWithoutLabel)) {
        start = previous.start + previous.text.indexOf(previousWithoutLabel);
        street = previousWithoutLabel;
        premiseLineIndex = previousIndex;
      }
    }
  }

  if (premiseLineIndex > 0) {
    const previous = lines[premiseLineIndex - 1];
    const previousText = previous.text.trim();
    if (UNIT_LINE_PATTERN.test(previousText)) {
      start = previous.start + previous.text.indexOf(previousText);
      street = `${previousText}, ${street}`;
    }
  }

  let end = anchorEnd;
  let country = null;
  const nextLine = lines[lineIndex + 1];
  if (nextLine && COUNTRY_LINE_PATTERN.test(nextLine.text.trim())) {
    end = nextLine.end;
    country = nextLine.text.trim();
  } else {
    const suffix = text.slice(anchorEnd, line.end);
    const countryMatch = suffix.match(/^\s*,?\s*(Australia|Commonwealth of Australia)\.?\s*$/i);
    if (countryMatch) {
      end = line.end;
      country = countryMatch[1];
    }
  }

  [start, end] = trimRange(text, start, end);
  if (start >= anchorStart) return null;

  const beforeState = text.slice(start, anchorStart);
  let suburbSource = beforeState.split(/[,\n]/).pop() ?? '';
  if (premise && suburbSource.startsWith(premise.text)) {
    suburbSource = suburbSource.slice(premise.text.length);
  }
  const suburb = cleanSuburb(suburbSource);
  const hasBox = /(?:p\.?\s?o\.?\s?box|gpo box|locked bag|private bag)/i.test(beforeState);
  const hasNumberedStreet = /\d+[a-zA-Z]?\s+[A-Za-z]/.test(beforeState) && !hasBox;
  const signals = ['state_postcode'];
  let confidence = 0.5;
  if (street) {
    signals.push(hasBox ? 'postal_box' : 'premise');
    confidence += hasBox ? 0.25 : 0.3;
  }
  if (suburb && !/\d{3,}/.test(suburb)) {
    signals.push('suburb');
    confidence += 0.1;
  }
  if (country) {
    signals.push('country');
    confidence += 0.05;
  }
  if (beforeState.includes(',') || beforeState.includes('\n')) {
    signals.push('structured');
    confidence += 0.05;
  }

  return {
    text: text.slice(start, end),
    start,
    end,
    confidence: Math.min(1, Number(confidence.toFixed(2))),
    signals,
    components: {
      street,
      suburb: suburb || null,
      state,
      stateName: STATE_NAMES[state],
      postcode,
      country: country ? 'Australia' : null,
      hasNumberedStreet,
    },
  };
}

export function detectAustralianAddresses(text, { minConfidence = 0 } = {}) {
  if (typeof text !== 'string') throw new TypeError('text must be a string');
  if (!text) return [];
  const lines = splitLines(text);
  const matches = [];
  for (const anchor of text.matchAll(STATE_POSTCODE_PATTERN)) {
    const match = detectOnAnchor(text, lines, anchor);
    if (!match || match.confidence < minConfidence) continue;
    const previous = matches.at(-1);
    if (previous && match.start < previous.end) {
      if (match.confidence > previous.confidence) matches[matches.length - 1] = match;
      continue;
    }
    matches.push(match);
  }
  return matches;
}

export function containsAustralianAddress(text, { minConfidence = 0.6 } = {}) {
  return detectAustralianAddresses(text, { minConfidence }).length > 0;
}
