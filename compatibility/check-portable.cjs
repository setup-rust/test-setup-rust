const { execFileSync } = require('node:child_process');
const { mkdtempSync, writeFileSync } = require('node:fs');
const { join } = require('node:path');
const { tmpdir } = require('node:os');
const { installPortableLinker } = require('../candidate/dist/portable.cjs');

async function main() {
  const directory = mkdtempSync(join(tmpdir(), 'rust-portable-'));
  const compiler = execFileSync('rustup', ['which', 'rustc', '--toolchain', process.env.RUSTUP_TOOLCHAIN || 'stable'], { encoding: 'utf8' }).trim();
  const host = /^host: (.+)$/m.exec(execFileSync(compiler, ['-vV'], { encoding: 'utf8' }))[1].trim();
  await installPortableLinker(compiler, host);
  const windows = process.platform === 'win32';
  const paths = process.env.PATH.split(require('node:path').delimiter);
  const linker = join(paths[0], windows ? (host.endsWith('-gnu') ? 'gcc.exe' : 'link.exe') : 'cc');
  const source = join(directory, 'hello.rs');
  const exe = join(directory, 'hello.exe');
  writeFileSync(source, 'fn main() { std::panic::set_hook(Box::new(|_| {})); assert!(std::panic::catch_unwind(|| panic!("test")).is_err()); println!("portable"); }');
  const env = { ...process.env, DEVELOPER_DIR: join(directory, 'empty-sdk'), SDKROOT: join(directory, 'empty-sdk') };
  execFileSync(compiler, [source, '-C', 'linker=' + linker, '-o', exe], {stdio: 'inherit', env});
  if (execFileSync(exe, {encoding:'utf8'}).trim() !== 'portable') throw Error('Unexpected program output');
  console.log('Portable linker passed for ' + host);
}
main().catch(error => { console.error(error.message); process.exitCode = 1; });
