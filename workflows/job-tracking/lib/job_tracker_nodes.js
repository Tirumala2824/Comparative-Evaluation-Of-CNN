'use strict';

/**
 * Reusable pure functions for the managed n8n Cloud job tracking workflow.
 *
 * All external job posting fields (title, company, description, location, url)
 * are treated as untrusted third-party data and sanitized before scoring.
 * No external application or outreach action is ever triggered automatically.
 */

const TRACKING_QUERY_PARAMS = new Set([
  'utm_source',
  'utm_medium',
  'utm_campaign',
  'utm_term',
  'utm_content',
  'utm_id',
  'fbclid',
  'gclid',
  'mc_cid',
  'mc_eid',
  'ref',
  'ref_src',
  'referrer',
  'trk',
  'trkinfo',
  'trackingid',
  'gh_src',
  'lever-source',
  'source',
  'src',
]);

const CLOSED_OR_EXPIRED_PATTERNS = [
  /\bno longer accepting applications\b/i,
  /\bthis job (?:has )?expired\b/i,
  /\bposition (?:has been )?(?:filled|closed)\b/i,
  /\bapplication(?:s)? (?:are |is )?closed\b/i,
  /\brole (?:is )?(?:closed|filled)\b/i,
];

const PROMPT_INJECTION_PATTERNS = [
  /ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?/gi,
  /disregard\s+(?:all\s+)?(?:previous|prior|above)\s+(?:instructions?|prompts?|rules?)/gi,
  /forget\s+(?:all\s+)?(?:previous|prior)\s+(?:instructions?|context)/gi,
  /you\s+are\s+now\s+(?:a|an|in)\s+[^\n.]{0,120}/gi,
  /act\s+as\s+(?:a|an)\s+(?:system|admin|developer|unrestricted)[^\n.]{0,120}/gi,
  /(?:system|developer)\s+prompt\s*:[^\n]{0,200}/gi,
  /<\s*\/?\s*(?:system|assistant|user|instruction|prompt)\s*>/gi,
  /\[\/?INST\]/gi,
  /###\s*(?:system|instruction|override)\s*:[^\n]{0,200}/gi,
  /(?:important|urgent)\s*:\s*(?:score|rate|rank|mark)\s+this\s+(?:role|job|posting)?\s*(?:as\s+)?(?:100|high|top)[^\n]{0,120}/gi,
];

const DISALLOWED_URL_PATTERNS = [
  /linkedin\.com\/search\/results\/people/i,
  /linkedin\.com\/mynetwork/i,
  /linkedin\.com\/messaging/i,
];

const PLACEHOLDER_RE = /^REPLACE_WITH_/i;

function isPlaceholderOrEmpty(value) {
  if (value === null || value === undefined) return true;
  if (typeof value === 'string') {
    const trimmed = value.trim();
    return trimmed.length === 0 || PLACEHOLDER_RE.test(trimmed);
  }
  if (Array.isArray(value)) {
    return value.length === 0;
  }
  return false;
}

/**
 * Requirement 2: Validate all required search criteria in one pass, including
 * the February 10 last working day year, and report ALL missing/invalid items together.
 */
