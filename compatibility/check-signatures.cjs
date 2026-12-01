const { rejects } = require('node:assert/strict');
const { mkdtemp, writeFile, appendFile } = require('node:fs/promises');
const { tmpdir } = require('node:os');
const { join } = require('node:path');
const { verifyRelease } = require('../candidate/dist/verify.cjs');

async function main() {
  const dir = await mkdtemp(join(tmpdir(), 'rust-signatures-'));
  const key = join(__dirname, '../candidate/keys/rust-release.gpg');
  for (const version of ['1.8.0', '1.85.1']) {
    const manifest = join(dir, 'manifest');
    const signature = join(dir, 'signature');
    for (const [suffix, file] of [['', manifest], ['.asc', signature]]) {
      const url = 'https://static.rust-lang.org/dist/channel-rust-' + version + '.toml' + suffix;
      const response = await fetch(url, {signal: AbortSignal.timeout(30000)});
      if (!response.ok) throw Error('HTTP ' + response.status + ' fetching ' + url);
      await writeFile(file, new Uint8Array(await response.arrayBuffer()));
    }
    await verifyRelease(key, signature, manifest);
    await appendFile(manifest, 'x');
    await rejects(verifyRelease(key, signature, manifest));
    console.log('Verified Rust ' + version + ' and rejected its modified manifest');
  }
}
main().catch(error => { console.error(error.message); process.exitCode = 1; });
