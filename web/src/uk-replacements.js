const EXAMPLES = Object.freeze([
  { lines: ['18 Rosewood Avenue', 'Camden, London', 'NW1 7QA', 'United Kingdom'] },
  { lines: ['Flat 2, 42 Willow Court', 'Manchester', 'M14 6TB', 'United Kingdom'] },
  { lines: ['7 Cedar Grove', 'Headingley, Leeds', 'LS6 4EB', 'United Kingdom'] },
  { lines: ['23 Orchard Lane', 'Clifton, Bristol', 'BS8 2TR', 'United Kingdom'] },
  { lines: ['Unit 4, 16 Kingston Street', 'Cambridge', 'CB1 2NU', 'United Kingdom'] },
  { lines: ['9 Meadowbank Road', 'Edinburgh', 'EH8 7HL', 'United Kingdom'] },
  { lines: ['31 Birchfield Close', 'Selly Oak, Birmingham', 'B29 6LP', 'United Kingdom'] },
  { lines: ['5 Aspen Terrace', 'York', 'YO10 4DX', 'United Kingdom'] },
  { lines: ['12 Maple Walk', 'Riverside, Cardiff', 'CF11 6BW', 'United Kingdom'] },
  { lines: ['Apartment 8, 27 Harbour View', 'Belfast', 'BT7 1AQ', 'United Kingdom'] },
]);

function hashText(value) {
  let hash = 2166136261;
  for (let index = 0; index < value.length; index += 1) {
    hash ^= value.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

export function createUkReplacement(match, index = 0, customAddress = '') {
  const custom = customAddress.trim();
  if (custom) return custom;
  const selected = EXAMPLES[(hashText(match.text) + index) % EXAMPLES.length];
  return selected.lines.join(', ');
}

export function getUkReplacementExamples() {
  return EXAMPLES.map((example) => example.lines.join(', '));
}