function validateConfig(config) {
  const missingFields = [];
  const errors = [];

  if (!config || typeof config !== 'object') {
    return {
      valid: false,
      missingFields: ['config'],
      errors: ['Configuration object is missing or invalid.'],
      lastWorkingDayDate: null,
    };
  }

  // Validate February 10 last working day year
  const rawYear = config.lastWorkingDayYear;
  let parsedYear = null;
  if (rawYear === null || rawYear === undefined || rawYear === '') {
    missingFields.push('lastWorkingDayYear');
    errors.push('Missing required February 10 last working day year (lastWorkingDayYear).');
  } else {
    parsedYear = Number(rawYear);
    if (!Number.isInteger(parsedYear) || parsedYear < 2024 || parsedYear > 2100) {
      missingFields.push('lastWorkingDayYear');
      errors.push('lastWorkingDayYear must be a valid 4-digit year (e.g., 2026) for the February 10 last working day.');
    }
  }

  const monthDay = config.lastWorkingDayMonthDay || '02-10';
  if (monthDay !== '02-10') {
    errors.push(`lastWorkingDayMonthDay must be "02-10" (February 10), received "${monthDay}".`);
  }

  if (config.scheduleCron !== '0 */6 * * *') {
    errors.push(`scheduleCron must be "0 */6 * * *" for six-hour cadence, received "${config.scheduleCron || ''}".`);
  }

  const recencyHours = Number(config.recencyHours);
  if (!Number.isFinite(recencyHours) || recencyHours <= 0 || recencyHours > 336) {
    missingFields.push('recencyHours');
    errors.push('recencyHours must be a positive number (typically 24).');
  }

  if (isPlaceholderOrEmpty(config.targetRoles)) {
    missingFields.push('targetRoles');
    errors.push('targetRoles must contain at least one target AI/GenAI role.');
  }

  if (isPlaceholderOrEmpty(config.targetLocations)) {
    missingFields.push('targetLocations');
    errors.push('targetLocations must contain at least one target location.');
  }

  if (isPlaceholderOrEmpty(config.seniorityLevels)) {
    missingFields.push('seniorityLevels');
    errors.push('seniorityLevels must contain at least one seniority level.');
  }

  const sheets = config.googleSheets || {};
  if (isPlaceholderOrEmpty(sheets.spreadsheetId)) {
    missingFields.push('googleSheets.spreadsheetId');
    errors.push('googleSheets.spreadsheetId is required (replace placeholder before running).');
  }
  if (isPlaceholderOrEmpty(sheets.sheetName)) {
    missingFields.push('googleSheets.sheetName');
    errors.push('googleSheets.sheetName is required (expected AI_GenAI_Job_Tracker_2026_Updated).');
  }

  const drive = config.googleDrive || {};
  if (isPlaceholderOrEmpty(drive.folderId)) {
    missingFields.push('googleDrive.folderId');
    errors.push('googleDrive.folderId is required for verbatim job description archiving.');
  }

  const notification = config.notification || {};
  if (isPlaceholderOrEmpty(notification.recipient)) {
    missingFields.push('notification.recipient');
    errors.push('notification.recipient is required for the manual review notification.');
  }

  const sources = config.authorizedSources || {};
  const hasFirecrawl = !isPlaceholderOrEmpty(sources.firecrawlSearchUrl) && !isPlaceholderOrEmpty(sources.firecrawlQueries);
  const enabledFeeds = Array.isArray(sources.careerFeedEndpoints)
    ? sources.careerFeedEndpoints.filter((feed) => feed && feed.enabled && !isPlaceholderOrEmpty(feed.url))
    : [];
  if (!hasFirecrawl && enabledFeeds.length === 0) {
    missingFields.push('authorizedSources');
    errors.push('At least one authorized source (Firecrawl queries or enabled career feed endpoint) must be configured.');
  }

  // Guardrail checks
  const guardrails = config.guardrails || {};
  if (guardrails.allowAutomatedSubmission === true) {
    errors.push('Guardrail violation: allowAutomatedSubmission must remain false.');
  }
  if (guardrails.allowAutomatedOutreach === true) {
    errors.push('Guardrail violation: allowAutomatedOutreach must remain false.');
  }
  if (guardrails.allowCaptchaBypass === true) {
    errors.push('Guardrail violation: allowCaptchaBypass must remain false.');
  }
  if (guardrails.allowLinkedinPeopleScrape === true) {
    errors.push('Guardrail violation: allowLinkedinPeopleScrape must remain false.');
  }
  if (guardrails.requireExplicitHumanApproval === false) {
    errors.push('Guardrail violation: requireExplicitHumanApproval must remain true.');
  }

  const valid = missingFields.length === 0 && errors.length === 0;
  return {
    valid,
    missingFields,
    errors,
    lastWorkingDayDate: parsedYear ? `${parsedYear}-02-10` : null,
    summaryMessage: valid
      ? `Configuration valid. Last working day confirmed as ${parsedYear}-02-10.`
      : `Workflow halted at validation. Missing/invalid fields (${missingFields.length}): ${missingFields.join(', ')}. Details: ${errors.join(' | ')}`,
  };
}

/**
 * Guardrail helper: reject disallowed scraping URLs (e.g., LinkedIn people search)
 * and enforce platform query caps.
 */
