// Claude Wrapped: helpers shared by the Claude Code scanner and the claude.ai chat export reader.

export const GAP_CAP_MS = 10 * 60 * 1000; // idle gaps longer than this do not count as active time

// Use-case "genres", scored from the first prompts of each session or chat.
export const CATEGORIES = [
  ['Building apps & sites', /\b(build|app|website|site|landing page|component|frontend|front-end|react|next\.?js|ui|page|feature|implement|dashboard|game|prototype|mvp|extension)\b/g],
  ['Fixing bugs', /\b(bug|bugs|error|errors|fix|fixing|broken|crash|crashing|failing|fails|doesn'?t work|not working|issue|traceback|exception|stack trace|debug)\b/g],
  ['Automation & agents', /\b(automate|automation|workflow|n8n|zapier|make\.com|agent|agents|cron|schedule|scheduled|webhook|integration|mcp|pipeline|bot|scrape|scraper)\b/g],
  ['Writing & content', /\b(write|writing|rewrite|script|post|linkedin|email|copy|blog|article|caption|newsletter|youtube|outline|tweet|thread|hook|title|description|proposal)\b/g],
  ['Data & analysis', /\b(data|analy[sz]e|analysis|csv|spreadsheet|sheet|excel|chart|report|metrics|sql|database|numbers|stats|dashboard|forecast)\b/g],
  ['Research & learning', /\b(research|explain|what is|how does|how do|learn|compare|summari[sz]e|understand|teach|why does|find out)\b/g],
  ['Design & media', /\b(design|logo|thumbnail|image|images|video|animation|animate|color|font|style|brand|branding|figma|render|edit|photo|music)\b/g],
  ['DevOps & setup', /\b(deploy|deployment|install|setup|set up|config|configure|server|docker|git|github|vercel|netlify|env|ssh|vps|aws|domain|dns|ci)\b/g],
  ['Refactoring & cleanup', /\b(refactor|clean ?up|organi[sz]e|rename|simplify|restructure|reorgani[sz]e|migrate|migration|tidy)\b/g],
  ['Testing & review', /\b(test|tests|testing|review|audit|verify|check|qa|lint|coverage)\b/g],
];

export function categorize(text) {
  if (!text) return 'Everything else';
  const t = text.toLowerCase();
  let cat = null, best = 0;
  for (const [name, re] of CATEGORIES) { const m = t.match(re); if (m && m.length > best) { best = m.length; cat = name; } }
  return cat || 'Everything else';
}

export const pad = n => (n < 10 ? '0' + n : '' + n);
export const dayKey = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
export const inc = (o, k, n = 1) => { o[k] = (o[k] || 0) + n; };

export function wordCount(s) {
  let n = 0, inWord = false;
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    const ws = c === 32 || c === 10 || c === 9 || c === 13;
    if (!ws && !inWord) { n++; inWord = true; } else if (ws) inWord = false;
  }
  return n;
}

export function newAgg() {
  return {
    files: 0, bytes: 0, subagentFiles: 0,
    models: {},               // model -> { msgs, input, output, cacheRead, cacheWrite }
    tools: {}, skills: {}, slash: {}, mcp: {}, agentTypes: {}, langs: {},
    hours: new Array(24).fill(0), weekdays: new Array(7).fill(0),
    days: {},                 // YYYY-MM-DD -> { prompts, msgs, minutes, tokens, sessions }
    sessions: [],
    prompts: 0, promptWords: 0, slashPrompts: 0,
    please: 0, thanks: 0, sorry: 0, swears: 0, pushback: 0, allCaps: 0, questions: 0, wow: 0,
    interrupts: 0, absolutelyRight: 0, greatQuestion: 0, claudeWords: 0, assistantTurns: 0,
    gitCommits: 0, gitPushes: 0, webSearches: 0, webFetches: 0, subagentsSpawned: 0, todoUpdates: 0,
    linesWritten: 0, filesTouched: 0,
    entrypoints: {}, versions: {},
    firstPrompt: null, lastPrompt: null, longestPrompt: null,
    vocab: {}, lines: {},     // word -> count, short whole prompt -> count
  };
}

// Function words in the languages people prompt in most, left out of "your word of the year".
const STOP = new Set(`the and for you that this with have are was but not can what all its it's i'm don't let's let
from they will just your has had been were would could should there their them then than when where which who how why
into out about also some more only very like make sure now get got use using want need one two its our does did doing
here other any each these those such may might must shall over still while into onto per via yes yeah okay
che non per una con del della delle dei degli nel nella nelle sul sulla sono come anche più piu questo questa questi
quello quella quelli tutto tutti tutte ma se mi ti ci vi lo la le gli il un uno di da in su tra fra al alla alle allo
ai agli è e' era sei sia ho hai ha abbiamo hanno fai fa poi però pero cosa dove quando perché perche quindi già gia
ora qui così cosi solo molto ancora sempre mai essere fare stato stata vuoi voglio puoi può puo devi deve io tu lui lei
noi voi loro mio mia tuo tua suo sua nostro questo cioè cioe dopo prima ecc etc
los las por una con del para que como pero más mas este esta esto son está esta les sus muy todo
les des une est pas pour que qui dans sur avec plus mais tout comme vous nous ont sont cette ces
der die das und nicht ist ein eine mit für auf den dem des sie ich wir ihr auch noch wie
uma com não para que por mais como mas são está isso este esta`.split(/\s+/));
const WORD_RE = /\p{L}[\p{L}'’]*/gu;

// Counts the words and short lines a person types, for "your word of the year". Long prompts are
// usually pasted logs or code, so only prompts of up to 80 words count toward the words.
function scoreVocab(A, prompt, words) {
  const low = prompt.toLowerCase();
  if (words <= 80) {
    for (const w of low.match(WORD_RE) || []) {
      const t = w.replace(/^(?:l|d|dell|dall|all|nell|sull|coll|un|quest|quell|c|s|m|t|v|n|j|qu)['’]/, '').replace(/['’]+$/, '');
      if (t.length < 3 || t.length > 24 || STOP.has(t)) continue;
      A.vocab[t] = (A.vocab[t] || 0) + 1;
    }
  }
  if (words >= 1 && words <= 6 && !low.startsWith('/') && !/https?:|[\\/{}<>=`]/.test(low)) {
    const line = low.replace(/\s+/g, ' ').replace(/^[\s"'“”‘’]+|[\s.!?,;:"'“”‘’…]+$/g, '');
    if (line.length >= 2 && line.length <= 48) A.lines[line] = (A.lines[line] || 0) + 1;
  }
}

// Drops one-off entries before a worker sends its maps back, to keep the messages small.
// the last prompt of the year worth showing: skip slash commands and the run that builds this page
export function noteLast(A, ts, text, project) {
  const t = String(text || '').replace(/\s+/g, ' ').trim();
  if (!t || t.startsWith('/') || /claude-wrapped/i.test(t)) return;
  if (!A.lastPrompt || ts > A.lastPrompt.ts) A.lastPrompt = { ts, text: t.slice(0, 160), project };
}
export function pruneVocab(A) {
  for (const k of ['vocab', 'lines']) for (const [w, n] of Object.entries(A[k] || {})) if (n < 2) delete A[k][w];
}

// Counts one human prompt into the aggregate: words, the receipts, questions, and ALL CAPS.
// Returns the prompt's word count.
export function scorePrompt(A, prompt) {
  const words = wordCount(prompt);
  A.promptWords += words;
  const low = prompt.toLowerCase();
  if (/\b(please|pls|plz|per ?favore|per piacere|ti prego|por favor|bitte|s'il (?:te|vous) pla[iî]t)\b/.test(low)) A.please++;
  if (/\b(thank you|thanks|thx|ty|appreciate it|grazie|gracias|merci|danke|obrigad[oa])\b/.test(low)) A.thanks++;
  if (/\b(sorry|my bad|apologies)\b/.test(low)) A.sorry++;
  if (/\b(wtf|wth|ffs|fuck\w*|shit\w*|damn\w*|goddamn|ugh+|bruh)\b/.test(low)) A.swears++;
  if (/\b(that'?s wrong|still (not|broken|doesn'?t|isn'?t)|not what i (asked|wanted)|doesn'?t work|try again|you broke|nope)\b/.test(low)) A.pushback++;
  if (/\b(wow|amazing|incredible|perfect|beautiful|love it|nailed it|awesome|insane)\b/.test(low)) A.wow++;
  if (prompt.includes('?')) A.questions++;
  const letters = prompt.replace(/[^A-Za-z]/g, '');
  if (letters.length >= 12 && letters.replace(/[^A-Z]/g, '').length / letters.length > 0.75) A.allCaps++;
  scoreVocab(A, prompt, words);
  return words;
}

// Counts one Claude reply's text: words and the catchphrases.
export function scoreReply(A, text) {
  A.claudeWords += wordCount(text);
  if (/absolutely right/i.test(text)) A.absolutelyRight++;
  if (/great question/i.test(text)) A.greatQuestion++;
}
