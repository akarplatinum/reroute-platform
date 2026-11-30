# Fable 5.2 VC Demo Generator Architecture

**Use Replit + Cloudflare to generate VC demos with Fable 5.2 and remember prompts**

---

## 🎯 GOAL

Build a system that:
1. ✅ Generates VC demo videos using Fable 5.2
2. ✅ Stores Fable prompts in D1 (reusable templates)
3. ✅ Hosts generation logic on Replit
4. ✅ Stores videos on Cloudflare R2
5. ✅ Serves videos via Cloudflare Workers
6. ✅ Integrates with existing ReRoute infrastructure

---

## 🏗️ ARCHITECTURE

```
┌─────────────────────────────────────────────────────────┐
│                   REQUEST FLOW                          │
└─────────────────────────────────────────────────────────┘

User/Agent Request
    ↓
ReRoute Ops Platform
    ↓
"Generate VC demo for Nike"
    ↓
Cloudflare Worker (cerebro-os-main)
    ↓
POST /video/generate → Replit Fable Service
    ↓
┌─────────────────────────────────────┐
│   REPLIT: Fable 5.2 Generator       │
├─────────────────────────────────────┤
│ 1. Fetch brand data from D1         │
│ 2. Get Fable prompt template from D1│
│ 3. Fill prompt with brand data      │
│ 4. Call Fable 5.2 API               │
│ 5. Wait for video generation        │
│ 6. Upload video to Cloudflare R2    │
│ 7. Store metadata in D1             │
│ 8. Return R2 URL                    │
└─────────────────────────────────────┘
    ↓
Cloudflare R2 Storage
    ├── r2://reroute-videos/demos/nike-2026-11-30.mp4
    └── Public URL: https://videos.getreroute.com/demos/nike.mp4
    ↓
Cloudflare Worker (video delivery)
    ↓
User views video
```

---

## 📦 COMPONENTS

### 1. Replit Service (Fable 5.2 Generator)

**File:** `/replit-fable-generator/main.py`