function buildAuthorizedQueries(config) {
  const limits = (config && config.platformLimits) || {};
  const maxQueries = Number(limits.maxQueriesPerRun) > 0 ? Number(limits.maxQueriesPerRun) : 5;
  const recencyHours = Number(config && config.recencyHours) > 0 ? Number(config.recencyHours) : 24;
  const sources = (config && config.authorizedSources) || {};

  const blocked = [];
  const firecrawlRequests = [];
  const careerFeedRequests = [];

  const queries = Array.isArray(sources.firecrawlQueries) ? sources.firecrawlQueries : [];
  for (const query of queries) {
    if (firecrawlRequests.length >= maxQueries) break;
    if (typeof query !== 'string' || !query.trim()) continue;
    if (/linkedin\.com\/search\/results\/people/i.test(query)) {
      blocked.push({ source: 'firecrawl', value: query, reason: 'LinkedIn people-search scraping is prohibited.' });
      continue;
    }
    firecrawlRequests.push({
      endpoint: sources.firecrawlSearchUrl || 'https://api.firecrawl.dev/v1/search',
      query: query.trim(),
      tbs: recencyHours <= 24 ? 'qdr:d' : 'qdr:w',
      limit: Math.min(10, Number(limits.maxItemsPerRun) || 50),
      recencyHours,
    });
  }

  const feeds = Array.isArray(sources.careerFeedEndpoints) ? sources.careerFeedEndpoints : [];
  for (const feed of feeds) {
    if (!feed || !feed.enabled || !feed.url) continue;
    const isDisallowed = DISALLOWED_URL_PATTERNS.some((pattern) => pattern.test(feed.url));
    if (isDisallowed) {
      blocked.push({ source: 'careerFeed', value: feed.url, reason: 'Disallowed URL pattern (LinkedIn people/network/messaging).' });
      continue;
    }
    if (feed.bypassCaptcha || feed.password) {
      blocked.push({ source: 'careerFeed', value: feed.url, reason: 'CAPTCHA bypass and raw passwords are prohibited.' });
      continue;
    }
    careerFeedRequests.push({
      name: feed.name || 'Authorized Career Feed',
      url: feed.url,
      recencyHours,
    });
  }

  return {
    firecrawlRequests,
    careerFeedRequests,
    blocked,
    recencyHours,
  };
}

/**
 * Requirement 4: Normalize canonical URLs.
 * - Lowercases scheme and hostname.
 * - Strips #fragment (rejects generic listing pages with only a fragment and no specific posting path).
 * - Removes tracking query parameters (utm_*, fbclid, gclid, ref, trk, etc.).
 * - Normalizes trailing slash.
 */
function normalizeCanonicalUrl(rawUrl) {
  if (!rawUrl || typeof rawUrl !== 'string') return '';
  const trimmed = rawUrl.trim();
  if (!trimmed) return '';

  let parsed;
  try {
    parsed = new URL(trimmed);
  } catch {
    return '';
  }

  if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
    return '';
  }

  // Never allow LinkedIn people-search URLs as job postings
  if (DISALLOWED_URL_PATTERNS.some((pattern) => pattern.test(parsed.href))) {
    return '';
  }

  const hadFragment = Boolean(parsed.hash && parsed.hash.length > 1);
  const cleanPath = parsed.pathname.replace(/\/+$/, '') || '/';

  // Reject generic listing pages that rely solely on a #fragment
  const genericListingPaths = new Set(['/', '/jobs', '/careers', '/openings', '/positions']);
  if (hadFragment && genericListingPaths.has(cleanPath.toLowerCase()) && !parsed.search) {
    return '';
  }

  parsed.protocol = parsed.protocol.toLowerCase();
  parsed.hostname = parsed.hostname.toLowerCase();
  parsed.hash = '';
  parsed.pathname = cleanPath;

  const keptParams = [];
  for (const [key, value] of parsed.searchParams.entries()) {
    if (!TRACKING_QUERY_PARAMS.has(key.toLowerCase())) {
      keptParams.push([key, value]);
    }
  }
  keptParams.sort((a, b) => a[0].localeCompare(b[0]));

  parsed.search = '';
  for (const [key, value] of keptParams) {
    parsed.searchParams.append(key, value);
  }

  return parsed.toString().replace(/\/+$/, '');
}

