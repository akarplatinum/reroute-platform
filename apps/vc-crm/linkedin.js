// Normalizes the `linkedin` field on partner records.
//
// Research passes sometimes dropped whatever profile URL they could find into
// `linkedin` — Crunchbase, vcsheet, NFX Signal, Wikipedia, a personal site — or
// just the bare handle. The UI renders that field as a link labelled "LinkedIn",
// so anything non-LinkedIn showed up as a LinkedIn link that went elsewhere.
//
// normalize() keeps `linkedin` strictly LinkedIn: bare handles are expanded,
// LinkedIn URLs are canonicalized, and a non-LinkedIn URL is either swapped for
// a verified profile from data/linkedin_overrides.json or moved to `profile_url`
// (rendered under its own host name) so the source isn't lost.
const fs = require("fs");
const path = require("path");

const OVERRIDES = (() => {
  try {
    const o = JSON.parse(fs.readFileSync(path.join(__dirname, "data", "linkedin_overrides.json"), "utf8"));
    delete o._comment;
    return o;
  } catch (_) { return {}; }
})();

const isLinkedIn = (u) => /^https?:\/\/([a-z0-9-]+\.)*linkedin\.com\//i.test(u);

// uk.linkedin.com/in/foo?trk=… → https://www.linkedin.com/in/foo
// The path is left exactly as-is (trailing slash included) so already-good links
// don't churn; only the scheme, the country subdomain and tracking params move.
function canonical(u) {
  const m = u.match(/^https?:\/\/(?:[a-z0-9-]+\.)*linkedin\.com(\/[^?#]*)/i);
  if (!m) return u;
  return "https://www.linkedin.com" + m[1];
}

// Same story for `twitter_x`: most rows hold a full URL, but 90 held a bare
// handle ("@zchelseaz", "peteflint") which the UI dropped straight into href=,
// producing a relative link that resolves against the CRM's own origin.
function normalizeX(value) {
  const raw = (value || "").trim();
  if (!raw) return "";
  if (/^https?:\/\//i.test(raw)) return raw.replace(/^http:/i, "https:");
  const handle = raw.replace(/^@+/, "").replace(/\/+$/, "");
  return /^[A-Za-z0-9_]{1,15}$/.test(handle) ? "https://x.com/" + handle : raw;
}

// Returns { linkedin, profile_url } — profile_url is "" unless a non-LinkedIn
// URL had to be set aside.
function normalize(value, name) {
  const raw = (value || "").trim();

  // A hand-verified override wins over ANYTHING stored, including an existing LinkedIn URL.
  //
  // This used to sit below the isLinkedIn early-return, which meant the overrides file could rescue
  // a Crunchbase link but could not correct a *wrong* LinkedIn one. That is the failure mode that
  // actually survives review: a wrong-person profile renders as a perfectly normal working link and
  // only shows itself when someone clicks through and finds a stranger. Found in the wild —
  // `/in/amewborn` was stored for Brian Long, and amewborn is a person who once posted *about* him.
  //
  // Safe to promote: measured 2026-08-02, all 45 entries either already match what is stored (41)
  // or fill an empty field (1). Zero disagree, so this reorders nothing that exists today.
  const verified = OVERRIDES[name];
  // ...but only when it actually disagrees. Without this, an override written with a trailing slash
  // rewrites every already-correct link just to add one, burying the two real corrections in 30
  // lines of cosmetic churn and making the diff impossible to review.
  const samePerson = (a, b) =>
    canonical(a || "").replace(/\/+$/, "").toLowerCase() === canonical(b || "").replace(/\/+$/, "").toLowerCase();
  if (verified && !(raw && samePerson(raw, verified)))
    return { linkedin: canonical(verified), profile_url: raw && !isLinkedIn(raw) ? raw : "" };

  if (!raw) return { linkedin: "", profile_url: "" };

  if (isLinkedIn(raw)) return { linkedin: canonical(raw), profile_url: "" };

  // Bare handle ("rexwoodbury") or path fragment ("in/rexwoodbury").
  if (!/^https?:\/\//i.test(raw) && !raw.includes(".")) {
    const handle = raw.replace(/^\/?(in\/)?/i, "").replace(/\/+$/, "");
    if (handle) return { linkedin: "https://www.linkedin.com/in/" + handle, profile_url: "" };
  }

  // No override and not a LinkedIn URL: keep the source under its own host rather than rendering it
  // as a "LinkedIn" link that goes to Crunchbase.
  return { linkedin: "", profile_url: raw };
}

// Applies the normalizers in place to a partner object ({name, linkedin, …}).
function fixPartner(p) {
  if (!p || typeof p !== "object") return false;
  let changed = false;
  if (typeof p.linkedin === "string") {
    const { linkedin, profile_url } = normalize(p.linkedin, p.name);
    if (linkedin !== p.linkedin || profile_url) {
      p.linkedin = linkedin;
      if (profile_url) p.profile_url = profile_url;
      else if (p.profile_url === "") delete p.profile_url;
      changed = true;
    }
  }
  if (typeof p.twitter_x === "string") {
    const x = normalizeX(p.twitter_x);
    if (x !== p.twitter_x) { p.twitter_x = x; changed = true; }
  }
  return changed;
}

module.exports = { normalize, normalizeX, fixPartner, isLinkedIn, OVERRIDES };
