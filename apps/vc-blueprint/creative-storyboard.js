// Restored original ReRoute story. Draft revision; prior approvals invalid.
// All source gates live in evidenceRequirements and the source drawer.
export const storyboardRevision = {
  "id": "original-story-restored-r2",
  "status": "Draft",
  "invalidatePriorApprovals": true,
  "openingSeconds": 165,
  "openingShots": 18,
  "masterMeaning": "Grouped summary of V01, not an additional film",
  "sketchStatus": "Local per-shot review sketches authorized by user; root agent implements them",
  "generationStatus": "No image generation or paid asset generation"
};

export const cover = {
  "layout": "Split opening cover: ReRoute logo, personalized VC/investor greeting and headline on the left; V01 video player on the right; slogan bottom-left; Learn more CTA below video.",
  "headline": "Your favorite retail brand most likely outsources its online sales to middlemen.",
  "slogan": "Marketplace Autopilot for legacy brands",
  "videoId": "V01",
  "videoTitle": "Marketplace Management in Under 3 Minutes",
  "cta": "Learn more",
  "copyStatus": "Founder-directed opening copy. The prevalence claim needs supporting evidence before an investor release; keep this source requirement in the source drawer."
};

export const creativeCharacters = {
  "CH01": {
    "name": "Helpful reseller",
    "kind": "quail",
    "visual": "Rounded friendly gray quail, black work apron, organized parcels.",
    "role": "Early operational contribution; inventory, listings, pricing and fulfillment. Can represent the exclusive reseller when the contract context is explicit."
  },
  "CH02": {
    "name": "Derpy chicken",
    "kind": "chicken",
    "visual": "Original awkward white chicken, red comb, oversized scanner; guru variant adds oversized glasses/headset; amateur variant carries copied checklist.",
    "role": "Price-gap research, standardized tools, course-selling guru and beginner variants. Course-selling is not itself theft or counterfeiting."
  },
  "CH03A": {
    "name": "Theft bird",
    "kind": "masked",
    "visual": "Dark masked bird moving genuine cartons from a loading area.",
    "role": "Theft of genuine inventory; a distinct fictional abuse story."
  },
  "CH03B": {
    "name": "Counterfeit character",
    "kind": "counterfeit",
    "visual": "Separate angular bird at a fake-product stamping bench; deliberately distinct silhouette from CH03A.",
    "role": "Manufactures or supplies fake goods; distinct from theft of genuine goods and ordinary resale."
  },
  "CH04": {
    "name": "Amazon first-party retailer",
    "kind": "mechanized",
    "visual": "Large original Terminator-like mechanical bird, one red mechanical eye, imposing but comically literal; no copied film-character likeness.",
    "role": "First-party wholesale purchase and retail operation."
  },
  "CH05": {
    "name": "Specialized agency",
    "kind": "professional-flock",
    "visual": "Coordinated professional birds with glasses, headsets, clipboards and orderly workstations.",
    "role": "Specialized management; actual ownership, service, resale or hybrid contracts must be distinguished."
  },
  "CH06": {
    "name": "Human brand team",
    "kind": "humans",
    "visual": "Recurring human retail brand team, capable and familiar with stores, confused by the marketplace's fragmented operating models.",
    "role": "Brand owners and operators; return to the same boardroom for continuity."
  },
  "CH07": {
    "name": "ReRoute",
    "kind": "robotic-pigeon",
    "visual": "Original compact red-and-white robotic pigeon, white shell, red wing plates, black joints, red circular eye and short red beak.",
    "role": "Marketplace autopilot beside the brand operator; purposeful automation, reviewable work and visible oversight."
  }
};

export const evidenceRequirements = [
  {
    "id": "market-share",
    "status": "Unresolved",
    "suppliedValues": [
      "18%",
      "17%",
      "7%"
    ],
    "claim": "Retail/ecommerce or other channel shares; the supplied values do not yet have compatible definitions.",
    "needed": "Original source, geography, quarter/year, numerator, denominator, retail exclusions and seasonal-adjustment basis. Do not infer a numeric wedge from conflicting figures.",
    "candidateSources": [
      {
        "title": "U.S. Census retail ecommerce release",
        "url": "https://www.census.gov/retail/ecommerce.html",
        "note": "Root research found a Q2 2026 release with 17.1% seasonally adjusted and 16.4% unadjusted, plus a September 28 notice that it is no longer the most up-to-date report and revisions are due November 19. Treat as a research lead, not a replacement number in the script."
      }
    ]
  },
  {
    "id": "market-values",
    "status": "Unresolved",
    "suppliedValues": [
      "$1.23T",
      "$7.95T"
    ],
    "claim": "Ecommerce and retail market values used for the requested pie-chart scene.",
    "needed": "Verify currency, year, geography, category scope and whether both values share the same denominator/period. Do not combine these with a share from a different year or series.",
    "candidateSources": [
      {
        "title": "U.S. Census retail ecommerce data",
        "url": "https://www.census.gov/retail/ecommerce.html",
        "note": "Candidate primary source; exact chosen period and compatible totals still required."
      }
    ]
  },
  {
    "id": "reseller-scale",
    "status": "Unresolved",
    "suppliedValues": [
      "$500B",
      "1M"
    ],
    "claim": "Proposed scale of reseller commerce and number of participants.",
    "needed": "Define reseller versus independent third-party seller, active versus registered seller, marketplace scope, time period, currency and GMV versus company revenue. No supplied value is approved.",
    "candidateSources": [
      {
        "title": "Amazon 2025 Small Business Empowerment Report",
        "url": "https://www.aboutamazon.com/news/small-business/amazon-2025-small-business-empowerment-report",
        "note": "Root research found a >60% independent-seller share of Amazon-store sales; this does not establish reseller-only share, $500B or 1M under the intended definitions."
      }
    ]
  },
  {
    "id": "brand-owned-share",
    "status": "Unresolved",
    "suppliedValues": [
      "Brand-owned sales percentage: not specified"
    ],
    "claim": "Proportion of marketplace sales operated by the brand itself.",
    "needed": "Specify population, ownership/operator definition, date and source. The brand name on a listing does not identify the seller or prove brand-operated sales.",
    "candidateSources": []
  },
  {
    "id": "channel-cost",
    "status": "Unresolved",
    "suppliedValues": [
      "25%"
    ],
    "claim": "Proposed marketplace or operating cost percentage.",
    "needed": "Define denominator and included referral, fulfillment, inbound, storage, advertising, return, software and agency costs. Fees vary by category, size, program, time and operating model.",
    "candidateSources": [
      {
        "title": "Amazon selling plans and fees",
        "url": "https://sell.amazon.com/pricing/",
        "note": "Official fee reference; does not establish a universal 25% all-in operating cost."
      }
    ]
  },
  {
    "id": "agency-aum",
    "status": "Unresolved",
    "suppliedValues": [
      "Agency AUM: amount not verified"
    ],
    "claim": "Assets, sales or revenue under management for named specialized operators.",
    "needed": "Firm, metric definition, currency, reporting period and primary source. Distinguish managed sales/GMV, assets under management and the agency's own realized revenue.",
    "candidateSources": []
  },
  {
    "id": "agency-models",
    "status": "Needs firm-specific contract evidence",
    "suppliedValues": [
      "Pattern",
      "Luminize"
    ],
    "claim": "Named examples for the specialized-operator discussion.",
    "needed": "Verify the exact offering being described before assigning inventory ownership, exclusivity, fees, resale or service-only terms. Names are references, not partnerships or endorsements.",
    "candidateSources": []
  },
  {
    "id": "retail-impact",
    "status": "Qualitative mechanism; quantified effects unavailable",
    "suppliedValues": [],
    "claim": "Online price competition can affect local-store comparisons and brand-retailer relationships.",
    "needed": "Keep the causal example qualitative unless a specific measured case, period and effect is sourced. No universal loss rate or daily lost-revenue claim.",
    "candidateSources": []
  },
  {
    "id": "opening-prevalence",
    "status": "Founder-directed copy; evidence pending",
    "suppliedValues": [
      "Your favorite retail brand most likely outsources its online sales to middlemen."
    ],
    "claim": "Prevalence of outsourcing among the intended retail-brand population.",
    "needed": "Define legacy/retail brand population, outsourcing, online channels, operating model and representative evidence. Preserve requested draft copy while withholding any claim of statistical verification.",
    "candidateSources": []
  },
  {
    "id": "product-and-traction",
    "status": "Founder evidence required",
    "suppliedValues": [
      "$3M founder-provided raise"
    ],
    "claim": "Current product capability, customer results, team evidence and capital milestones.",
    "needed": "Approved product proof with date/scope/status, customer permissions and measurement periods, approved team biography, allocation/targets/dates and working booking route. The raise amount is founder-provided; no other numerical traction or budget allocation is invented.",
    "candidateSources": []
  }
];

