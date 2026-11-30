const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const { homedir, tmpdir } = require('node:os');
const { join, resolve } = require('node:path');
const { performance } = require('node:perf_hooks');

const [baseline, optimized] = process.argv.slice(2).map((dir) => resolve(dir, 'dist/index.cjs'));
const version = '1.85.1';
const systemHome = process.env.RUSTUP_HOME || join(homedir(), '.rustup');
const stable = fs.readdirSync(join(systemHome, 'toolchains')).find((name) => name.startsWith('stable-'));
const host = stable.slice('stable-'.length);
const win = process.platform === 'win32';

function run(cmd, args, cwd, env) {
  const result = spawnSync(cmd, args, { cwd, env, encoding: 'utf8' });
  if (result.status !== 0 || result.stderr?.includes('Using rustup to finish')) throw Error(result.stderr || result.stdout || String(result.error));
  return result.stdout;
}

function measure(action) {
  const dir = fs.mkdtempSync(join(process.env.RUNNER_TEMP || tmpdir(), 'cold-pair-'));
  const home = join(dir, 'rustup'), store = join(dir, 'cache'), output = join(dir, 'outputs');
  const link = join(home, 'toolchains', stable);
  fs.mkdirSync(join(home, 'toolchains'), { recursive: true });
  fs.copyFileSync(join(systemHome, 'settings.toml'), join(home, 'settings.toml'));
  fs.symlinkSync(join(systemHome, 'toolchains', stable), link, win ? 'junction' : 'dir');
  const env = { ...process.env, RUNNER_ENVIRONMENT: 'github-hosted', RUSTUP_HOME: home, RUNNER_TOOL_CACHE: store,
    'INPUT_RUST-VERSION': version, INPUT_CACHE: 'false', GITHUB_OUTPUT: output,
    GITHUB_ENV: join(dir, 'env'), GITHUB_PATH: join(dir, 'path') };
  try {
    const started = performance.now();
    run(process.execPath, [action], dir, env);
    const elapsed = Number(((performance.now() - started) / 1000).toFixed(4));
    const values = Object.fromEntries(fs.readFileSync(output, 'utf8').trim().split(/\r?\n/).map(line => line.split('=')));
    if (values['rust-version'] !== version || values.host !== host || values.source !== 'upstream') throw Error('Unexpected toolchain or download source: ' + JSON.stringify(values));
    run('cargo', ['+' + version, '-V'], dir, env);
    fs.writeFileSync(join(dir, 'main.rs'), 'fn main() { println!("ready"); }');
    const exe = join(dir, win ? 'check.exe' : 'check');
    run('rustc', ['+' + version, 'main.rs', '-o', exe], dir, env);
    if (run(exe, [], dir, env).trim() !== 'ready') throw Error('Compiler verification failed');
    return elapsed;
  } finally {
    fs.unlinkSync(link);
    fs.rmSync(dir, { recursive: true, force: true, maxRetries: 3 });
  }
}

run('rustc', ['+stable','-vV'], process.cwd(), process.env);
for (let i = 0; i < 4; i++) {
  const baselineFirst = (i + Number(process.env.REPLICATE)) % 2 !== 0;
  const first = measure(baselineFirst ? baseline : optimized);
  const second = measure(baselineFirst ? optimized : baseline);
  console.log('COLDPAIR ' + JSON.stringify({ replicate: Number(process.env.REPLICATE), sample: i + 1,
    baseline_first: baselineFirst, baseline_s: baselineFirst ? first : second, optimized_s: baselineFirst ? second : first }));
}
