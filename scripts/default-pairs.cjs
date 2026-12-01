const { spawnSync } = require('node:child_process');
const { mkdtempSync, readFileSync, writeFileSync } = require('node:fs');
const { tmpdir } = require('node:os');
const { join, resolve } = require('node:path');
const { performance } = require('node:perf_hooks');

const [baseline, optimized] = process.argv.slice(2,4).map((path) => resolve(path, 'dist/index.cjs'));
const directory = mkdtempSync(join(tmpdir(), 'rust-default-'));
const output = join(directory, 'outputs');
const env = { ...process.env, GITHUB_ENV: join(directory, 'env'), GITHUB_PATH: join(directory, 'path'), GITHUB_OUTPUT: output };
const selfHosted = process.argv.includes('--self-hosted');
if (selfHosted) env.RUNNER_ENVIRONMENT = 'self-hosted';
const guard = join(directory, 'offline.cjs');
writeFileSync(guard, `globalThis.fetch = () => { throw Error("Unexpected fetch during preinstalled setup"); };
const cp = require("node:child_process");
const spawn = cp.spawn;
cp.spawn = function(program, args, options) {
  if (!/rustc(?:\\.exe)?$/i.test(program) || args.join(" ") !== "-vV") throw Error("Unexpected warm setup process: " + program + " " + args.join(" "));
  return spawn.call(this, program, args, options);
};`);

function measure(action, offline = false) {
  writeFileSync(output, '');
  const args = offline ? ['--require', guard, action] : [action];
  const start = performance.now();
  const result = spawnSync(process.execPath, args, { cwd: directory, env, encoding: 'utf8' });
  const elapsed = performance.now() - start;
  if (result.status !== 0 || !/^source=preinstalled$/m.test(readFileSync(output, 'utf8'))) {
    throw Error(result.stderr || result.stdout || 'Default setup failed');
  }
  return Number(elapsed.toFixed(3));
}

measure(baseline, true);
measure(optimized, true);
for (let i = 0; i < 20; i++) {
  const first = i % 2 === 0;
  const a = measure(first ? baseline : optimized);
  const b = measure(first ? optimized : baseline);
  console.log((selfHosted ? 'SELFHOST ' : 'PAIR ') + JSON.stringify({ sample: i + 1, baseline_first: first,
    baseline_ms: first ? a : b, optimized_ms: first ? b : a }));
}
