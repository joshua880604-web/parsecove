# ParseCove

A browser-local developer toolbox with 24 tools, 14 guides and 3 task collections across 45 indexable pages. Try it at [parsecove.com](https://parsecove.com/).

## Use the tools

| Tool | What it does |
| --- | --- |
| [Unix timestamp converter](https://parsecove.com/unix-timestamp-converter/) | Convert seconds or milliseconds to dates, convert timezone-explicit dates to timestamps, and check current Unix time. |
| [PX to REM converter](https://parsecove.com/px-to-rem/) | Convert PX to REM or REM to PX with a custom root font size, including lists of values. |
| [REM to PX converter](https://parsecove.com/rem-to-px/) | Start with REM values, set the computed root font size, and copy or download pixel results as CSV. |
| [CSS clamp font-size generator](https://parsecove.com/css-clamp-generator/) | Set two font sizes and viewport widths, copy fluid CSS in px or rem, and inspect an isolated viewport at different root sizes. |
| [HTML entity encoder / decoder](https://parsecove.com/html-encode-decode/) | Encode HTML characters or decode named/numeric references once, with text, attribute and semicolon-only decoding contexts. |
| [URL encoder / decoder](https://parsecove.com/url-encode-decode/) | Separate component, full URI and form-value modes; preserve plus semantics and reject malformed percent-encoded UTF-8. |
| [URL parser](https://parsecove.com/url-parser/) | Inspect HTTP/HTTPS components, resolve relative references with an explicit base, preserve repeated query pairs and report malformed percent-encoded fields. |
| [Remove duplicate lines](https://parsecove.com/remove-duplicate-lines/) | Retain first or last matching lines in source order, set comparison and blank-line rules, and copy or download exact LF/CRLF output. |
| [Text to binary](https://parsecove.com/text-to-binary/) | Encode UTF-8 text as complete 8-bit bytes, decode binary strictly, inspect byte values and download original bytes even when UTF-8 fails. |
| [JavaScript regex tester](https://parsecove.com/regex-tester/) | Inspect native JavaScript matches, captures and UTF-16 ranges; preview bounded replacements in a terminable worker and export exact JSON reports. |
| [JSONL viewer](https://parsecove.com/jsonl-viewer/) | Inspect JSONL/NDJSON source lines, page and search records, locate errors and export JSONL or a JSON array with exact number tokens. |
| [UUID v4 generator](https://parsecove.com/uuid-generator/) | Generate up to 1000 random identifiers using Web Crypto; reformat the same batch as lines or a JSON string array. |
| [Base64 decoder and encoder](https://parsecove.com/base64/) | Decode UTF-8 text or encode it using standard Base64 or Base64URL, with explicit padding controls and validation. |
| [Base64URL decoder and encoder](https://parsecove.com/base64url-decode/) | Decode the URL-safe alphabet as UTF-8 text or hex, encode with optional padding, compare standard Base64 and download original bytes. |
| [Base64 to image converter](https://parsecove.com/base64-to-image/) | Preview PNG, JPEG, GIF or WebP bytes and download the original image, or encode a local image as Base64. |
| [Image to Base64 converter](https://parsecove.com/image-to-base64/) | Start with an image file and copy or download a complete data URL, raw Base64, HTML image tag or CSS background declaration. |

The toolbox also includes [HEX to RGB](https://parsecove.com/hex-to-rgb/) with explicit alpha-byte rounding, [JSON unescape / escape](https://parsecove.com/json-unescape/) with separate string formats and one-layer decoding, and [HEX to text](https://parsecove.com/hex-to-text/) with strict UTF-8 and original-byte downloads.

The tools are free to use without an account. Conversion inputs are processed in your browser; they are not uploaded to a conversion API. Supported formats, size limits and validation rules are documented on each tool page and below.

`encoding_pages.py` renders the HTML, URL and UUID entry points. HTML uses the pinned local `entities` bundle (including its license); URL and UUID do not load that parser. HTML output stays plain text, URL inputs are never fetched, and UUID v4 generation uses Web Crypto with no Math.random fallback. HTML/URL accept 250,000 input UTF-16 code units and 3,000,000 output characters. UUID batches are limited to 1000. The shared controller clears stale output after input changes, preserves exact clipboard/download text and keeps values out of storage and navigation URLs. `node --test tests/encoding.test.mjs` checks context, Unicode and UUID generation rules. `PARSECOVE_TEST_URL=http://127.0.0.1:3016 python3 tests/encoding_tools.py` checks all 2231 HTML5 named references, native browser URL modes, exact control-character copies/downloads, inert markup, capability failures, stable UUID reformatting and responsive layouts.

`url_parser_page.py` supplies the URL inspector and worked examples. `url-parser-core.js` uses the native WHATWG URL API for structure, then strictly decodes each query field with an explicit plus-sign rule. It retains the original input, serialized fields, ordered duplicates and the distinction between a missing equals sign and an empty value. Invalid query fields retain their encoded spelling with null decoded values and field-specific errors. Relative references require an explicit HTTP/HTTPS base; pasted addresses are never fetched, saved or put into the address bar. Inputs are capped at 250,000 UTF-16 code units, queries at 500 nonempty pairs and exports at 3,000,000 characters. Table cells are abbreviated at 180 code points; JSON copy/download retain complete values. `tests/url-parser.test.mjs` verifies parsing and boundary rules; `tests/url_parser.py` exercises real browser copying, downloads, stale-output clearing, navigation, local processing and responsive/static content. The existing URL query guide links to this inspector for repeated-parameter diagnostics.

`dedupe_lines_page.py` renders the physical-line cleanup tool. Its native `dedupe-lines-core.js` module compares exact line text by default, optionally uses locale-independent lowercase and ECMAScript trim() as comparison keys, and retains original text in source order. Blank-line exclusion is separately counted. LF/CRLF/CR input boundaries are accepted; the browser editor normalizes its line breaks. An explicit LF/CRLF export policy and final-separator option govern clipboard and UTF-8 TXT download. A terminal separator does not create another source item. Retained blank items can make the textual representation ambiguous when no separator is appended; counts describe retained source lines. Limits are 1,000,000 UTF-16 code units and 100,000 lines, with 100 removal previews of at most 120 code points. Full output remains intact. The tool does not parse CSV, equate JSON values, sort, upload or persist text. The Data & text collection, JSONL viewer and existing CSV/JSONL workflow link to it with record-boundary cautions. `tests/dedupe-lines.test.mjs` and `tests/dedupe_lines.py` cover retention, framing, Unicode, boundaries, provenance, exact exports and browser navigation.

`binary_page.py` renders text-to-binary and binary-to-text conversion. `binary-core.js` uses native TextEncoder and fatal UTF-8 decoding with BOM preservation. Binary input accepts ASCII whitespace only at whole-byte boundaries; every segment has a bit count divisible by eight. No prefixes, partial-byte padding, Unicode normalization or alternate character set is guessed. Text is limited to 250,000 UTF-16 code units, binary input to 2,000,000 characters and conversion to 200,000 bytes. Space, line and contiguous output formats change notation only. The editor normalizes pasted CR/CRLF; decoded Copy/TXT output retains CR, LF, NUL and U+FEFF through a separate exact-text target. Output has no added framing. Invalid UTF-8 retains inspected bytes and BIN download, with no text result; malformed bit syntax clears all prior results. The byte table shows 128 rows, while output and downloads remain complete. `tests/binary.test.mjs` and `tests/binary_tool.py` check byte coverage, strict decoding, limits, Unicode, control-byte downloads, stale state and navigation. The encoding collection, HEX tool and existing troubleshooting guide provide related entry points.

`regex_page.py` supplies the JavaScript RegExp workbench. Every run creates a module worker using `regex-worker.js`; `regex-runner.js` allows 5 seconds to start and 2 seconds to execute, then terminates on completion, failure, timeout or cancellation. There is no page-thread fallback. `regex-core.js` uses native matching, explicit Unicode zero-width advancement and a bounded JavaScript replacement-template implementation tested against native String.replace. Limits: pattern/template 10,000 UTF-16 units each, flags 16, source 200,000, 500 recorded matches, 100 numbered captures per match, 500,000 units of aggregate matched/captured values, 1,000,000 replacement units and 3,000,000 JSON characters. An extra match marks the report limited and blocks replacement; other size failures are explicit. JSON null distinguishes unmatched captures from empty strings; d supplies ranges. Exact JSON preserves unpaired surrogates, while ill-formed replacement text cannot be copied or exported as TXT. The table shows 100 matches; highlighting uses 20,000 source units and avoids split surrogate boundaries. Editing any input cancels pending work and clears old output. Leaving or hiding the page also terminates a pending worker. Markup is inert and input never enters storage or navigation URLs. The existing JSON.parse guide now explains the separate JSON string layer for regex patterns; the text collection and line cleanup tool link to the tester. `tests/regex.test.mjs` compares replacement token rules and worker lifecycle behavior; `tests/regex_tool.py` verifies real worker timeout/cancellation, native matches, exact exports, limits, markup and responsive/static content.

The CSS clamp generator uses explicit reference-root and viewport assumptions, sorted size bounds for decreasing type, and up to 10 decimal places in the copied expression. Its preview has a real isolated CSS viewport, visually scaled to fit; changing the preview root freezes the generated CSS to show shifted rem breakpoints. `node --test tests/clamp.test.mjs` checks the model; `python3 tests/clamp.py` verifies the generated syntax in Chromium, clipboard, root changes, validation, navigation and responsive controls. Browser UI zoom and accessibility of a consuming layout require separate checks.

## Read the guides

[Developer guides](https://parsecove.com/guides/) connects worked explanations to the conversion tools. The first guide, [REM vs EM](https://parsecove.com/guides/rem-vs-em/), includes a root/parent/child comparison, nested font examples, source references, an in-page glossary and FAQ. The registry, static content and article metadata live in `guide_pages.py`. Guide publication dates are explicit content dates and do not change on every build. [How to save a Base64 image](https://parsecove.com/guides/save-base64-image/) adds a complete PNG fixture, copyable data URL, checked JavaScript and Python download examples, troubleshooting, terms and FAQ. Its source is `image_save_guide.py`. [Unix timestamps: seconds vs milliseconds](https://parsecove.com/guides/unix-timestamp-seconds-vs-milliseconds/) adds a unit comparison that runs in the browser, explicit-unit tool examples, UTC and offset checks, and executable JavaScript/Python snippets in `timestamp_units_guide.py`.

`python3 tests/guides.py` verifies the comparison against actual browser CSS, defaults and invalid inputs, copy, navigation, static content, structured data and responsive layouts.

[Invalid Base64: why decoding fails](https://parsecove.com/guides/fix-invalid-base64/) adds nine complete public samples, separate encoding and UTF-8 results, strict JavaScript/Python checks, terms and FAQ. Its source is `base64_errors_guide.py`.

Three connected workflow guides live in `workflow_guides.py`: [JSON.parse errors and precision](https://parsecove.com/guides/json-parse-errors/), [CSV, JSON and JSONL records](https://parsecove.com/guides/csv-json-jsonl/), and [URL query encoding](https://parsecove.com/guides/url-encoding-query-parameters/). They include seven native parse cases, two explicit CSV type policies and three query round trips. `workflow-guide-fixtures.json` supplies complete inputs; the guide labs in `dist/assets/workflow-guides.js` use native APIs or the existing local converter. Only the record guide loads the CSV parser. Examples remain readable without JavaScript, and dynamic results use text/value assignment. The five published JavaScript snippets are executed from the generated HTML by `tests/workflow-guides.test.mjs`. `PARSECOVE_TEST_URL=http://127.0.0.1:3018 python3 tests/workflow_guides.py` checks native failures and strict-tool differences, exact copying, real cross-tool handoffs, JSONL export blocking, HTML attribute parsing, seven tool backlinks and responsive/static content.

Two more worked guides in `advanced_guides.py` cover [JavaScript regex flags, groups and replacement](https://parsecove.com/guides/javascript-regex-capture-groups/) and [UTF-8 units and byte representations](https://parsecove.com/guides/utf8-bytes-characters/). Ten fixed regex cases use the existing terminable worker; ten byte cases compare independent expected UTF-8, binary, HEX and Base64 values, including composed/decomposed accents, a joined emoji, BOM, controls and invalid UTF-8. `advanced-guide-fixtures.json` provides complete values, with Python-produced byte expectations. `advanced-guides.js` switches cases locally and clears stale regex results while a new worker runs. Static default examples and prose remain readable without JavaScript. Both guides connect tools, existing guides and their topic collections; dates are explicit content dates.

The existing CSV/JSON/JSONL guide now includes a four-line cleanup that retains three valid records. Exact duplicate source text is removed while false/False strings and leading-zero IDs survive. The full source, cleaned JSONL and validated array are copyable; a later CSV handoff is verified. `tests/advanced-guides.test.mjs` executes all five newly published snippets and checks every fixture against native JavaScript or independent byte encodings. `tests/advanced_guides.py` exercises live examples, exact copying, real tool handoffs, case-sensitive cleanup, navigation, structured data and responsive/static content. The regex guide includes capture access and replacement rules; the encoding guide compares ASCII, UTF-8 BOM behavior and exact HEX/Base64 lengths.

The [UTF-8 BOM guide](https://parsecove.com/guides/utf8-bom/) in `bom_guide.py` distinguishes leading signatures from embedded U+FEFF, compares complete byte cases and provides two runnable JavaScript examples. `bom-guide-fixtures.json` includes absent, repeated, partial, malformed and non-UTF-8 inputs plus exact CSV/JSONL files. The parent UTF-8 guide keeps a short BOM summary and links to this focused workflow. Tests check unchanged payload bytes, decoder policies, CSV acceptance, JSONL rejection and successful validation after an explicit one-prefix removal.

Two decision guides in `decision_guides.py` cover [fluid typography with CSS clamp()](https://parsecove.com/guides/css-clamp-fluid-typography/) and [reading a JSON diff](https://parsecove.com/guides/compare-json-files/). The first derives one fixed rule, measures it in an isolated browser viewport and distinguishes root changes from actual zoom checks. The second interprets complete API responses through eight cases: object/array order, exact numbers, types, missing/null fields, pointer escaping and duplicate keys. They connect their tools, collections and related guides. They address separate review tasks rather than requiring one guide per tool.

`decision-guide-fixtures.json` supplies the complete public cases. The generator accepts only `?example=guide-fluid`; JSON Compare accepts the eight fixed `guide-…` tokens from the fixture allowlist. Unknown tokens and arbitrary URL inputs are ignored. These additions bring the sharing allowlist to 26 public examples. `node --test tests/decision-guides.test.mjs` executes the published pointer code and checks all fixtures against the production engines. With `python3 tests/serve_embed.py` running, `python3 tests/worked_decisions.py` verifies browser font measurements, exact reports and clipboard bytes, all nine tool handoffs, invalid-state clearing, no-JavaScript content and ten responsive layouts. Preview measurements wait for the browser to recalculate viewport units and discard outdated callbacks.

## Sharing public pages

All 24 tool pages and 14 guides have a Share button beside the heading. `share_pages.py` supplies build-time public metadata and the fixed example allowlist; `sharing.js` handles the native dialog, exact clipboard links, Markdown, cover preview and download. `share-core.js` accepts only the canonical HTTPS page and an explicitly listed example token. It never reads tool input, results, files, location search/hash or browser storage. The share dialog resets to the clean page URL whenever it opens. Device sharing is offered only when the browser exposes the API; cancellation, failure and unavailable clipboard access keep the copy/manual-selection path usable. Native share completion is described as a handoff, not proof of publication.

Every indexable page has a 1200×630 PNG Open Graph image and `summary_large_image` metadata. Forty-two distinct covers use first-party titles and fixed public examples; general informational pages reuse the site cover. Their SVG sources and manifest are generated by `python3 build.py`. PNGs are committed assets, so production builds use only Python's standard library. After changing cover content, run `python3 scripts/render_share_covers.py` in the browser QA environment. It checks text bounds, updates only changed PNGs and records source/image hashes. `tests/sharing.test.mjs` checks canonical/public-example links, metadata, image dimensions and source consistency. `PARSECOVE_TEST_URL=http://127.0.0.1:3027 python3 tests/sharing.py` checks real clipboard text, input exclusion, public examples, cover downloads, keyboard/focus behavior, responsive dialogs and mocked native-share outcomes; it never posts to external services.

## Share, Cite and Embed interface

The dialog keeps its tabs, close button and live copy feedback outside the scrolling content. Share prioritizes a clean page/public-example link and offers native device sharing where available, plus plain X, LinkedIn and email draft links. No provider SDK loads; the visitor reviews and sends from their chosen app. Copy buttons show a brief Copied state, clear on tab/format changes, and retain exact manual selection when clipboard access fails. Pending copy promises cannot write feedback into a different tab.

Cite is available on all 24 tools and 14 guides. Markdown, HTML links and plain text references always use the canonical page, independently of the public example selected in Share. The formatter escapes markup and adds no invented authors, dates or formal citation-style claims. `share-core.js` validates the public URL before constructing any destination or reference.

The three supported calculator embeds keep their copyable code above an explicitly loaded, toggleable live preview. Width/height changes update an open preview without replacing entered preview values; closing the preview, leaving its tab or closing the dialog removes its iframe. Other tools offer Share and Cite without an inactive Embed tab.

`python3 tests/sharing_ux.py` checks all 114 citation-format clipboard cases, intercepted social/email draft activations, private-value exclusion, stale-copy handling, denied clipboard access, complete tab keyboard behavior, preview cleanup and 15 responsive/scrolled layouts. Run `python3 tests/serve_embed.py` first. The established sharing, embedding and warm-cache browser tests remain regression checks.

Design references reviewed on 2026-11-30: [Omni Calculator documentation](https://www.omnicalculator.com/reports/documentation) for separate sharing/embedding/citation tasks, and [CodePen embeds](https://blog.codepen.io/docs/embeds/) for configurable, explicitly loaded previews and copyable embed code. These references inform interaction choices; ParseCove retains its own styling and local-input policy.

## Export public page resources

All 24 tools and 14 guides include an Export tab in the sharing dialog. Choose Markdown or plain text to preview and download a UTF-8 page summary with its description, canonical link and source reference; copying the same text remains available. The separate PNG download uses the existing 1200 × 630 public cover and a descriptive filename. These resources are independent of the public example selected in Share and contain no current inputs, files, results, location parameters or embed appearance settings.

`share-export-core.js` builds deterministic public files from the validated page metadata, escapes Markdown labels, validates the first-party cover path and derives safe filenames from the canonical route. The controller creates local Blob downloads only after a click, releases object URLs, and says that a download was requested rather than claiming a file was saved. A blocked download keeps the copy path available; clipboard denial selects the preview for manual copying. The new tab uses the existing keyboard/focus handling, with four compact touch targets on narrow screens.

`node --test tests/share-export.test.mjs` covers all 76 public file variants, existing cover assets, UTF-8, safe references and rejected formats/resources. With `python3 tests/serve_embed.py` running, `python3 tests/share_export.py` checks exact download and clipboard bytes on all 38 pages, byte-identical PNGs, file names/MIME types, real private-input exclusion, Blob cleanup, failure fallbacks, keyboard navigation and 15 responsive layouts. No email or social post is sent by these checks.

## Browser cache and script releases

`runtime_assets.py` publishes JavaScript, CSS and parser licenses under one content-addressed `/assets/runtime/<hash>/` tree. HTML entry points and relative imports/workers therefore stay on the same release even when a browser retains older `/assets/app.js` or sharing modules. The tree changes whenever one of its sources changes and can use immutable caching. `dist/assets/runtime-manifest.json` tracks the current tree and retains the latest three trees for pages left open across deployments; commit generated trees with the build. The original asset files remain the editable sources and unit-test entry points. Builds are deterministic and still use only Python's standard library.

Sharing has its own module entry point, `share-entry.js`, so a converter-controller load failure does not prevent the dialog from initializing, and a sharing load failure does not stop the converter. `python3 tests/runtime_assets.py` checks release URLs, module/worker paths and retention. `python3 tests/sharing_cache.py` uses Chromium's real HTTP cache, primes old unversioned script responses, verifies sharing/copy/embedding without clearing that cache, and checks sharing while the main app is unavailable. The test owns its local fixture on port 3030 and closes it afterwards.

## Deploy to Cloudflare Pages

Connect `joshua880604-web/parsecove` in **Cloudflare → Workers & Pages → Create application → Pages → Import an existing Git repository**. Use these settings:

| Setting | Value |
| --- | --- |
| Production branch | `main` |
| Framework preset | `None` |
| Build command | `python3 build.py` |
| Build output directory | `dist` |
| Root directory | Leave at the repository root |

The production build uses only Python’s standard library and the committed static assets. No server, Worker entrypoint, API keys or environment variables are needed. Pinned development dependencies reproduce the locally vendored parsers; Cloudflare does not need to rebuild those bundles. Git integration deploys future pushes to `main` automatically after the initial setup. This checkout alone does not create a Cloudflare project or authorize access to the account.

See [the deployment guide](DEPLOYMENT.md) for custom-domain setup and launch checks.

## Develop

- `python3 build.py` regenerates HTML, canonical metadata, structured data, sitemap and robots.
- `python3 -m http.server 3000 --directory dist` serves the static site.
- `npm test` verifies conversion functions.
- `python3 tests/browser.py` runs browser flows against localhost:3000 with Chromium installed at `/usr/bin/chromium`.

Conversion logic is in `dist/assets/core.js`. UI behavior is in `dist/assets/app.js`. All inputs stay in browser memory. No external scripts, analytics, fonts, APIs, cookies, or input history are added by the application. Hosting access controls may require sign-in independently of the application.

The two image routes share `image_pages.py` and the same byte-validation and encoding logic. `/base64-to-image/` starts with Base64 input; `/image-to-base64/` starts with a local file. The encoder offers complete local examples, clipboard output and text downloads for data URLs, raw Base64, HTML and CSS. It does not fetch remote image URLs or convert image formats.

`python3 tests/image_encoder.py` verifies file selection, PNG/JPEG/GIF/WebP byte round trips, four output formats and downloads, clipboard copy, invalid-file clearing, drag and drop, mode switching, metadata, internal links and responsive layouts against localhost:3000.

`python3 tests/rem_converter.py` checks default and batch conversion, custom roots, rounding, quick examples, clipboard and CSV output, invalid-input clearing, both modes, static metadata and responsive layouts against localhost:3000.

The Base64URL entry point uses the same strict RFC 4648 byte parser as the existing Base64 tool. It accepts URL-safe input only. Valid binary data remains available as hex, standard Base64 and original byte downloads when it is not UTF-8. It does not parse or verify whole JWTs. Its static reference content is in `base64url_page.py`.

`python3 tests/base64url.py` checks padded and unpadded values, Unicode, binary output and downloads, strict validation, both modes, metadata, static content and responsive layouts against localhost:3000. Browser tests accept an alternate origin through `PARSECOVE_TEST_URL`.

`python3 tests/image_save_guide.py` verifies the full published data URL, clipboard, original-byte downloads, executable JavaScript/Python and HTML examples, article metadata, links and responsive layouts. The two image tools accept `?example=png`, `?example=jpeg` or `?example=webp` to load predefined local fixtures. Other preset values are ignored; user-provided text and files are never added to URLs.

`python3 tests/timestamp_guide.py` checks both unit interpretations, negative and early timestamps, independent range errors, clipboard clearing, published code execution, explicit-unit tool presets, article metadata and responsive layouts. The timestamp converter accepts the predefined `?example=seconds` and `?example=milliseconds` links; custom input is never added to URLs.

`python3 tests/base64_errors_guide.py` checks the nine staged results, clearing and clipboard, executable published code, tool handoffs, allowlisted presets, metadata and responsive layouts. The text decoder accepts the fixed `?example=one-byte`, `unpadded`, `bad-padding`, `bad-character`, `url-safe` and `trailing-bits` examples. The Base64URL tool accepts `emoji`, `json` and `binary` examples. Unknown presets are ignored; custom input is never serialized into links.

Tool-specific FAQ additions live in `faq_content.py`. Each answer has a stable fragment identifier and links to a relevant worked guide. The questions stay on the tool page; no separate FAQ or short glossary pages are generated.

The three newer tools use `new_tool_pages.py`, `dist/assets/conversion-core.js` and `dist/assets/new-tools.js`. Their UI module loads only on their own routes. `npm test` covers original and new conversion functions; `python3 tests/new_tools.py` checks browser flows, downloads, clipboard, metadata, local processing and responsive layouts.

The two data tools, [YAML ↔ JSON](https://parsecove.com/yaml-to-json/) and [CSV ↔ JSON](https://parsecove.com/csv-to-json/), support pasted input, local UTF-8 files, examples, exact-result copying and downloads. Their static descriptions and type rules live in `data_tool_pages.py`; controllers and pure conversion modules live in `dist/assets/data-*.js`, `yaml-core.js` and `csv-core.js`. Each route loads only its required local parser. `dist/assets/vendor/` includes pinned versions, upstream licenses and bundle hashes. Run `npm ci` and `npm run vendor:data` to reproduce these bundles; no CDN or conversion service is used. Strict JSON validation rejects duplicate keys, malformed Unicode and unsafe integer literals before conversion. YAML uses the 1.2 core schema; unsupported tags, merges, multiple documents, non-string mapping keys and cycles are rejected. CSV defaults to string values, validates rectangular records, and exposes type inference, headers, delimiters, nested-cell serialization, spreadsheet formula protection and output line endings as explicit choices.

`npm test` includes format round trips, empty values, quoting, type preservation, limits, aliases, duplicate keys and unsafe integers. `python3 tests/data_tools.py` checks both data tools, file decoding, exact clipboard/download bytes, stale-file cancellation, local module loading, static metadata and responsive layouts.

The [HEX to RGBA converter](https://parsecove.com/hex-to-rgba/) accepts HEX and independent opacity. Its primary RGBA result preserves the selected decimal alpha; secondary 8-digit HEX rounds to the nearest alpha byte and reports that difference. Embedded 4-/8-digit HEX alpha takes precedence and disables the separate control. The existing RGB converter retains its byte-aligned behavior. The same input also drives a side-by-side background-alpha and element-opacity comparison with identical child content and separately copyable CSS. Invalid or cleared inputs hide the comparison and clear its snippets. `PARSECOVE_TEST_URL=http://127.0.0.1:3026 python3 tests/rgba_comparison.py` checks native parent/child styles, six complete input cases, exact copying, invalidation, tool/collection handoffs and responsive/static content.

Two more worked guides, [YAML vs JSON](https://parsecove.com/guides/yaml-vs-json/) and [JSON backslashes and double encoding](https://parsecove.com/guides/json-double-encoding/), use checked fixtures from `guide-fixtures.json`. The YAML demo uses the actual converter; the JSON demo inspects one layer and never recursively coerces strings. `data_guides.py` holds their static text and published code. The CSV page includes a complete nested-cell serialization example and explicitly separates it from automatic column/row expansion, which is outside the tool’s capabilities.

`related_content.py` defines task-specific tool/guide recommendations and four home directory groups. Global navigation and search retain every tool; page recommendations are curated rather than listing every other tool. `python3 tests/content_expansion.py` verifies these workflows, guide examples and code, local-only requests, metadata and responsive layouts.

## Publication and SEO

The canonical origin is `https://parsecove.com`, defined in `build.py`. DNS validation and HTTPS issuance must finish before the custom domain serves traffic. The site includes indexable static descriptions, examples, source references and a sitemap. Submit the production-domain sitemap to Search Console after launch. The existing `.openai/hosting.json` records the previous Sites deployment; Cloudflare Pages uses the build settings above and the contents of `dist`. No traffic, ranking, or earnings claims are made.

## Embeddable calculators

Appearance can be Light, Dark or System. The generated frame URL uses only one public fragment token: `#theme=light`, `#theme=dark` or `#theme=auto`. Existing bare embed URLs continue to use Light. System follows the visitor’s device preference, with an explicit iframe `color-scheme` so a host page’s forced appearance does not override that choice. The small first-party `embed-theme.js` applies the token before the stylesheet paints and updates on fragment changes. Switching appearance keeps the same frame document, inputs and outputs; it sends no theme or conversion request and no parent message. Invalid tokens fall back to Light. JavaScript-disabled embeds retain the readable Light example.

`python3 tests/embed_themes.py` checks real publisher origins, device preferences and host color schemes, copied code, state retention, live system changes, strict token handling, rendered text contrast and responsive layouts. Run `python3 tests/serve_embed.py` first. [CodePen’s theme documentation](https://blog.codepen.io/docs/embeds/themes/) informed the Light/Dark/System choices; ParseCove uses its own palettes and retains its public-default/input privacy policy.


PX to REM, REM to PX and HEX to RGBA offer **Share tool → Embed**. Choose responsive, 360px or 600px width and 560px, 680px or 800px height, preview the actual calculator, then copy the HTML. A source link below the iframe is optional and uses `rel="nofollow noopener"`. Fixed widths shrink to their host column; shorter frames scroll internally. Editors must permit custom iframes and the host policy must allow `https://parsecove.com`. Clipboard access also depends on browser/host permissions; failed copies select the exact result for manual copying.

`embed_pages.py` generates the three `/embed/<tool>/` pages. They reuse `core.js` / `rgba-core.js`, start with fixed public defaults, and have no input parameters, parent messaging, analytics or conversion requests. Main-page inputs, results and URL parameters never enter embed code. The iframe uses a sandbox, a no-referrer policy and an explicit clipboard permission. Preview frames are removed on tab change or dialog close.

The generated `dist/_headers` applies only to `/embed/*`, allows framing, blocks connection requests and sets `X-Robots-Tag: noindex, follow`. Each mini page also has a robots noindex meta tag and a canonical pointing to its main tool. They remain crawlable so crawlers can read noindex, stay outside Sitemap, and omit application/content schema. The 45 indexable pages and 24 application entities remain the SEO entry points. Cloudflare must serve the generated headers; another host needs equivalent configuration.

Run `python3 tests/serve_embed.py` to serve the site at localhost:3028 and an independent publisher fixture at localhost:3029. Then run `python3 tests/embed.py` for cross-origin calculations, real clipboard, denied-copy fallback, input exclusion, dimension/source combinations, keyboard/preview cleanup, narrow frames and no-JavaScript defaults. The fixture applies the generated headers locally; it does not certify production response headers. `npm test`, `python3 tests/schema.py` and `python3 scripts/seo_audit.py` include the embedded copies explicitly.

## Limits

- Timestamps: integer seconds/milliseconds; timezone-explicit ISO inputs with up to millisecond precision; JavaScript Date range; batch maximum 2,000 rows.
- PX/REM: numeric input only, up to 1,000 values, explicit positive root size, 0–8 decimal places.
- Base64 text: UTF-8, standard/Base64URL, strict invalid-input handling. The dedicated Base64URL page accepts at most 2 million encoded input characters or 1 MB (1,000,000 bytes) of text to encode.
- Images: PNG/JPEG/GIF/WebP; maximum 10 MB decoded/file size and 40 megapixels for preview. Original byte downloads; no compression or format conversion; SVG is intentionally unsupported.

## Advertising verification and layout hooks

`ad-slots.json` controls placement markup at build time. `slots_enabled` is **false** by default, so the published HTML has no ad containers, empty reserved gaps or network ad requests. Per-placement switches:

- `home_after_tools`: one placement after the entire tool directory.
- `tool_primary`: one placement after the entire workbench, outside inputs, results, copy and download controls.
- `tool_secondary`: an optional placement after explanations/FAQ and before related tools; off by default and hidden below 1120px even if configured on.

The account-provided Google seller record is stored in the repository's `ads.txt`. Every build copies it to `dist/ads.txt`, served at `https://parsecove.com/ads.txt`. It declares publisher `pub-5145325695425659` as a direct seller for AdSense verification and authorization. After deployment, use the ads.txt verification option in AdSense and submit the site for review when verification succeeds.

Setting `slots_enabled` to true **only reserves layout containers**; it does not load ads. Ad scripts, ad requests and a consent integration are not enabled by the ads.txt record.

For isolated local layout QA (never deploy this preview):

```sh
PARSECOVE_AD_PREVIEW=1 PARSECOVE_BUILD_DIR=/workspace/work/parsecove-ad-preview python3 build.py
```

The preview adds non-clickable, clearly labelled placeholders and uses the same responsive slot CSS. Planned surface sizes: up to 320×100 on narrow screens, 468×60 at 900px, 728×90 at 1120px and 970×90 at 1440px. These are layout targets, not a promise of inventory, fill, policy approval or earnings. Actual units must fit their containers. Never clip or resize an ad creative to force a fit.

Before enabling real AdSense: obtain the account's unit IDs; review placements; implement Google's supported loading and regional consent requirements; update privacy disclosures to reflect actual advertising behavior; and verify layout stability with real ads. Keep conversion inputs/files out of ad requests and analytics. Ad approval and public access are separate from these hooks.

## Conversion references and examples

The thirteen tool pages keep their stable URLs and include statically rendered task-specific reference sections. PX/REM common values are rendered at a 16px root for no-JavaScript readers, then updated using the selected root and precision. Numeric example buttons select the direction matching their displayed units. The two CSS converter pages share `css_pages.py` and the same conversion function; `/rem-to-px/` starts in REM mode with its own worked examples and reference table. Both pages offer CSV downloads that include the input and output units and root size.

The timestamp page includes a device-clock display refreshed once per second. Pause freezes both units; copying also pauses so copied values stay visible. The display is not a synchronized time service. JavaScript and Python examples use explicit UTC instants.

`dist/assets/examples/` contains original 320×180 PNG, JPEG and WebP fixtures. `image-examples.js` contains the same bytes as Base64 for in-browser examples. Downloads preserve these bytes; no format conversion or compression is performed. Image errors link to an on-page troubleshooting reference.

`python3 tests/content_updates.py` checks live-clock pause/copy, original image download bytes, MIME mismatch handling, PX examples/root changes, metadata and five responsive widths against localhost:3000.

## Shared interface

`build.py` generates the grouped task navigation and searchable home directory. The shared visual layer lives in `dist/assets/ui.css`, loaded after the base component styles; conversion logic and route metadata stay independent. The directory combines a category with a text query, announces result counts, and keeps all tool links in static HTML. Global search supports `/` and Ctrl/Cmd+K. On narrow screens the navigation drawer traps focus, makes the obscured page inert, and restores focus when closed.

With a local static server running, `PARSECOVE_TEST_URL=http://127.0.0.1:3011 python3 tests/ui_refresh.py` checks category/search combinations, empty-state recovery, keyboard search, drawer focus/resize behavior, static links without JavaScript, sticky headers and 30 responsive page layouts. Existing converter and guide browser suites cover the underlying workflows.

## JSON document workflows

[JSON minify / format](https://parsecove.com/json-minify/) and [JSON compare](https://parsecove.com/json-compare/) use a strict local syntax tree in `dist/assets/json-document.js`. Layout changes reuse source number/string tokens, preserving large integers, exponents, negative zero, string escapes and object member order. UTF-8 input/output byte counts are measured directly. Comparison treats object members as unordered and arrays as positional; it normalizes decimal number tokens with string coefficients and BigInt exponents instead of floating point. The report distinguishes missing/null/types and uses JSON Pointer paths. Duplicate decoded keys, invalid Unicode and invalid syntax are rejected. Preflight bounds nesting and value counts before recursive parsing. Reports cap difference counts, path lengths, value previews and serialized size; downloaded reports contain the same bounded previews, not a complete patch.

The existing [CSV converter](https://parsecove.com/csv-to-json/#csv-to-jsonl) now offers JSON array or JSON Lines output. JSONL emits one compact object/array per LF-terminated line and an empty file for zero records. Quoted field line breaks become JSON escapes. Headers, delimiters and explicit type inference retain the existing rules. Switching from a generated JSONL result into JSON-to-CSV carries the parsed records as a JSON array; The CSV route does not import JSONL; the JSONL viewer can inspect existing JSONL and export a JSON array for that route.

`json_workflow_pages.py` supplies static examples, policies, metadata and workflow links. `dist/assets/json-workflows.js` loads only on the two document-tool routes. `npm run vendor:data` reproduces the locally bundled parser exports and manifest hashes. `npm test` includes lossless layout, exact decimals, strict validation, bounded reports and JSONL records. `PARSECOVE_TEST_URL=http://127.0.0.1:3012 python3 tests/json_workflows.py` checks browser copy/download bytes, file errors and stale-read cancellation, difference paths/types, safe text rendering, limits, mobile layouts and static content.

## Structured data

`structured_data.py` emits one static JSON-LD graph per indexable page. Shared `/#organization`, `/#website` and `/#logo` identities stay consistent across the site. The public SVG logo reuses the existing brand mark at explicit 512 × 512 dimensions. Tool pages link a distinct WebPage, WebApplication and a genuine zero-priced Offer matching a visible Free badge; each non-home content page has a breadcrumb matching a real navigation path. Guide authors/publishers resolve to the shared organization. Home and guide-directory ItemLists follow the actual visible cards, including their positions and destinations. About uses AboutPage. Error responses omit content structured data.

The graph contains no invented ratings, reviews, social identities, contact details or unsupported search action. Valid Schema.org markup and Google rich-result eligibility are different checks: Google’s software-app result also needs a genuine review or rating, and a generic developer-tool ItemList does not imply carousel eligibility. FAQ rich results were discontinued in May 2026, so no FAQPage batch was added.

`python3 tests/schema.py` checks all 32 sitemap pages against their HTML metadata, the shared entities, real destinations, free offers, visible directory order, guide authors/dates, logo dimensions, script escaping and cross-page ID resolution. Existing browser suites locate the intended entities inside the graph. This local test does not certify Google rich-result eligibility.

Official references: [Organization](https://developers.google.com/search/docs/appearance/structured-data/organization), [Software app](https://developers.google.com/search/docs/appearance/structured-data/software-app), [Breadcrumbs](https://developers.google.com/search/docs/appearance/structured-data/breadcrumb), [Search feature updates](https://developers.google.com/search/updates).

## Tool collections

Run `python3 scripts/seo_audit.py` after a build to cross-check static navigation, lowercase directory URLs, Sitemap membership, robots permissions and canonical/OG/breadcrumb relationships. Add `--output-dir /tmp/parsecove-seo-audit` to save the JSON findings and CSV page inventory. Functional `?example=` links keep their clean canonical destinations. The custom 404 template has `noindex,follow`, no canonical and no content schema; production HTTP 404 status and host/alias redirects still require actual HTTP checks against Cloudflare.

[JSON, YAML & CSV tools](https://parsecove.com/data-format-tools/), [CSS unit & color tools](https://parsecove.com/css-tools/) and [Encoding & URL tools](https://parsecove.com/encoding-tools/) are scoped CollectionPages, separate from the 24 tool applications and fourteen guides. `collection_pages.py` provides their task recommendations, input-rule comparison tables, existing tool cards, guide links and complete examples. `encoding_collection.py` supplies the encoding workflows: a percent-encoded Base64 value decoded in two known steps, one text represented as HTML/URL/Base64/HEX, and a bundled PNG converted to a data URL and back to identical image bytes. `collection-fixtures.json` contains the worked text examples; the full image data URL is generated from the bundled example PNG. The selector is progressively enabled by `dist/assets/collections.js`; direct tool links, comparisons and examples remain readable without JavaScript. Collection navigation appears in the three relevant sidebar group headings and home groups. Twenty-three tool pages link back to their collection through real breadcrumb paths and contextual browse links; thirteen guides include a collection handoff.

The schema uses CollectionPage and ordered positions for each visible tool list, without treating a collection as another software application. The existing tool URLs, canonical URLs and pricing remain unchanged. `python3 tests/schema.py` checks all 45 sitemap pages. `PARSECOVE_TEST_URL=http://127.0.0.1:3014 python3 tests/category_hubs.py` checks all twenty-three recommendations, full data and encoding handoffs, exact example copying, byte-identical PNG downloads, CSS values at two root sizes, no-JavaScript links, mobile navigation, responsive layouts and all internal destinations. The encoding collection addresses existing task navigation; no search-volume or traffic claim is made for the collection keyword.

## JSON Lines inspection

`jsonl_page.py` and `dist/assets/jsonl-*.js` provide a local viewer for explicit JSONL or JSON-array input. Physical LF source lines and record numbers remain distinct; one final terminator is accepted while blank records, BOMs, duplicate keys and malformed Unicode are reported. Per-line JSONL errors do not hide other records, but any invalid record blocks a full export. Global input/record/node budgets bound work. Source tokens retain exact numeric spellings and string escapes; wrapping records in an array also checks the added container depth/node and single-document limits. Search and pagination never reduce the exported dataset. File reads use a revision guard; raw CRLF input is retained separately from the textarea’s normalized display for source copying and location mapping. Values stay in memory and are not placed in URLs or browser storage.

`node --test tests/jsonl.test.mjs` checks line endings, errors, source positions, precision, filtering and resource boundaries. `PARSECOVE_TEST_URL=http://127.0.0.1:3017 python3 tests/jsonl_viewer.py` checks native browser paging, search, selection, file cancellation, exact copy/download, safe text output, maximum records, static content, navigation and responsive layouts.
