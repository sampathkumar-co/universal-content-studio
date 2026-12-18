# Growth intelligence

Request or ingest authorized YouTube Studio/Instagram Insights exports. Use official APIs when configured. Record platform, content ID, format, publication date, measurement window, audience, traffic source, paid/organic status and metric definitions. Do not equate views across platforms. Public competitor counts cannot reveal private retention or reach.

Diagnose in stages: recommendation eligibility/account status; distribution and impressions; click or viewed-vs-swiped behavior; retention by timestamp; shares/saves/comments; profile and follower conversion; leads and sales. Map retention dips to actual scenes. Compare with matched prior content of similar length, format, audience and age. Separate observations, plausible explanations, competing explanations, confidence and next experiment. Missing data means unknown, not zero. Do not assert shadow bans or guaranteed virality.

Test one primary variable where feasible (hook, packaging, pacing, concept, CTA); predefine metric and observation window. Report sample sizes, confounders and uncertainty. Use authorized tracking links and aggregate conversion data. Maintain a local learning log with creative attributes, metrics, hypotheses, results and decisions. Do not automatically change permanent rules based on one post.

For a time-specific pacing test, give `growth_evidence.py` retention rows with `retention_definition`, `retention_source`, and `retention` points containing `seconds` and `fraction`. Attach optional `edit_beats` with `start`, `end` and `purpose`. The helper compares the loss over identical short time spans using at least five matched posts, each with at least 200 qualified starts. It can nominate a specific editing window, one intervention, and a completion guard. Check the actual scene and transfer only the proposed variable to the next experiment.

Official references: https://developers.google.com/youtube/analytics/metrics and https://developers.facebook.com/docs/insights/references/ .

## Live provider commands

Run these only after the account owner authorizes access. Enter the short-lived access token at the hidden prompt. The CLI makes GET requests to the named provider, does not follow redirects, and stores successful reports in `provider_reports` in the same SQLite database as the local observations.

```powershell
python platform_insights.py youtube metrics.db VIDEO_ID 2026-08-01 2026-08-31
python platform_insights.py youtube metrics.db VIDEO_ID 2026-08-01 2026-08-31 --retention
python platform_insights.py instagram metrics.db MEDIA_ID --version vNN.0 --metrics views,reach,saved,shares
python platform_insights.py history metrics.db VIDEO_ID youtube
````

Use a YouTube user OAuth token authorized for Analytics reports. For Instagram Login, use a professional account, an Instagram user token, and the basic and insights permissions for that login type. Replace `vNN.0` with the approved Graph version. Metric availability depends on media type and version. Keep native counts and report windows. Paid/organic context, swipe-away, completion, click-through and revenue attribution require separate supported reports or authorized exports. Reach, views and impressions have distinct definitions. YouTube's elapsed video time ratio is a fraction of video duration, and its audience watch ratio can exceed one after rewatches. [YouTube reports](https://developers.google.com/youtube/analytics/reference/reports/query) · [Meta Insights](https://developers.facebook.com/documentation/instagram-platform/insights)

Provider reports and normalized local observations coexist. Compare only matching platform definitions and measurement windows. The local import can continue accepting other authorized metrics or commerce exports using its documented fields. Evidence for a website conversion or sale should include the actual conversion source, window and attribution rule.

## Learning journal

Use `python learning.py metrics.db BRAND --add entry.json` to append an observation, hypothesis, experiment plan or experiment result. Omit `--add` to read a brand's entry history. An experiment result refers to the plan ID returned when the plan was stored. See `FIELDS` in `learning.py` for the required keys. Treat results with weak samples, unmeasured confounders or inconsistent windows as tentative. Consult the brand's prior entries when proposing the next creative test.

## Reach and public competitor analysis

Use `python growth_evidence.py export.json` when you have authorized first-party counts and time-stamped, shareable public observations. Use one row per post per observation window. A row must include `id`, `platform`, `format`, `view_definition`, `duration_seconds`, `published_at` and `observed_at`. Datetimes need time zones. First-party rows also require matching `distribution` (paid or organic), `window` and `funnel_definition`. See the tool's field lists for optional counts. Top-level keys are `first_party`, `prior_posts`, `public_target`, and `public_competitors`. Each competitor row can cite `source`.

Use the matched median and sample size to distinguish distribution, opening response and completion. If viewers see the first frame but rarely start, test whether the first picture promises something specific and clear. If starts are healthy and viewers leave during explanation, test moving the proof closer to the promise. Check traffic composition, audience familiarity and post age before attributing changes to creative. Public views and interactions can help identify clips to study. Tag their observable opening, proof and payoff and record player timecodes. Public counts cannot reveal private retention or prove why a technique worked.
