const { channel } = require('node:diagnostics_channel');
const { performance } = require('node:perf_hooks');
const { spawn } = require('node:child_process');
const { basename } = require('node:path');

const time = () => Math.round(performance.now());
const mark = (event, name) => console.log('PROFILE ' + JSON.stringify({ ms: time(), event, name }));
for (const [topic, event] of [['create', 'fetch'], ['trailers', 'received']]) {
  channel('undici:request:' + topic).subscribe(({ request }) => {
    const url = new URL(request.path, request.origin);
    mark(event, basename(url.pathname));
  });
}
channel('http.server.request.start').subscribe(({ request, response }) => {
  const name = basename(new URL(request.url, 'http://localhost').pathname);
  mark('requested', name);
  response.once('finish', () => mark('served', name));
});
require('node:child_process').spawn = function (command, args, ...rest) {
  const name = basename(command) + ' ' + args[0];
  mark('spawn', name);
  const child = spawn.call(this, command, args, ...rest);
  child.once('close', () => mark('exit', name));
  return child;
};
mark('start', 'action');
process.once('exit', () => mark('end', 'action'));
