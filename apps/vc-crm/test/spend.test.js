// What the Bedrock swap costs, and what stops it.
//
// Three things in callModel are worth pinning down, because all three fail
// silently rather than loudly:
//
//   1. The SigV4 signature. A wrong one is a 403 with no hint which of the
//      eight steps was wrong, so it is checked against a signature computed
//      independently, with the clock pinned so the result is reproducible.
//   2. The price table. It is what the cap is enforced against, so a typo in a
//      rate does not break anything visibly — it just moves the ceiling.
//   3. The JSON fallback. Bedrock has no structured outputs, so every schema
//      caller now depends on the model returning parseable JSON and on the
//      fence being stripped when it does not obey.
const fs = require("fs");
const REPO = require("path").join(__dirname, "..") + "/";

const src = fs.readFileSync(REPO + "src/worker.js", "utf8").replace("export default", "const _u =");
const wk = new Function(
  `${src}\nreturn { signV4, usdOf, priceOf, modelId, modelError, stripFence, schemaInstruction, spendMonth, familyOf, isProfileId, ADAPTIVE_THINKING, NO_EFFORT, SMALL_MODEL };`
)();

let fails = 0;
const eq = (name, got, want) => {
  const ok = got === want;
  console.log((ok ? "PASS  " : "FAIL  ") + name + (ok ? "" : `\n      got ${JSON.stringify(got)}\n     want ${JSON.stringify(want)}`));
  if (!ok) fails++;
};
const near = (name, got, want) => eq(name, Math.abs(got - want) < 1e-9, true);

// ---- 1. SigV4 ----
// Expected values come from an independent implementation of the documented
// algorithm, not from this one. Pinning the clock is what makes them stable:
// signV4 stamps x-amz-date from new Date(), and the date is inside the scope
// string and the signing key, so an unpinned run signs differently every time.
const RealDate = Date;
function withClock(stamp, fn) {
  const iso = `${stamp.slice(0, 4)}-${stamp.slice(4, 6)}-${stamp.slice(6, 8)}T${stamp.slice(9, 11)}:${stamp.slice(11, 13)}:${stamp.slice(13, 15)}.000Z`;
  globalThis.Date = class extends RealDate {
    constructor(...a) {
      a.length ? super(...a) : super(iso);
    }
  };
  return Promise.resolve(fn()).finally(() => {
    globalThis.Date = RealDate;
  });
}

const CREDS = { keyId: "AKIDEXAMPLE", secret: "wJalrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY" };