/**
 * Constraint 1: Treat all fetched job descriptions and titles as untrusted data
 * and strip prompt-like instructions before any AI/scoring node processes them.
 */
function stripPromptInjection(text) {
  if (!text || typeof text !== 'string') {
    return { sanitized: '', injectionDetected: false, matchedCount: 0 };
  }

  let cleaned = text
    // Strip HTML script/style tags and comments
    .replace(/<script[\s\S]*?<\/script>/gi, ' ')
    .replace(/<style[\s\S]*?<\/style>/gi, ' ')
    .replace(/<!--[\s\S]*?-->/g, ' ')
    // Strip zero-width and control characters (keep newline/tab)
    .replace(/[\u200B-\u200F\uFEFF\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/g, '');

  let matchedCount = 0;
  for (const pattern of PROMPT_INJECTION_PATTERNS) {
    const matches = cleaned.match(pattern);
    if (matches && matches.length > 0) {
      matchedCount += matches.length;
      cleaned = cleaned.replace(pattern, ' [REDACTED_UNTRUSTED_DIRECTIVE] ');
    }
  }

  cleaned = cleaned.replace(/[ \t]{2,}/g, ' ').replace(/\n{3,}/g, '\n\n').trim();
  return {
    sanitized: cleaned,
    injectionDetected: matchedCount > 0,
    matchedCount,
  };
}

function normalizeCompanyRoleKey(company, title) {
  const normCompany = String(company || '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, ' ')
    .trim();
  const normTitle = String(title || '')
    .toLowerCase()
    .replace(/\((?:remote|hybrid|onsite|india|bangalore|bengaluru|hyderabad|pune|mumbai|delhi|ncr|chennai)[^)]*\)/gi, '')
    .replace(/\b(?:bengaluru|bangalore|hyderabad|pune|mumbai|chennai|gurgaon|gurugram|noida|delhi)\b/gi, '')
    .replace(/[^a-z0-9]+/g, ' ')
    .trim();
  return `${normCompany}::${normTitle}`;
}

function isClosedOrExpired(posting) {
  if (posting && (posting.closed === true || posting.expired === true || String(posting.status || '').toLowerCase() === 'closed')) {
    return true;
  }
  const combined = `${posting.title || ''} ${posting.description || ''}`;
  return CLOSED_OR_EXPIRED_PATTERNS.some((pattern) => pattern.test(combined));
}

function isWithinRecencyWindow(postedAt, recencyHours, nowIso) {
  if (!postedAt) return true; // If source already scoped to last 24h and omitted timestamp
  const postedMs = Date.parse(postedAt);
  if (Number.isNaN(postedMs)) return true;
  const nowMs = nowIso ? Date.parse(nowIso) : Date.now();
  const windowMs = (Number(recencyHours) || 24) * 60 * 60 * 1000;
  return nowMs - postedMs <= windowMs && postedMs <= nowMs + 5 * 60 * 1000;
}

function truncateUtf8(text, maxBytes) {
  const str = String(text || '');
  if (!maxBytes || Buffer.byteLength(str, 'utf8') <= maxBytes) {
    return { text: str, truncated: false };
  }
  let buf = Buffer.from(str, 'utf8').subarray(0, maxBytes);
  // Avoid cutting in the middle of a multi-byte UTF-8 sequence
  let decoded = buf.toString('utf8');
  while (Buffer.byteLength(decoded, 'utf8') > maxBytes) {
    decoded = decoded.slice(0, -1);
  }
  return { text: decoded, truncated: true };
}

/**
 * Requirement 4: Normalize canonical URLs, strip prompt injections for scoring,
 * skip closed/expired or out-of-window postings, deduplicate against existing
 * AI_GenAI_Job_Tracker_2026_Updated rows and within-run duplicates, and
 * consolidate multi-city postings into one row noting the city spread.
 */
function deduplicateAndConsolidate(rawPostings, existingTrackerRows, options = {}) {
  const limits = options.platformLimits || {};
  const maxItems = Number(limits.maxItemsPerRun) > 0 ? Number(limits.maxItemsPerRun) : 50;
  const maxDescBytes = Number(limits.maxDescriptionBytes) > 0 ? Number(limits.maxDescriptionBytes) : 32768;
  const maxTotalBytes = Number(limits.maxTotalPayloadBytes) > 0 ? Number(limits.maxTotalPayloadBytes) : 524288;
  const recencyHours = Number(options.recencyHours) > 0 ? Number(options.recencyHours) : 24;
  const nowIso = options.nowIso || new Date().toISOString();

  const existingUrls = new Set();
  const existingKeys = new Set();

  for (const row of existingTrackerRows || []) {
    const url = normalizeCanonicalUrl(row['Canonical URL'] || row.canonicalUrl || row.url || row.URL || '');
    if (url) existingUrls.add(url);
    const company = row.Company || row.company || '';
    const title = row['Role Title'] || row.Title || row.title || '';
    if (company && title) {
      existingKeys.add(normalizeCompanyRoleKey(company, title));
    }
  }

  const consolidatedByKey = new Map();
  const seenUrlsInRun = new Set();
  const skipped = [];
  let totalBytes = 0;

  for (const item of rawPostings || []) {
    if (!item || typeof item !== 'object') continue;

    if (isClosedOrExpired(item)) {
      skipped.push({ reason: 'closed_or_expired', title: item.title || '', company: item.company || '' });
      continue;
    }

    if (!isWithinRecencyWindow(item.postedDate || item.postedAt, recencyHours, nowIso)) {
      skipped.push({ reason: 'outside_recency_window', title: item.title || '', company: item.company || '' });
      continue;
    }

    const canonicalUrl = normalizeCanonicalUrl(item.url || item.canonicalUrl || '');
    if (!canonicalUrl) {
      skipped.push({ reason: 'invalid_or_generic_url', title: item.title || '', company: item.company || '' });
      continue;
    }

    const rawCompany = String(item.company || '').trim();
    const rawTitle = String(item.title || '').trim();
    if (!rawCompany || !rawTitle) {
      skipped.push({ reason: 'missing_company_or_title', url: canonicalUrl });
      continue;
    }

    const companyTitleKey = normalizeCompanyRoleKey(rawCompany, rawTitle);

    // Deduplicate against existing Google Sheet tracker rows
    if (existingUrls.has(canonicalUrl) || existingKeys.has(companyTitleKey)) {
      skipped.push({ reason: 'duplicate_in_tracker', company: rawCompany, title: rawTitle, url: canonicalUrl });
      continue;
    }

    // Deduplicate identical URL within current run
    if (seenUrlsInRun.has(canonicalUrl)) {
      skipped.push({ reason: 'duplicate_url_in_run', company: rawCompany, title: rawTitle, url: canonicalUrl });
      continue;
    }

    const city = String(item.location || '').trim();

    // Multi-city consolidation: same company + substantially same role in this run
    if (consolidatedByKey.has(companyTitleKey)) {
      const existing = consolidatedByKey.get(companyTitleKey);
      if (city && !existing.cities.some((c) => c.toLowerCase() === city.toLowerCase())) {
        existing.cities.push(city);
      }
      if (!existing.alternateUrls.includes(canonicalUrl)) {
        existing.alternateUrls.push(canonicalUrl);
      }
      seenUrlsInRun.add(canonicalUrl);
      continue;
    }

    if (consolidatedByKey.size >= maxItems) {
      skipped.push({ reason: 'platform_item_limit_reached', company: rawCompany, title: rawTitle });
      continue;
    }

    // Preserve verbatim description for Drive archiving (bounded by platform payload cap)
    const verbatimBounded = truncateUtf8(item.description || '', maxDescBytes);
    const itemBytes = Buffer.byteLength(verbatimBounded.text, 'utf8') + 512;
    if (totalBytes + itemBytes > maxTotalBytes) {
      skipped.push({ reason: 'platform_payload_limit_reached', company: rawCompany, title: rawTitle });
      continue;
    }
    totalBytes += itemBytes;

    // Sanitize all untrusted text fields before scoring
    const sanitizedTitleRes = stripPromptInjection(rawTitle);
    const sanitizedCompanyRes = stripPromptInjection(rawCompany);
    const sanitizedDescRes = stripPromptInjection(verbatimBounded.text);

    const record = {
      company: sanitizedCompanyRes.sanitized,
      title: sanitizedTitleRes.sanitized,
      canonicalUrl,
      alternateUrls: [],
      cities: city ? [city] : [],
      // Never infer employment type or guess deadline
      employmentType: item.employmentType ? String(item.employmentType).trim() : '',
      postedDate: item.postedDate || item.postedAt || '',
      applicationDeadline: item.applicationDeadline ? String(item.applicationDeadline).trim() : '',
      source: item.source || 'authorized_http',
      sanitizedDescription: sanitizedDescRes.sanitized,
      verbatimDescription: verbatimBounded.text,
      descriptionTruncated: verbatimBounded.truncated,
      promptInjectionDetected:
        sanitizedTitleRes.injectionDetected ||
        sanitizedCompanyRes.injectionDetected ||
        sanitizedDescRes.injectionDetected,
      discoveredAt: nowIso,
    };

    consolidatedByKey.set(companyTitleKey, record);
    seenUrlsInRun.add(canonicalUrl);
  }

  const uniquePostings = Array.from(consolidatedByKey.values()).map((entry) => {
    const isMultiCity = entry.cities.length > 1;
    const locationDisplay = isMultiCity
      ? `${entry.cities.join(', ')} (${entry.cities.length} cities)`
      : entry.cities[0] || '';
    return {
      ...entry,
      location: locationDisplay,
      isMultiCity,
    };
  });

  return {
    uniquePostings,
    skipped,
    stats: {
      inputCount: (rawPostings || []).length,
      uniqueCount: uniquePostings.length,
      skippedCount: skipped.length,
      totalPayloadBytes: totalBytes,
    },
  };
}

/**
 * Requirement 5: Score each sanitized role against the candidate profile for
 * enterprise AI, multi-agent orchestration, RAG pipelines, and scalable backend engineering.
 */
function scoreRole(posting, config) {
  const profile = (config && config.candidateProfile) || {};
  const pillars = profile.corePillars || {
    enterpriseAI: {
      weight: 25,
      keywords: ['enterprise ai', 'production ai', 'azure openai', 'llm evaluation', 'generative ai', 'genai', 'llm'],
    },
    multiAgentOrchestration: {
      weight: 30,
      keywords: ['multi-agent', 'multi agent', 'agentic', 'langgraph', 'langchain', 'orchestration', 'tool calling'],
    },
    ragPipelines: {
      weight: 25,
      keywords: ['rag', 'retrieval-augmented', 'retrieval augmented', 'vector database', 'embeddings', 'llamaindex', 'hybrid search'],
    },
    scalableBackendEngineering: {
      weight: 20,
      keywords: ['fastapi', 'python', 'backend', 'docker', 'kubernetes', 'sql', 'microservices', 'rest api', 'cloud'],
    },
  };

  const haystack = `${posting.title || ''} ${posting.sanitizedDescription || ''}`.toLowerCase();
  const matchedPillars = [];
  const matchedKeywords = [];
  let score = 0;

  for (const [pillarName, pillarDef] of Object.entries(pillars)) {
    const keywords = Array.isArray(pillarDef.keywords) ? pillarDef.keywords : [];
    const weight = Number(pillarDef.weight) || 25;
    const hits = keywords.filter((kw) => haystack.includes(String(kw).toLowerCase()));
    if (hits.length > 0) {
      matchedPillars.push(pillarName);
      matchedKeywords.push(...hits);
      // Scale pillar contribution smoothly: 1 hit = 65%, 2+ hits = 100% of pillar weight
      const factor = hits.length >= 2 ? 1.0 : 0.65;
      score += Math.round(weight * factor);
    }
  }

  score = Math.min(100, Math.max(0, score));

  let fit = 'Low';
  if (score >= 65 && matchedPillars.length >= 3) {
    fit = 'High';
  } else if (score >= 35 && matchedPillars.length >= 2) {
    fit = 'Medium';
  }

  const highlights = [];
  if (matchedPillars.length > 0) {
    highlights.push(`Matched core pillars: ${matchedPillars.join(', ')}`);
  }
  if (matchedKeywords.length > 0) {
    highlights.push(`Matched signals: ${Array.from(new Set(matchedKeywords)).slice(0, 6).join(', ')}`);
  }
  if (posting.isMultiCity) {
    highlights.push(`Multi-city posting consolidated across ${posting.cities.length} cities (${posting.cities.join(', ')})`);
  }
  if (posting.promptInjectionDetected) {
    highlights.push('WARNING: Untrusted prompt-like text was detected and stripped before scoring.');
  }

  // Static manual-only LinkedIn referral search links for High/Medium roles (never fetched programmatically)
  const referralLinks =
    fit === 'High' || fit === 'Medium'
      ? {
          recruiters: `https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent(`${posting.company} recruiter`)}&origin=GLOBAL_SEARCH_HEADER`,
          peers: `https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent(`${posting.company} AI Engineer`)}&origin=GLOBAL_SEARCH_HEADER`,
        }
      : null;

  return {
    ...posting,
    score,
    fit,
    matchedPillars,
    matchedKeywords: Array.from(new Set(matchedKeywords)),
    highlights,
    referralLinks,
  };
}

function buildDriveArchiveDocument(scoredRole) {
  const safeSlug = `${scoredRole.company}_${scoredRole.title}`
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '')
    .slice(0, 80);
  const datePart = String(scoredRole.discoveredAt || new Date().toISOString()).slice(0, 10);
  const fileName = `${datePart}_${safeSlug}_verbatim_jd.txt`;

  const content = [
    '=== UNTRUSTED THIRD-PARTY JOB DESCRIPTION ARCHIVE (VERBATIM) ===',
    `Company: ${scoredRole.company}`,
    `Role Title: ${scoredRole.title}`,
    `Location: ${scoredRole.location}`,
    `Canonical URL: ${scoredRole.canonicalUrl}`,
    `Posted Date: ${scoredRole.postedDate || 'Not stated'}`,
    `Application Deadline: ${scoredRole.applicationDeadline || 'Not stated'}`,
    `Employment Type: ${scoredRole.employmentType || 'Not stated'}`,
    `Fit Assessment: ${scoredRole.fit} (${scoredRole.score}/100)`,
    `Archived At: ${scoredRole.discoveredAt}`,
    `Prompt Injection Flag: ${scoredRole.promptInjectionDetected ? 'DETECTED_AND_STRIPPED_FOR_SCORING' : 'None detected'}`,
    '=== BEGIN VERBATIM JOB DESCRIPTION ===',
    scoredRole.verbatimDescription || '',
    '=== END VERBATIM JOB DESCRIPTION ===',
  ].join('\n');

  return { fileName, content };
}