```python
from flask import Flask, request, jsonify
import os
import requests
import boto3
from datetime import datetime

app = Flask(__name__)

# Fable 5.2 API
FABLE_API_KEY = os.environ.get('FABLE_API_KEY')
FABLE_API_URL = 'https://api.fable.app/v5.2/generate'

# Cloudflare R2 (S3-compatible)
s3 = boto3.client(
    's3',
    endpoint_url=os.environ.get('R2_ENDPOINT'),
    aws_access_key_id=os.environ.get('R2_ACCESS_KEY_ID'),
    aws_secret_access_key=os.environ.get('R2_SECRET_ACCESS_KEY'),
)
R2_BUCKET = 'reroute-videos'

# D1 API (via Cloudflare Worker)
D1_API_URL = 'https://cerebro-os-main.reroute-f61.workers.dev/api/d1'

def get_fable_prompt(template_name):
    """Fetch Fable prompt template from D1"""
    response = requests.post(D1_API_URL, json={
        'query': 'SELECT prompt_text FROM fable_prompts WHERE template_name = ?',
        'params': [template_name]
    })
    data = response.json()
    return data['results'][0]['prompt_text']

def get_brand_data(brand_name):
    """Fetch brand data from D1"""
    response = requests.post(D1_API_URL, json={
        'query': '''
            SELECT name, revenue_monthly, seller_count, market_share, channel_1p, channel_3p
            FROM brands WHERE name = ?
        ''',
        'params': [brand_name]
    })
    return response.json()['results'][0]

def generate_fable_video(prompt, brand_name):
    """Call Fable 5.2 API to generate video"""
    response = requests.post(FABLE_API_URL, 
        headers={'Authorization': f'Bearer {FABLE_API_KEY}'},
        json={
            'prompt': prompt,
            'style': 'professional',
            'duration': 90,
            'resolution': '1920x1080',
            'format': 'mp4',
            'voice': 'professional-male',
            'music': 'corporate-uplifting',
        }
    )
    
    result = response.json()
    
    # Fable returns a job_id, poll until complete
    job_id = result['job_id']
    
    while True:
        status_response = requests.get(
            f'{FABLE_API_URL}/status/{job_id}',
            headers={'Authorization': f'Bearer {FABLE_API_KEY}'}
        )
        status = status_response.json()
        
        if status['status'] == 'completed':
            return status['video_url']
        elif status['status'] == 'failed':
            raise Exception(f"Fable generation failed: {status['error']}")
        
        time.sleep(5)  # Poll every 5 seconds

def upload_to_r2(video_url, brand_name):
    """Download video from Fable and upload to R2"""
    # Download video
    video_response = requests.get(video_url)
    video_data = video_response.content
    
    # Generate R2 key
    timestamp = datetime.now().strftime('%Y-%m-%d')
    key = f'demos/{brand_name.lower().replace(" ", "-")}-{timestamp}.mp4'
    
    # Upload to R2
    s3.put_object(
        Bucket=R2_BUCKET,
        Key=key,
        Body=video_data,
        ContentType='video/mp4',
        CacheControl='public, max-age=31536000',
    )
    
    # Return public URL
    return f'https://videos.getreroute.com/{key}'

def store_video_metadata(brand_name, r2_url, prompt):
    """Store video metadata in D1"""
    requests.post(D1_API_URL, json={
        'query': '''
            INSERT INTO vc_demos (brand_name, video_url, prompt_used, created_at)
            VALUES (?, ?, ?, datetime('now'))
        ''',
        'params': [brand_name, r2_url, prompt]
    })

@app.route('/generate', methods=['POST'])
def generate():
    """Main endpoint: Generate VC demo video"""
    data = request.json
    brand_name = data['brand_name']
    template = data.get('template', 'vc-demo-v1')
    
    try:
        # 1. Get brand data
        brand_data = get_brand_data(brand_name)
        
        # 2. Get Fable prompt template
        prompt_template = get_fable_prompt(template)
        
        # 3. Fill prompt with brand data
        prompt = prompt_template.format(
            brand_name=brand_data['name'],
            revenue=f"${brand_data['revenue_monthly'] / 1_000_000:.1f}M",
            sellers=brand_data['seller_count'],
            market_share=f"{brand_data['market_share'] * 100:.0f}%",
            channel_1p=brand_data['channel_1p'],
            channel_3p=brand_data['channel_3p'],
        )
        
        # 4. Generate video with Fable 5.2
        fable_video_url = generate_fable_video(prompt, brand_name)
        
        # 5. Upload to R2
        r2_url = upload_to_r2(fable_video_url, brand_name)
        
        # 6. Store metadata
        store_video_metadata(brand_name, r2_url, prompt)
        
        return jsonify({
            'success': True,
            'video_url': r2_url,
            'brand_name': brand_name,
            'prompt': prompt,
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/prompts', methods=['GET'])
def list_prompts():
    """List all available Fable prompt templates"""
    response = requests.post(D1_API_URL, json={
        'query': 'SELECT template_name, version, last_used FROM fable_prompts'
    })
    return jsonify(response.json())

@app.route('/prompts', methods=['POST'])
def create_prompt():
    """Create or update a Fable prompt template"""
    data = request.json
    
    requests.post(D1_API_URL, json={
        'query': '''
            INSERT INTO fable_prompts (template_name, prompt_text, version, created_at)
            VALUES (?, ?, ?, datetime('now'))
            ON CONFLICT(template_name) DO UPDATE SET
                prompt_text = excluded.prompt_text,
                version = excluded.version
        ''',
        'params': [data['template_name'], data['prompt_text'], data['version']]
    })
    
    return jsonify({'success': True})

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy', 'service': 'fable-generator'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
```

**Replit Secrets:**
```env
FABLE_API_KEY=your_fable_api_key
R2_ENDPOINT=https://[account-id].r2.cloudflarestorage.com
R2_ACCESS_KEY_ID=your_r2_access_key
R2_SECRET_ACCESS_KEY=your_r2_secret_key
```

---

### 2. D1 Database Schema

**File:** `/home/sean/reroute-platform/schema-fable-prompts.sql`