export const storyboard = [
  {
    "id": "S01",
    "title": "Clouds. Storefront. Shoppers.",
    "kicker": "01 / THE WORLD THE BRAND KNOWS",
    "narration": "ReRoute emerges from the clouds. We arrive outside a retail store, then move inside to shoppers, shelves and the sound of checkout.",
    "visual": "The original opening establishes a complete retail world before discussing the product or marketplace: logo in clouds, store exterior, store interior and ordinary human activity.",
    "action": "Open with the requested cloud logo, then begin the descent. The webpage around the player keeps logo and VC greeting on the left, video on the right. Give the store its own establishing shot before entering. Do not turn the scene into a fictional-product advertisement. Let checkout sounds carry the scene. Use several generic products, keeping the original retail setup central.",
    "camera": "Wide cloud composition; gentle descending move, never a product close-up. Street-level three-quarter wide; move toward the entrance. Glide past a shelf to checkout; finish with a scanner flash matching the boardroom projector.",
    "sound": "Airy opening note; distant street ambience begins underneath. Street ambience, truck door, footsteps and store bell. Shopping murmur, basket wheel, barcode beep, register and receipt printer.",
    "overlay": "ReRoute / Marketplace Autopilot for legacy brands / The retail world / Products. Shelves. Customers.",
    "component": "P01.04",
    "seconds": 21,
    "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Cloud opening with a clean empty center reserved for supplied ReRoute logo, red route descending toward a distant storefront. No invented logo. Airy contrast and clear film-title space. Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Clear complete local-store exterior with awning, wide display window, delivery truck and human shoppers, no real store logos. Emphasize the place and familiar retail activity. Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Retail interior, distinct shoppers at shelves and a cashier scanning a basket at checkout. Human figures, ordinary unbranded products, warm comic activity, clear aisle perspective. Make checkout visible.",
    "notes": "This is a grouped summary of the restored V01 opening, not a separate invented film. See the linked individual shots for frame, sound and action details. Draft revision invalidates earlier approval.",
    "sceneKey": "store-interior",
    "characters": [
      "CH06"
    ],
    "shotIds": [
      "V01-S01",
      "V01-S02",
      "V01-S03"
    ],
    "sceneSequence": [
      "clouds",
      "store-exterior",
      "store-interior"
    ]
  },
  {
    "id": "S02",
    "title": "The boardroom looks for an answer.",
    "kicker": "02 / WHO RUNS ONLINE SALES?",
    "narration": "The human brand team faces Amazon, Walmart and eBay on a projector. A retail/ecommerce chart raises the opportunity; confused, they look out the window for help.",
    "visual": "Confused human boardroom → named marketplace projector → source-gated retail/ecommerce chart → humans at the window. These are retained original scenes, not a product-page shortcut.",
    "action": "Make the confused humans a specific visual and emotional beat. They understand their retail business and are questioning the online operating model. Typeset marketplace names as factual references to the channels; avoid implying all platforms share identical catalog, offer or fulfillment mechanics. Preserve the chart scene. Keep the conflicting supplied values and denominator questions in the source drawer; do not show numeric segment sizes or narrate unverified percentages. Give the window transition a full visual beat. It connects the humans' question to the first reseller rather than dropping a seller onto an unrelated product.",
    "camera": "Medium-wide boardroom composition; quick reaction cut between two humans. Over the humans' shoulders toward the projector screen, with one reaction insert. Square to projector for a readable chart, then hold the human reaction at the frame edge. Start behind humans at the window; push through the glass into the spotlight.",
    "sound": "Retail ambience cuts to the projector fan and one awkward chair squeak. Projector click, three destination tones, then a soft confused human murmur. Single slide click and a quiet room tone. Window latch, distant marketplace bustle and a soft spotlight switch.",
    "overlay": "Who's running our online sales? / Amazon · Walmart · eBay / Retail / Ecommerce / Someone offers to handle it.",
    "component": "P01.04",
    "seconds": 32,
    "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Human brand team around a boardroom table, visibly puzzled but capable, projector, loose blank marketplace printouts and empty presentation wall. Strong readable expressions and a small comic silence. Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Boardroom projector lights a large screen divided into three destination regions for separately composited Amazon, Walmart and eBay names. Blank seller account, price and shipment shapes multiply on the screen; puzzled humans remain in foreground. Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Boardroom presentation with a large uncalibrated circular category diagram and two blank legend regions. No measured wedge proportions, numeric values or market-size claims. Keep humans looking at the screen and room for later sourced chart typesetting. Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Human brand team at a large boardroom window looking outward, beyond it a theatrical dark marketplace stage with a small emerging spotlight. No seller fully revealed yet; use clear window framing.",
    "notes": "This is a grouped summary of the restored V01 opening, not a separate invented film. See the linked individual shots for frame, sound and action details. Draft revision invalidates earlier approval.",
    "sceneKey": "boardroom",
    "characters": [
      "CH06"
    ],
    "shotIds": [
      "V01-S04",
      "V01-S05",
      "V01-S06",
      "V01-S07"
    ],
    "sceneSequence": [
      "boardroom",
      "projector",
      "market-chart",
      "window"
    ]
  },
  {
    "id": "S03",
    "title": "The helpful quail builds the foundation.",
    "kicker": "03 / THE EARLY RESELLER",
    "narration": "A spotlight finds the helpful quail. It buys inventory and builds the listings, pricing, stock and fulfillment operations that bring the brand into the online channel.",
    "visual": "CH01 steps forward under a spotlight with a practical operating toolkit; a work montage shows its useful contribution and separate wholesale payment to the humans.",
    "action": "Establish the reseller's useful original role, including taking inventory and operating the channel. Keep this character distinct from later guru, theft and counterfeit birds. Explain the foundation before criticizing commoditization. Separate wholesale acquisition from marketplace order and settlement; no universal arrangement implied.",
    "camera": "Medium character reveal, then widen to show the human response and practical props. Four linked workstations, one clean camera move across them; finish on the seller's order receipt.",
    "sound": "Friendly quail chirp, parcel tap and the first confident musical phrase. Keyboard taps, label printer, inventory scan, parcel belt.",
    "overlay": "The reseller builds the online business. / Listings → pricing → inventory → fulfillment",
    "component": "P02.04",
    "seconds": 20,
    "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Friendly gray quail in black work apron under a white spotlight, carrying a practical parcel and presenting listing, pricing and inventory props to the human brand team. Helpful expression, no villain imagery. Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Four-station cutaway workshop run by helpful quail: blank listing workstation, price-tag console, organized inventory and shipment conveyor. Human brand supplies goods at one end; a blank wholesale receipt returns separately. Clear material and payment paths.",
    "notes": "This is a grouped summary of the restored V01 opening, not a separate invented film. See the linked individual shots for frame, sound and action details. Draft revision invalidates earlier approval.",
    "sceneKey": "helpful-reseller",
    "characters": [
      "CH01",
      "CH06"
    ],
    "shotIds": [
      "V01-S08",
      "V01-S09"
    ],
    "sceneSequence": [
      "helpful-reseller",
      "operations"
    ]
  },
  {
    "id": "S04",
    "title": "The model scales. The playbook gets sold.",
    "kicker": "04 / COMMODITIZATION, CLASSES AND TELEPORTS",
    "narration": "Software standardizes the work. Derpy guru chickens sell courses. Amateurs click signup and teleport onto the same listing, carrying identical tools into increasingly crowded competition.",
    "visual": "Repeated toolkits make scale visible; the guru sells the course; students literally teleport from Signup to individual offers on the existing shared listing.",
    "action": "Make scale and commoditization a distinct beat. The film depicts the mechanism of increasingly accessible tools, not an invented numerical industry timeline. Restore the course-selling layer as a central visual gag and commercial shift. The guru sells instruction; the students are newcomers rather than inherently dishonest actors. Make the signup-to-teleport gag literal. Use match cuts between the button and the arrival portal; show separate offers sharing one catalog page, not cloned products.",
    "camera": "Pull back from one workstation to a repeated row; hold the visual repetition. Start on guru's confidently mismatched eyes, then reveal the class and identical toolkits. Button close-up → portal arrival → wide listing crowded with new sellers.",
    "sound": "One toolkit click becomes a rhythmic sequence of identical clicks. Pointer tap, enthusiastic chicken cluck, synchronized pencil scratches. Mouse click, comic teleport pop, repeated at an accelerating but readable pace.",
    "overlay": "Standard tools. Repeatable work. Easier entry. / Learn the playbook. Become a reseller. / Click. Arrive. Compete. / One listing. More sellers.",
    "component": "P04.06",
    "seconds": 28,
    "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. One quail-operated marketplace workstation expands into a row of similar stations with scanners, repricing dials, checklists and shipment rails. New chicken operators receive matching toolkits. No counts, market-size graphics or charts. Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Derpy original white chicken guru with red comb, oversized glasses and headset sells a course to awkward chicken students. Large blank course board, identical scanner kits and checklists, blank enrollment receipts. Satirical, distinct from criminal birds; no named course or real person. Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Awkward chicken newcomer clicks a large blank signup button on a laptop; red comic teleport ring deposits it beside the helpful quail on one shared product listing. Additional separate offer slots await arriving chickens. No generated labels or price figures.",
    "notes": "This is a grouped summary of the restored V01 opening, not a separate invented film. See the linked individual shots for frame, sound and action details. Draft revision invalidates earlier approval.",
    "sceneKey": "classroom",
    "characters": [
      "CH01",
      "CH02"
    ],
    "shotIds": [
      "V01-S10",
      "V01-S11",
      "V01-S12"
    ],
    "sceneSequence": [
      "scale",
      "classroom",
      "signup",
      "listing"
    ]
  },
  {
    "id": "S05",
    "title": "Meet the flock—and distinguish the bad actors.",
    "kicker": "05 / DIFFERENT BIRDS, DIFFERENT BEHAVIOR",
    "narration": "Quick persona glances introduce the operators. A masked theft bird and a separate counterfeit character have their own clearly labeled stories, apart from ordinary resale.",
    "visual": "Separate theft-of-genuine-goods and counterfeit-making vignettes, followed by memorable persona poses for helpful, opportunistic, amateur and professional operators.",
    "action": "Keep theft and counterfeiting separate in staging, silhouette and label. Do not put masks on the helpful reseller or represent every anonymous seller as criminal. Give each persona a distinct silhouette, prop and two-word role. Keep the glances fast and memorable; deeper role explanations belong in V02 and the cast panel.",
    "camera": "Hard split or two short cuts between the loading-area theft and counterfeit bench; never merge the characters. Rapid eye-level portraits and freeze poses, ending on the entire shared listing.",
    "sound": "Stealthy carton scrape for theft; off-kilter stamping sound for counterfeiting. One distinct short sonic cue per silhouette, resolving into a common marketplace murmur.",
    "overlay": "Stolen genuine goods / Counterfeit goods / Different birds. Different incentives.",
    "component": "P02.03",
    "seconds": 18,
    "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Two separate comic panels: masked dark theft bird removes genuine generic cartons from loading dock; distinct angular counterfeit bird at a fake-goods stamping bench creates visibly off-model packages. Black-white-red, original fictional characters and brands, no real accused business. Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Persona-card lineup of original educational comic birds: helpful quail with parcels, derpy scanner chicken, amateur chicken with checklist, professional agency bird with headset; masked theft and angular counterfeit characters occupy clearly separated behavior cards. No text baked into art.",
    "notes": "This is a grouped summary of the restored V01 opening, not a separate invented film. See the linked individual shots for frame, sound and action details. Draft revision invalidates earlier approval.",
    "sceneKey": "faceoff",
    "characters": [
      "CH01",
      "CH02",
      "CH03A",
      "CH03B",
      "CH05"
    ],
    "shotIds": [
      "V01-S13",
      "V01-S14"
    ],
    "sceneSequence": [
      "theft",
      "counterfeit",
      "faceoff"
    ]
  },
  {
    "id": "S06",
    "title": "The price war reaches the local shelf.",
    "kicker": "06 / ONLINE COMPETITION, OFFLINE CONSEQUENCES",
    "narration": "Offer prices collide online. The story returns to the store as shoppers compare phone prices with shelf tags and retailers call the brand for answers.",
    "visual": "Crowded seller offers and repricers match-cut to phone versus shelf price comparison, a store-clerk call and the human brand's reaction.",
    "action": "Connect online price competition to the local retail relationship without asserting every product or retailer suffers the same effect. No unsourced loss totals.",
    "camera": "Quick listing close-up, then match the online tag to the physical shelf tag and hold the shopper comparison.",
    "sound": "Repricer ticks, phone notification, store bell and ringing desk phone.",
    "overlay": "Online competition. Offline consequences.",
    "component": "P03.04",
    "seconds": 11,
    "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Split comic scene: crowded seller offers with competing blank price tags; original local store where a shopper compares a phone with shelf tag and clerk calls the human brand team. Clear causal composition, no numerical losses or fake prices.",
    "notes": "This is a grouped summary of the restored V01 opening, not a separate invented film. See the linked individual shots for frame, sound and action details. Draft revision invalidates earlier approval.",
    "sceneKey": "retail-impact",
    "characters": [
      "CH02",
      "CH06"
    ],
    "shotIds": [
      "V01-S15"
    ],
    "sceneSequence": [
      "pricewar",
      "retail-impact"
    ]
  },
  {
    "id": "S07",
    "title": "Other models. Different relationships.",
    "kicker": "07 / FIRST PARTY, EXCLUSIVE OR AGENCY",
    "narration": "An enormous mechanized first-party bird, an exclusive reseller and a professional agency flock offer different ways to run the channel. The humans must compare the responsibilities.",
    "visual": "Amazon 1P mechanized bird, exclusive reseller gate and specialized agency flock each receive a separate reveal. Pattern/Luminize remain references; any AUM or contract-specific claim awaits evidence.",
    "action": "Explain Amazon 1P wholesale, exclusive resale and specialized services as alternatives. Keep any agency assets-under-management claim in the source drawer until its definition, period and source are verified.",
    "camera": "Three theatrical reveals with equal time; end on humans trying to compare the options.",
    "sound": "Heavy mechanical step, exclusive gate latch, coordinated agency headset clicks.",
    "overlay": "Amazon 1P / Exclusive reseller / Specialized agency",
    "component": "P02.04",
    "seconds": 12,
    "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Three original comic character stations: imposing mechanized first-party bird with one red mechanical eye, friendly reseller behind a single authorized gate, and polished professional agency flock with glasses, headsets and clipboards. Human brand team considers all three. No copied movie character, real logos, AUM figures or endorsements.",
    "notes": "This is a grouped summary of the restored V01 opening, not a separate invented film. See the linked individual shots for frame, sound and action details. Draft revision invalidates earlier approval.",
    "sceneKey": "alternatives",
    "characters": [
      "CH04",
      "CH01",
      "CH05",
      "CH06"
    ],
    "shotIds": [
      "V01-S16"
    ],
    "sceneSequence": [
      "amazon",
      "exclusive",
      "agency"
    ]
  },
  {
    "id": "S08",
    "title": "ReRoute puts the brand in the seller's seat.",
    "kicker": "08 / THE MARKETPLACE AUTOPILOT",
    "narration": "Back in the confused boardroom, a red-and-white robotic pigeon arrives. The brand gets an autopilot—and an invitation to understand the economics and explore retail orchestration.",
    "visual": "Return to the same human team; CH07 organizes the operating console. Close on the brand in control, with economics, product operations and future retail orchestration as the next chapters.",
    "action": "Restore the strong thesis: let the brand operate its online business with an autopilot. Keep the pigeon purposeful and expressive, with human oversight visible in the console. Close the introduction with the next chapters: marketplace economics first, operating system next, retail orchestration vision beyond. Do not end on a fictional product close-up.",
    "camera": "Boardroom reaction shot, then purposeful pigeon entrance and a stable over-shoulder view of the new console. Pull back from humans and pigeon to three connected chapter destinations; hold the CTA on a clean split composition.",
    "sound": "Earlier awkward room tone resolves into a crisp pigeon startup chirp and orderly interface clicks. Store bell motif returns with a confident resolved electronic note.",
    "overlay": "ReRoute / Marketplace Autopilot for legacy brands / Learn the economics. Meet the autopilot. Explore retail orchestration. / Learn more",
    "component": "P06.02",
    "seconds": 23,
    "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Same confused human boardroom, small red-and-white robotic pigeon gliding through doorway then organizing scattered tools into a calm operator console. Pigeon has white shell, red wing plates, black joints, red circular eye and short red beak. Human brand team takes controls; no fake dashboard data. Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Original comic closing tableau, human brand team and red-white robotic pigeon at center, three clear destinations: blank economics ledger, marketplace operating console and original retail store linked as a future node. Empty CTA area. No national network, partner claims, invented figures or generated text.",
    "notes": "This is a grouped summary of the restored V01 opening, not a separate invented film. See the linked individual shots for frame, sound and action details. Draft revision invalidates earlier approval.",
    "sceneKey": "reroute",
    "characters": [
      "CH06",
      "CH07"
    ],
    "shotIds": [
      "V01-S17",
      "V01-S18"
    ],
    "sceneSequence": [
      "boardroom",
      "reroute",
      "economics",
      "reroute",
      "retail-network"
    ]
  }
];