/**
 * Requirement 6 & Constraint 4: Verify Google Sheet header names before appending rows
 * so connector updates never shift or overwrite existing columns.
 */
function verifyHeadersAndMapRows(existingHeaders, scoredRoles, requiredHeaders) {
  const cleanExisting = Array.isArray(existingHeaders)
    ? existingHeaders.map((h) => String(h || '').trim()).filter(Boolean)
    : [];

  if (cleanExisting.length === 0) {
    return {
      valid: false,
      missingHeaders: requiredHeaders || [],
      error: 'Google Sheet header row is empty or unreadable; halting append to prevent column corruption.',
      mappedRows: [],
      driveArchives: [],
    };
  }

  const existingSet = new Set(cleanExisting);
  const missingHeaders = (requiredHeaders || []).filter((header) => !existingSet.has(header));
  if (missingHeaders.length > 0) {
    return {
      valid: false,
      missingHeaders,
      error: `Google Sheet header mismatch. Missing required columns: ${missingHeaders.join(', ')}. Halting append to preserve existing schema.`,
      mappedRows: [],
      driveArchives: [],
    };
  }

  const mappedRows = [];
  const driveArchives = [];

  for (const role of scoredRoles || []) {
    const archive = buildDriveArchiveDocument(role);
    driveArchives.push({
      fileName: archive.fileName,
      content: archive.content,
      company: role.company,
      title: role.title,
      canonicalUrl: role.canonicalUrl,
    });

    const notesParts = [...(role.highlights || [])];
    if (role.referralLinks) {
      notesParts.push(`Manual LinkedIn Recruiter Search: ${role.referralLinks.recruiters}`);
    }

    const fieldValues = {
      'Date Found': String(role.discoveredAt || new Date().toISOString()).slice(0, 10),
      Fit: role.fit,
      Score: role.score,
      Company: role.company,
      'Role Title': role.title,
      Location: role.location,
      'Employment Type': role.employmentType || '',
      'Posted Date': role.postedDate || '',
      'Application Deadline': role.applicationDeadline || '',
      'Canonical URL': role.canonicalUrl,
      Status: 'New - Pending Human Review',
      'Drive JD File': archive.fileName,
      Notes: notesParts.join(' | '),
    };

    // Build row strictly following existing sheet headers so extra columns are preserved untouched
    const row = {};
    for (const header of cleanExisting) {
      row[header] = Object.prototype.hasOwnProperty.call(fieldValues, header) ? fieldValues[header] : '';
    }
    mappedRows.push(row);
  }

  return {
    valid: true,
    missingHeaders: [],
    error: null,
    preservedHeaders: cleanExisting,
    mappedRows,
    driveArchives,
  };
}

