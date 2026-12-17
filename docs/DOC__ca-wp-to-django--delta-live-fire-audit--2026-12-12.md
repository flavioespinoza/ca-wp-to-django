# Delta Live-Fire Audit


Every claim about the WordPress site, proven or disproven by running it in Docker: 94 in all, with 57 decisions for the Django rebuild, 20 out of scope, and 17 disproven.


**File:** `docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md`


v1.3.3 | Mon Dec 14 2026 - 07:51 PM (MST)


Delta is a set of AI models, each running in its own sandbox with its own Docker. Each one started the original WordPress stack from this challenge, then proved or disproved each claim it found with a command and the raw output of that command. Delta finds; it never fixes. This document is the evidence the rebuild's decisions start from: every finding names the fact that forces a decision and a reference id (`run N` plus a claim id, for example `run 4 F33`) that points to the proof. The proof for each id (the exact command and its raw output) is kept and available on request.


## The Players


Everything below uses these names and no others. A chain of command runs from the lead, through the Helper, to Delta Six, to the operators, to the fireteams, and the reports travel back the same way.


![Diagram of the players: Flavio Espinoza, the lead, talks with Helper - MacBook Pro, who talks with Delta Six; Delta Six sends the standing order to the Operators, who create Fireteams and send reports to the Independent Grader, while the Probe Suite re-runs recorded proofs and the Sentinel halts lanes on limits.](img/IMG__delta-recon--players-site.png)


*Delta's full design has ten operator seats. In this assessment the main lanes ran on four models (Fable 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5); the Gemini and Kimi seats produced leads only (Neon and Kimi in a chat app, Hydrogen and Carbon in the Antigravity command line in read-only plan mode), and GPT 6.2 Astra and DeepSeek V4.1 Flash ran in earlier rounds only.*


Reading it: the lead talks to Helper - MacBook Pro, which talks to Delta Six. Delta Six hands every operator the same standing order. An operator creates fireteams. The Independent Grader reads raw files only. The Probe Suite and the fireteams are both re-runs; the Sentinel watches and can stop a lane.


| Name | What it is | Made by |
| --- | --- | --- |
| Flavio Espinoza | the lead | not applicable |
| Helper - MacBook Pro | relays between the lead and Delta Six | the lead |
| Delta Six | the orchestrator of Delta Company | Helper - MacBook Pro |
| Operator | one AI model in its own Docker sandbox; runs the standing order | Delta Six |
| Fireteam | a subagent that re-runs an earlier run's proofs and tries to break them | an operator |
| Independent Grader | reads the raw files itself; did not run the trial | Delta Six |
| Probe Suite | a Python engine that re-runs every recorded proof in Docker and diffs the output | Delta Six |
| Sentinel | watches lanes and halts them on limits; it never decides | Delta Six |
| Standing Order | the one prompt every operator in a round receives | Delta Six |


## The Two Decisions That Matter Most


> [!IMPORTANT]
> Decision 1 (rating source) and Decision 2 (JWT signing and verification) shape the data model, homepage query, API contract, and auth architecture across the rebuild.


### Decision 1: Where The Rating Comes From

<a id="d1-a"></a>
- **A**: The Question -- Where does a brand's rating come from?

<a id="d1-b"></a>
- **B**: What We Observed -- Live-site inspection revealed stored rating drift, missing write updates, and homepage filtering side effects.
  <a id="d1-b1"></a>
  - **b1**: Stored And Derived Rating Mismatch -- On the running site, the ACF `average_rating` field disagrees with the mean of the brand's reviews on 4 of 5 brands, including Acme at 4.2 stored against 3.917 derived, and that disagreement changes the ranking (finding `A`: run 1 N01; run 4 F11; run 5 F19; run 6 F02; run 7 S01, S02).
  <a id="d1-b2"></a>
  - **b2**: Stale Stored Display On Save -- The old site displays the stored value, and saving a review does not update it (run 1 N01; run 4 F11; run 5 F19; run 6 F02; run 7 S01, S02).
  <a id="d1-b3"></a>
  - **b3**: Homepage Ordering And Dropped Unrated Brands -- The homepage orders featured brands by that stored average with a limit of 6, and any brand lacking an `average_rating` meta row is dropped from the homepage (finding `AS`: run 5 F21, F22; run 7 S22, S23).

<a id="d1-c"></a>
- **C**: What We Deduced -- Each fact narrows the field one step at a time across three implementation paths.
  <a id="d1-c1"></a>
  - **c1**: Stored Value Drift Under Option a1 -- Because saving a review does not refresh `average_rating`, any stored value will drift out of sync with the underlying reviews; in Django, `update()` and bulk methods bypass `save()`, so storing the value (`a1`) still goes stale, and keeping the old homepage query drops unrated brands (findings `Z` and `AS`).
  <a id="d1-c2"></a>
  - **c2**: Derived Rating Behavior Under Option a2 -- Because the reviews themselves hold the ground truth, deriving the rating (`a2`) eliminates drift; `Avg` and `Count` over one reverse relation produce the right numbers, though a second to-many join multiplies them unless `Count(distinct)` repairs the count, and PostgreSQL sorts a NULL average first in descending order unless `nulls_last` is set (findings `Z` and `X`).
  <a id="d1-c3"></a>
  - **c3**: Dual Source Reconciliation Under Option a3 -- Storing and deriving both (`a3`) avoids choosing a single source of truth only by forcing reconciliation on every write.

<a id="d1-d"></a>
- **D**: Proof Of The Deduction -- Finding `A` was established across five verification steps on the running site and marked shown and reproduced (✔ shown, ↻ reproduced), as was finding `AS`.
  <a id="d1-d1"></a>
  - **d1**: Initial Operator Discovery -- First, the Opus 5.5 operator in run 1 `N01` showed that the stored average differs from the mean of the reviews on 4 of 5 brands.
  <a id="d1-d2"></a>
  - **d2**: Independent Grader Confirmation -- Next, the Independent Grader confirmed the claim from the raw files and quoted a raw line (✔ shown).
  <a id="d1-d3"></a>
  - **d3**: Independent Multi-Operator Replication -- Then Fable 5.2, Opus 5.5, Sonnet 5.5, and Haiku 5.5 operators found the same disagreement independently from the open prompt (run 4 `F11`; run 5 `F19`; run 6 `F02`; run 7 `S01`, `S02`).
  <a id="d1-d4"></a>
  - **d4**: Fresh Stack And Probe Suite Reproduction -- Afterward, the fireteam on run 6 re-ran the proof from the run's own command on a fresh stack (↻ reproduced), and the Probe Suite re-ran the probe on both bases and got the same output.
  <a id="d1-d5"></a>
  - **d5**: Source File Recording Scope -- The source files record these verification steps and verdicts without printing the literal command text or raw output lines.
  <a id="d1-d6"></a>
  - **d6**: Database Probe Command -- The command (the probe Delta ran against the WordPress database, from the run 1 `N01` evidence) is included verbatim below.

    ```sql
    select p.ID, p.post_name, m.meta_value stored, count(*) n, sum(rt.meta_value) total, round(sum(rt.meta_value)/count(*),2) mean, (m.meta_value+0 = round(sum(rt.meta_value)/count(*),2)) stored_eq_mean from wp_posts p join wp_postmeta m on m.post_id=p.ID and m.meta_key='average_rating' join wp_postmeta r on r.meta_key='brand' and r.meta_value=p.ID join wp_postmeta rt on rt.post_id=r.post_id and rt.meta_key='rating' where p.post_type='brand' group by p.ID order by p.ID
    ```

  <a id="d1-d7"></a>
  - **d7**: Recorded Raw Output Table -- The raw output, as recorded on Fri Dec 11 2026, is included verbatim below.

    ```txt
    ID	post_name	stored	n	total	mean	stored_eq_mean
    7	acme-insurance	4.2	12	47	3.92	0
    8	primepath-bank	4.0	12	46	3.83	0
    9	homeshield-pro	3.9	12	37	3.08	0
    10	swiftstream-internet	3.5	12	42	3.50	1
    11	urbanretail-co	4.4	12	44	3.67	0
    ```

  <a id="d1-d8"></a>
  - **d8**: Single Matching Brand Result -- Only one brand of five, `swiftstream-internet`, has `stored_eq_mean` equal to 1: its stored average matches the mean of its reviews, while the other four do not.

<a id="d1-e"></a>
- **E**: The Conclusion -- For the Django rebuild, Decision 1 forces an explicit architectural choice among three options, each with a known consequence.
  <a id="d1-e1"></a>
  - **e1**: Explicit Choice Among Three Options -- Teams must choose to store the rating (`a1`) and accept staleness from `update()`, bulk writes, and dropped unrated brands; derive the rating (`a2`) with `Avg`, `Count(distinct)` when a second to-many join is present, and `nulls_last` on descending sorts; or store and derive both (`a3`) and reconcile them on every write.
  <a id="d1-e2"></a>
  - **e2**: Homepage Hero Dependency And Full Record -- The homepage hero's data source follows directly from this decision, and finding `A` holds the full record.

