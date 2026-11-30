#!/usr/bin/env node
'use strict';
/**
 * Shazam — the public CSV behind the "Download CSV" button on shazam.com/charts
 * (no key). The list of countries comes from Shazam's own locations file, so
 * markets Shazam adds or drops are picked up automatically.
 *
 *   https://www.shazam.com/services/charts/locations
 *   https://www.shazam.com/services/charts/csv/top-200/<urlName>   (world + 70 countries)
 *
 * Each chart ranks the most-Shazamed songs over the past 7 days and is refreshed
 * daily. It has rank, artist and title only: no counts, ids or artwork (artwork
 * is filled in from the other platforms by build-data.js).
 *
 * Output: store/raw/shazam_<cc>.json (cc = "global" for the world chart)
 */
const path = require('path');
const { RAW_DIR, CACHE_DIR, httpGet, mapLimit, splitArtists, readJSON, writeJSON, sleep } = require('./lib/common');

const BASE = 'https://www.shazam.com/services/charts';
const LOCATIONS_CACHE = path.join(CACHE_DIR, 'shazam_locations.json');

async function get(url, label) {
  let last;
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      const { status, body } = await httpGet(url, { headers: { Accept: 'text/csv, application/json' } });
      if (status === 200) return body;
      if (status === 404) return null;
      last = new Error(`HTTP ${status}`);
      if (status < 500 && status !== 429) break;
    } catch (e) { last = e; }
    await sleep(1500 * 2 ** attempt);
  }
  throw new Error(`${label}: ${last.message}`);
}

/** Minimal RFC 4180 parser (quoted fields, "" escapes). */
function parseCSV(text) {
  const rows = [];
  let row = [];
  let field = '';
  let q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) {
      if (ch === '"') {
        if (text[i + 1] === '"') { field += '"'; i++; } else q = false;
      } else field += ch;
    } else if (ch === '"') q = true;
    else if (ch === ',') { row.push(field); field = ''; }
    else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && text[i + 1] === '\n') i++;
      row.push(field); rows.push(row); row = []; field = '';
    } else field += ch;
  }
  if (field || row.length) { row.push(field); rows.push(row); }
  return rows;
}

/** -> { period, items } or null */
function parseChart(text) {
  const rows = parseCSV(String(text || '').replace(/^﻿/, ''));
  const head = rows.findIndex((r) => r[0] === 'Rank' && r[1] === 'Artist' && r[2] === 'Title');
  if (head < 0) return null;
  // e.g. "Monday, 30 November 2026 [performance over the past 7 days]"
  const period = rows.slice(0, head).map((r) => r.join(',').trim()).find(Boolean) || '';
  const items = [];
  for (const r of rows.slice(head + 1)) {
    const rank = parseInt(r[0], 10);
    const artist = (r[1] || '').trim();
    const title = (r[2] || '').trim();
    if (!rank || !artist || !title) continue;
    items.push({ rank, title, artist, artists: splitArtists(artist) });
  }
  return items.length ? { period, items } : null;
}

async function locations() {
  try {
    const body = await get(`${BASE}/locations`, 'shazam locations');
    const d = body && JSON.parse(body);
    if (d && Array.isArray(d.countries) && d.countries.length) {
      writeJSON(LOCATIONS_CACHE, { fetched: new Date().toISOString(), countries: d.countries.map((c) => ({ id: c.id, name: c.name, urlName: c.urlName, listid: c.listid })), global: { listid: ((d.global || {}).top || {}).listid || '' } });
      return readJSON(LOCATIONS_CACHE);
    }
  } catch (e) { console.warn('  ', e.message); }
  const cached = readJSON(LOCATIONS_CACHE);
  if (cached) console.warn('   using cached Shazam locations');
  return cached;
}

async function fetchChart(cc, urlName, listid) {
  let body;
  try { body = await get(`${BASE}/csv/top-200/${urlName}`, `shazam ${cc}`); } catch (e) { console.warn('  ', e.message); return null; }
  await sleep(250);
  const parsed = body && parseChart(body);
  if (!parsed) return null;
  return {
    id: `shazam_${cc}`, platform: 'shazam', type: 'songs', country: cc,
    period: parsed.period,
    source_url: `https://www.shazam.com/charts/top-200/${urlName}`,
    playlist: listid ? `https://music.apple.com/playlist/${listid}` : '',
    fetched: new Date().toISOString(), items: parsed.items,
  };
}

async function main() {
  console.log('=== Shazam ===');
  const loc = await locations();
  const jobs = [['global', 'world', loc && loc.global && loc.global.listid]];
  for (const c of (loc && loc.countries) || []) {
    const cc = String(c.id || '').toLowerCase();
    if (/^[a-z]{2}$/.test(cc) && c.urlName) jobs.push([cc, c.urlName, c.listid]);
  }
  const charts = (await mapLimit(jobs, 3, ([cc, urlName, listid]) => fetchChart(cc, urlName, listid))).filter(Boolean);
  for (const c of charts) writeJSON(path.join(RAW_DIR, `${c.id}.json`), c);
  console.log(`  charts: ${charts.length} of ${jobs.length}`);
  if (!charts.length) process.exitCode = 1;
}

if (require.main === module) main().catch((e) => { console.error('FATAL', e); process.exitCode = 1; });

module.exports = { parseCSV, parseChart };
