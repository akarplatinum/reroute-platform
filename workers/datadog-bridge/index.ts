/**
 * DataDog Bridge Worker
 * Forwards metrics from Cloudflare Workers to DataDog
 * Triggers Telegram alerts on anomalies
 */

interface Env {
  DATADOG_API_KEY: string;
  TELEGRAM_BOT_TOKEN: string;
  TELEGRAM_CHAT_ID: string;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    
    if (url.pathname === '/metric') {
      return await handleMetric(request, env);
    }
    
    if (url.pathname === '/alert') {
      return await handleAlert(request, env);
    }
    
    return new Response('DataDog Bridge OK', { status: 200 });
  }
};

async function handleMetric(request: Request, env: Env) {
  const metric = await request.json();
  
  // Send to DataDog
  await fetch('https://api.datadoghq.com/api/v1/series', {
    method: 'POST',
    headers: {
      'DD-API-KEY': env.DATADOG_API_KEY,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      series: [{
        metric: metric.name,
        points: [[Math.floor(Date.now() / 1000), metric.value]],
        tags: metric.tags || []
      }]
    })
  });
  
  // Check for anomalies
  if (metric.value > metric.threshold) {
    await sendTelegramAlert(env, `⚠️ ${metric.name} = ${metric.value} (threshold: ${metric.threshold})`);
  }
  
  return new Response('Metric recorded', { status: 200 });
}

async function handleAlert(request: Request, env: Env) {
  const alert = await request.json();
  
  await sendTelegramAlert(env, `🚨 ${alert.title}\n${alert.message}`);
  
  return new Response('Alert sent', { status: 200 });
}

async function sendTelegramAlert(env: Env, message: string) {
  await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      chat_id: env.TELEGRAM_CHAT_ID,
      text: message,
      parse_mode: 'Markdown'
    })
  });
}
