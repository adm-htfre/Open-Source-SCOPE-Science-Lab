// Serverless handler for bug reporting to Notion
// Compatible with Vercel Serverless Functions, Next.js API routes, or Cloudflare Workers.

export default async function handler(req, res) {
  if (req.method === 'OPTIONS') {
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');
    return res.status(204).end();
  }

  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  res.setHeader('Access-Control-Allow-Origin', '*');

  const NOTION_TOKEN = process.env.NOTION_TOKEN;
  const NOTION_DATABASE_ID = (process.env.NOTION_DATABASE_ID || 'f4256f023e7742ffb8dedf6c40656478').replace(/-/g, '');

  if (!NOTION_TOKEN) {
    return res.status(500).json({ error: 'NOTION_TOKEN environment variable is not configured' });
  }

  try {
    const { title, summary, priority, diagnostics, recording_url } = req.body;

    const diagBlocks = [];
    if (diagnostics && typeof diagnostics === 'object') {
      for (const [k, v] of Object.entries(diagnostics)) {
        if (k === 'recent_console_errors') continue;
        diagBlocks.push({
          object: 'block',
          type: 'bulleted_list_item',
          bulleted_list_item: {
            rich_text: [
              { type: 'text', text: { content: `${k}: ` }, annotations: { bold: true } },
              { type: 'text', text: { content: String(v).slice(0, 200) } }
            ]
          }
        });
      }
    }

    const children = [
      {
        object: 'block',
        type: 'callout',
        callout: {
          icon: { emoji: '🐞' },
          rich_text: [{ type: 'text', text: { content: `Bug report submitted from SCOPE Science Lab at ${new Date().toISOString()}` } }]
        }
      },
      {
        object: 'block',
        type: 'heading_2',
        heading_2: { rich_text: [{ type: 'text', text: { content: 'Problem Summary' } }] }
      },
      {
        object: 'block',
        type: 'paragraph',
        paragraph: { rich_text: [{ type: 'text', text: { content: summary || 'No summary provided.' } }] }
      },
      {
        object: 'block',
        type: 'heading_2',
        heading_2: { rich_text: [{ type: 'text', text: { content: 'Screen & Audio Recording' } }] }
      },
      {
        object: 'block',
        type: 'paragraph',
        paragraph: {
          rich_text: [
            { type: 'text', text: { content: recording_url ? '📹 Recording: ' : '📹 Recording captured' } },
            ...(recording_url ? [{ type: 'text', text: { content: recording_url, link: { url: recording_url } } }] : [])
          ]
        }
      },
      {
        object: 'block',
        type: 'heading_2',
        heading_2: { rich_text: [{ type: 'text', text: { content: 'Environment Diagnostics' } }] }
      },
      ...diagBlocks
    ];

    const response = await fetch('https://api.notion.com/v1/pages', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${NOTION_TOKEN}`,
        'Content-Type': 'application/json',
        'Notion-Version': '2022-06-28'
      },
      body: JSON.stringify({
        parent: { database_id: NOTION_DATABASE_ID },
        icon: { type: 'emoji', emoji: '🐞' },
        properties: {
          Name: { title: [{ type: 'text', text: { content: `[Bug] ${title || 'Untitled Bug'}` } }] },
          Priority: { select: { name: ['Low', 'Medium', 'High 🔥'].includes(priority) ? priority : 'Medium' } },
          Status: { select: { name: 'To Do' } }
        },
        children: children.slice(0, 100)
      })
    });

    const data = await response.json();
    if (!response.ok) {
      return res.status(response.status).json({ error: data });
    }

    return res.status(200).json({ success: true, notion_url: data.url, id: data.id });
  } catch (err) {
    return res.status(500).json({ error: err.message || 'Internal error' });
  }
}