(async () => {
  await withClock("20150830T123600Z", async () => {
    const h = await wk.signV4({
      ...CREDS,
      region: "us-east-1",
      service: "bedrock-mantle",
      host: "bedrock-mantle.us-east-1.api.aws",
      path: "/anthropic/v1/messages",
      body: JSON.stringify({ model: "anthropic.claude-opus-5" }),
    });
    eq(
      "a long-term-credential signature matches the reference",
      h.authorization,
      "AWS4-HMAC-SHA256 Credential=AKIDEXAMPLE/20150830/us-east-1/bedrock-mantle/aws4_request, " +
        "SignedHeaders=content-type;host;x-amz-date, " +
        "Signature=84659d905337910f71a43db3c041604c62ce815a2c67355750bd943ef3f39a61"
    );
    eq("the date header is the one that was signed", h["x-amz-date"], "20150830T123600Z");
    eq("no session-token header without a session token", "x-amz-security-token" in h, false);
  });

  // A session token changes SignedHeaders, so it changes the signature: the
  // case that breaks if someone signs with SSO credentials and forgets to
  // include the token in the canonical headers.
  await withClock("20260821T170000Z", async () => {
    const h = await wk.signV4({
      ...CREDS,
      token: "FQoGZXIvYXdzEBYaD",
      region: "us-west-2",
      service: "bedrock-mantle",
      host: "bedrock-mantle.us-west-2.api.aws",
      path: "/anthropic/v1/messages",
      // Non-ASCII on purpose: the payload hash is over UTF-8 bytes, and a body
      // hashed as anything else signs correctly and is rejected on arrival.
      body: JSON.stringify({ a: "é unicode — dash" }),
    });
    eq(
      "a temporary-credential signature matches the reference",
      h.authorization,
      "AWS4-HMAC-SHA256 Credential=AKIDEXAMPLE/20260821/us-west-2/bedrock-mantle/aws4_request, " +
        "SignedHeaders=content-type;host;x-amz-date;x-amz-security-token, " +
        "Signature=4e8f7a42588fdda01b724a1c18bd2449d7dc64a914d279afdea758f65995701f"
    );
    eq("the session token is sent as well as signed", h["x-amz-security-token"], "FQoGZXIvYXdzEBYaD");
  });

  // ---- 2. the price table ----
  // One intro: the system prompt read from cache, the fund block fresh, and a
  // short email plus its thinking. This is the number the $100 cap divides.
  const intro = { input_tokens: 340, cache_read_input_tokens: 4896, output_tokens: 800 };
  near("an intro on Opus 5 costs about 2.4 cents", wk.usdOf("anthropic.claude-opus-5", intro), 0.024148);
  near("the same intro on Sonnet 5 costs about 1 cent", wk.usdOf("anthropic.claude-sonnet-5", intro), 0.0096592);

  // Uncached, the same call is roughly double — which is the whole argument for
  // the cache_control breakpoint on the system block.
  const uncached = { input_tokens: 5236, output_tokens: 800 };
  near("without the cache it is about 4.6 cents", wk.usdOf("anthropic.claude-opus-5", uncached), 0.04618);

  // The write is charged once per run, not per call, so it has to be priced
  // separately from a read or the first call looks like a cache failure.
  near(
    "a cache write is 1.25x input, not 0.1x",
    wk.usdOf("anthropic.claude-opus-5", { cache_creation_input_tokens: 4896 }),
    0.0306
  );

  near("a model with no rate is priced as Opus 5 rather than free", wk.usdOf("anthropic.claude-unknown", intro), 0.024148);
  near("missing usage fields count as zero", wk.usdOf("anthropic.claude-opus-5", {}), 0);
  eq("the anthropic. prefix does not change the rate", wk.priceOf("anthropic.claude-haiku-4-5").out, 5);

  // 904 funds is the whole list in data/vcs.json — the run this was sized for.
  const run = wk.usdOf("anthropic.claude-opus-5", intro) * 904;
  eq("the full 904-fund run lands well inside the $100 cap", run < 100, true);
  console.log(`      (904 intros on Opus 5, cached: $${run.toFixed(2)})`);

  // ---- 3. model id and errors ----
  // The default is a cross-region inference profile, not a bare mantle id,
  // because bedrock-mantle answers 403 for every model on this account.
  eq("the default model is an inference profile id", wk.modelId({}), "us.anthropic.claude-opus-4-6-v1");
  eq(
    "BEDROCK_MODEL_ID overrides it, for a differently-entitled account",
    wk.modelId({ BEDROCK_MODEL_ID: "anthropic.claude-opus-4-8" }),
    "anthropic.claude-opus-4-8"
  );

  // The transport is chosen from the id's shape and nothing else, so these two
  // predicates are the whole routing decision. Getting either wrong signs for
  // the wrong service and returns a 403 that reads exactly like a dead key.
  eq("a region-prefixed id routes to bedrock-runtime", wk.isProfileId("us.anthropic.claude-opus-4-6-v1"), true);
  eq("a bare id routes to mantle", wk.isProfileId("anthropic.claude-opus-5"), false);

  // familyOf is what the rate table and the thinking config key off, so a name
  // it fails to normalise is a call priced as Opus and thinking silently off.
  eq("familyOf strips the profile prefix and the version tail", wk.familyOf("us.anthropic.claude-opus-4-6-v1"), "claude-opus-4-6");
  eq("familyOf strips a dated snapshot id", wk.familyOf("us.anthropic.claude-sonnet-4-5-20250929-v1:0"), "claude-sonnet-4-5");
  eq("familyOf leaves a bare mantle id alone", wk.familyOf("anthropic.claude-opus-5"), "claude-opus-5");
  eq("a profile id is priced as its family, not as the fallback", wk.priceOf("us.anthropic.claude-sonnet-4-5-20250929-v1:0").in, 3);

  // Omitting `thinking` on a 4.6-generation model turns reasoning off outright,
  // and nothing in the response says so — hence a test rather than a comment.
  eq("Opus 4.6 asks for adaptive thinking", wk.ADAPTIVE_THINKING.has(wk.familyOf("us.anthropic.claude-opus-4-6-v1")), true);
  eq("Sonnet 4.5 does not, since it would 400", wk.ADAPTIVE_THINKING.has(wk.familyOf("us.anthropic.claude-sonnet-4-5-20250929-v1:0")), false);
  eq(
    "a missing key says which secrets are missing",
    wk.modelError(new Error("no_creds")),
    "No AWS credentials configured on the Worker (AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY)"
  );
  eq(
    "the budget error carries the numbers, not just the fact",
    wk.modelError(new Error("budget_exceeded:101.20:100.00")),
    "Monthly Bedrock budget reached: $101.20 of $100.00 spent. Raise BEDROCK_MONTHLY_USD_CAP or wait for the month to roll over."
  );
  eq("anything else passes through unchanged", wk.modelError(new Error("Bedrock refused")), "Bedrock refused");

  // ---- 4. the JSON fallback ----
  eq("a fenced reply is unwrapped", wk.stripFence('```json\n{"a":1}\n```'), '{"a":1}');
  eq("an unlabelled fence is unwrapped too", wk.stripFence('```\n{"a":1}\n```'), '{"a":1}');
  eq("bare JSON is left alone", wk.stripFence('{"a":1}'), '{"a":1}');
  eq("a fence inside the JSON is not mistaken for the wrapper", wk.stripFence('{"a":"```"}'), '{"a":"```"}');
  eq(
    "the schema instruction actually carries the schema",
    wk.schemaInstruction({ type: "object" }).includes('{"type":"object"}'),
    true
  );
  eq("and it forbids the fence in words", /markdown fence/.test(wk.schemaInstruction({})), true);

  // ---- 5. the month key ----
  eq("the spend month is UTC, matching the month AWS bills", /^\d{4}-\d{2}$/.test(wk.spendMonth()), true);

  // ---- 6. not every model takes an effort ----
  //
  // Haiku 4.5 answers "output_config.effort: Extra inputs are not permitted" and
  // fails the whole request. It was sent unconditionally, so every SMALL_MODEL
  // call failed, and /api/humanize had been 502-ing on the one button whose job
  // is to clean a draft up. Verified against live Bedrock 2026-08-25.
  eq("the small model is excluded from effort", wk.NO_EFFORT.has(wk.familyOf(wk.SMALL_MODEL)), true);
  eq("and the default model still gets it", wk.NO_EFFORT.has(wk.familyOf("us.anthropic.claude-opus-4-6-v1")), false);
  eq("a new model gets effort by default", wk.NO_EFFORT.has(wk.familyOf("anthropic.claude-opus-5")), false);

  process.exit(fails ? 1 : 0);
})();