### Decision 2: Who Can Mint A JWT

<a id="d2-a"></a>
- **A**: Default Symmetric Signing Setup -- A default simplejwt setup signs with HS256 and `SIGNING_KEY` defaults to each project's own `SECRET_KEY`.

<a id="d2-b"></a>
- **B**: Shared Secret Verification Constraint -- The `VERIFYING_KEY` setting is ignored for HMAC, so a second project can only verify a JWT if it holds the issuer's secret.

<a id="d2-c"></a>
- **C**: Forged Token Acceptance Risk -- With that shared key, main can mint JWTs the auth service accepts, and a hand-minted JWT with an unknown user id is accepted as editor (run 4 F62, F63; run 5 F50 to F52; run 6 F32, F33; run 8 A01, A14).

<a id="d2-d"></a>
- **D**: Two Ways Forward -- Two architectural paths govern whether main can mint tokens.
  <a id="d2-d1"></a>
  - **d1**: Option c1 Keep The Shared HMAC Key -- Keeping the shared HMAC key (`c1`) makes main a second issuer, and a JWT already issued stays valid until it expires even after the user is demoted, deactivated, or deleted (finding `AK`).
  <a id="d2-d2"></a>
  - **d2**: Option c2 Sign Asymmetrically With RS256 Or ES256 -- Signing asymmetrically with RS256 or ES256 (`c2`) leaves main holding only the public key; ES256 works through PyJWT though simplejwt's documentation lists HMAC and RSA only (run 8 A06).

<a id="d2-e"></a>
- **E**: Decision 7 And Related Findings -- Decision 7 of the challenge asks how main validates a JWT; findings `AJ`, `BD`, `AK`, `AH`, and `AL` hold the rest.


## Counts And Verdict Legend


The audit spans 10 runs and 94 claims in all, with 57 findings that force a decision (10 areas, one table each), 20 findings the brief does not ask us to fix, 17 claims disproven or narrowed, 126 proofs re-run by fireteams (83 reproduced), 234 cross-check flags triaged, and 14 probe suite runs.


| Metric | Count | Detail |
| --- | ---: | --- |
| Total claims audited | 94 | 57 decision-forcing, 20 out of scope, 17 disproven or narrowed |
| Operator runs | 10 | verification lanes (runs 1 to 3, 8 to 10) and open analysis (runs 4 to 7) |
| Findings that force a decision | 57 | organized into 10 areas, one table each (`A` to `BE`) |
| Findings not required by the brief | 20 | context only, collapsed below (`A` to `T`) |
| Claims disproven or narrowed | 17 | collapsed below so nobody chases them (`A` to `Q`) |
| Fireteam re-run proofs | 126 | 83 reproduced, 32 with differences, 10 not reproduced strict, 1 not run |
| Cross-check flags triaged | 234 | 87 wrong on raw files, 106 already caught by graders, 41 computed left (42 lines settled) |
| Probe suite runs | 14 | 7 runs on each of 2 bases |


Every verdict is a word plus a symbol, always together; the word carries the meaning and the color is a third cue only. The palette is Okabe-Ito (no red against green).


| Symbol | Verdict | Meaning | Color |
| :---: | --- | --- | --- |
| ✔ | **shown** | an independent grader confirmed the run's verdict from the raw files | blue `#0072B2` |
| ↻ | **reproduced** | a fireteam or the probe suite re-ran it and got the same raw output | sky blue `#56B4E9` |
| ≠ | **differs** | re-run with a difference the record names | orange `#E69F00` |
| ⚡ | **broken under variation** | the as-written re-run matched, but a named variation reversed a named part | vermilion `#D55E00` |
| ✖ | **disproven** | the running system contradicted the claim | reddish purple `#CC79A7` |
| ◆ | `[DECISION]` | the finding forces a decision in the rebuild | yellow `#F0E442` |
| ○ | `[NOT REQUIRED]` | context only; the brief does not ask for a fix | grey `#999999` |


Pairs are kept apart by shape and word, so they survive a black and white print: ✔ against ↻ (check against loop), ≠ against ✖ (unequal against cross), ⚡ against ◆ (bolt against diamond). A part of a claim that was not tested, or that rests on documentation, is written in the cell.


## Table Of Contents