```sql
-- Fable prompt templates (reusable)
CREATE TABLE IF NOT EXISTS fable_prompts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_name TEXT UNIQUE NOT NULL,
    prompt_text TEXT NOT NULL,
    version TEXT DEFAULT '1.0',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_used TIMESTAMP
);

-- Generated VC demos
CREATE TABLE IF NOT EXISTS vc_demos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_name TEXT NOT NULL,
    video_url TEXT NOT NULL,
    prompt_used TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    view_count INTEGER DEFAULT 0
);

-- Seed with default VC demo prompt
INSERT OR REPLACE INTO fable_prompts (template_name, prompt_text, version) VALUES (
    'vc-demo-v1',
    'Create a professional 90-second video for investor pitch about {brand_name}.

Opening (10s):
- Show {brand_name} logo
- Text overlay: "Marketplace Intelligence Report"

Problem Statement (20s):
- Show Amazon marketplace chaos
- Text: "{sellers} unauthorized resellers competing"
- Text: "Only {market_share} brand control"
- Text: "${revenue}/month at risk"

Channel Breakdown (20s):
- Show pie chart:
  - 1P (Amazon): {channel_1p}%
  - 3P (Authorized): {channel_3p}%
  - 3P (Unauthorized): {unauthorized}%
- Highlight unauthorized segment in red
- Text: "Brand losing buy box to resellers"

Solution (20s):
- Show ReRoute platform interface
- Text: "AI-powered marketplace autopilot"
- Show automated enforcement actions
- Text: "5% fee vs 20-50% traditional"

Recovery Projection (15s):
- Show revenue waterfall:
  - Current: ${revenue}
  - After enforcement: ${recovery}
  - Net gain: ${gain}
- Text: "90-day implementation"

Call to Action (5s):
- Text: "Schedule demo: getreroute.com"
- ReRoute logo

Style: Professional, clean, corporate blue color scheme
Voice: Professional male narrator, authoritative but friendly
Music: Uplifting corporate background, subtle',
    '1.0'
);

-- Brand demo prompt (customer-facing)
INSERT OR REPLACE INTO fable_prompts (template_name, prompt_text, version) VALUES (
    'brand-demo-v1',
    'Create a personalized 60-second demo video for {brand_name}.

Opening (5s):
- {brand_name} logo
- Text: "Your Marketplace Analysis"

Current State (15s):
- Show {brand_name} products on Amazon
- Highlight buy box competition
- Text: "{sellers} sellers found"
- Text: "You control {market_share}"

The Problem (15s):
- Show reseller takeover visualization
- Text: "Resellers winning buy box"
- Text: "Your revenue: ${revenue}/month"
- Text: "At-risk revenue: ${at_risk}/month"

ReRoute Solution (15s):
- Show platform enforcing automatically
- Remove unauthorized sellers
- Reclaim buy box
- Text: "Automated 24/7 protection"

Your Recovery (10s):
- Revenue projection:
  - Today: {market_share}
  - After ReRoute: {target_share}
  - Revenue gain: ${gain}/month
- Text: "5% of recovered revenue only"

Style: Personalized, brand-focused, their colors if possible
Voice: Friendly, consultative
Music: Soft, professional',
    '1.0'
);
```

---

### 3. Cloudflare Worker (Video Delivery + D1 Proxy)

**File:** `/home/sean/reroute-platform/workers/video-delivery/index.ts`

```typescript
export interface Env {
  R2_BUCKET: R2Bucket;
  DB: D1Database;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    
    // Serve videos from R2
    if (url.pathname.startsWith('/demos/') || url.pathname.startsWith('/templates/')) {
      const key = url.pathname.slice(1); // Remove leading "/"
      
      const object = await env.R2_BUCKET.get(key);
      
      if (!object) {
        return new Response('Video not found', { status: 404 });
      }
      
      // Increment view count
      if (url.pathname.startsWith('/demos/')) {
        const brandName = key.split('/')[1].split('-')[0];
        await env.DB.prepare(
          'UPDATE vc_demos SET view_count = view_count + 1 WHERE video_url LIKE ?'
        ).bind(`%${brandName}%`).run();
      }
      
      return new Response(object.body, {
        headers: {
          'Content-Type': 'video/mp4',
          'Cache-Control': 'public, max-age=31536000',
          'Access-Control-Allow-Origin': '*',
        }
      });
    }
    
    // D1 query proxy (for Replit)
    if (url.pathname === '/api/d1' && request.method === 'POST') {
      const { query, params } = await request.json() as { query: string; params: any[] };
      
      const result = await env.DB.prepare(query).bind(...params).all();
      
      return Response.json(result);
    }
    
    // Trigger Replit generation
    if (url.pathname === '/api/video/generate' && request.method === 'POST') {
      const { brand_name, template } = await request.json() as { brand_name: string; template?: string };
      
      // Call Replit service
      const response = await fetch('https://fable-generator.[your-username].repl.co/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ brand_name, template: template || 'vc-demo-v1' }),
      });
      
      return response;
    }
    
    // List all demos
    if (url.pathname === '/api/demos' && request.method === 'GET') {
      const demos = await env.DB.prepare(
        'SELECT * FROM vc_demos ORDER BY created_at DESC LIMIT 50'
      ).all();
      
      return Response.json(demos);
    }
    
    return new Response('Not found', { status: 404 });
  }
};
```

**Deploy:**
```bash
cd /home/sean/reroute-platform/workers/video-delivery
npx wrangler deploy

# Bind R2 bucket
npx wrangler r2 bucket create reroute-videos
npx wrangler deploy --r2 R2_BUCKET=reroute-videos

# Bind D1 database
npx wrangler deploy --d1 DB=reroute-db
```

---

### 4. Cloudflare R2 Setup