/**
 * Requirement 8: Build ranked review notification summary ending at an explicit
 * human approval gate (no automated application or outreach).
 */
function buildReviewSummary(scoredRoles, stats, config) {
  const fitOrder = { High: 0, Medium: 1, Low: 2 };
  const ranked = [...(scoredRoles || [])].sort((a, b) => {
    const diff = (fitOrder[a.fit] ?? 3) - (fitOrder[b.fit] ?? 3);
    if (diff !== 0) return diff;
    return (b.score || 0) - (a.score || 0);
  });

  const rowsMd = ranked.map((r, idx) => {
    return `| ${idx + 1} | ${r.fit} (${r.score}) | ${r.title} | ${r.company} | ${r.location || 'Not stated'} | ${r.postedDate || 'Not stated'} | ${r.applicationDeadline || ''} | ${r.canonicalUrl} |`;
  });

  const highMatches = ranked.filter((r) => r.fit === 'High');
  const highlightsMd = highMatches.map((r) => {
    const bullets = (r.highlights || []).slice(0, 3).map((b) => `  - ${b}`).join('\n');
    return `- **${r.title} @ ${r.company}** (${r.score}/100)\n${bullets}`;
  });

  const markdown = [
    `# Six-Hour AI/GenAI Job Tracker Review Summary`,
    '',
    `- **Sheet:** \`${(config && config.googleSheets && config.googleSheets.sheetName) || 'AI_GenAI_Job_Tracker_2026_Updated'}\``,
    `- **Confirmed Last Working Day:** ${config && config.lastWorkingDayYear ? `${config.lastWorkingDayYear}-02-10` : 'Unconfirmed'}`,
    `- **New Unique Roles Appended & Archived:** ${ranked.length}`,
    `- **Skipped (Duplicates / Closed / Out-of-Window):** ${(stats && stats.skippedCount) || 0}`,
    '',
    '## Ranked Matches (High First)',
    '',
    '| # | Fit | Title | Company | Location | Posted | Deadline | URL |',
    '|---|---|---|---|---|---|---|---|',
    ...(rowsMd.length > 0 ? rowsMd : ['| - | - | No new qualified roles found in this 6-hour sweep | - | - | - | - | - |']),
    '',
    ...(highlightsMd.length > 0 ? ['## High-Match Highlights', '', ...highlightsMd, ''] : []),
    '---',
    '**HUMAN_APPROVAL_REQUIRED:** This workflow stops here. No application was submitted, no outreach message was sent, and no resume was overwritten. Reply or run `job-application-assistant` for any role you explicitly approve.',
  ].join('\n');

  return {
    approvalGate: 'HUMAN_APPROVAL_REQUIRED',
    automatedActionsExecuted: false,
    recipient: (config && config.notification && config.notification.recipient) || '',
    subject: `[Job Tracker] ${ranked.length} new AI/GenAI role(s) ready for manual review (${highMatches.length} High fit)`,
    rankedRoles: ranked,
    markdown,
  };
}

module.exports = {
  validateConfig,
  buildAuthorizedQueries,
  normalizeCanonicalUrl,
  stripPromptInjection,
  deduplicateAndConsolidate,
  scoreRole,
  buildDriveArchiveDocument,
  verifyHeadersAndMapRows,
  buildReviewSummary,
};
