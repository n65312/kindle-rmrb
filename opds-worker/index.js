function xml(value = '') {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');
}

async function listAll(bucket, prefix) {
  const objects = [];
  let cursor;
  do {
    const page = await bucket.list({ prefix, cursor, limit: 1000 });
    objects.push(...page.objects.filter((o) => o.key.endsWith('.epub')));
    cursor = page.truncated ? page.cursor : undefined;
  } while (cursor);
  return objects;
}

function titleFor(key) {
  const date = key.slice(key.lastIndexOf('/') + 1, key.lastIndexOf('.'));
  if (key.startsWith('daily/')) return `人民日报 [${date}]`;
  if (key.startsWith('weekly/')) return `阮一峰的网络日志 [${date}]`;
  return key;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname === '/opds.xml') {
      const [daily, weekly] = await Promise.all([
        listAll(env.BUCKET, 'daily/'),
        listAll(env.BUCKET, 'weekly/'),
      ]);
      const objects = [...daily, ...weekly].sort((a, b) => b.key.localeCompare(a.key));
      const updated = objects[0]?.uploaded?.toISOString() || new Date().toISOString();

      const entries = objects
        .map((obj) => {
          const key = obj.key;
          const date = key.slice(key.lastIndexOf('/') + 1, key.lastIndexOf('.'));
          const stamp = obj.uploaded?.toISOString() || updated;
          return `<entry>
    <id>${xml(key)}</id>
    <title>${xml(titleFor(key))}</title>
    <updated>${stamp}</updated>
    <dc:date>${xml(date)}</dc:date>
    <link rel="http://opds-spec.org/acquisition" href="/book/${encodeURIComponent(key)}" type="application/epub+zip"/>
  </entry>`;
        })
        .join('\n  ');

      const body = `<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/">
  <id>kindle-rmrb-opds</id>
  <title>Kindle Chinese News Delivery</title>
  <updated>${updated}</updated>
  <author><name>kindle-rmrb</name></author>
  <link rel="self" href="/opds.xml" type="application/atom+xml;profile=opds-catalog"/>
  ${entries}
</feed>`;

      return new Response(body, {
        headers: {
          'Content-Type': 'application/atom+xml;profile=opds-catalog; charset=utf-8',
          'Cache-Control': 'no-store',
        },
      });
    }

    if (url.pathname.startsWith('/book/')) {
      const key = decodeURIComponent(url.pathname.slice('/book/'.length));
      const obj = await env.BUCKET.get(key);
      if (!obj) return new Response('Not found', { status: 404 });
      const filename = key.slice(key.lastIndexOf('/') + 1);
      return new Response(obj.body, {
        headers: {
          'Content-Type': 'application/epub+zip',
          'Content-Disposition': `attachment; filename="${filename}"`,
          'Cache-Control': 'public, max-age=300',
        },
      });
    }

    return new Response('OK', { status: 200 });
  },
};
