// Read a public post through X's embed endpoint (no login): node tw.mjs ID...
const tok = id => ((Number(id) / 1e15) * Math.PI).toString(36).replace(/(0+|\.)/g, '');
for (const id of process.argv.slice(2)) {
  try {
    const r = await fetch(`https://cdn.syndication.twimg.com/tweet-result?id=${id}&token=${tok(id)}&lang=en`, { headers: { 'User-Agent': 'Mozilla/5.0' } });
    const t = await r.text();
    let j; try { j = JSON.parse(t); } catch { console.log(id, 'HTTP', r.status, 'unreadable', t.slice(0, 80)); continue; }
    console.log(id, '| @' + (j.user?.screen_name ?? '?'), '|', (j.created_at ?? '').slice(0, 10), '|', (j.text ?? j.__typename ?? '').replace(/\s+/g, ' ').slice(0, 230));
  } catch (e) { console.log(id, 'error', String(e).slice(0, 100)); }
}