```bash
# Create R2 bucket
npx wrangler r2 bucket create reroute-videos

# Get R2 credentials for Replit
npx wrangler r2 credential create reroute-videos-write

# Output:
# Access Key ID: [save to Replit secrets]
# Secret Access Key: [save to Replit secrets]
# Endpoint: https://[account-id].r2.cloudflarestorage.com
```

**Custom domain for videos:**
```bash
# In Cloudflare Dashboard:
# R2 → reroute-videos → Settings → Custom Domains
# Add: videos.getreroute.com
```

---

## 🚀 DEPLOYMENT STEPS

### Step 1: Set Up D1 Database
```bash
cd /home/sean/reroute-platform

# Create tables
npx wrangler d1 execute reroute-db --file=schema-fable-prompts.sql

# Verify
npx wrangler d1 execute reroute-db --command="SELECT * FROM fable_prompts"
```

### Step 2: Deploy Cloudflare Worker
```bash
cd workers/video-delivery
npx wrangler deploy --r2 R2_BUCKET=reroute-videos --d1 DB=reroute-db
```

### Step 3: Set Up Replit
```bash
# 1. Go to Replit
# 2. Create new Python Repl: "fable-generator"
# 3. Upload main.py
# 4. Add Secrets:
#    - FABLE_API_KEY
#    - R2_ENDPOINT
#    - R2_ACCESS_KEY_ID
#    - R2_SECRET_ACCESS_KEY
# 5. Install dependencies:
pip install flask requests boto3

# 6. Run:
python main.py

# 7. Keep alive:
# Replit → Settings → Always On = true
```

### Step 4: Test End-to-End
```bash
# Generate VC demo for Nike
curl -X POST https://cerebro-os-main.reroute-f61.workers.dev/api/video/generate \
  -H "Content-Type: application/json" \
  -d '{"brand_name": "Nike", "template": "vc-demo-v1"}'

# Response:
# {
#   "success": true,
#   "video_url": "https://videos.getreroute.com/demos/nike-2026-11-30.mp4",
#   "brand_name": "Nike",
#   "prompt": "Create a professional 90-second video for investor pitch..."
# }

# View video:
open https://videos.getreroute.com/demos/nike-2026-11-30.mp4
```

---

## 🎨 INTEGRATION WITH REROUTE OPS PLATFORM

**In your ReRoute Ops chatbot:**

```typescript
// When user requests VC demo
agent.on('generate_vc_demo', async (brand_name) => {
  // Call Cloudflare Worker → Replit → Fable
  const response = await fetch('/api/video/generate', {
    method: 'POST',
    body: JSON.stringify({ brand_name, template: 'vc-demo-v1' })
  });
  
  const { video_url } = await response.json();
  
  // Show video in chat
  return {
    type: 'video',
    url: video_url,
    message: `VC demo generated for ${brand_name}! Video will be ready in ~2 minutes.`
  };
});
```

**User chat flow:**
```
User: "Generate VC demo for Nike"
Agent: "Generating VC demo for Nike... ⏳"
        [2 minutes later]
        "✅ VC demo ready!"
        [Embedded video player]
        https://videos.getreroute.com/demos/nike-2026-11-30.mp4
        
        [Copy Link] [Download] [Share]
```

---

## 💰 COST ESTIMATE

**Fable 5.2:**
- ~$0.50 - $5.00 per video (depends on length/quality)
- 100 demos/month = $50 - $500/month

**Cloudflare R2:**
- Storage: $0.015/GB/month
- 100 videos x 50MB = 5GB = $0.08/month
- Bandwidth: FREE (class A/B operations only)

**Cloudflare Workers:**
- FREE (under 100K requests/day)

**Replit:**
- FREE tier works (or $7/month Always On)

**Total: ~$50 - $510/month** (mostly Fable API)

---

## 🎯 BENEFITS

1. ✅ **Fable prompts stored in D1** - Reusable, versionable templates
2. ✅ **Videos on R2** - Cheap, unlimited bandwidth, fast CDN
3. ✅ **Replit hosts logic** - Easy to update, no infra management
4. ✅ **Integrated with platform** - One-click VC demo generation
5. ✅ **Cloudflare-first** - Your entire stack stays consistent
6. ✅ **Scalable** - Generate 1000s of demos if needed

---

## 📋 NEXT STEPS

1. **Get Fable 5.2 API access**
2. **Deploy D1 schema** (schema-fable-prompts.sql)
3. **Set up R2 bucket** (reroute-videos)
4. **Build Replit service** (copy main.py)
5. **Deploy video-delivery worker**
6. **Test with one brand** (Nike)
7. **Integrate with Ops Platform** (chatbot)
8. **Generate all VC demos** (23 brands in pipeline)

---

**Ready to build this!** 🎬🚀

#fable #video-generation #replit #cloudflare #vc-demos