export const directions = {
  "cinematic": {
    "name": "The original retail-to-autopilot story",
    "premise": "Begin with the ReRoute cloud logo, physical store and confused human boardroom. Follow the original reseller-economy story into the brand-operated marketplace autopilot and the future retail network.",
    "technique": "Original educational comic film grammar: establishing shots, character reactions, spotlight entrances, work montages, signup teleport gags, quick persona portraits and clear business diagrams. Layered 2.5D staging may support individual scenes without replacing them.",
    "palette": {
      "background": "#090A0C",
      "paper": "#F4F1E9",
      "ink": "#191B1F",
      "accent": "#E42D38"
    },
    "composition": "Opening webpage: logo, personalized VC greeting and exact requested headline on the left; V01 video on the right; slogan Marketplace Autopilot for legacy brands. Film starts in clouds and the retail world. Keep the recurring human boardroom as the emotional anchor. The fictional SKU appears only as a later teaching example.",
    "characterLock": "CH01 helpful quail; CH02 derpy chicken with guru and amateur variants; CH03A masked theft bird; CH03B separate counterfeit character; CH04 imposing original mechanized first-party bird; CH05 professional agency flock; CH06 recurring human brand team; CH07 compact red-and-white robotic pigeon.",
    "motion": "Follow the 18 V01 shots in sequence. Give shoppers and checkout sound room, let confused human reactions land, make signup-to-listing teleportation literal, and keep theft distinct from counterfeit. Use quiet diagrams when explaining money. No lens or X-ray effect.",
    "implementation": [
      "Render per-shot draft SVG sketches from sceneKey and characters. Where sceneSequence exists, preserve the specified sub-beats within that shot.",
      "Keep the exact restored V01 narrative order; do not reuse generic product-stage art in place of clouds, retail, boardroom, projector, chart or window.",
      "Treat the eight master beats as grouped summaries of V01 shotIds, not a separate 84-second film. Their durations sum to the 165-second opening.",
      "Keep source and metric gates in the evidence drawer, and preserve the pie-chart scene with no numeric proportions until the chosen dataset is verified.",
      "Use semantic narration, captions, keyboard-operable playback and still frames; reduced motion preserves all scene meaning.",
      "Current sketches are local review artifacts. All revised videos are Draft; old approval hashes must be invalidated. No paid image or video generation is authorized by this revision."
    ],
    "productionAssets": [
      "Recurring human boardroom and retail store references.",
      "Separate original character sheets for all eight stable IDs, including distinct theft and counterfeit silhouettes.",
      "Cloud-logo plate, store exterior/interior, boardroom/projector/chart/window, spotlight quail, operating montage, course classroom and teleport-to-listing scenes.",
      "Exact UI and financial overlays composited separately after evidence and script approval."
    ],
    "accessibility": "Every scene has a readable narration/transcript, static poster, direct action control and reduced-motion state. Audio begins only after opt-in. No essential information depends on depth, color or animation.",
    "successCriteria": "The viewer recognizes the original retail/boardroom story, understands the helpful reseller before commoditization, remembers classes and teleporting entrants, distinguishes operating models and bad actors, and sees ReRoute put the brand in the operator seat.",
    "status": "Draft — original narrative restored"
  },
  "alternative": {
    "name": "Rejected: operating-system X-ray",
    "premise": "The user rejected this direction. Retained only as schema-compatible decision history; it must not be offered as an active treatment.",
    "technique": "Inactive. Do not implement or generate the red scanning lens, mask reveal or X-ray scenes.",
    "palette": {
      "background": "#090A0C",
      "paper": "#F4F1E9",
      "ink": "#191B1F",
      "accent": "#E42D38"
    },
    "composition": "No active composition; use the original restored story instead.",
    "characterLock": "Reuse the cinematic character and product references. Render the hidden operator systems as external tools, connectors and decisions rather than exposing anatomy, suggesting surveillance or turning an ordinary reseller into a villain.",
    "motion": "Disabled.",
    "implementation": [
      "Remove or disable the X-ray tab and its comparison CTA.",
      "Do not reinterpret the original narrative as a scanning-lens story.",
      "Retain rejection status only where decision history is useful."
    ],
    "sceneReveals": [],
    "productionAssets": [],
    "accessibility": "No active interface or animation for this rejected treatment.",
    "successCriteria": "The rejected direction is absent from the active review experience.",
    "status": "Rejected by user",
    "rejected": true
  }
};