- [The Players](#the-players) -- who is who, and the chain of command
- [The Two Decisions That Matter Most](#the-two-decisions-that-matter-most)
  - [Decision 1: Where The Rating Comes From](#decision-1-where-the-rating-comes-from)
  - [Decision 2: Who Can Mint A JWT](#decision-2-who-can-mint-a-jwt)
- [Counts And Verdict Legend](#counts-and-verdict-legend) -- audit totals and accessible verdict symbols
- [The Standing Order](#the-standing-order) -- what every operator was told
- [How It Ran](#how-it-ran) -- models, graders, diagrams, fireteams, cross-check, and probe suite totals
- [Findings That Force A Decision](#findings-that-force-a-decision) -- 57 findings in 10 areas
  - [Data model and fields](#data-model-and-fields) -- 9 findings (`A` to `I`)
  - [Migration behavior](#migration-behavior) -- 10 findings (`J` to `S`)
  - [API paging and ordering](#api-paging-and-ordering) -- 6 findings (`T` to `Y`)
  - [What "Top" Means For The Top Review Snippet](#what-top-means-for-the-top-review-snippet) -- the proposed definition of the top review, with its sources
  - [API contract and writes](#api-contract-and-writes) -- 6 findings (`Z` to `AE`)
  - [Auth and JWTs](#auth-and-jwts) -- 8 findings (`AF` to `AM`)
  - [Shared library](#shared-library) -- 5 findings (`AN` to `AR`)
  - [Pages and templates](#pages-and-templates) -- 5 findings (`AS` to `AW`)
  - [SCSS and the reference stylesheet](#scss-and-the-reference-stylesheet) -- 3 findings (`AX` to `AZ`)
  - [Ops and compose](#ops-and-compose) -- 3 findings (`BA` to `BC`)
  - [Security](#security) -- 2 findings (`BD` and `BE`)
- [Not Required](#not-required) -- 20 findings, collapsed
- [Disproven](#disproven) -- 17 claims, collapsed
- [Version Facts](#version-facts) -- challenge pins, tested stack versions, and version-sensitive behavior
- [Open Items](#open-items) -- record weak spots, non-re-runnable probes, and priority takeaways
- [Credit](#credit) -- contributors and authorship


## The Standing Order


What every operator was told, as the record states it:


> - Identical prompt for every operator in a round: no list of known findings, no answer key.
> - Tests are batched in script files, with the full output saved and at most 40 lines printed back.
> - Framework defaults are used, so the defaults show.
> - Use Context7 or the local docs pack (1,604 files: Django 6.1.4, DRF 3.18.3 and the rest), because Context7's monthly quota was exhausted on Dec 10.
> - A claim that rests on documentation instead of the running system is marked `asserted only`.


## How It Ran


- **Models** -- one model per operator. Fable 5.2, Opus 5.5, Sonnet 5.5 and Haiku 5.5 ran the main lanes. Runs 4 to 7 gave four models the same open prompt with no list of known findings and no answer key; they found the same things independently, so parallel ids are listed where they add a fact. Runs 1 to 3 and 8 to 10 were verification lanes. GPT 6.2 Astra was out of credits from Dec 09 and DeepSeek V4.1 Flash ran only in earlier rounds.
- **Independent Grader** -- every grade is made by a grader that did not run the trial, from the raw files it opened itself, and every verdict quotes a raw line. A report also passes an automatic check before it counts as done: verdict words from the allowed set, every cited evidence path exists, every number in the prose appears in a raw file.
- **Models Answering Without A Sandbox** -- Gemini 4 Neon and Kimi K3.1 Pro were driven by pasting a prompt and the source files into a chat app. Gemini 4 Hydrogen and Gemini 4 Carbon ran through the Antigravity command line in read-only plan mode, each on one bundle of files. With no sandbox, their answers are leads: Hydrogen gave 89 claims, Carbon 100, Kimi 56, scored against the record and not proven on the stack, so none counts as a finding here. A lead counts after a lane proves it (the Neon claims were proven in runs 1 to 3 and 8 to 10).


### How Leads Became Proofs


![Diagram of how leads became proofs: chat-app sources (Neon, Hydrogen, Carbon, Kimi) produce leads that Operator lanes run on Docker, the Cross-check is triaged into wrong, already caught, and left for the verify lane, and each Proof goes to the Independent Grader for verdicts.](img/IMG__delta-recon--leads-to-proofs.png)


A chat-app answer is a lead until a lane proves it; the cross-check is Neon reading the runs' claims and flagging the ones it doubts, and each flag is then settled against the raw files.


### One Operator Lane, Start To Finish


![Sequence diagram of one operator lane from start to finish: Delta Six sends the standing order, the Operator runs claims on the WordPress stack and reports to the Independent Grader, then Fireteams re-run and try to break the proofs, and the Probe Suite re-runs every probe, with the Sentinel watching throughout.](img/IMG__delta-recon--one-lane.png)


<details>
<summary>Worked example: one lane on finding A plus verify-lane cross-check examples (open to read)</summary>


The same lane, on one real claim (finding `A`, the stored average):


| Step | Who | What happened |
| --- | --- | --- |
| 1 | Opus 5.5 operator, run 1 `N01` | showed the stored average differs from the mean of the reviews on 4 of 5 brands |
| 2 | Independent Grader | confirmed it from the raw files and quoted a raw line: ✔ shown |
| 3 | Fable 5.2, Opus 5.5, Sonnet 5.5 and Haiku 5.5 operators | found it independently from the open prompt (run 4 `F11`; run 5 `F19`; run 6 `F02`; run 7 `S01`, `S02`) |
| 4 | fireteam on run 6 | re-ran the proof from the run's own command on a fresh stack: ↻ reproduced |
| 5 | Probe Suite | re-ran the probe on both bases and got the same output |


Cross-check examples, from the verify lane: the claim that the collation test in run 6 `F42` tested collation was upheld as a flaw (the upper-case URL 200 comes from WordPress lowercasing); the 102 hard-coded length occurrences of run 3 `C4` became 99 on the raw output; the lost update of run 1 `N16` was upheld and re-tested under true concurrency (finding `AE`).


</details>


### Runs And Totals


The ten runs and who ran them:


| Run | Lane | Model |
| --- | --- | --- |
| 1 | data and schema claims (verification) | Opus 5.5 |
| 2 | stylesheet (verification) | Sonnet 5.5 |
| 3 | stylesheet, second look (verification) | Sonnet 5.5 |
| 4 | open analysis | Fable 5.2 |
| 5 | open analysis | Opus 5.5 |
| 6 | open analysis | Sonnet 5.5 |
| 7 | open analysis (resumed once after a usage halt) | Haiku 5.5 |
| 8 | auth and shared library (verification) | Sonnet 5.5 |
| 9 | API contract (verification) | Sonnet 5.5 |
| 10 | migration at scale (verification) | Sonnet 5.5 |


Also run: a read-only lane for Kimi K3.1 Pro, and the cross-check verify lane on Sonnet 5.5 (below).


Fireteams: eight fireteams re-ran an earlier run's proofs from that run's own commands on a fresh stack, from that run's own destination code, on the pinned images, then tried to break each shown line with named variations (the control's factor put back, another input, another order, a second run, the opposite setting).


| Outcome | Symbol | Proofs | Share of 126 (computed) | Meaning |
| --- | :---: | ---: | ---: | --- |
| Re-run | | 126 | 100.0% | proofs the fireteams re-ran |
| Reproduced | ↻ | 83 | 65.9% | same raw output |
| With differences | ≠ | 32 | 25.4% | a difference the record names |
| Not reproduced, strict definition | ✖ | 10 | 7.9% | every one of the 10 matched as written |
| Not run | ○ | 1 | 0.8% | not executed |


Check: 83 + 32 + 10 + 1 = 126.


| Fireteam re-ran | Model |
| --- | --- |
| run 4, run 5, run 6, run 7 (one fireteam each) | Sonnet 5.5 |
| run 8, run 9, run 10 (one fireteam each) | Fable 5.2 |
| the four destination proofs of run 4, with run 4's own importers | Opus 5.5 |


Cross-check triage: one model's 234 cross-check flags on runs 1 to 10 (Gemini 4 Neon) were triaged against the raw files.


| Step | Flags | Share of 234 (computed) |
| --- | ---: | ---: |
| All cross-check flags, runs 1 to 10 | 234 | 100.0% |
| Wrong on the raw files | 87 | 37.2% |
| Already caught by the graders | 106 | 45.3% |
| Left for the verify lane (computed: 234 minus 87 minus 106) | 41 | 17.5% |


| Verify lane settled 42 flag lines | Flags |
| --- | ---: |
| Upheld | 12 |
| Refuted | 28 |
| Not tested | 2 |


The triage leaves 41 flags (computed) and the verify lane settled 42 flag lines; the verify lane count of 42 is the one used here.


Probe Suite: a Python engine that re-runs every recorded proof inside Docker, against that run's own destination code on pinned images, masks timestamps, ids and timings, and diffs against the recorded output.


| Item | Value |
| --- | --- |
| What it is | a Python engine that re-runs every recorded probe in Docker |
| Runs covered | 7 |
| Bases | 2 (the second lacks 254 plugin build assets and images) |
| Valid suites | 14 (7 runs on each of 2 bases) |
| Cap per probe | 900 seconds |
| Why the cap | one probe (the seed-idempotency probe, run 1 `N07`) waited forever on a wp-cli container and was killed by hand after 80 and 46 minutes; the cap stops one hung probe from blocking the whole suite |
| Result across bases | probe for probe agreement; no probe measured a difference from the 254 missing assets (see Disproven item `Q`) |


## Findings That Force A Decision


This section contains 57 findings in 10 areas, one table each, ordered by area. Every table uses the same five columns: ID, Finding, Verdict, Decision, and Proof. Every decision cell starts with ◆.


### Data model and fields


This group contains 9 findings (`A` to `I`).


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| <a id="f-a"></a>`A` | **Stored Average Disagrees With The Reviews** -- the ACF `average_rating` differs from the mean of the brand's reviews on 4 of 5 brands (Acme 4.2 stored, 3.917 derived) and changes the ranking; the old site shows the stored value; saving a review does not update it | ✔ shown, ↻ reproduced | ◆ store, derive, or both; decision 1 of the challenge asks exactly this | run 1 N01; run 4 F11; run 5 F19; run 6 F02; run 7 S01, S02; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md#L23) |
| <a id="f-b"></a>`B` | **Same Author Reviews The Same Brand Twice** -- 20 of 40 (brand, author) pairs carry two reviews, so a unique constraint on (brand, author) rejects the data on import | ✔ shown, ↻ reproduced | ◆ the review key is the WordPress post id or a surrogate, never (brand, author) | run 1 N06; run 4 F16; run 7 S06, D17; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md#L42) |
| <a id="f-c"></a>`C` | **Reviewer Location Belongs To The Review** -- `reviewer_location` varies per review (2 to 4 per author) | ✔ shown | ◆ location is a review field, not a user field | run 1 N05; run 6 F03; run 7 S03; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-220--2026-12-14.md#L37) |
| <a id="f-d"></a>`D` | **One Slug Is 51 Characters** -- review 12's `post_name` is 51 characters; Django's `SlugField` at its default `max_length` of 50 truncates or fails, and a non-ASCII slug of 54 characters aborts on `varying(50)`; on every import review 12 is rejected and 59 of 60 are written | ✔ shown, ↻ reproduced | ◆ slug length; the challenge requires URL slugs to match the WordPress permalinks | run 1 N03; run 4 F20; run 5 F17; run 6 F10; run 7 D05; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md#L40) |
| <a id="f-e"></a>`E` | **Slugs Cannot Be Rebuilt From Titles** -- brand 7 is titled "Acme Insurance Co." with slug `acme-insurance`; review slugs strip apostrophes; slugs are unique per post type, not globally | ✔ shown | ◆ import the stored slug, never derive it | run 1 N04 in part; run 4 F21; run 5 F13, F18; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-220--2026-12-14.md#L31) |
| <a id="f-f"></a>`F` | **Naive Datetimes, Site Zone UTC** -- every `wp_posts` row stores a naive datetime, `post_date` equals `post_date_gmt`, `gmt_offset` is 0, `timezone_string` is empty; Django with `USE_TZ` and a non-UTC `TIME_ZONE` shifts a naive save by the offset and warns 60 times; aware against naive raises `TypeError` | ✔ shown, ↻ reproduced | ◆ read `post_date_gmt` as UTC | run 1 N09, N10; run 4 F31; run 5 F25; run 6 F09; run 10 C10, N05, N05b; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-220--2026-12-14.md#L33) |
| <a id="f-g"></a>`G` | **Brands Have No Author And No Short Description** -- all 5 brands and pages 4 to 6 have `post_author` 0, which is no user; `post_excerpt` is empty on all 65 brand and review posts and no ACF field holds a short description; REST generates an excerpt and the theme trims to 22 words | ✔ shown | ◆ where the API's `short_description` comes from | run 1 N11, N12; run 6 F04; run 7 S05; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-220--2026-12-14.md#L36) |
| <a id="f-h"></a>`H` | **Industry Is One Term Per Brand, And Multi-Term Breaks Two Things** -- the taxonomy is non-hierarchical and every brand has exactly one term; a second term gives REST `[5,2]`, the brand page shows only the first badge, and a Django multi-industry filter inflates counts | ✔ shown | ◆ one industry foreign key or many-to-many | run 1 N23; run 4 F55; run 5 F23; run 6 F05; run 7 S10; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-220--2026-12-14.md#L44) |
| <a id="f-i"></a>`I` | **Bodies Are HTML, Escaping Is Inconsistent** -- every body contains `<p>` HTML and the default posts hold block-editor comments; a Django template prints the stored HTML as text unless the `safe` filter is used; REST hands over transformed text (entities, a typographic apostrophe) that a Django page then double-escapes; a script written into a body by a probe is stored as is, stripped on one WordPress page and printed on another (the shipped dump holds none: `grep -c -i '<script'` on `db/dump.sql` is `0`) | ✔ shown | ◆ store raw HTML, render with an allow-list, and import from the database, not REST (run 6 F08: the two doors differ on 60 of 60 review bodies) | run 1 N14; run 4 F39 to F41; run 5 F07; run 6 F08, F11; run 7 S12; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-220--2026-12-14.md#L34) |


### Migration behavior


This group contains 10 findings (`J` to `S`).


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| <a id="f-j"></a>`J` | **Second Import Re-Stamps Every Row** -- an unchanged second run of a blind `update_or_create` rewrites every row and moves `updated_at` on 60 of 60 and 5 of 5; a content hash avoids it; the bulk path (`bulk_create` with conflicts) skips `save()`, leaves `auto_now` stale and writes no many-to-many rows | ✔ shown, ↻ reproduced | ◆ idempotence strategy for re-runs; decision 3 of the challenge asks how you re-run safely | run 4 F30, F38; run 5 F32, F39; run 6 F16, F17; run 10 C11, C12; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-220--2026-12-14.md#L29) |
| <a id="f-k"></a>`K` | **A Destination Edit Is Erased By The Next Import** -- an editor's PATCH is overwritten by the next import; a hand-deleted row comes back under a new primary key | ✔ shown, ⚡ broken under variation | ◆ who owns a row after cut-over | run 4 F34, F35; run 5 F35, F36; run 6 F20; run 7 D13; run 10 C08; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-220--2026-12-14.md#L40) |
| <a id="f-l"></a>`L` | **Source Delete Is Not Propagated Without Pruning** -- a trashed or hard-deleted source row stays in the destination and its page serves 200 unless the importer prunes; with `--prune` a trashed brand deletes and 11 reviews cascade; an empty source with pruning empties the destination and exits 0 | ✔ shown, ↻ reproduced | ◆ mirror deletes or keep | run 4 F33, F36; run 5 F34, F37; run 6 F19a, F19b, F21; run 7 D08, D09, D10; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-220--2026-12-14.md#L46) |
| <a id="f-m"></a>`M` | **A Source Slug Rename Is Followed, The Old URL Dies** -- WordPress redirects old slugs with 301; the old URL returns 404 on the destination | ✔ shown, ↻ reproduced | ◆ keep a slug history or accept dead links | run 4 F32; run 5 F15; run 6 F18; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-220--2026-12-14.md#L49) |
| <a id="f-n"></a>`N` | **Bad Rows** -- a non-numeric rating `abc` aborts the import to 0 rows, or continues with 59 and 1 error; WordPress renders it as 0.0 with 0 stars; rating 9 is stored and displayed as 5.0 on the old site and rejected by a CHECK constraint on the destination; a 300-character title aborts with `DataError` where WordPress truncates the slug to 200; the bulk path fails the whole batch on one bad row | ✔ shown, ↻ reproduced | ◆ per-row error policy | run 1 N02 in part; run 4 F37; run 5 F38; run 6 F22, F23; run 7 S08, S09, D11, D12; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md#L41) |
| <a id="f-o"></a>`O` | **Draft And Trash Semantics** -- drafts stay in the tables and vanish from REST, pages and counts; a draft brand with published reviews breaks a publish-only import; trashing a brand leaves its reviews published and the back-link lands on the archive | ✔ shown | ◆ which statuses import | run 5 F11, F12; run 7 S11; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-220--2026-12-14.md#L43) |
| <a id="f-p"></a>`P` | **Dump Is Point-In-Time And A Naive Parser Mishandles It** -- `db/dump.sql` INSERT counts equal live counts for 9 tables, hold 152 `localhost:8080` strings and 9 hashes; a naive parser mismatches 41 rows, all with a backslash; direct database reads reach everything REST hides | ✔ shown, ↻ reproduced | ◆ the migration source: database, dump or REST | run 6 F43; run 10 C03 in part; [spec](specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#L80); private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)) |
| <a id="f-q"></a>`Q` | **Case, Accent And Space Matching** -- the old site matches slugs case-, accent- and space-insensitively (collation `utf8mb4_unicode_520_ci`) and forgives URL shapes; bare Django matches exactly; one part corrected: the upper-case URL 200 comes from WordPress lowercasing, not from the collation | ✔ shown (one part corrected) | ◆ slug normalization on lookup | run 4 F22, F23; run 6 F10, F42; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-330--2026-12-14.md#L36) |
| <a id="f-r"></a>`R` | **Scale Facts For 100x** -- `iterator()` buffers in the Python process on MariaDB and uses a server cursor on PostgreSQL; `update_or_create` is 5 statements per row (501 and 338 on the row path against 11 on the bulk path); `bulk_update` with no batch size is superlinear; a checkpointed resume by last id needs a unique, non-null, total ordering | ✔ shown, ⚡ parts broken under variation | ◆ the 100x plan the challenge asks for | run 4 F45; run 9 B09; run 10 C04, C11, C13, C15, N06; [spec](specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#L87); private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)) |
| <a id="f-s"></a>`S` | **Two Databases, Write Order, Transactions** -- Django refuses a cross-database FK or M2M at check or query time; writes succeed in the order users, industries, brands, reviews, and the reverse fails at the first missing parent on an empty destination but succeeds on a populated one; a caught `DatabaseError` inside `atomic()` followed by a query raises `TransactionManagementError` | ✔ shown, ⚡ one part broken under variation | ◆ the auth service has its own database and no FK to content; the challenge requires that | run 10 C14, C16, C17, N04; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-310--2026-12-14.md#L24) |


### API paging and ordering


This group contains 6 findings (`T` to `Y`).


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| <a id="f-t"></a>`T` | **With No Settings DRF Returns A Bare Array And Ignores Every Parameter** -- a stock `ModelViewSet` with no `REST_FRAMEWORK` settings returns the whole list with 200 and ignores paging, filter and sort parameters | ✔ shown, ↻ reproduced | ◆ pagination class, page size and ordering are set explicitly | run 4 F50; run 5 F40; run 9 B14, N01; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md#L22) |
| <a id="f-u"></a>`U` | **Pagination Shapes And Edges** -- `PageNumberPagination` returns `count`, `next`, `previous`, `results`; a page past the end returns 404 `{"detail":"Invalid page."}` where `LimitOffset` returns 200 with empty results; `page_size=abc` and unknown `ordering=` are silently ignored; the old REST caps `per_page` at 100 and returns 400 past the end; a cursor paginator's default ordering `-created` gives 500 on a model without it | ✔ shown, ↻ reproduced | ◆ decision 4 of the challenge; the mobile app meets two contracts during cut-over (asserted only) | run 4 F51; run 5 F09; run 6 F26; run 7 S25, S26; run 9 B06, N02; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md#L32) |
| <a id="f-v"></a>`V` | **Offset Paging Drifts Under Writes, Cursor Paging Needs A Unique Key** -- an insert before the page repeats a row and a delete skips one; a cursor on a unique key is clean under every variation; a cursor on an `Avg` annotation repeats or misses the boundary row because a float literal is compared with a numeric average | ✔ shown (one control found faulty) | ◆ cursor pagination keyed on `(sort field, id)` | run 9 B07, B08 in part, N03; run 10 C02, N02; [spec](specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#L104); private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)) |
| <a id="f-w"></a>`W` | **Ties Have No Order** -- a five-way tie on `review_count` has no tie-breaker, so two identical requests can differ; a unique tie-breaker (`,id`) stops it; the order changed after `VACUUM FULL` and after two reloads while the `,id` control held | ✔ shown, narrowed to "ties with arbitrary order", not a reorder after re-import | ◆ every ordering ends in `id` | run 4 F54a; run 5 F42; run 6 F28 in part; run 9 B10 in part; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md#L31) |
| <a id="f-x"></a>`X` | **NULL Sorts First On Descending** -- a brand with no reviews gets `Avg` NULL and `Count` 0; PostgreSQL puts NULL first on `-average_rating` and last on ascending unless `nulls_last`, so the unrated brand sorts first "by best average" | ✔ shown, ↻ reproduced | ◆ explicit null ordering | run 4 F53; run 5 F41; run 6 F29; run 7 D24; run 9 B03; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md#L26) |
| <a id="f-y"></a>`Y` | **What Top Means For The Top Review Snippet** -- In response to the brief, verbatim: "the "top review snippet" for that brand (you decide what "top" means and document it)" ([CHALLENGE.md line 56](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/CHALLENGE.md#L56)). See [What Top Means](#what-top-means-for-the-top-review-snippet). "highest rated" gives 3 to 5 tied reviews per brand at rating 5 and the pick moves between loads and after an import; a correlated `Subquery` limited to one row gives one per brand in the main query; the recorded SQL length in run 9 B15 cannot be reproduced from the delivered code, so do not cite it | ✔ shown (one record not reproducible) | ◆ define "top" (the challenge says you decide) with a total order | run 4 F56; run 5 F43; run 6 F14; run 9 B15, B17 in part; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-210--2026-12-13.md#L21) |


### What "Top" Means For The Top Review Snippet

<a id="top-a"></a>
- **A**: Challenge Documentation Mandate -- The challenge prompt states, "you decide what "top" means and document it" (CHALLENGE.md line 56).

<a id="top-b"></a>
- **B**: Leadership Policy Ownership -- Choosing which customer review a company features on its brand cards is a policy decision for company leadership, not a unilateral engineering call.
  <a id="top-b1"></a>
  - **b1**: Engineering Pushback And Sign-Off Gate -- Because that choice shapes how every listed brand is represented to readers, we push back on finalizing it in engineering alone and present the rule below as a proposal that does not ship to production until leadership signs off.

<a id="top-c"></a>
- **C**: Platform Practices And User Research -- Published platform practices and user research point to a clear pattern for what makes a featured review useful.
  <a id="top-c1"></a>
  - **c1**: Relevance And Recency Defaults -- Major platforms such as Amazon and Yelp default to a relevance or helpfulness sort rather than raw highest star rating, and Amazon weights newer reviews higher because quality changes over time while noting that specific, detailed reviews help readers most [1], [5].
  <a id="top-c2"></a>
  - **c2**: Review Length And Depth Signal -- Large-scale analysis of 7.8 million reviews by PowerReviews found that review length is the factor most strongly linked to helpfulness votes, while academic research on online reviews confirms that review depth predicts usefulness more often than a high star rating alone [2], [4].
  <a id="top-c3"></a>
  - **c3**: Reader Trust And Critical Feedback -- Usability research from the Baymard Institute also found that showing only glowing reviews first makes readers suspect fake reviews, and that more than half of tested users actively look for critical feedback [3].

<a id="top-d"></a>
- **D**: Proposed Definition Of Top Review -- Because our review records contain only title, body, star rating, reviewer name, reviewer location, and publish date (with no helpfulness votes), our proposed definition of the top review for a brand is the most recent detailed review.
  <a id="top-d1"></a>
  - **d1**: Step One Detail Filter With Fallback -- First, a developer implements this rule using only those fields by filtering a brand's reviews to those whose plain-text body (after stripping HTML tags and trimming outer whitespace) has at least 200 characters, falling back to all reviews for that brand if none reach 200 characters. Only published reviews count at every step; drafts and other statuses never qualify. A brand with no published reviews has no top review: the value is empty (null) and the card shows no snippet.
  <a id="top-d2"></a>
  - **d2**: Step Two Deterministic Sort Order -- Second, select the single first review when sorted by publish date descending (newest first), then plain-text body length descending (longest first), then star rating descending (highest first), then title ascending (alphabetical from A to Z), then reviewer name ascending (alphabetical from A to Z), and finally the review's record id ascending, so the order is always total (this matches the rule in this audit that every ordering ends in the id).
  <a id="top-d3"></a>
  - **d3**: Research Alignment And Determinism Rationale -- Sorting by publish date and body length aligns with the research on recency and detail, avoids always pinning a five-star review on a low-rated brand, and finishes with content-based tie-breakers so the exact same review is always chosen across page loads and database re-imports.
  <a id="top-d4"></a>
  - **d4**: Snippet Text Is A Design Question -- The rule picks the review; whether the card shows the whole body or a trimmed piece is left to the Architect.

#### References

<a id="top-ref-1"></a>
- [1] Amazon, "How Amazon customer reviews and star ratings work," https://www.aboutamazon.com/news/retail/amazon-customer-reviews-star-ratings
<a id="top-ref-2"></a>
- [2] PowerReviews, "Anatomy of a Helpful Review," https://www.powerreviews.com/wp-content/uploads/2017/08/Anatomy-of-a-Helpful-Review-Study.pdf
<a id="top-ref-3"></a>
- [3] Baymard Institute, "5 Requirements for the 'Ratings Distribution Summary'," https://baymard.com/research-articles/user-ratings-distribution-summary
<a id="top-ref-4"></a>
- [4] Saumya et al., "Ranking Online Consumer Reviews," arXiv, https://arxiv.org/pdf/1901.06274
<a id="top-ref-5"></a>
- [5] Yelp Support Center, "How is the order of reviews determined?," https://www.yelp-support.com/article/How-is-the-order-of-reviews-determined?l=en_US


### API contract and writes


This group contains 6 findings (`Z` to `AE`).


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| <a id="f-z"></a>`Z` | **Annotations Multiply Over A Second Join** -- `Avg` and `Count` over one reverse relation are right; a second to-many join multiplies them and `Count(distinct)` repairs it; `update()` and the bulk methods bypass `save()` so a stored average goes stale | ✔ shown | ◆ where the derived average is computed | run 9 B01, B02, B05; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-210--2026-12-13.md#L39) |
| <a id="f-aa"></a>`AA` | **Filters** -- `ModelChoiceFilter` filters by pk unless `to_field_name`; an invalid value returns 400; `MultipleChoiceFilter` ORs by default; `BaseInFilter` keeps only the last repeated parameter; a misspelt parameter is ignored and an empty value returns all; WordPress filters brands by industry term id, not slug | ✔ shown | ◆ filter parameter names (decision 4) | run 5 F10; run 6 F27; run 9 B13, N04 to N06; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md#L33) |
| <a id="f-ab"></a>`AB` | **The Field An API Caller Reads Is Not The Name It Can Filter Or Sort By** -- serializer field names, `filterset_fields` and `ordering_fields` are three namespaces; unknown ordering fields are ignored silently; without `ordering_fields` any serializer field sorts | ✔ shown | ◆ one published vocabulary | run 4 F52; run 9 B11; [spec](specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#L99); private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)) |
| <a id="f-ac"></a>`AC` | **Row Shapes** -- `DecimalField` serializes as a string where WordPress REST gives numbers; the snippet is the whole review (264 and 227 characters with `<p>`) where WordPress trims to 24 words; `founded_year` is an int and `average_rating` a float on the WordPress side | ✔ shown | ◆ number and snippet types in the contract | run 4 F57; run 5 F08; run 6 F30 in part; run 7 S28; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md#L25) |
| <a id="f-ad"></a>`AD` | **A PATCH Of One Field Rewrites All 16 Columns** -- a stock `ModelViewSet` PATCH issues an UPDATE of every non-key column; the importer's `update_or_create` passes `update_fields`; on re-run an empty `short_description` now returns 400 "may not be blank" where the record had 200 | ✔ shown, ↻ reproduced, ≠ differs | ◆ blank handling on the write endpoint | run 4 F47; run 5 F45; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-330--2026-12-14.md#L29) |
| <a id="f-ae"></a>`AE` | **Concurrent Edits Lose Updates Only When The Server Runs More Than One Request At Once** -- two editors who read the row and each PATCH: sequentially, the second overwrites the first; under true concurrency with 200 repetitions per configuration, the default gunicorn (one sync worker) loses 0 of 200 because it serializes requests, `--workers 4` loses 196 of 200, `--threads 4` loses 200 of 200, with no conflict status; a PATCH that meets an open transaction holding the row waits 3.03 seconds and then wins | ✔ shown, then re-tested under true concurrency (verify lane upheld) | ◆ optimistic locking (a version or `updated_at` precondition) or accept last write wins; the challenge's Dockerfile default never runs two requests at once | run 1 N16; run 4 F47; [spec](specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#L102); private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)) |


### Auth and JWTs


This group contains 8 findings (`AF` to `AM`).


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| <a id="f-af"></a>`AF` | **WordPress Hashes Are A Format Django Does Not Know** -- all 9 users carry `$wp$2y$10$` bcrypt hashes (length 63) seeded from `changeme` (admin `admin`); Django's `identify_hasher` fails and a copied hash logs in 401; the hash can be checked outside WordPress (bcrypt over base64 of HMAC-SHA384 of the password with key `wp-sha384`), probe MATCH three times | ✔ shown, ↻ reproduced | ◆ the password bridge: a custom hasher that verifies `$wp$` and upgrades on first login, or reset all passwords; the challenge allows a reset | run 1 N18; run 4 F14, F60, F61; run 5 F28, F29; run 6 F06; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-320--2026-12-14.md#L26) |
| <a id="f-ag"></a>`AG` | **Roles** -- 1 administrator and 8 subscribers, nobody holds an editor role; the public REST users list omits email, login and roles and hides users with no published post; anonymous `context=edit` returns 401; but Yoast's title and description are served to anonymous requests under `yoast_head_json` and the SHA-256 of each listed user's email sits in the avatar URL | ✔ shown, ⚡ one part broken under variation | ◆ role model for the auth service (for example administrator to editor, subscriber to reader) | run 1 N17, N19; run 4 F13; run 5 F06; run 6 F07; run 10 C01; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-320--2026-12-14.md#L23) |
| <a id="f-ah"></a>`AH` | **User Ids Survive Only If The Auth Database Is Empty First** -- importing `wp_users` into a non-empty auth table shifts ids: sarah_k's JWT carries user id 3, which in the main app is Mike T.; the control with an empty auth database gives 2 | ✔ shown, ↻ reproduced | ◆ the user id claim is the WordPress id or a stable external id, never the auth row's pk | run 4 F67; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-300--2026-12-14.md#L32) |
| <a id="f-ai"></a>`AI` | **A Second User Import Reverts Passwords And Roles** -- the auth import re-run throws away a user's new password and a hand-granted editor role; a deleted WordPress user stays; the control without a second run keeps both | ✔ shown, ↻ reproduced | ◆ the user import runs once, or never touches credentials on re-run | run 4 F68; run 6 F24; run 7 D32 in part; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-320--2026-12-14.md#L29) |
| <a id="f-aj"></a>`AJ` | **What A Default simplejwt JWT Carries And Who Signs It** -- default algorithm HS256; `SIGNING_KEY` defaults to each project's own `SECRET_KEY`; `VERIFYING_KEY` is ignored for HMAC, so a second project needs the issuer's secret; a default JWT carries five claims, `user_id` as a string, 300-second access and 86,400-second refresh lifetimes, no role; with the shared key main can mint JWTs the auth service accepts, and a hand-minted JWT with an unknown user id is accepted as editor | ✔ shown, ↻ reproduced | ◆ decision 7: how main validates a JWT. The shared HMAC key makes main a second issuer; asymmetric signing (RS256 or ES256, main holds only the public key) removes that, and ES256 works through PyJWT though simplejwt's documentation lists HMAC and RSA only (run 8 A06) | run 4 F62, F63; run 5 F50 to F52; run 6 F32, F33; run 8 A01, A14; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-300--2026-12-14.md#L23) |
| <a id="f-ak"></a>`AK` | **Revocation Does Not Reach Issued JWTs** -- a demoted, deactivated or deleted user's access JWT still PATCHes 200 until expiry; the refresh re-issues the old role because custom claims live in the refresh JWT; a login after the demotion gives `reader` and 403; a `POST` to the blacklist endpoint returns 200 and revokes nothing unless the blacklist app is installed and migrated | ✔ shown, ↻ reproduced, ⚡ one line broken under variation (without the blacklist app a reused refresh is accepted) | ◆ decision 7 asks how you revoke; the honest answer is short access lifetime plus a blacklist with the app installed, or a check-back to the auth service | run 4 F64; run 5 F54; run 6 F34; run 8 A09 to A12; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-310--2026-12-14.md#L29) |
| <a id="f-al"></a>`AL` | **Auth Service Down** -- login returns 000 and refresh fails; a held access JWT still PATCHes 200 (local verification); public GET 200; with a stateless verifier main needs no database query and never calls auth after issue | ✔ shown, ↻ reproduced | ◆ decision 7's "what happens when the auth service is down": say whether writes continue on held JWTs | run 4 F65; run 5 F53 in part; run 6 F35; run 7 D30; run 8 A03, A13; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-330--2026-12-14.md#L40) |
| <a id="f-am"></a>`AM` | **401 Versus 403, The Header, And JWT Checks** -- without `authenticate_header` DRF returns 403 with no `WWW-Authenticate`; with it 401 plus `WWW-Authenticate: Bearer`; a refresh JWT is accepted as access and a JWT with no `exp` verifies by default; `alg none` is refused | ✔ shown, ↻ reproduced | ◆ enforce the JWT type claim and require `exp` | run 4 F66; run 6 F36, F37; run 8 A15; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-300--2026-12-14.md#L25) |


### Shared library


This group contains 5 findings (`AN` to `AR`).


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| <a id="f-an"></a>`AN` | **Installed Alone, Half Of It Does Not Import** -- the library's DRF adapter raises `ImproperlyConfigured` without Django settings once it touches DRF (`BaseAuthentication`, `BasePermission`, `APIView`); its core imports without Django; its 7 tests pass in bare `python:3.13-slim` with PyJWT and pytest; the DRF module needs packages it does not declare | ✔ shown | ◆ decision 8: what is in the library; optional dependencies as extras keep the core importable | run 4 F70, F71; run 5 F58; run 6 F40; run 7 D33; run 8 A18 in part, A19, N07; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-300--2026-12-14.md#L37) |
| <a id="f-ao"></a>`AO` | **Same Version Number, New Code: pip Keeps The Old Code** -- pip does not reinstall a same-version local path or wheel, nor move a git URL to a new same-version commit, unless `--force-reinstall`; `--upgrade` alone does not | ✔ shown, ↻ reproduced | ◆ decision 8: version bump policy; a changed library needs a new version or a forced reinstall | run 4 F72; run 5 F56; run 8 A20 in part, A21 in part, N09; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-300--2026-12-14.md#L42) |
| <a id="f-ap"></a>`AP` | **One Service On A Newer Library Version Locks Editors Out** -- a JWT format change in one service and not the other breaks writes until both deploy | ✔ shown | ◆ decision 8: how to release a breaking change without deploying both at once | run 4 F73; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-300--2026-12-14.md#L31) |
| <a id="f-aq"></a>`AQ` | **A Service-Folder Build Context Cannot Reach The Sibling Library** -- `COPY ../sharedlib` fails with "forbidden path outside the build context"; `ADD`, absolute paths and symlinks in the context behave the same | ✔ shown, ↻ reproduced | ◆ build context layout (a repository-root context) | run 5 F57; run 8 A22; [spec](specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#L42); private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)) |
| <a id="f-ar"></a>`AR` | **A Library Installed At Container Start Is Missing From One-Off Containers** -- `docker compose run` of a service whose library was pip-installed in the entrypoint does not have it | ✔ shown | ◆ install at build time | run 4 F74; [spec](specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#L42); private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)) |


### Pages and templates


This group contains 5 findings (`AS` to `AW`).


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| <a id="f-as"></a>`AS` | **Homepage Featured Order Follows The Stored Average And Drops Unrated Brands** -- brands by stored average, limit 6; a brand with no `average_rating` meta row is dropped from the homepage | ✔ shown, ↻ reproduced | ◆ the hero's data source after the average decision | run 5 F21, F22; run 7 S22, S23; [spec](specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#L55); private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)) |
| <a id="f-at"></a>`AT` | **The Old Site Caps Every Brand At 100 Reviews** -- `cr_get_reviews_for_brand()` takes a limit of 100, so a brand with more than 100 reviews shows a count of 100 and lists 100; the review archive is 10 per page and a page past the end returns 404 | ✔ shown, ↻ reproduced | ◆ the brand page's review count comes from a count, not a capped list | run 1 N25; run 4 F19; run 5 F20; run 7 S24, S31; [spec](specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#L66); private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)) |
| <a id="f-au"></a>`AU` | **Two h1 Per Page, The Yoast Title, And Unlinked Routes** -- the page title is the Yoast title HTML-escaped; `header.php` puts an `<h1>` in the header so every page has two; the industry badges are plain `<span>` elements with no link; `/industry/<slug>/` is a live route rendered by `index.php`; `/author/<nicename>/` returns 200 "Nothing found"; no template links to `/industry/` | ✔ shown | ◆ which WordPress URL surface the destination honors; the challenge names only `/brand/<slug>/` and `/review/<slug>/` | run 1 N27 to N32; run 7 S21; [spec](specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#L30); private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)) |
| <a id="f-av"></a>`AV` | **65 Of 65 Brand And Review Permalinks Resolve** -- every brand and review permalink answers 200 (the 65 brand and review posts of the 71 in the dump); the trailing-slash form 301; WordPress forgives shapes bare Django does not (`/brand/acme-insurance` without the slash, mixed case); a missing trailing slash on PATCH gives 500 or 301 | ✔ shown, ↻ reproduced | ◆ `APPEND_SLASH` and case handling | run 4 F22; run 5 F14, F44; run 6 F12, F31; run 7 S29; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-330--2026-12-14.md#L37) |
| <a id="f-aw"></a>`AW` | **SEO Data Is Two Postmeta Keys Per Brand And Templates For Reviews** -- `_yoast_wpseo_title` and `_yoast_wpseo_metadesc` on brands only; review SEO is generated from templates, not stored; `wp_yoast_indexable` (76 rows at dump time, 79 or 80 live) hard-codes `http://localhost:8080` URLs | ✔ shown | ◆ decision 2: Yoast title and description as two fields, the rest dropped | run 1 N22; run 4 F18; run 5 F27; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-220--2026-12-14.md#L32) |


### SCSS and the reference stylesheet


This group contains 3 findings (`AX` to `AZ`).


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| <a id="f-ax"></a>`AX` | **One Media Query** -- exactly one, `max-width: 640px`, lines 324 to 329 of the reference stylesheet, four changes, desktop-first; inline `padding: 48px 0` on the two archive templates overrides it (asserted only) | ✔ shown | ◆ breakpoints and design variables in the SCSS (decision 6) | run 2 E5; run 3 C2; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-400--2026-12-14.md#L43) |
| <a id="f-ay"></a>`AY` | **Design Variables Defined, Used Unevenly** -- `--color-accent` is never referenced and duplicates `--color-star`; `--color-card` is used once while nine hard-coded `#ffffff` sit in the CSS and one inline on `front-page.php`; `border: 1px solid var(--color-border)` repeats eight times plus once inline; 99 hard-coded length occurrences, not 102 | ✔ shown (one count corrected) | ◆ decision 6: variable set and mixins | run 2 E1 to E4; run 3 C3 to C5; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-400--2026-12-14.md#L45) |
| <a id="f-az"></a>`AZ` | **Naming** -- flat hyphenated names, no BEM, no utilities; inconsistent prefixes; six heading-tied selectors; three classes used once; WordPress emits its own pagination classes and 113 generated DOM classes the theme does not style; five WordPress inline `<style>` blocks on every page | ✔ shown | ◆ decision 6: naming convention and what the SCSS must cover of WordPress's own markup | run 2 E7 in part; run 3 C6, C7, N1, N2, N3; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-400--2026-12-14.md#L47) |


### Ops and compose


This group contains 3 findings (`BA` to `BC`).


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| <a id="f-ba"></a>`BA` | **The Source Database Has No Door From The Host** -- `docker-compose.yml` publishes no host port for the database; `db/dump.sql` imports only when the volume is empty | ✔ shown, ↻ reproduced | ◆ the importer reaches MariaDB over the compose network, not the host | run 1 N26; run 4 F15; [spec](specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#L43); private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)) |
| <a id="f-bb"></a>`BB` | **Destination Defaults That Bite** -- gunicorn binds 127.0.0.1 and serves no `/static/`; one sync worker queues logins (4 concurrent login requests 0.61 seconds, 4 workers 0.18); `DJANGO_ALLOWED_HOSTS=""` with DEBUG off returns 400 on every path; `migrate` without `makemigrations` reports success with the table missing; `postgres:18` cannot start with its volume at `/var/lib/postgresql/data` | ✔ shown, ↻ reproduced | ◆ the destination compose: bind address, workers, static files, allowed hosts, the PostgreSQL 18 volume path | run 5 F46 to F49; run 6 F25, F31; run 7 D01, D02; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-310--2026-12-14.md#L23) |
| <a id="f-bc"></a>`BC` | **Destination Services Attached To The Old Stack's Network** -- the destination compose joins the WordPress network to reach MariaDB, so the old teardown cannot remove the network while the destination runs | ✔ shown in part | ◆ network topology for the migration window | run 7 D03; [spec](specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#L43); private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)) |


### Security


This group contains 2 findings (`BD` and `BE`).


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| <a id="f-bd"></a>`BD` | **The Shared HMAC Key Makes Every Service An Issuer** -- the HS256 key sits in every service's compose environment; a JWT minted with it is accepted as editor; a wrong key gets 403 | ✔ shown, ↻ reproduced | ◆ asymmetric signing, or accept that main can mint (see `AJ`) | run 4 F63; run 6 F32; run 7 D31; [evidence](evidence/EVIDENCE__ca-wp-to-django--module-300--2026-12-14.md#L24) |
| <a id="f-be"></a>`BE` | **Stored Script Reaches One Page** -- a `<script>` inserted by a probe into a review body reaches the single review page unescaped (stripped by `wp_kses_post` on the brand page, printed raw by `the_content()` on the single review page); the shipped dump holds no script | ✔ shown in part | ◆ sanitize on import or on render | run 1 N15; run 4 F41; run 7 S19, S20; [spec](specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#L62); private records (raw runs live outside this repository; see [how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)) |


## Not Required


<details>
<summary>Not required: 20 findings the brief does not ask us to fix (open to read)</summary>


Same columns as above. The decision column reads ○ because none of these forces a rebuild decision.


IDs `A` to `J`:


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| `A` | **No Foreign Keys In The Source** -- `wp_postmeta` and `post_author` carry no constraint in MariaDB; no review is orphaned today | ✔ shown | ○ context for the import | run 1 N13 |
| `B` | **The Old Site Is Not Static** -- reading public pages writes `wp_options` transients and Yoast indexable rows; content tables do not change | ✔ shown, ↻ reproduced | ○ it is why dump checksums and baseline counts drift between runs | run 4 F01; run 5 F02 in part, F26; run 6 F15; run 7 S17, S34 |
| `C` | **Seed Is Not Idempotent And Exits 1** -- `scripts/seed.sh` keys on titles, returns early without updating review meta, rewrites brand ACF meta every run, and exits 1 at its plugin-install line on the shipped stack | ✔ shown | ○ the "idempotent" claim in `scripts/seed.sh` line 3 and README line 80 is wrong | run 1 N07 in part; run 5 F03; run 7 S15; run 10 C05, N01, N08 |
| `D` | **N Plus One** -- `reviews.count()` once per brand is N queries, twice is 2N; a sliced `Prefetch` runs one extra query for the page and returns full objects | ✔ shown | ○ it decides the list endpoint's query plan | run 9 B04 in part, B16 |
| `E` | **Versioning Classes** -- how each DRF versioning class reads the version | ✔ shown in part | ○ context only | run 9 B18 |
| `F` | **Key Material Edges** -- PyJWT warns on an HMAC key shorter than the hash output; RS256, PS256, ES256 and EdDSA need `cryptography` | ✔ shown, ⚡ one broken under variation | ○ beyond choosing a key length of at least 32 bytes | run 6 F39; run 8 A02, A05 |
| `G` | **Known Credentials Work On The Old Site** -- `admin`/`admin` and the seeded `changeme` log in at the real form | ✔ shown | ○ test data | run 1 N18; run 7 S32 |
| `H` | **Version Specifiers** -- `~=1.4` excludes 2.0.0; a pre-release is excluded unless asked | ✔ shown, ⚡ broken under variation | ○ context only | run 8 A23, N10 |
| `I` | **pymysql Reports The Wrong Version** -- 2.2.8 reported, package 1.2.4; no defect | ✔ shown | ○ no defect | run 7 D04 |
| `J` | **Six Recent Reviews, Dates, Star Rounding** -- 6 latest reviews, date follows `TIME_ZONE`, star count is the floor | ✔ shown | ○ beyond parity | run 4 F42; run 7 S04 |


IDs `K` to `T`:


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| `K` | **Reference Equals Theme Equals Served** -- `reference/theme.css` and the theme's `style.css` are identical rule for rule, and the served CSS (200, `text/css`, 6,622 bytes) is byte-identical to the file | ✔ shown, ↻ reproduced | ○ it settles that the SCSS compiles to one known target | run 2 E6; run 3 C1 |
| `L` | **Contrast** -- the eight text-on-background pairs as rendered pass at 4.5:1 or better except those the review named; non-text borders fall below 3:1; only width 1280 was measured | ✔ shown (part not tested) | ○ beyond the brief's basic a11y expectations | run 2 E8 in part; run 3 C8, N4 |
| `M` | **The Documented Start Works, The Documents Are Wrong In Detail** -- `cp .env.example .env; make up` reaches healthy with all 71 posts about 3 seconds after `up`; the README's "3 static pages" is wrong (4 published pages and 1 draft), "~30 fields" (CHALLENGE.md line 105) is wrong, "idempotent" (`scripts/seed.sh` line 3 and README line 80) is wrong; the content counts (5 brands, 60 reviews, 8 reviewers plus admin) are right | ✔ shown, ↻ reproduced | ○ the rebuild's README should not repeat the wrong claims | run 4 F04; run 5 F01, F05; run 6 F01; run 7 S13 to S15 |
| `N` | **Cold Start Of The New Stack** -- API 200 after about 2 seconds, fingerprints identical across cold starts; the brand fingerprint after a second import takes a different value on each run because of the re-stamped `updated_at` | ✔ shown, ↻ reproduced, ≠ differs | ○ context only | run 6 F41 |
| `O` | **Management Command Edges** -- exit codes of `CommandError` | ✔ shown, ≠ differs | ○ context only | run 10 C18 |
| `P` | **Collations** -- MariaDB `utf8mb4_unicode_520_ci`, PostgreSQL `en_US.utf8`; all source tables utf8mb4 except `wp_yoast_seo_links` (utf8mb3) | ✔ shown | ○ context only | run 1 N24; run 6 F42 |
| `Q` | **Anonymous REST Exposes More Than The Users List Shows** -- `yoast_head_json` serves the Yoast title and description and the avatar URL carries the SHA-256 of the email | ⚡ broken under variation | ○ relevant only if WordPress stays up during cut-over | run 10 C01 |
| `R` | **Remote-User Header Spoof** -- with `RemoteUserAuthentication` and its backend, a header naming an existing user authenticates with no credentials and creates a row on first request | ✔ shown | ○ a warning against that authentication class behind a proxy | run 8 A16 in part, N05 |
| `S` | **Known Credentials In The Repository** -- `admin`/`admin` in the README and CHALLENGE, `changeme` in `seed.sh`, 9 bcrypt hashes in the committed dump | ✔ shown | ○ the rebuild must not carry them into the auth service unchanged | run 1 N18; run 6 F43 |
| `T` | **Nothing To Run For The React Component** -- the challenge ships no React code, so Delta tested the endpoint behaviors the component would meet (bare-array default, page-past-end 404, ignored parameters, ties, NULL first, snippet shape) and nothing of the component itself | no probe | ○ nothing to run | no probe id |


</details>


## Disproven


<details>
<summary>Disproven: 17 claims, so nobody chases them (open to read)</summary>


Same columns as above. Verdict words follow the record; the decision column says what, if anything, is left to do.


IDs `A` to `I`:


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| `A` | **Postmeta Is About 30 Fields Per Brand** -- each brand has 10 `wp_postmeta` rows, each review 8 | ✖ disproven as written | ◆ decision 2 of the challenge rests on a false premise | run 4 F10; run 5 F04; run 7 S13 |
| `B` | **DB Healthcheck Passes Before The Dump Loads** -- healthy and the 71 rows arrive together, about 3 seconds after `up` | ✖ disproven | none | run 5 F59; run 6 F01 |
| `C` | **Character Set Loss On The Database-To-PostgreSQL Path** -- em dashes and multibyte bodies survive | ✖ disproven | none | run 5 F60 |
| `D` | **Importing rest_framework Without Settings Raises** -- disproven for the bare import; it is the DRF classes (`BaseAuthentication`, `BasePermission`, `APIView`) that raise | ✖ disproven (narrowed to the DRF classes) | none | run 5 F61; run 8 A18, N07 |
| `E` | **Serving Public Pages Writes Nothing To The Database** -- run 7 S16 marked it disproven, but its own raw file shows `before=141 after=141` and an empty diff; the grader marked it asserted only and the verify lane upheld that | asserted only (the run's "disproven" is not supported) | other runs showed writes to `wp_options` and Yoast tables, so the fact stands on those probes, not on run 7 S16 | run 7 S16 |
| `F` | **Algorithm Confusion With A Public Key And [HS256, RS256]** -- the library refuses it | ✖ disproven as a risk | none | run 8 A07 |
| `G` | **A Brand Repeated Or Missing Across Pages After A Write** -- disproven in the setup tested; the drift exists under offset paging with an insert or delete between pages | ✖ disproven in the setup tested | the claim depends on the write | run 4 F54b disproven; run 9 B07 shown |
| `H` | **Review Count Ties Reorder After Re-Import** -- narrowed: the order under ties is arbitrary and changes with `VACUUM FULL` or reloads; a re-import by itself did not reorder in the fireteam passes | ✖ narrowed | none | run 4 F54a; run 9 B10 |
| `I` | **Blind Upsert Moves updated_at On Every Row** -- true on the per-row path, false on the importer's bulk path (0 of 65), while still overwriting the edit | ✖ disproven on the bulk path | none | run 10 C08 |


IDs `J` to `Q`:


| ID | Finding | Verdict | Decision | Proof |
| --- | --- | --- | --- | --- |
| `J` | **A Refresh JWT Is Blacklisted After Rotation** -- only with the blacklist app installed; without it the reused refresh is accepted | ✖ disproven without the blacklist app | none | run 8 A11 |
| `K` | **Reversed Write Order Fails** -- only on an empty destination; on a populated one it succeeds | ✖ disproven on a populated destination | none | run 10 C17 |
| `L` | **Checkpoint Resume With >= Loses Nothing** -- with a non-unique key under `LIMIT` paging it loses 0 to 7 rows depending on the crash point | ✖ disproven | none | run 10 C15 |
| `M` | **One Source Edit Gives Updated 1, Created 0, Same State As A Fresh Run** -- a term rename creates a sixth industry | ✖ disproven | none | run 10 C19 |
| `N` | **The 102 Hard-Coded Length Occurrences** -- the raw output says 99 | ✖ disproven (count corrected) | none | run 3 C4 |
| `O` | **The Collation Test In Run 6 F42** -- the upper-case URL 200 comes from WordPress lowercasing the request, not from collation; the SQL collation facts hold | ✖ disproven (the test did not test collation) | none | run 6 F42 |
| `P` | **87 Of One Model's 234 Cross-Check Flags** -- wrong on the raw files (see the cross-check triage table in How It Ran) | ✖ disproven | none | cross-check triage |
| `Q` | **The 254 Missing Plugin Assets Changed A Probe** -- refuted: seven runs re-ran on both bases and agree probe for probe; the differences are tie orders landing either way, one import statement count, and two stdout-only probes | ✖ disproven (refuted) | none | probe suites, both bases |


</details>


## Version Facts


- **`A`**: `What The Challenge Pins` -- only the WordPress side: `mariadb:11`, `wordpress:6.9-php8.3-apache`, `wordpress:cli-php8.3`, `phpmyadmin:5` in `docker-compose.yml`; no Python, Django, PostgreSQL, Node or React version appears in CHALLENGE.md or README.md. The shared library is to have "its own pyproject.toml, versioned".
- **`B`**: `What Delta Ran` -- old stack by image digest: MariaDB 11.8.10, PHP 8.3.31, WordPress 6.9.4, Yoast SEO 27.6, ACF 6.8.1. Destination at the current releases of Dec 10 2026: Python 3.13.18 or 3.14.11, Django 6.1.4, djangorestframework 3.18.3, django-filter 26.2, gunicorn 27.0.1, psycopg 3.3.10, PyJWT 2.15.1, djangorestframework-simplejwt 5.5.1, PostgreSQL 18.7.
- **`C`**: `Version-Sensitive Facts` -- `postgres:18` moved the data directory (run 7 D01); Django 6.1 `SlugField` defaults to `max_length` 50; DRF 3.18 with no settings returns a bare array; simplejwt 5.5 defaults to HS256 with `SIGNING_KEY = SECRET_KEY`; WordPress 6.9 hashes are `$wp$2y$`, not the older `$P$` phpass; Python 3.13 against 3.14 changed only traceback paths and `pip` notice lines.
- **`D`**: `What A Rebuild On Older Pins Would Have To Re-Check` -- a Django 5.x or DRF 3.15 destination was never run; the DRF and simplejwt defaults above come from the 3.18 and 5.5 documentation and the running system, and run 8's report names which facts rest on documentation alone.


## Open Items


- **`A`**: `Two Weak Spots In The Records` -- run 9 B15's SQL length cannot be reproduced from the delivered code (the code changed between its first and cold run), and run 7 S16's "disproven" rests on a raw file that shows the opposite. Both are marked in the grades and fireteam reports. Do not cite B15's SQL length or S16's "disproven".
- **`B`**: `Browser Probes Are Not Re-Runnable` -- runs 2 and 3 drove a headless browser the records do not hold whole, so the suites fail those lines (6 of 10 probes in run 3, 8 of 9 in run 2); the rendered contrast and inline-style facts rest on the original outputs and the graders' reads.
- **`C`**: `Seed Probe Hangs` -- the seed-idempotency probe (run 1 N07) waits forever on a wp-cli container; it needs a timeout before reuse (the suite cap of 900 seconds per probe now stops it from blocking a suite).
- **`D`**: `Kept On Request` -- the fireteam reports (126 proofs), the verify-lane results and the two-base suite comparisons exist as commands and raw output, available on request.
- **`E`**: `Chat-App Leads Are Unproven` -- the Hydrogen and Carbon leads (89 and 100 claims) were scored against the record, not proven on the stack; a verify lane on the Hydrogen set is the next lane if a second reviewer's leads are to be tested.
- **`F`**: `The Verify Lane Count` -- the triage leaves 41 flags (computed) and the verify lane settled 42 flag lines (12 upheld, 28 refuted, 2 not tested); the one-line difference is not reconciled in the record.
- **`G`**: `One Proof Inside This Repository` -- not yet done: one provable example run inside the Django project by the same method (a cross-check, a verify lane, the probe suite, and the standing order), so a reader can reproduce it without Delta's own records. Whether Delta itself is made public is open.
- **`H`**: `What Delta Would Say First` -- the rebuild's hardest facts are data facts, not framework facts: the stored average is wrong, the review key is not unique, one slug is too long, the dates are naive UTC, the bodies are HTML and the single review template prints them raw, and the WordPress ids must survive into the auth service or every JWT names the wrong person. The framework facts (DRF defaults, simplejwt key sharing, PostgreSQL null order, offset drift) are the defaults doing what their documentation says, each shown on the running system and most re-executed by a fireteam.


## Credit


Credit: Helper - MacBook Pro (adbf8def), Opus 5.5; Editor subagent, Sonnet 5.5; Designer subagent, Sonnet 5.5; Researcher subagent, Sonnet 5.5; findings by Delta Company
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
