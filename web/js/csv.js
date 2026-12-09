/**
 * RFC-4180 compliant CSV parser (handles quoted fields, escaped quotes,
 * CRLF/LF line endings, and multiline cell values such as historical context).
 */
export function parseCSV(text) {
  const rows = [];
  let row = [];
  let field = "";
  let inQuotes = false;

  for (let i = 0; i < text.length; i++) {
    const ch = text[i];

    if (inQuotes) {
      if (ch === '"') {
        if (text[i + 1] === '"') {
          field += '"';
          i++;
        } else {
          inQuotes = false;
        }
      } else {
        field += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ",") {
      row.push(field);
      field = "";
    } else if (ch === "\r") {
      if (text[i + 1] === "\n") i++;
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
    } else if (ch === "\n") {
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
    } else {
      field += ch;
    }
  }

  if (field.length > 0 || row.length > 0) {
    row.push(field);
    rows.push(row);
  }

  if (rows.length === 0) return [];

  const headers = rows[0].map((h) => h.trim());
  const records = [];

  for (let r = 1; r < rows.length; r++) {
    const values = rows[r];
    if (values.length === 1 && values[0].trim() === "") continue;
    const obj = {};
    for (let c = 0; c < headers.length; c++) {
      obj[headers[c]] = (values[c] ?? "").trim();
    }
    records.push(obj);
  }

  return records;
}

let cachedPerformances = null;

/**
 * Loads and caches performance records from data/performances.csv.
 */
export async function loadPerformances() {
  if (cachedPerformances) return cachedPerformances;

  const response = await fetch("data/performances.csv");
  if (!response.ok) {
    throw new Error(`Impossibile caricare data/performances.csv (${response.status})`);
  }
  const text = await response.text();
  const records = parseCSV(text);

  // Sort chronologically by extracted start year (entries without year last)
  records.sort((a, b) => {
    const ya = a.year ? parseInt(a.year, 10) : Number.MAX_SAFE_INTEGER;
    const yb = b.year ? parseInt(b.year, 10) : Number.MAX_SAFE_INTEGER;
    if (ya !== yb) return ya - yb;
    return a.id.localeCompare(b.id);
  });

  cachedPerformances = records;
  return records;
}

/**
 * Extracts clickable URLs and plain-text references from source fields.
 */
export function parseReferenceEntries(rawText) {
  if (!rawText) return [];
  const urlRegex = /(https?:\/\/[^\s)>"']+)/g;
  const entries = [];
  const urlsFound = new Set();

  let match;
  while ((match = urlRegex.exec(rawText)) !== null) {
    const cleanUrl = match[1].replace(/[.,;]+$/, "");
    if (!urlsFound.has(cleanUrl)) {
      urlsFound.add(cleanUrl);
      entries.push({ type: "url", url: cleanUrl, label: formatUrlLabel(cleanUrl) });
    }
  }

  // Also preserve descriptive citation text if the field contains more than bare URLs
  const stripped = rawText
    .replace(urlRegex, "")
    .replace(/[()[\]]/g, " ")
    .replace(/\s+/g, " ")
    .trim();

  if (stripped.length > 3) {
    entries.unshift({ type: "text", text: stripped });
  }

  return entries;
}

function formatUrlLabel(url) {
  try {
    const parsed = new URL(url);
    const host = parsed.hostname.replace(/^www\./, "");
    const path = parsed.pathname.length > 42
      ? parsed.pathname.slice(0, 42) + "…"
      : parsed.pathname;
    return `${host}${path === "/" ? "" : path}`;
  } catch {
    return url;
  }
}
