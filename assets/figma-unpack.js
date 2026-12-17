// Expand ASCII scene JSON, never code. A tilde escapes itself or introduces a backward copy.
function unpackMatterData(data, expected) {
  const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
  const bytes = new Uint8Array(expected);
  let i = 0, written = 0;
  function invalid() { throw new Error('Incomplete or invalid packed Matter scene.'); }
  function digit() {
    const n = alphabet.indexOf(data[i++]);
    if (n < 0) invalid();
    return n;
  }
  while (i < data.length) {
    const c = data.charCodeAt(i++);
    if (c !== 126 || data[i] === '~') {
      if (c === 126) i++;
      if (written >= expected || c > 127) invalid();
      bytes[written++] = c;
      continue;
    }
    if (i + 5 > data.length) invalid();
    const distance = (digit() << 12) | (digit() << 6) | digit();
    const count = 7 + ((digit() << 6) | digit());
    if (!distance || distance > written || written + count > expected) invalid();
    // Copy forwards so a repeated run can refer into the bytes it just wrote.
    for (let end = written + count; written < end; written++) bytes[written] = bytes[written - distance];
  }
  if (written !== expected) invalid();
  const chunks = [];
  for (let p = 0; p < written; p += 8192) chunks.push(String.fromCharCode(...bytes.subarray(p, p + 8192)));
  return JSON.parse(chunks.join(''));
}