export const videoStoryboards = [
  {
    "id": "V01",
    "page": "P01",
    "title": "Marketplace Management in Under 3 Minutes",
    "objective": "Restore the original animated introduction: familiar physical retail, the confused brand boardroom, the reseller's early contribution, commoditization and a multiplying flock, alternative operating models, then ReRoute's marketplace autopilot and retail vision.",
    "revision": "original-story-restored-r2",
    "approvalStatus": "Draft",
    "approvalNote": "Revised story; all earlier approvals are invalid. Current local sketches are for review, not approved production.",
    "shots": [
      {
        "sceneKey": "clouds",
        "characters": [],
        "title": "ReRoute above the clouds",
        "narration": "Your favorite brands know retail. Who runs their online sales? ReRoute starts where those brands started: the store.",
        "visual": "The official ReRoute logo appears in a bright opening between black-and-white clouds. A red route drops through the cloud layer toward a retail street below.",
        "action": "Open with the requested cloud logo, then begin the descent. The webpage around the player keeps logo and VC greeting on the left, video on the right.",
        "camera": "Wide cloud composition; gentle descending move, never a product close-up.",
        "sound": "Airy opening note; distant street ambience begins underneath.",
        "overlay": "ReRoute / Marketplace Autopilot for legacy brands",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Cloud opening with a clean empty center reserved for supplied ReRoute logo, red route descending toward a distant storefront. No invented logo. Airy contrast and clear film-title space.",
        "seconds": 6,
        "id": "V01-S01"
      },
      {
        "sceneKey": "store-exterior",
        "characters": [
          "CH06"
        ],
        "title": "Outside the retail store",
        "narration": "A storefront. A delivery truck. Customers walking in. For the brand, this is a business it understands.",
        "visual": "Establish the full exterior of a local retail store: awning, window, delivery truck and shoppers. Human brand people observe the familiar retail flow.",
        "action": "Give the store its own establishing shot before entering. Do not turn the scene into a fictional-product advertisement.",
        "camera": "Street-level three-quarter wide; move toward the entrance.",
        "sound": "Street ambience, truck door, footsteps and store bell.",
        "overlay": "The retail world",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Clear complete local-store exterior with awning, wide display window, delivery truck and human shoppers, no real store logos. Emphasize the place and familiar retail activity.",
        "seconds": 7,
        "id": "V01-S02"
      },
      {
        "sceneKey": "store-interior",
        "characters": [
          "CH06"
        ],
        "title": "Inside: shoppers and checkout",
        "narration": "Shoppers browse. Registers ring. Products move to checkout. The brand knows the rhythms of stores and replenishment.",
        "visual": "Interior shelves, shoppers inspecting ordinary unbranded goods, a clerk scanning a basket and a short checkout line. Product assortment establishes the brand's physical retail world.",
        "action": "Let checkout sounds carry the scene. Use several generic products, keeping the original retail setup central.",
        "camera": "Glide past a shelf to checkout; finish with a scanner flash matching the boardroom projector.",
        "sound": "Shopping murmur, basket wheel, barcode beep, register and receipt printer.",
        "overlay": "Products. Shelves. Customers.",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Retail interior, distinct shoppers at shelves and a cashier scanning a basket at checkout. Human figures, ordinary unbranded products, warm comic activity, clear aisle perspective. Make checkout visible.",
        "seconds": 8,
        "id": "V01-S03"
      },
      {
        "sceneKey": "boardroom",
        "characters": [
          "CH06"
        ],
        "title": "The confused brand boardroom",
        "narration": "The boardroom turns to online sales. The humans look confused: who's selling our products, and who runs that business?",
        "visual": "Cut to several human brand executives around a conference table. Their expressions shift from retail confidence to puzzled glances. A projector waits beside scattered online-sales printouts.",
        "action": "Make the confused humans a specific visual and emotional beat. They understand their retail business and are questioning the online operating model.",
        "camera": "Medium-wide boardroom composition; quick reaction cut between two humans.",
        "sound": "Retail ambience cuts to the projector fan and one awkward chair squeak.",
        "overlay": "Who's running our online sales?",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Human brand team around a boardroom table, visibly puzzled but capable, projector, loose blank marketplace printouts and empty presentation wall. Strong readable expressions and a small comic silence.",
        "seconds": 8,
        "id": "V01-S04"
      },
      {
        "sceneKey": "projector",
        "characters": [
          "CH06"
        ],
        "title": "Amazon. Walmart. eBay.",
        "narration": "Amazon. Walmart. eBay. The projector reveals seller accounts, pricing decisions, platform rules and unfamiliar fulfillment requirements.",
        "visual": "The boardroom projector displays Amazon, Walmart and eBay as three named marketplace destinations. Their account, listing, pricing and shipment icons crowd the slide while humans exchange uncertain looks.",
        "action": "Typeset marketplace names as factual references to the channels; avoid implying all platforms share identical catalog, offer or fulfillment mechanics.",
        "camera": "Over the humans' shoulders toward the projector screen, with one reaction insert.",
        "sound": "Projector click, three destination tones, then a soft confused human murmur.",
        "overlay": "Amazon · Walmart · eBay",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Boardroom projector lights a large screen divided into three destination regions for separately composited Amazon, Walmart and eBay names. Blank seller account, price and shipment shapes multiply on the screen; puzzled humans remain in foreground.",
        "seconds": 8,
        "id": "V01-S05"
      },
      {
        "sceneKey": "market-chart",
        "characters": [
          "CH06"
        ],
        "title": "Retail versus ecommerce",
        "narration": "The retail-versus-ecommerce chart reveals an opportunity. The humans still need an answer: who will operate this online business?",
        "visual": "The next projector slide is the requested retail/ecommerce pie-chart scene. In the draft sketch it is an uncalibrated category diagram with Retail and Ecommerce labels; numerical wedges await a consistent verified dataset.",
        "action": "Preserve the chart scene. Keep the conflicting supplied values and denominator questions in the source drawer; do not show numeric segment sizes or narrate unverified percentages.",
        "camera": "Square to projector for a readable chart, then hold the human reaction at the frame edge.",
        "sound": "Single slide click and a quiet room tone.",
        "overlay": "Retail / Ecommerce",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Boardroom presentation with a large uncalibrated circular category diagram and two blank legend regions. No measured wedge proportions, numeric values or market-size claims. Keep humans looking at the screen and room for later sourced chart typesetting.",
        "seconds": 9,
        "evidenceKeys": [
          "market-share",
          "market-values"
        ],
        "id": "V01-S06"
      },
      {
        "sceneKey": "window",
        "characters": [
          "CH06"
        ],
        "title": "Looking out for help",
        "narration": "They look out the window for help. A spotlight finds a friendly bird ready to take on the work.",
        "visual": "The human team turns away from the projector and looks through the boardroom window. Outside, a dark marketplace stage appears. A narrow white spotlight begins to find the helpful quail.",
        "action": "Give the window transition a full visual beat. It connects the humans' question to the first reseller rather than dropping a seller onto an unrelated product.",
        "camera": "Start behind humans at the window; push through the glass into the spotlight.",
        "sound": "Window latch, distant marketplace bustle and a soft spotlight switch.",
        "overlay": "Someone offers to handle it.",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Human brand team at a large boardroom window looking outward, beyond it a theatrical dark marketplace stage with a small emerging spotlight. No seller fully revealed yet; use clear window framing.",
        "seconds": 7,
        "id": "V01-S07"
      },
      {
        "sceneKey": "helpful-reseller",
        "characters": [
          "CH01",
          "CH06"
        ],
        "title": "The helpful quail steps forward",
        "narration": "The helpful quail offers to buy inventory, build listings, manage pricing and ship orders. The humans have a plan.",
        "visual": "The spotlight reveals CH01, the friendly rounded quail in a work apron. It presents a practical bundle: inventory cart, blank listing card, price tag and ready-to-ship parcel. Humans visibly relax.",
        "action": "Establish the reseller's useful original role, including taking inventory and operating the channel. Keep this character distinct from later guru, theft and counterfeit birds.",
        "camera": "Medium character reveal, then widen to show the human response and practical props.",
        "sound": "Friendly quail chirp, parcel tap and the first confident musical phrase.",
        "overlay": "The reseller builds the online business.",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Friendly gray quail in black work apron under a white spotlight, carrying a practical parcel and presenting listing, pricing and inventory props to the human brand team. Helpful expression, no villain imagery.",
        "seconds": 9,
        "id": "V01-S08"
      },
      {
        "sceneKey": "operations",
        "characters": [
          "CH01",
          "CH06"
        ],
        "title": "The early operating foundation",
        "narration": "The reseller builds the foundation: listings, pricing, inventory and fulfillment. The brand supplies the products and receives wholesale payment.",
        "visual": "A concise montage shows CH01 creating a listing, adjusting a price, receiving inventory and arranging fulfillment. A separate wholesale receipt travels back to the human brand. The first online order goes to the reseller's offer.",
        "action": "Explain the foundation before criticizing commoditization. Separate wholesale acquisition from marketplace order and settlement; no universal arrangement implied.",
        "camera": "Four linked workstations, one clean camera move across them; finish on the seller's order receipt.",
        "sound": "Keyboard taps, label printer, inventory scan, parcel belt.",
        "overlay": "Listings → pricing → inventory → fulfillment",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Four-station cutaway workshop run by helpful quail: blank listing workstation, price-tag console, organized inventory and shipment conveyor. Human brand supplies goods at one end; a blank wholesale receipt returns separately. Clear material and payment paths.",
        "seconds": 11,
        "id": "V01-S09"
      },
      {
        "sceneKey": "scale",
        "characters": [
          "CH01",
          "CH02"
        ],
        "title": "The model scales and the work standardizes",
        "narration": "The model scales. Software standardizes research, repricing and fulfillment. Specialist work becomes a playbook that other sellers can copy.",
        "visual": "The first workstation expands into a row of similar operations. Shared research tools, repricers and fulfillment workflows appear as standardized toolkits. The original quail remains visible as different birds acquire the same machinery.",
        "action": "Make scale and commoditization a distinct beat. The film depicts the mechanism of increasingly accessible tools, not an invented numerical industry timeline.",
        "camera": "Pull back from one workstation to a repeated row; hold the visual repetition.",
        "sound": "One toolkit click becomes a rhythmic sequence of identical clicks.",
        "overlay": "Standard tools. Repeatable work. Easier entry.",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. One quail-operated marketplace workstation expands into a row of similar stations with scanners, repricing dials, checklists and shipment rails. New chicken operators receive matching toolkits. No counts, market-size graphics or charts.",
        "seconds": 9,
        "evidenceKeys": [
          "reseller-scale"
        ],
        "id": "V01-S10"
      },
      {
        "sceneKey": "classroom",
        "characters": [
          "CH02"
        ],
        "title": "The derpy gurus sell the playbook",
        "narration": "Derpy guru chickens sell that playbook as a course. Students get the same toolkit, the same checklist and big ambitions.",
        "visual": "A derpy CH02 guru in oversized glasses or a headset presents an enormous course board. Several awkward chickens copy identical checklists. A course signup panel glows beside the instructor's stack of blank enrollment receipts.",
        "action": "Restore the course-selling layer as a central visual gag and commercial shift. The guru sells instruction; the students are newcomers rather than inherently dishonest actors.",
        "camera": "Start on guru's confidently mismatched eyes, then reveal the class and identical toolkits.",
        "sound": "Pointer tap, enthusiastic chicken cluck, synchronized pencil scratches.",
        "overlay": "Learn the playbook. Become a reseller.",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Derpy original white chicken guru with red comb, oversized glasses and headset sells a course to awkward chicken students. Large blank course board, identical scanner kits and checklists, blank enrollment receipts. Satirical, distinct from criminal birds; no named course or real person.",
        "seconds": 10,
        "id": "V01-S11"
      },
      {
        "sceneKey": "signup",
        "characters": [
          "CH02",
          "CH01"
        ],
        "title": "Click signup. Teleport onto the listing.",
        "narration": "Amateurs click signup and teleport onto the same listing. More birds, similar tools, the same products. Competition gets crowded.",
        "visual": "Close on an amateur chicken clicking Signup. A red teleport ring drops it directly onto the existing shared listing beside CH01. More clicks trigger short comic teleports, filling separate seller slots under the same product page.",
        "action": "Make the signup-to-teleport gag literal. Use match cuts between the button and the arrival portal; show separate offers sharing one catalog page, not cloned products.",
        "camera": "Button close-up → portal arrival → wide listing crowded with new sellers.",
        "sound": "Mouse click, comic teleport pop, repeated at an accelerating but readable pace.",
        "overlay": "Click. Arrive. Compete. / One listing. More sellers.",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Awkward chicken newcomer clicks a large blank signup button on a laptop; red comic teleport ring deposits it beside the helpful quail on one shared product listing. Additional separate offer slots await arriving chickens. No generated labels or price figures.",
        "seconds": 9,
        "sceneSequence": [
          "signup",
          "listing"
        ],
        "id": "V01-S12"
      },
      {
        "sceneKey": "theft",
        "characters": [
          "CH03A",
          "CH03B"
        ],
        "title": "Two different bad actors",
        "narration": "A masked bird steals genuine inventory. A separate counterfeit character makes fakes. These are distinct abuses, not ordinary resale.",
        "visual": "Two clearly separated vignettes: CH03A, a masked theft bird, sneaks genuine cartons from a loading area; CH03B, a differently shaped counterfeit bird, stamps imitations at a fake-product bench. Each then attempts to enter the marketplace.",
        "action": "Keep theft and counterfeiting separate in staging, silhouette and label. Do not put masks on the helpful reseller or represent every anonymous seller as criminal.",
        "camera": "Hard split or two short cuts between the loading-area theft and counterfeit bench; never merge the characters.",
        "sound": "Stealthy carton scrape for theft; off-kilter stamping sound for counterfeiting.",
        "overlay": "Stolen genuine goods / Counterfeit goods",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Two separate comic panels: masked dark theft bird removes genuine generic cartons from loading dock; distinct angular counterfeit bird at a fake-goods stamping bench creates visibly off-model packages. Black-white-red, original fictional characters and brands, no real accused business.",
        "seconds": 10,
        "sceneSequence": [
          "theft",
          "counterfeit"
        ],
        "id": "V01-S13"
      },
      {
        "sceneKey": "faceoff",
        "characters": [
          "CH01",
          "CH02",
          "CH03A",
          "CH03B",
          "CH05"
        ],
        "title": "Quick glances across the flock",
        "narration": "Quick introductions: helpful operator, price-gap hunter, course graduate, professional manager. Different personalities and incentives gather around one listing.",
        "visual": "Fast persona-style character cards: CH01 organized quail, CH02 scanner chicken, CH02 amateur/course variant, CH05 polished manager. Theft and counterfeit get distinct brief cards labeled by behavior, kept separate from legitimate models.",
        "action": "Give each persona a distinct silhouette, prop and two-word role. Keep the glances fast and memorable; deeper role explanations belong in V02 and the cast panel.",
        "camera": "Rapid eye-level portraits and freeze poses, ending on the entire shared listing.",
        "sound": "One distinct short sonic cue per silhouette, resolving into a common marketplace murmur.",
        "overlay": "Different birds. Different incentives.",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Persona-card lineup of original educational comic birds: helpful quail with parcels, derpy scanner chicken, amateur chicken with checklist, professional agency bird with headset; masked theft and angular counterfeit characters occupy clearly separated behavior cards. No text baked into art.",
        "seconds": 8,
        "id": "V01-S14"
      },
      {
        "sceneKey": "retail-impact",
        "characters": [
          "CH02",
          "CH06"
        ],
        "title": "The price war reaches the local shelf",
        "narration": "Prices collide online. Pressure reaches local retailers as shoppers compare offers and stores ask the brand what's happening.",
        "visual": "Competing offer tags jostle on the listing and repricers step downward. Cut to the original retail interior: a shopper compares a phone with a shelf tag; the clerk phones the brand; the boardroom receives the complaint.",
        "action": "Connect online price competition to the local retail relationship without asserting every product or retailer suffers the same effect. No unsourced loss totals.",
        "camera": "Quick listing close-up, then match the online tag to the physical shelf tag and hold the shopper comparison.",
        "sound": "Repricer ticks, phone notification, store bell and ringing desk phone.",
        "overlay": "Online competition. Offline consequences.",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Split comic scene: crowded seller offers with competing blank price tags; original local store where a shopper compares a phone with shelf tag and clerk calls the human brand team. Clear causal composition, no numerical losses or fake prices.",
        "seconds": 11,
        "sceneSequence": [
          "pricewar",
          "retail-impact"
        ],
        "evidenceKeys": [
          "retail-impact"
        ],
        "id": "V01-S15"
      },
      {
        "sceneKey": "alternatives",
        "characters": [
          "CH04",
          "CH01",
          "CH05",
          "CH06"
        ],
        "title": "The other operating models",
        "narration": "Alternatives appear: Amazon buys wholesale, one reseller gets exclusivity, or an agency manages operations. Each arrangement changes the relationship.",
        "visual": "Three distinct entrances: CH04, a large original Terminator-like mechanized first-party bird with one mechanical eye; CH01 behind an exclusive-reseller gate; CH05, a coordinated professional agency flock with headsets and clipboards. Pattern and Luminize appear only as named reference captions for agency discussion, not asserted clients or identical contracts.",
        "action": "Explain Amazon 1P wholesale, exclusive resale and specialized services as alternatives. Keep any agency assets-under-management claim in the source drawer until its definition, period and source are verified.",
        "camera": "Three theatrical reveals with equal time; end on humans trying to compare the options.",
        "sound": "Heavy mechanical step, exclusive gate latch, coordinated agency headset clicks.",
        "overlay": "Amazon 1P / Exclusive reseller / Specialized agency",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Three original comic character stations: imposing mechanized first-party bird with one red mechanical eye, friendly reseller behind a single authorized gate, and polished professional agency flock with glasses, headsets and clipboards. Human brand team considers all three. No copied movie character, real logos, AUM figures or endorsements.",
        "seconds": 12,
        "sceneSequence": [
          "amazon",
          "exclusive",
          "agency"
        ],
        "evidenceKeys": [
          "agency-aum",
          "agency-models"
        ],
        "id": "V01-S16"
      },
      {
        "sceneKey": "reroute",
        "characters": [
          "CH06",
          "CH07"
        ],
        "title": "Confused humans. Enter the autopilot.",
        "narration": "The humans are confused again. Then a red-and-white robotic pigeon arrives: give the brand an autopilot for marketplace operations.",
        "visual": "Return to the same boardroom and confused human faces. A small original red-and-white robotic pigeon glides in and assembles the scattered tools into one clear operating console. The humans move into the operator seats.",
        "action": "Restore the strong thesis: let the brand operate its online business with an autopilot. Keep the pigeon purposeful and expressive, with human oversight visible in the console.",
        "camera": "Boardroom reaction shot, then purposeful pigeon entrance and a stable over-shoulder view of the new console.",
        "sound": "Earlier awkward room tone resolves into a crisp pigeon startup chirp and orderly interface clicks.",
        "overlay": "ReRoute / Marketplace Autopilot for legacy brands",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Same confused human boardroom, small red-and-white robotic pigeon gliding through doorway then organizing scattered tools into a calm operator console. Pigeon has white shell, red wing plates, black joints, red circular eye and short red beak. Human brand team takes controls; no fake dashboard data.",
        "seconds": 12,
        "sceneSequence": [
          "boardroom",
          "reroute"
        ],
        "id": "V01-S17"
      },
      {
        "sceneKey": "retail-network",
        "characters": [
          "CH06",
          "CH07"
        ],
        "title": "Learn the economics. See the larger vision.",
        "narration": "ReRoute puts the brand in the seller's seat. Follow the economics, explore the operating system, and see where retail orchestration leads.",
        "visual": "The console briefly connects to an economics ledger, a marketplace workflow and the original retail store as a future fulfillment node. The film closes with ReRoute, the human brand team and an explicit Learn more CTA.",
        "action": "Close the introduction with the next chapters: marketplace economics first, operating system next, retail orchestration vision beyond. Do not end on a fictional product close-up.",
        "camera": "Pull back from humans and pigeon to three connected chapter destinations; hold the CTA on a clean split composition.",
        "sound": "Store bell motif returns with a confident resolved electronic note.",
        "overlay": "Learn the economics. Meet the autopilot. Explore retail orchestration. / Learn more",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Original comic closing tableau, human brand team and red-white robotic pigeon at center, three clear destinations: blank economics ledger, marketplace operating console and original retail store linked as a future node. Empty CTA area. No national network, partner claims, invented figures or generated text.",
        "seconds": 11,
        "sceneSequence": [
          "economics",
          "reroute",
          "retail-network"
        ],
        "id": "V01-S18"
      }
    ],
    "notes": "Original opening restored; this supersedes the generic fictional-product-first script. Target 165 seconds, 18 shots. Retail, the confused boardroom, projector, chart, window and helpful reseller precede the software/commoditization story. Guru classes and signup teleportation are mandatory. Theft and counterfeiting stay distinct. Amazon 1P, exclusive resale and specialized agencies remain distinct models. Source gates belong in the source drawer and production notes, not repeated voiceover disclaimers. Current numerical inputs are unresolved; see evidenceRequirements. Draft storyboard and review sketches only; no paid generation. Earlier approvals are invalid."
  },
  {
    "id": "V02",
    "page": "P02",
    "title": "The Marketplace Landscape",
    "objective": "Compare the operating spectrum: an unaware brand and anonymous open-market flock, an aware brand with an exclusive reseller, Amazon first-party wholesale, specialized agency management, and the brand operating directly with ReRoute.",
    "revision": "original-story-restored-r2",
    "approvalStatus": "Draft",
    "approvalNote": "Rewritten landscape spectrum; earlier approvals are invalid.",
    "shots": [
      {
        "sceneKey": "faceoff",
        "characters": [
          "CH06",
          "CH01",
          "CH02",
          "CH04",
          "CH05",
          "CH07"
        ],
        "title": "Place the brand on the spectrum",
        "narration": "Where does the brand sit? Start with what it knows about sellers, then ask who owns and operates the channel.",
        "visual": "The human brand team stands before a left-to-right marketplace landscape. Open-market flock, exclusive reseller, mechanized first-party bird, professional agency flock and ReRoute occupy distinct stations.",
        "action": "Introduce the spectrum as business arrangements, not a linear ranking of good and bad birds. Owner, operator and payment recipient are separate comparison fields.",
        "camera": "Wide frontal spectrum with one deliberate move from left to right.",
        "sound": "Five distinct short station cues, then a pause on the humans.",
        "overlay": "Marketplace landscape / Who knows? Who owns? Who operates?",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Human brand team before five distinct comic stations: anonymous ordinary birds, one exclusive quail, imposing mechanized bird, coordinated agency flock, red-white robotic pigeon beside humans. Keep model labels blank for typesetting.",
        "seconds": 10,
        "id": "V02-S01"
      },
      {
        "sceneKey": "listing",
        "characters": [
          "CH06",
          "CH01",
          "CH02"
        ],
        "title": "Unaware brand. Open marketplace.",
        "narration": "An unaware brand doesn't know who sells online. An anonymous flock competes on shared listings while the brand runs its stores.",
        "visual": "The humans face their familiar retail business while an ordinary, unnamed flock accumulates on shared listings behind them. Sellers use different offers and tools; anonymous faces are not masked criminals.",
        "action": "Show open-market visibility and operator separation. Avoid equating anonymous sellers with theft or counterfeiting.",
        "camera": "Foreground humans facing the store; reveal the listing and unnamed flock in the background.",
        "sound": "Retail checkout fades into overlapping seller clicks.",
        "overlay": "Unaware / Open-market sellers",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Human brand team looking toward a store while an unnamed flock of ordinary quails and chickens competes on one shared marketplace page behind them. Separate seller cards, no masks or criminal props. Show lack of brand visibility through composition.",
        "seconds": 10,
        "id": "V02-S02"
      },
      {
        "sceneKey": "exclusive",
        "characters": [
          "CH06",
          "CH01"
        ],
        "title": "Aware brand. Exclusive reseller.",
        "narration": "An aware brand appoints an exclusive reseller. That partner buys inventory and runs the channel, with responsibilities shaped by their agreement.",
        "visual": "The human team shakes hands with one helpful quail. A clear exclusive gate connects them to the designated offer; other marketplace activity remains outside the contract boundary.",
        "action": "Explain exclusivity as a contractual relationship, not automatic technical power to remove all other marketplace sellers.",
        "camera": "Medium handshake to a side view of the inventory and offer connection.",
        "sound": "Handshake cloth rustle and a single gate latch.",
        "overlay": "Aware / Exclusive reseller / One appointed operating partner",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Helpful quail and human team agree at an exclusive partner gate, with inventory moving to the quail and a designated offer beyond. Other distant seller cards remain outside agreement boundary. No false lock over an entire marketplace.",
        "seconds": 10,
        "id": "V02-S03"
      },
      {
        "sceneKey": "amazon",
        "characters": [
          "CH06",
          "CH04"
        ],
        "title": "Amazon becomes the retailer",
        "narration": "Amazon's first-party model buys wholesale and makes Amazon the retailer. The relationship and economics differ from a third-party seller account.",
        "visual": "CH04 enters as a towering original Terminator-like mechanized bird with one mechanical eye. The human passes inventory and receives a wholesale document; the bird takes the retailer position.",
        "action": "Distinguish wholesale invoicing, terms and deductions from third-party seller settlement. Keep the original visual joke without copying an existing film character.",
        "camera": "Low angle reveals size, then level side view clarifies the commercial exchange.",
        "sound": "Heavy mechanical step followed by an overly literal receipt-printer sound.",
        "overlay": "Amazon 1P / Amazon buys wholesale and acts as retailer",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Original imposing mechanized first-party bird with one red mechanical eye and heavy metal body accepts inventory from humans, issues a blank wholesale document and occupies retailer station. Comic literalness, not menace. No copied Terminator likeness or invented terms.",
        "seconds": 10,
        "id": "V02-S04"
      },
      {
        "sceneKey": "agency",
        "characters": [
          "CH06",
          "CH05"
        ],
        "title": "The professional operating flock",
        "narration": "Specialized operators manage marketplace work. Pattern and Luminize are reference points; the agreement defines ownership, operations, fees and who gets paid.",
        "visual": "CH05 is a polished flock with glasses, headsets, clipboards and coordinated operations stations. Pattern and Luminize appear as separately composited reference captions beside the model discussion, not customer or endorsement logos.",
        "action": "Show a service-management model while acknowledging that actual firms can offer resale or hybrid arrangements. Keep AUM and firm-specific contract claims in the source drawer.",
        "camera": "Medium professional flock reveal, then a wider view of brand and operator working together.",
        "sound": "Coordinated headset clicks and an efficient paper shuffle.",
        "overlay": "Specialized agency / Pattern · Luminize / Compare the contract",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Professional agency bird flock with glasses, headsets and clipboards runs coordinated research, pricing, inventory and support stations beside the human brand. Empty caption areas for named model references. No assets-under-management figures, firm logos or endorsement imagery.",
        "seconds": 10,
        "id": "V02-S05"
      },
      {
        "sceneKey": "reroute",
        "characters": [
          "CH06",
          "CH07"
        ],
        "title": "The brand takes the seller's seat",
        "narration": "ReRoute puts the brand in the operator's seat. The human keeps the business; the pigeon connects information, decisions and accountable work.",
        "visual": "The human team occupies the operator desk and owns the offer context. CH07, the compact red-and-white robotic pigeon, organizes signals and tasks beside them; the other models remain visible for comparison.",
        "action": "Position the direct model clearly. ReRoute supports brand operations rather than taking over every independent seller's actions. Continue to the listing and economics.",
        "camera": "End on an eye-level human-and-pigeon composition, with the complete spectrum behind.",
        "sound": "Clear pigeon chirp and one confident console click.",
        "overlay": "Brand direct / ReRoute / Marketplace Autopilot for legacy brands",
        "productionPrompt": "Original educational comic storyboard sketch, black, off-white and signal red, 16:9, expressive birds and human brand team, strong ink contours, restrained cyberpunk machinery. Keep text, logos, figures and UI as editable overlays; no baked text or invented data. Human brand team in seller operator seats with compact red-white robotic pigeon beside controls, separate signal proposal approval and task objects on desk. Other marketplace-model silhouettes sit behind for comparison. No live-state claims, figures or generated UI.",
        "seconds": 10,
        "id": "V02-S06"
      }
    ],
    "notes": "Original Marketplace Landscape spectrum restored. The open-market flock is anonymous, not criminal by default. Exclusivity is contractual and does not guarantee platform control. Amazon 1P differs from third-party seller settlement. Pattern and Luminize are named reference points for specialized operators, not asserted partners or proof that every contract is service-only. Any AUM claim needs a source, date and definition. This is a draft for review sketches; previous approvals are invalid."
  },
  {
    "id": "V03",
    "page": "P03",
    "title": "One Product, Many Offers",
    "objective": "Open a shared listing after the marketplace-landscape chapter and distinguish the brand, catalog content, competing seller offers and the order recipient.",
    "shots": [
      {
        "id": "V03-S01",
        "seconds": 10,
        "title": "The catalog layer",
        "narration": "This is our product: NORTHSTAR Field Soap. Its shared product page contains the catalog information shoppers use to understand the item.",
        "visual": "After the landscape introduction, open a concrete fictional NS-01 product page as a teaching example. The shared image, title and description form the catalog layer; the story is no longer being introduced through the carton.",
        "action": "Identify the catalog surface and persistent product identity. Mark the example as fictional and simplified.",
        "camera": "Frontal product close-up, slowly widen to reveal the full rear panel.",
        "sound": "Soft paper unfold and a single product tap.",
        "overlay": "Inside a listing / Shared catalog / Teaching example",
        "productionPrompt": "Original black-white-red comic diagram. Single plain soap carton centered within a blank product catalog page with empty image, title and description regions. Clear paper-like geometry, restrained ink, no real branding or generated text. Keep the product and empty page separate for typesetting.",
        "sceneKey": "listing",
        "characters": [
          "CH06"
        ]
      },
      {
        "id": "V03-S02",
        "seconds": 10,
        "title": "The offer layer",
        "narration": "Now separate offers from the catalog. Different sellers can offer the same item, each with its own price, inventory and delivery terms.",
        "visual": "Three offer plinths slide forward below the shared catalog: quail, chicken and human. Their blank price, stock and delivery fields align.",
        "action": "Reveal separate seller-specific fields without changing the product information.",
        "camera": "Small sideward move exposes the depth gap between catalog and offer layers, then returns toward frontal.",
        "sound": "Three restrained paper clicks with no competitive race cue.",
        "overlay": "Seller offers / Price · available inventory · delivery",
        "productionPrompt": "Original black-white-red educational comic, one blank product catalog behind three separate seller offer plinths. Friendly quail, white scanner chicken and recurring human appear beside their own empty fields. Same plain soap carton persists behind. Shallow cutaway depth, no letters, prices or marketplace logos.",
        "sceneKey": "listing",
        "characters": [
          "CH01",
          "CH02",
          "CH06"
        ]
      },
      {
        "id": "V03-S03",
        "seconds": 10,
        "title": "Make the seller visible",
        "narration": "Choose an offer and watch its seller details change. The packaging carries the brand, but the selected seller is a separate identity.",
        "visual": "The selected offer gains a red outline. Its seller portrait, delivery card and price field update together; the product title does not move.",
        "action": "In the web, let the viewer choose an offer and announce the selected seller in text. Do not hide the seller behind the product brand.",
        "camera": "Lock the overall layout. Use a modest crop on seller details, then restore the full page.",
        "sound": "A single selection click and a subtle outline pulse.",
        "overlay": "Brand on the product ≠ seller on the offer / Selected seller: [name]",
        "productionPrompt": "Original comic product-page illustration, black white red. Recurring plain carton fixed on rear catalog, one of three seller offer panels selected by clear red outline. Distinct seller portraits and blank fields remain readable in shape. No typography, amounts or logos; leave overlays to the compositor.",
        "sceneKey": "listing",
        "characters": [
          "CH01",
          "CH02",
          "CH06"
        ]
      },
      {
        "id": "V03-S04",
        "seconds": 10,
        "title": "Follow this specific order",
        "narration": "The order goes to the selected offer. Watch which bird receives it: the product's brand and the seller running the transaction are different roles.",
        "visual": "A white order token travels from the example purchase control to the selected offer. Unselected offers stay visible but inactive.",
        "action": "Require Simulate purchase after selection. Preserve the selected seller when moving to the economics chapter.",
        "camera": "Static page view with one clear token movement. Hold the destination seller afterward.",
        "sound": "Soft order stamp on arrival; no real checkout or payment sound.",
        "overlay": "Simulated order → selected offer / No real purchase",
        "productionPrompt": "Original black-white-red diagram scene. A white order disc with red rim travels along one clear path from a blank purchase control to one highlighted seller plinth under a shared product page. Other offers remain visible but subdued. No numbers, text, logos or actual checkout interface.",
        "sceneKey": "listing",
        "characters": [
          "CH01",
          "CH02"
        ]
      },
      {
        "id": "V03-S05",
        "seconds": 10,
        "title": "Competition sits beneath the product",
        "narration": "Shared tools can attract similar sellers to this page. Their offers compete on price and other terms while the product stays unchanged.",
        "visual": "Two course-graduate chickens bring matching tools to new offer slots. A steady carton anchors the frame as the seller row becomes busier.",
        "action": "Connect the course-and-tool story to listing mechanics. Avoid suggesting that price alone controls order selection.",
        "camera": "Fixed product panel, lateral expansion of the offer row. Keep the row legible rather than piling illegible cards.",
        "sound": "Familiar toolkit click motif returns twice, then stops.",
        "overlay": "Same product. Competing offers. / Price is one offer attribute.",
        "productionPrompt": "Original black-white-red comic, fixed soap carton and blank shared product page. Two new white chicken sellers arrive with matching scanner and checklist kits, joining distinct seller plinths below. Preserve clear separation and readable silhouettes, no generated prices, chart claims, company logos or text.",
        "sceneKey": "signup",
        "characters": [
          "CH02"
        ]
      },
      {
        "id": "V03-S06",
        "seconds": 10,
        "title": "The order leads to the ledger",
        "narration": "Now follow the seller's payment. Separate what the brand received upstream from the marketplace proceeds and the work needed to operate this sale.",
        "visual": "The selected seller keeps the order token as the page transforms into two empty ledger lanes labeled earlier and later in composition.",
        "action": "Transition to economics with seller context intact; do not infer brand proceeds from a retail arbitrage purchase.",
        "camera": "Match the order token's position as the listing becomes a side-on ledger set.",
        "sound": "One page turn; pulse slows to create room for the explanation.",
        "overlay": "Earlier: inventory acquisition / Later: marketplace settlement / Follow the money",
        "productionPrompt": "Original comic transition plate, black off-white red. Highlighted seller and white order token remain fixed while a blank product page unfolds into two separated horizontal ledger lanes. Recurring human and soap carton at the earlier lane. No numbers, currencies or written labels; keep panels empty for exact overlays.",
        "sceneKey": "economics",
        "characters": [
          "CH01",
          "CH06"
        ]
      }
    ],
    "notes": "The original retail-and-boardroom story is established by V01; this chapter now uses a fictional product only as a local listing example. Shared catalog content and seller offers are distinct. Explicit offer selection teaches the order recipient and does not model every marketplace's ranking algorithm. No Featured Offer share is equated with sales share.",
    "revision": "original-story-restored-r2",
    "approvalStatus": "Draft",
    "approvalNote": "Revised original-story continuity; all previous approvals are invalid."
  },
  {
    "id": "V04",
    "page": "P04",
    "title": "Who Gets Paid, and What Is the Work Worth?",
    "objective": "Follow the brand's upstream wholesale payment and the seller's later marketplace proceeds, then reveal the standardized tools, course-selling playbooks and brand-operated alternative.",
    "shots": [
      {
        "id": "V04-S01",
        "seconds": 10,
        "title": "The first payment happened earlier",
        "narration": "Before the customer order, our reseller pays the brand sixty dollars per unit. The reseller now owns and manages that inventory.",
        "visual": "The human hands the carton to the quail on an upper lane. An exact $60 receipt moves back to the human; the lower lane stays empty.",
        "action": "Label this as an illustrative wholesale arrangement and keep the acquisition event separate from marketplace settlement.",
        "camera": "Locked side view on the earlier lane. Hold the transfer and receipt together.",
        "sound": "One carton slide and one quiet transaction click.",
        "overlay": "ILLUSTRATIVE USD / UNIT / Earlier: reseller pays brand $60 / Reseller owns inventory",
        "productionPrompt": "Original black-white-red comic ledger scene. Recurring human transfers plain soap carton to helpful gray quail on an upper horizontal rail; a blank receipt returns toward human. Lower rail remains empty. Nearly orthographic, clean negative space. No text, dollar signs, amounts or logos; exact economics added later.",
        "sceneKey": "economics",
        "characters": [
          "CH01",
          "CH06"
        ]
      },
      {
        "id": "V04-S02",
        "seconds": 10,
        "title": "The later settlement is different",
        "narration": "Later, the customer pays one hundred dollars. Channel costs reduce the seller's proceeds; its earlier inventory purchase is a separate expense.",
        "visual": "The lower lane carries the $100 teaching example through three modeled channel-cost stations totaling $28. Net channel proceeds resolve to $72, with the earlier $60 acquisition shown separately; not every channel cost is presented as marketplace-withheld.",
        "action": "Reveal all modeled categories: $15 referral, $8 fulfillment/inbound/storage and $5 returns/ads/software/operations. Show $12 reseller remainder before overhead and taxes.",
        "camera": "Static side view of both lanes; use moving token highlights, not traveling text.",
        "sound": "Three low deduction ticks and a subdued settlement click.",
        "overlay": "$100 − $15 − $8 − $5 = $72 / Less $60 acquisition = $12 / Illustrative; before reseller overhead and taxes",
        "productionPrompt": "Original black-white-red comic diagram. Two separate payment lanes, lower lane with customer silhouette, neutral marketplace gateway, three blank cost panels and quail seller. Earlier acquisition receipt remains above. Exact amounts will be composited. No generated lettering, symbols, money shower or profit chart; clean flat reading angle.",
        "sceneKey": "economics",
        "characters": [
          "CH01",
          "CH06"
        ]
      },
      {
        "id": "V04-S03",
        "seconds": 10,
        "title": "A repeatable operating system",
        "narration": "Research, pricing, inventory and shipment work support that seller. Standard tools can make parts of the process easier for competitors to reproduce.",
        "visual": "The seller's ledger panel opens to show the scanner, calculator, inventory gauge and shipment conveyor. A second toolkit assembles alongside the first.",
        "action": "Connect the economic spread to actual operational work. Show what is repeatable without denying capital, inventory risk or expertise.",
        "camera": "Short controlled reveal behind the seller; settle on the two toolkits.",
        "sound": "Familiar scanner chirp and two matching assembly clicks.",
        "overlay": "The work behind the proceeds / Research · pricing · inventory · shipments",
        "productionPrompt": "Original black-white-red comic cutaway. Helpful quail beside blank ledger, behind it a precise scanner, calculator, inventory gauge and shipment conveyor. A matching toolkit appears beside a second original bird. Clean operational mechanism, no text, software logos or claims that the tools remove all work.",
        "sceneKey": "operations",
        "characters": [
          "CH01",
          "CH02"
        ]
      },
      {
        "id": "V04-S04",
        "seconds": 10,
        "title": "Classes multiply the playbook",
        "narration": "The guru chicken packages a course. More sellers copy its workflow, reach the same listings and compete for the same economic opportunity.",
        "visual": "The course instructor stamps matching checklists. Graduates appear at the NS-01 offer rail; a modeled spread band tightens as blank price tags move.",
        "action": "Explicitly connect course-selling and easy-to-copy tools to entry and price competition. Label the sequence as an illustrative dynamic, not measured industry history.",
        "camera": "One left-to-right sequence from class to toolkits to shared listing; stop on the tightened band.",
        "sound": "Checklist stamps repeat, followed by one quiet repricer tick.",
        "overlay": "Tools + classes → copied workflows → crowded listings → price competition / Illustrative dynamic",
        "productionPrompt": "Original comic black-white-red storyboard tableau. Generic guru chicken with oversized glasses hands identical blank checklists to student birds; next station shows them using matching scanners at one shared product listing. A narrow blank band suggests reduced room after costs. No real personalities, text, numbers, logos or fraud imagery.",
        "sceneKey": "classroom",
        "characters": [
          "CH02"
        ]
      },
      {
        "id": "V04-S05",
        "seconds": 10,
        "title": "Compare a brand-operated model",
        "narration": "Compare the brand operating directly with wholesale: channel proceeds, acquisition costs and responsibilities move to different places. The ledger makes that tradeoff visible.",
        "visual": "The human takes the seller position in a parallel model. The $60 wholesale and $72 direct columns stay side by side with all included costs visible.",
        "action": "Show the exact $12/$60 = 20% modeled proceeds difference as an optional detail; never call it profit margin or promised uplift.",
        "camera": "Frontal locked comparison with no parallax; leave time to read the shared assumptions.",
        "sound": "Two neutral ledger taps, with no celebratory gain cue.",
        "overlay": "$60 wholesale vs $72 direct channel proceeds / Illustrative USD per unit / Before identical product costs and corporate overhead",
        "productionPrompt": "Original black-white-red comic comparison environment. Human brand operator occupies seller desk in one of two equal blank ledger panels; helpful quail remains in the wholesale panel. Same plain soap carton anchors both. Flat readable composition, no generated figures, profit arrows or text; exact model labels composited later.",
        "sceneKey": "economics",
        "characters": [
          "CH01",
          "CH06"
        ]
      },
      {
        "id": "V04-S06",
        "seconds": 10,
        "title": "The decision is about responsibility",
        "narration": "Direct operation still carries costs, working capital and inventory exposure. Can the brand run the required work with effective software and oversight?",
        "visual": "The human examines a balanced set of tools, inventory boxes and approval controls. The curtain silhouette from the reveal chapter sits behind the system.",
        "action": "Lead to the tools reveal while keeping the tradeoffs visible. Do not label wholesale discounts as a universal management fee.",
        "camera": "Slow push to the tool system, holding the human and risk/oversight objects in frame.",
        "sound": "A measured mechanical click and a short silence before the reveal.",
        "overlay": "Software supports the work. The operating responsibility remains. / Look behind the curtain",
        "productionPrompt": "Original black-white-red comic. Recurring human considers a compact tool rail, inventory cartons, blank capital ledger and clear approval console. Helpful quail stands aside with neutral friendly expression. Dark stage panels hint at the next reveal. No text, currencies, logos, guaranteed gains or villain imagery.",
        "sceneKey": "reroute",
        "characters": [
          "CH06",
          "CH07"
        ]
      }
    ],
    "notes": "Use the exact illustrative USD-per-unit model already defined in content.js, not a universal 25% cost claim. The cost table retains $100 less $15/$8/$5 = $72, versus $60 wholesale; $12/$60 is a modeled 20% difference in proceeds, not measured performance or profit margin. Source and assumption detail belongs in the drawer and ledger, not repetitive voiceover disclaimers. Tools/classes/commoditization remains a central causal sequence.",
    "revision": "original-story-restored-r2",
    "approvalStatus": "Draft",
    "approvalNote": "Revised original-story continuity; all previous approvals are invalid."
  },
  {
    "id": "V05",
    "page": "P06",
    "title": "Meet Your Marketplace Autopilot",
    "objective": "Make the original ReRoute reveal concrete: the red-and-white pigeon turns fragmented marketplace tools into a brand-operated Locate, Sell and Control workflow.",
    "shots": [
      {
        "id": "V05-S01",
        "seconds": 10,
        "title": "Step behind the performance",
        "narration": "Behind the confident seller sits software and operating routines. Part of the advantage can be turning information into useful business action.",
        "visual": "The quail steps aside and the mechanism opens: research signals feed a decision desk, inventory plan and shipment rail.",
        "action": "Use the original stage reveal: seller steps aside and the operating tools become visible. X-ray is rejected; do not use a scan mask or diagnostic-lens treatment.",
        "camera": "Hold center axis while the system reveals, then one small push to its operator station.",
        "sound": "Curtain rail or scan hum according to treatment, followed by one purposeful click.",
        "overlay": "Insight → decision → execution",
        "productionPrompt": "Original black-white-red comic reveal. Friendly quail steps aside to show demand lens, pricing calculator, inventory bins and shipment rail feeding a blank operator console. Restrained cyberpunk mechanisms, clean separable layers, no text or logos. Provide both surface silhouette and exposed-system composition if making the X-ray treatment.",
        "sceneKey": "operations",
        "characters": [
          "CH01",
          "CH06"
        ]
      },
      {
        "id": "V05-S02",
        "seconds": 10,
        "title": "The brand asks for the controls",
        "narration": "Give those capabilities to the brand. ReRoute is building a marketplace autopilot: a red-and-white robotic pigeon connecting the operator with practical, reviewable workflows.",
        "visual": "The human approaches the console; the small red-and-white robotic pigeon wakes beside it and offers a blank proposal card.",
        "action": "Introduce ReRoute as the brand's operating concept, with capability status pending verification.",
        "camera": "Medium human-and-pigeon composition, moving only enough to reveal the proposal surface.",
        "sound": "Single friendly startup chirp; keep the human central in the audio narration.",
        "overlay": "Built by resellers. Built for retail. / Marketplace Autopilot for legacy brands",
        "productionPrompt": "Original comic in black, off-white and red. Recurring human in rolled-sleeve jacket approaches a console with compact robotic pigeon: white shell, red wings, black joints, red circular eye, short red beak. Pigeon offers a blank proposal card, human is the operator. No logos, text or fictitious interface data.",
        "sceneKey": "reroute",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V05-S03",
        "seconds": 10,
        "title": "Locate the opportunity",
        "narration": "Locate means finding products and seller activity, then identifying work worth investigating. A signal starts a review; it is not a decision.",
        "visual": "A controlled scanner identifies NS-01 among marketplace offers. It creates an evidence card with empty source, time and assumption fields for exact UI overlays.",
        "action": "Show a specific product-and-offer finding with a reviewable source. Mark unknown data unavailable rather than filling gaps.",
        "camera": "Top-down lens movement, then lock the evidence card as it opens.",
        "sound": "One scanner tick and a soft card-placement sound.",
        "overlay": "LOCATE / Product → seller activity → reviewable signal",
        "productionPrompt": "Original black-white-red comic operational diagram. A precise red scanner locates recurring soap carton among three blank seller offers, then produces an empty evidence card with three simple regions. Small robotic pigeon at edge, generous negative space. No metrics, source text, logos or invented market data.",
        "sceneKey": "listing",
        "characters": [
          "CH07"
        ]
      },
      {
        "id": "V05-S04",
        "seconds": 10,
        "title": "Prepare the sale",
        "narration": "Sell means preparing offers and inventory work. Recommendations expose assumptions, required inputs and dependencies before the operator decides what should be submitted.",
        "visual": "The product offer, inventory plan and inbound shipment preparation become separate linked objects. A missing input keeps one dependency visibly open.",
        "action": "Emphasize preparation before submission. A missing input must remain an explicit dependency, not be silently invented.",
        "camera": "Side-on object rail; small focus shift from offer to inventory plan to shipment preparation.",
        "sound": "Two linked clicks followed by a neutral pause at the unresolved dependency.",
        "overlay": "SELL / Offer + inventory plan + shipment preparation / Review inputs and dependencies",
        "productionPrompt": "Original black-white-red comic. Three distinct blank objects on a clean rail: seller offer, inventory planning tray and shipment preparation box. One connector remains visibly open to show a needed input. Human and small robotic pigeon inspect the rail together. No generated labels, quantities, fake confirmations or logos.",
        "sceneKey": "shipment",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V05-S05",
        "seconds": 10,
        "title": "Control the brand's own work",
        "narration": "Control means tracking the brand's tasks, exceptions and shipment states. It does not mean controlling every seller or removing responsibility for oversight.",
        "visual": "The human sees a task board with distinct open, review and submitted regions. Other seller cards stay outside the control boundary.",
        "action": "Make scope clear: the brand's authorized work and activity history. Do not imply power over competing sellers.",
        "camera": "Static interface framing, with a clear visual boundary around the brand's workspace.",
        "sound": "Soft task tick and a quiet exception notification, no alarm.",
        "overlay": "CONTROL / Brand tasks · exceptions · activity history",
        "productionPrompt": "Original black-white-red comic environment. Human operator and compact pigeon beside a blank task board with distinct state columns inside a clear workspace boundary. Separate seller cards remain beyond the boundary. Calm readable layout, no text, numerical dashboards, promises or logos.",
        "sceneKey": "dashboard",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V05-S06",
        "seconds": 10,
        "title": "A visible chain of action",
        "narration": "The chain is visible: signal, proposal, review or rules, submission, then confirmation. Next, enter the workspace and turn a question into work.",
        "visual": "Five separate objects connect in sequence. The proposal opens into the actual local dashboard frame, with the human and pigeon at its edges.",
        "action": "Lead into the guided simulation without implying every stage is implemented or live. Keep confirmation distinct from submission.",
        "camera": "Track across five stable objects, then match the proposal rectangle to the dashboard view.",
        "sound": "Five soft, distinct clicks with the last held for the next scene.",
        "overlay": "Signal → proposal → review/rules → submission → confirmation / Enter the workspace",
        "productionPrompt": "Original black-white-red comic transition. Five distinct blank workflow objects arranged left to right, ending in a clean empty dashboard rectangle. Human and small robotic pigeon at the edges, precise connector lines. No written statuses, metrics or generated UI; reserve the rectangle for the real local simulation.",
        "sceneKey": "dashboard",
        "characters": [
          "CH06",
          "CH07"
        ]
      }
    ],
    "notes": "Restored autopilot thesis follows the confused-boardroom pigeon entrance in V01. Keep brand-direct ambition clear and the human operator visible. Specific current capability evidence and status live in the source drawer. Control concerns the brand's authorized work, not other sellers. X-ray direction rejected.",
    "revision": "original-story-restored-r2",
    "approvalStatus": "Draft",
    "approvalNote": "Revised original-story continuity; all previous approvals are invalid."
  },
  {
    "id": "V06",
    "page": "P07",
    "title": "A brand request becomes an operating workflow",
    "objective": "Show one continuous NS-01 workflow in a Muse-like conversational workspace paired with an operational dashboard: stock question, editable supply-chain forecast, approved replenishment proposal, shipment draft, acceptance-gated labels and accountable task tracking.",
    "shots": [
      {
        "id": "V06-S01",
        "seconds": 10,
        "title": "Ask what needs stock",
        "narration": "The brand asks ReRoute what needs stock. Beside the conversation, the dashboard highlights NS-01, its current inventory position and the forecast.",
        "visual": "Establish one persistent workspace: a narrow conversation column with CH07, the red-and-white robotic pigeon, beside the human's request; a larger dashboard shows inventory, forecast, shipment and task panels. NS-01 is selected across the board. The stock question highlights its current inventory and projected coverage without replacing the dashboard with chat. The shared fixture begins with 40 units physically on hand; this physical quantity remains unchanged throughout the video.",
        "action": "Enter the same fictional NS-01 scenario used throughout this video. Ask 'What needs stock?' and select the flagged product. Preserve its SKU, inventory fixture and forecast context across the following five shots. Keep a discreet simulation label on the workspace.",
        "camera": "Brief over-shoulder introduction of CH06 at the desk, then lock front-on to a legible workspace. Keep the conversation column around one-third of the frame and the operational dashboard around two-thirds.",
        "sound": "One message tick and a soft inventory-card highlight; the pigeon gives a restrained acknowledgment chirp.",
        "overlay": "What needs stock? / NS-01 / Conversation + operating dashboard",
        "productionPrompt": "Original black, off-white and signal-red comic product-demo frame. CH06 human brand operator at desk; CH07 compact red-white robotic pigeon with white shell, red wing plates, black joints, red circular eye and short red beak beside a narrow conversation column. Large adjacent blank dashboard regions for inventory, forecast, shipment and tasks. Keep all four panels visible and reserve exact text, charts and values for local UI compositing. No generated metrics or chat-only composition.",
        "sceneKey": "dashboard",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V06-S02",
        "seconds": 10,
        "title": "Edit the supply-chain forecast",
        "narration": "Update demand and lead-time assumptions. ReRoute compares the old and revised forecasts, showing how those edits change the replenishment need.",
        "visual": "The same chat thread records the brand's forecast update request while the dashboard expands a supply-chain forecast panel. Editable demand, supplier lead-time and buffer assumptions sit beside a before/after chart. A muted Original curve and red Updated curve share the same labeled axes, horizon and units. Inventory coverage and replenishment recommendation update together for NS-01. In the shared fixture, daily demand changes from 4 to 6 units over the same 20-day horizon: 80 becomes 120 forecast units, with a 20-unit safety buffer.",
        "action": "Show the human editing explicit assumptions and applying the update. Preserve the original inputs and forecast, display the revised inputs and recalculated forecast side by side, and record the revision. Use a reproducible illustrative fixture; do not present an unexplained curve as measured production data. Show demand 4/day → 6/day, a 20-day planning horizon and safety stock of 20; keep the horizon and units identical between curves. Lead-time/horizon controls are inspectable assumptions rather than an unexplained simultaneous change.",
        "camera": "Keep the chat column anchored. Crop the film gently toward the forecast and assumption controls, retaining enough inventory context to explain the change. Hold both forecasts still for comparison.",
        "sound": "Two light input clicks, one apply-update click and a subtle chart-update tone.",
        "overlay": "Original forecast → updated forecast / Demand · lead time · buffer",
        "productionPrompt": "Original black-white-red comic workspace frame, same CH06 and CH07 beside persistent conversation column. Main dashboard has a broad blank forecast plot region, adjacent editable-assumptions panel and smaller inventory card. Reserve matching original/updated plot geometry, axes, inputs and numbers for accurate local SVG or UI composition. Pigeon stays at chat edge; no invented curve values, decorative analytics or baked labels.",
        "sceneKey": "forecast",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V06-S03",
        "seconds": 10,
        "title": "Review and approve replenishment",
        "narration": "The forecast becomes a replenishment proposal. Review its quantity, timing and dependencies, then approve the plan that will drive the shipment.",
        "visual": "A replenishment proposal opens beside the updated NS-01 forecast. The proposal shows the same SKU, proposed quantity, target timing, inventory position, task owner and dependencies. The human inspects the calculation and selects Approve. The state changes from Proposed to Approved while the updated forecast remains visible and the chat summarizes the approved work. The updated recommendation is 120 forecast units + 20 safety units − 40 on hand = 100 units to replenish.",
        "action": "Create the proposal from the revised forecast and preserve its forecast-version reference. Let the human review quantity, timing, ownership and dependencies before approval. Approval authorizes this proposed work; it does not create a label, prove shipment acceptance or change inventory to received. The approved quantity is 100 units, preserving the 120 + 20 − 40 calculation and the original physical stock of 40.",
        "camera": "Stable side-by-side forecast and proposal view. In the film, shift emphasis from the calculation to the approval control, then hold the Approved state and audit entry together.",
        "sound": "A soft proposal-card placement, review clicks and one distinct approval click.",
        "overlay": "Updated forecast → replenishment proposal / Review → approve",
        "productionPrompt": "Original black-white-red comic product workspace. Persistent narrow chat and small red-white pigeon; main area split between a blank updated-forecast panel and a large structured replenishment proposal with empty quantity, timing, owner and dependency regions. CH06 reviews a clearly separated approval control. Exact values, statuses, chart and activity entry will be composited from the illustrative UI; no generated confirmation text.",
        "sceneKey": "forecast",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V06-S04",
        "seconds": 10,
        "title": "Create the shipment and its tasks",
        "narration": "A shipment draft appears with assigned tasks and carton details. Review it, submit it, and wait for acceptance before requesting labels.",
        "visual": "The approved plan creates shipment draft RR-NS01-001 in the same dashboard. Its NS-01 line item, carton plan, origin/destination placeholders, owner and linked tasks are visible. The task panel includes carton details, review shipment and prepare labels. The human reviews the draft and explicitly simulates submission; status becomes Submitted, awaiting acceptance. Both label controls remain disabled. The draft contains 100 units across five cartons of 20; use RR-NS01-001 consistently for the shipment and linked tasks.",
        "action": "Create one shipment draft from the approved proposal, linked back to its forecast and approval. Review the shipment fields and dependencies, then use the local simulated submission transition. Preserve separate Draft, Submitted and Accepted states. Carrier and carton label retrieval must remain unavailable in Draft and Submitted; show the acceptance dependency rather than returning labels early.",
        "camera": "Keep the chat-and-dashboard shell stable. Emphasize the shipment object and adjacent task list, then show Submitted awaiting acceptance alongside disabled label controls.",
        "sound": "A shipment-object creation tick, task assignment clicks and a subdued submission sound distinct from approval.",
        "overlay": "RR-NS01-001 / Draft → Submitted / Labels await acceptance",
        "productionPrompt": "Original black-white-red comic workspace with same human and robotic pigeon. Main area contains a large blank shipment object, NS-01 line-item region, carton-plan grid and adjacent task list. Two label-preview controls appear visibly disabled until later acceptance. Exact shipment ID, fields, states, controls and task labels are composed locally; no real addresses, barcodes, carrier identifiers or generated data.",
        "sceneKey": "shipment",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V06-S05",
        "seconds": 10,
        "title": "Retrieve labels for the accepted shipment",
        "narration": "Once accepted, retrieve the shipment's carrier and carton labels. Every preview stays linked to that shipment and the next packing task.",
        "visual": "A distinct simulated acceptance event moves RR-NS01-001 from Submitted to Accepted. Only then do Get carrier label and Get carton labels become available. The brand requests the labels in the persistent chat; the dashboard reveals two separate preview types linked to that shipment, its carton references and NS-01. The task rail records Labels ready, leaving Pack cartons as pending. The carton-label set covers those same five cartons; the carrier-label preview remains a distinct document type.",
        "action": "Make the acceptance event explicit before enabling retrieval. Generate or retrieve only safe demonstration label assets in the local simulation, and tie carrier/carton previews and downloads to RR-NS01-001. Keep preview artifacts non-operational and visibly sample-marked. Acceptance and label availability do not imply carrier pickup, delivery or inventory receipt.",
        "camera": "Hold shipment ID and Accepted status in the same view as the enabled label controls. Then enlarge the two preview panels while retaining shipment and carton references; keep the pigeon in the conversation column.",
        "sound": "One acceptance notification, two quiet document-retrieval sounds and a restrained label-preview click; no delivery chime.",
        "overlay": "Accepted → labels available / Carrier label + carton labels / Linked to RR-NS01-001",
        "productionPrompt": "Original black-white-red comic product workspace. Persistent chat with compact red-white pigeon; main dashboard shows accepted-shipment header region and two distinct empty document preview cards for carrier and carton labels. Reserve shipment/carton references and clearly non-operational sample label graphics for deterministic local composition. No invented scannable barcode, live address, shipping purchase, delivery checkmark or generated text.",
        "sceneKey": "labels",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V06-S06",
        "seconds": 10,
        "title": "Track the whole operating workflow",
        "narration": "Forecasts, inventory, shipment status and tasks stay connected. The audit log records each decision; receiving remains a later stage awaiting confirmation.",
        "visual": "Pull back within the same workspace to a dashboard overview: original/updated forecast history, unchanged physical on-hand inventory, RR-NS01-001 accepted with labels ready, and a task board with owners and dependencies. The audit log lists forecast edited, proposal approved, shipment drafted, submission sent, acceptance recorded and labels retrieved. Pack cartons, dispatch and receiving remain pending unless separately evidenced. The pigeon sits beside the completed conversation. The final cards retain 40 physically on hand and 100 planned inbound units; physical handoff, dispatch and receiving remain pending.",
        "action": "Keep every object linked to the same NS-01 plan and shipment. Show completed software actions separately from pending physical work, and preserve the audit trail across the workflow. Provide replay/reset for the local demonstration; do not increment on-hand inventory or show Received/Delivered from approval, acceptance or label retrieval.",
        "camera": "Slow return from label detail to the full dashboard. Hold the task board, shipment state, inventory card and activity log together for the final frame; do not leave this video for a separate retail-network scene.",
        "sound": "Soft task-update ticks and a quiet resolved pigeon acknowledgment; leave room to read the final dashboard.",
        "overlay": "Forecast + inventory + shipment + tasks / One connected activity trail",
        "productionPrompt": "Original black-white-red comic final product frame. Same human operator, narrow persistent conversation with red-white pigeon, and a rich dashboard of separate forecast-history, inventory, shipment, task-board and audit-log regions. Distinct task columns and connecting object references; leave exact states and records for local rendering. No delivered inventory, upward performance claim, imaginary completed physical shipment or generated metrics.",
        "sceneKey": "tasks",
        "characters": [
          "CH06",
          "CH07"
        ]
      }
    ],
    "notes": "One continuous product video, one fictional SKU NS-01 and shipment RR-NS01-001. Use a Muse-like relationship between conversation and editable work objects: the robot/chat column stays visible beside a substantial operating dashboard, never as the sole screen. Required flow: stock question → editable old/updated supply-chain forecast → replenishment review/approval → shipment draft and tasks → simulated submission → separate simulated acceptance → carrier/carton label retrieval → dashboard/task/audit tracking. Labels are unavailable before acceptance and always reference the same shipment/cartons. All depicted product behavior is a proposed local simulation pending founder verification of actual capabilities; keep a discreet simulation label and production/source note, not repeated disclaimers in the voiceover. Use deterministic sample UI and non-operational label artifacts; do not imply a real carrier purchase, live marketplace action, pickup, delivery or inventory receipt. Actual on-hand inventory does not increase merely because a proposal, shipment or label state advances. No image generation or paid assets. Shared local fixture: 40 units on hand; demand 4/day → 6/day; 20-day demand 80 → 120; safety buffer 20; replenishment 120 + 20 − 40 = 100 units; five cartons × 20; shipment RR-NS01-001. These are demonstration inputs, not verified customer metrics.",
    "revision": "v06-product-workflow-r3",
    "approvalStatus": "Draft",
    "approvalNote": "V06 has been rewritten as one product workflow; prior V06 approval is invalid. Other video records remain unchanged."
  },
  {
    "id": "V07",
    "page": "P08",
    "title": "From Marketplace Work to Retail Orchestration",
    "objective": "Return to the original retail store and explain how a marketplace autopilot could expand into coordinating eligible fulfillment across participating retail locations.",
    "shots": [
      {
        "id": "V07-S01",
        "seconds": 10,
        "title": "Start with useful work",
        "narration": "Return to the store where the story began. Useful marketplace work is the starting point; connecting those operations opens a larger retail opportunity.",
        "visual": "Return to the same retail-store exterior and interior introduced in V01, then reveal the human's marketplace operating objects beside the store. This connects the larger vision to the original retail world.",
        "action": "Begin with the wedge and its concrete workflow, still labeled as a product concept unless verified.",
        "camera": "Close view of three work objects, then a small pullback reveals the desk boundary.",
        "sound": "Three familiar soft operational clicks, no grand infrastructure swell.",
        "overlay": "Start with marketplace work. Build toward retail orchestration.",
        "productionPrompt": "Original black-white-red comic. Recurring human and compact pigeon at desk with three blank operational objects: product signal card, reviewed task and activity receipt. Same soap carton nearby. Restrained machinery, no network map yet, no generated text, performance metrics or logos.",
        "sceneKey": "store-exterior",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V07-S02",
        "seconds": 10,
        "title": "Connect operational information",
        "narration": "The vision connects online demand with participating retail locations. Inventory and workflow information help determine where an order could be picked and shipped.",
        "visual": "Inventory tray, task state and order token connect to a small central router. Nearby warehouse and store silhouettes remain potential nodes.",
        "action": "Reveal the future vision label before network expansion. Show required information as inputs, not existing integrations.",
        "camera": "Measured top-down pullback from desk to tabletop map.",
        "sound": "Low connecting pulse with three distinct input clicks.",
        "overlay": "Online demand → participating retail locations",
        "productionPrompt": "Original comic black-white-red tabletop map. Blank inventory tray, task object and white order token connect to a central router, with modest warehouse and store silhouettes at edge. Few clean lines, no globe-scale network, no brand logos or data labels. Preserve negative space for a persistent vision badge.",
        "sceneKey": "retail-network",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V07-S03",
        "seconds": 10,
        "title": "Eligibility comes before routing",
        "narration": "Nearby is not enough. Participation, inventory, picking capacity, cost and delivery requirements all need to fit before a location becomes eligible.",
        "visual": "A nearby store remains gated. Five eligibility checks appear in the fixed companion panel; a different node has all required conditions for the example.",
        "action": "Inspect a node and show each required input. Keep participation and capacity explicit rather than assuming all stores can ship.",
        "camera": "Lock map; focus on one node at a time with a stable eligibility panel.",
        "sound": "Neutral inspection ticks; use a soft closed-gate sound for the ineligible store.",
        "overlay": "Participation · inventory · pick capacity · cost · delivery / Nearby does not guarantee eligible",
        "productionPrompt": "Original black-white-red comic map. Central router and two modest stores, nearer store with simple closed gate, farther store with clear available path. Five empty eligibility indicator shapes in an adjacent fixed panel. No text, inventory counts, distances, real brands or promise of fulfillment.",
        "sceneKey": "retail-network",
        "characters": [
          "CH07"
        ]
      },
      {
        "id": "V07-S04",
        "seconds": 10,
        "title": "Route one illustrative order",
        "narration": "Compare the eligible routes. One store has the right inventory and capacity; another cannot take this order. The chosen path follows those operating constraints.",
        "visual": "The white order token moves along one approved illustrative route. The unavailable node stays visible with its reason in the actual web panel.",
        "action": "Choose an eligible node using the existing simulation and exact values. Do not promise the cheapest or fastest route absent modeled evidence.",
        "camera": "Static map, one token movement; finish with selected node and eligibility details visible together.",
        "sound": "A single route-selection click and soft token arrival.",
        "overlay": "Inventory + capacity + participation → eligible route",
        "productionPrompt": "Original black-white-red comic. White order token with red rim follows one deliberate route from central router to a modest participating store; another node stays gated. Clean tabletop composition and empty companion panel for exact simulated details. No delivery celebration, logos, generated labels or unverified scale.",
        "sceneKey": "retail-network",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V07-S05",
        "seconds": 10,
        "title": "A network depends on real agreements",
        "narration": "Behind each route are participation, reliable inventory and a working process. The network becomes useful when those pieces connect to an actual customer order.",
        "visual": "The route separates into three dependency objects: participation agreement, inventory source and operating procedure. None is disguised as a completed customer logo wall.",
        "action": "Make the dependencies legible and carry the future-vision badge through the entire shot.",
        "camera": "Frontal diagram of three dependencies below the map; no expansion into an unsupported nationwide footprint.",
        "sound": "Three measured clicks, with an open musical ending to signal work ahead.",
        "overlay": "Connect the operating pieces.",
        "productionPrompt": "Original black-white-red comic system diagram. A modest possible retail route rests above three separate blank dependency objects: agreement sheet, inventory source tray and operating checklist. Human and small pigeon inspect them. No signatures, real logos, completion checkmarks, text or national-scale map.",
        "sceneKey": "retail-network",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V07-S06",
        "seconds": 10,
        "title": "Connect the vision to milestones",
        "narration": "Marketplace commerce first, retail orchestration next. A useful operating system can become the layer connecting brands, online demand and the retail infrastructure already around us.",
        "visual": "The network resolves into three empty evidence and milestone panels; the human and pigeon return beside the opening storefront.",
        "action": "Continue to P09 for founder-approved evidence and raise details, preserving explicit current-versus-future status.",
        "camera": "Slow return to the opening storefront position, then a still closing frame with space for the next chapter.",
        "sound": "Opening shop bell motif and one resolved low electronic note.",
        "overlay": "Marketplace commerce first. Retail orchestration next.",
        "productionPrompt": "Original black-white-red comic closing frame. Recurring storefront, human brand operator and small robotic pigeon beside three clean empty evidence panels. A few route lines recede in background. No invented traction, partner logos, numerical targets or text; leave room for exact founder-approved overlays.",
        "sceneKey": "evidence",
        "characters": [
          "CH06",
          "CH07"
        ]
      }
    ],
    "notes": "Retail orchestration is future vision and the map is illustrative; retain that status in the map legend/source drawer without repeating release caveats in voiceover. Return to the original store, not a newly invented product-first network. Location eligibility includes participation, inventory, capacity, cost and delivery. No unverified network density, 20:1 ratio, store partners or delivery advantage.",
    "revision": "original-story-restored-r2",
    "approvalStatus": "Draft",
    "approvalNote": "Revised original-story continuity; all previous approvals are invalid."
  },
  {
    "id": "V08",
    "page": "P09",
    "title": "Build the Next Layer With Us",
    "objective": "Close the original thesis with a product walkthrough, evidence slots for actual customer outcomes, founder-provided $3M raise and a direct invitation to meet.",
    "shots": [
      {
        "id": "V08-S01",
        "seconds": 10,
        "title": "The thesis in one frame",
        "narration": "Your favorite retail brands should be able to operate their online business. ReRoute brings the marketplace autopilot to that ambition, with retail orchestration beyond.",
        "visual": "The human and pigeon stand at the operating console. A small future routing map sits behind, visually subordinate to the present product concept.",
        "action": "Restate the wedge and future direction with explicit concept/vision status until verified proof is available.",
        "camera": "Stable human-scale composition; small push toward the console, not the map.",
        "sound": "Calm reprise of the main operational pulse.",
        "overlay": "Marketplace commerce first. Retail orchestration next.",
        "productionPrompt": "Original black-white-red comic. Recurring human and compact robotic pigeon beside a clear operator console, modest possible store network behind at smaller scale. Product work is foreground, future map secondary. No text, live-status badges, metrics, partner logos or claims of deployment.",
        "sceneKey": "reroute",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V08-S02",
        "seconds": 10,
        "title": "Show the product evidence",
        "narration": "Follow a question into a recommendation, a decision and a task. The product's purpose is practical: making marketplace work visible, manageable and accountable.",
        "visual": "A founder-approved product capture occupies the center, framed by date, scope and live/pilot/concept fields. Until supplied, the review board states evidence required.",
        "action": "Insert only verified product footage. Keep the local simulation visibly illustrative if it remains the available asset; never relabel it as live proof.",
        "camera": "Locked evidence frame, no motion obscuring status or source.",
        "sound": "Quiet page turn and a neutral evidence-card click.",
        "overlay": "Product walkthrough / From question to accountable work",
        "productionPrompt": "Create only an original black-white-red comic framing plate with a large blank central evidence window and three small blank metadata regions beneath. Human and pigeon remain unobtrusive at the edge. No generated product screens, traction charts, text, statistics or invented proof.",
        "sceneKey": "dashboard",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V08-S03",
        "seconds": 10,
        "title": "Let verified outcomes speak",
        "narration": "For a brand, the question is what changes in the business: clearer operations, better-informed decisions and outcomes that can be traced to the work.",
        "visual": "Three restrained evidence cards reserve space for a real customer example, measured outcome and supporting source; no logo or statistic is filled speculatively.",
        "action": "Populate only with founder-approved, sourced evidence. Leave missing proof explicitly unavailable in the review version; revise final narration to match the evidence supplied.",
        "camera": "Still card layout, with a deliberate pause on the source/period region.",
        "sound": "One soft card placement per verified item; silence for unavailable material.",
        "overlay": "Customer outcomes / The work. The result. The evidence.",
        "productionPrompt": "Original black-white-red editorial framing plate. Three clean empty evidence cards with ample metadata space, human operator holding a blank source folder, compact pigeon nearby. No customer logos, testimonials, charts, percentages, text or implied successful contracts.",
        "sceneKey": "evidence",
        "characters": [
          "CH06"
        ]
      },
      {
        "id": "V08-S04",
        "seconds": 10,
        "title": "What the raise is intended to advance",
        "narration": "ReRoute is raising three million dollars to advance automation, repeatable brand onboarding and the path toward a retail pilot. Each stage should earn the next.",
        "visual": "The founder-provided $3M raise sits above a three-stage rail: automation, repeatable onboarding and retail pilot. No invented allocations or deadlines appear.",
        "action": "Use the founder-provided raise amount. Require approved targets, allocation and timing before adding more specific funding claims.",
        "camera": "Frontal three-stage composition; a single measured highlight connects the stages.",
        "sound": "Three grounded clicks, avoiding financial jackpot cues.",
        "overlay": "Raising $3M / Automation → repeatable onboarding → retail pilot",
        "productionPrompt": "Original black-white-red comic milestone rail with three blank stations: precise workflow mechanism, repeatable welcome doorway and modest retail pilot store. Large clean blank region above for exact raise amount. No generated numbers, dates, percentages, company logos or completed-milestone checkmarks.",
        "sceneKey": "raise",
        "characters": [
          "CH06",
          "CH07"
        ]
      },
      {
        "id": "V08-S05",
        "seconds": 10,
        "title": "Make the team case with evidence",
        "narration": "Built by resellers means understanding the daily work. Built for retail means putting that operating knowledge into the hands of the brands behind the products.",
        "visual": "Founder footage or approved portraits replace stand-in figures. A concrete operations artifact and a real product artifact support the biography instead of generic claims.",
        "action": "Use only approved names, biographies, photographs and execution evidence. Leave the human brand character separate from the founder's identity.",
        "camera": "Simple eye-level portrait framing, then one cut to the approved work artifact.",
        "sound": "Room for founder voice; music lowers and stays unobtrusive.",
        "overlay": "Built by resellers. Built for retail.",
        "productionPrompt": "Original black-white-red editorial frame for future founder footage, with a large empty portrait region and two empty supporting-artifact regions. Minimal comic mechanical border only. Do not invent a founder's face, identity, biography, resume, company logos or text.",
        "sceneKey": "evidence",
        "characters": [
          "CH06"
        ]
      },
      {
        "id": "V08-S06",
        "seconds": 10,
        "title": "A concrete invitation",
        "narration": "Meet the founder, see the product and examine the next milestones. Help build the operating layer between the brands people know and their online business.",
        "visual": "The human and pigeon close the story beside the NS-01 carton. A clean founder-walkthrough CTA sits with the approved contact route and supporting materials.",
        "action": "Use an approved working booking URL when supplied. Until then, show the required production input rather than a fake booked-meeting confirmation.",
        "camera": "Still final composition with generous reading space; keep the CTA stable through the end hold.",
        "sound": "One quiet resolved note and space for the spoken invitation.",
        "overlay": "Book a founder walkthrough",
        "productionPrompt": "Original black-white-red comic final frame. Recurring human brand operator, compact red-white robotic pigeon and plain soap carton together beside a large clean blank CTA area. Warm confident posture, restrained route line returns to storefront silhouette. No text, contact details, QR codes, investor logos or invented booking confirmation.",
        "sceneKey": "reroute",
        "characters": [
          "CH06",
          "CH07"
        ]
      }
    ],
    "notes": "Investor-facing narration restores the thesis and invitation; source/production gates stay here and in the evidence drawer. Before release, replace proof slots with real dated product evidence, approved customer outcomes and authorized team materials. Do not fill them with invented traction, logos or testimonials. $3M is founder-provided; milestone targets, allocations and dates need approval. Keep a real booking route before publishing. Draft revision invalidates prior approvals.",
    "revision": "original-story-restored-r2",
    "approvalStatus": "Draft",
    "approvalNote": "Revised original-story continuity; all previous approvals are invalid."
  }
];
