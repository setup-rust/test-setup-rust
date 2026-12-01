const { execFileSync } = require('node:child_process');
const { mkdtempSync, rmSync, writeFileSync } = require('node:fs');
const { tmpdir } = require('node:os');
const { join } = require('node:path');

const [platformId, registeredId, timingId] = process.argv.slice(2);
if (![platformId, registeredId, timingId].every(id => /^\d+$/.test(id || ''))) {
  throw Error('Usage: node scripts/platform-report.cjs PLATFORM_RUN SELF_HOSTED_RUN TIMING_RUN');
}
const dir = mkdtempSync(join(tmpdir(), 'rust-platform-report-'));
const maxBuffer = 64 * 1024 ** 2;

function gh(path) {
  return execFileSync('gh', ['api', '--allow-escape-sequences', 'repos/setup-rust/test-setup-rust/actions/runs/' + path], { maxBuffer });
}

function samples(log, marker) {
  const records = [...log.matchAll(new RegExp('^\\S+ ' + marker + ' (\\{.+\\})$', 'gm'))];
  if (!records.length) return;
  const pairs = records.map(match => JSON.parse(match[1]));
  if (pairs.length !== 20 || pairs.some((pair, i) => pair.sample !== i + 1 ||
      ![pair.baseline_ms, pair.optimized_ms].every(ms => Number.isFinite(ms) && ms > 0))) {
    throw Error('Incomplete timing samples for ' + marker);
  }
  return pairs.map(pair => [pair.baseline_ms, pair.optimized_ms]);
}

function collect(id) {
  const { conclusion, head_sha, html_url, run_attempt } = JSON.parse(gh(id));
  if (conclusion !== 'success') throw Error('Incomplete or unsuccessful run ' + id);
  const attempt = id + '/attempts/' + run_attempt;
  const jobs = JSON.parse(gh(attempt + '/jobs?per_page=100')).jobs;
  const zip = join(dir, id + '.zip');
  writeFileSync(zip, gh(attempt + '/logs'));
  const files = execFileSync('unzip', ['-Z1', zip], { encoding: 'utf8' })
    .split('\n').filter(file => /^\d+_[^/]+\.txt$/.test(file));
  const results = [];
  const revisions = new Set();
  for (const file of files) {
    const log = execFileSync('unzip', ['-p', zip, file], { encoding: 'utf8', maxBuffer }).replace(/\r/g, '');
    const name = /Complete job name: (.+)/.exec(log)?.[1];
    const job = jobs.find(item => item.name === name);
    if (!job || job.conclusion !== 'success') throw Error('Missing successful job for ' + file);
    const result = { name, url: job.html_url };
    const line = /^\S+ RESULT\t(.+)$/m.exec(log);
    if (line) {
      const [host, preinstalled, stable, source, pinSource, repeat, image] = line[1].split('\t');
      if (!host || !stable || !pinSource || repeat !== 'preinstalled') throw Error('Invalid result from ' + name);
      Object.assign(result, { host, preinstalled, stable, source, pin: '1.85.1', pinSource, repeat, image });
    } else if (/^(Hosted|Self-hosted|Container) \//.test(name)) {
      throw Error('Missing compiler result from ' + name);
    }
    result.hostedSamples = samples(log, 'PAIR');
    result.selfHostedSamples = samples(log, 'SELFHOST');
    if (id === timingId || id === registeredId) {
      const refs = [...log.matchAll(/^\S+\s+ref: ([0-9a-f]{40})\s*$/gm)].map(match => match[1]);
      if (refs.length !== 2 || !result.selfHostedSamples || (id === timingId && !result.hostedSamples)) {
        throw Error('Missing checkout revisions or timings for ' + name);
      }
      revisions.add(refs.join(' '));
    } else {
      const ref = /Download action repository 'setup-rust\/setup-rust@([0-9a-f]{40})'/.exec(log)?.[1] ||
        /^\S+\s+ref: ([0-9a-f]{40})\s*$/m.exec(log)?.[1];
      if (!ref) throw Error('Missing action revision for ' + name);
      revisions.add(ref);
    }
    results.push(result);
  }
  if (jobs.length !== results.length || revisions.size !== 1) throw Error('Inconsistent logs for run ' + id);
  const refs = [...revisions][0].split(' ');
  return { url: html_url, testCommit: head_sha, attempt: run_attempt, candidate: refs.at(-1), baseline: refs.at(-2),
    jobs: results.sort((a, b) => a.name.localeCompare(b.name, 'en')) };
}

try {
  const platforms = collect(platformId);
  const registered = collect(registeredId);
  const timing = collect(timingId);
  if (platforms.candidate !== timing.candidate || registered.candidate !== timing.candidate || registered.baseline !== timing.baseline) {
    throw Error('Different revisions tested across runs');
  }
  process.stdout.write(JSON.stringify({ platforms, registered, timing }, null, 2) + '\n');
} finally {
  rmSync(dir, { recursive: true, force: true });
}
