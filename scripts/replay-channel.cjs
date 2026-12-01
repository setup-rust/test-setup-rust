const fetch = globalThis.fetch;
let stale = true;
globalThis.fetch = (input, options) => {
  const url = new URL(input);
  if (url.origin === 'https://static.rust-lang.org') {
    if (process.env.REPLAY_CHANNEL === 'nightly' && /^\/dist\/channel-rust-nightly\.toml(?:\.asc)?$/.test(url.pathname)) {
      url.pathname = url.pathname.replace('/dist/', '/dist/2020-10-27/');
    }
    if (process.env.REPLAY_CHANNEL === 'rollout' && url.pathname === '/dist/channel-rust-stable.toml.asc') {
      if (stale) {
        stale = false;
        url.pathname = '/dist/channel-rust-1.85.1.toml.asc';
      } else if (new Headers(options?.headers).get('cache-control') !== 'no-cache') {
        throw Error('Expected a fresh manifest and signature request after the mismatch');
      } else {
        console.log('Fetched a fresh release signature after the simulated rollout');
      }
    }
  }
  return fetch(url, options);
};
