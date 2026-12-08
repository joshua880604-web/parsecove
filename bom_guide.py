"""A byte-first BOM workflow, with complete inputs and explicit receiver policies."""
from pathlib import Path
import html
import json
from advanced_guides import header
from workflow_guides import sample, ending
from bom_file_section import bom_file_section

FIXTURES = json.loads(Path(__file__).with_name('bom-guide-fixtures.json').read_text())

REMOVE_CODE = r'''function removeUtf8Bom(bytes) {
  const present = bytes.length >= 3 &&
    bytes[0] === 0xef && bytes[1] === 0xbb && bytes[2] === 0xbf;
  // Copy the payload; leave the original bytes unchanged.
  return bytes.slice(present ? 3 : 0);
}
const payload = new TextEncoder().encode("id,name\r\n001,中\r\n");
const original = Uint8Array.from([0xef, 0xbb, 0xbf, ...payload]);
const cleaned = removeUtf8Bom(original);
console.log(original.length, cleaned.length); // 21 18
console.log(original[0] === 0xef); // true: the original is unchanged
console.log(JSON.stringify(new TextDecoder("utf-8", {
  fatal: true, ignoreBOM: true
}).decode(cleaned)));
// "id,name\r\n001,中\r\n"'''

DECODER_CODE = r'''const bytes = Uint8Array.of(0xef, 0xbb, 0xbf, 0x41, 0xef, 0xbb, 0xbf, 0x42);
const consume = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
const preserve = new TextDecoder("utf-8", {
  fatal: true, ignoreBOM: true
}).decode(bytes);
// Escape U+FEFF for diagnostic display only.
const visible = text => JSON.stringify(text).replaceAll("\uFEFF", "\\uFEFF");
console.log(visible(consume));  // "A\uFEFFB"
console.log(visible(preserve)); // "\uFEFFA\uFEFFB"
console.log(consume.length, preserve.length); // 3 4'''


def bom_guide(code_example, faq, copy):
    f = FIXTURES
    body = header(2, [
        ('bom-file-checker', 'Check your local file'),
        ('bom-definition', 'What a BOM means'), ('bom-inspect', 'Inspect complete bytes'),
        ('bom-remove', 'Remove one prefix'), ('bom-cases', 'Check boundary cases'),
        ('bom-decoder', 'TextDecoder behavior'), ('bom-data-formats', 'CSV and JSONL'),
        ('bom-mojibake', 'Unexpected characters'), ('workflow-faq', 'FAQ'),
    ])
    body += bom_file_section(f)
    body += '''<section class="guide-section" id="bom-definition"><h2>What is a byte order mark?</h2><p>A byte order mark, or BOM, is a signature at the beginning of a text byte stream. The Unicode code point U+FEFF has the UTF-8 bytes EF BB BF. In UTF-8, this prefix can identify the encoding; UTF-8 has no big-endian or little-endian byte order to choose.</p><p>UTF-8 with BOM and UTF-8 without BOM encode the payload with the same UTF-8 rules. The former adds three signature bytes before the payload. Their files differ byte for byte, so hashes, byte counts and signatures over the whole file can differ even when a receiver presents the same text.</p><div class="table-wrap advanced-guide-table"><table><caption>Common leading signatures; confirm the producer's encoding contract</caption><thead><tr><th>Encoding</th><th>Signature bytes</th><th>What to check</th></tr></thead><tbody><tr><td>UTF-8</td><td><code>EF BB BF</code></td><td>Optional signature; no byte-order selection</td></tr><tr><td>UTF-16LE</td><td><code>FF FE</code></td><td>Little-endian UTF-16 code units</td></tr><tr><td>UTF-16BE</td><td><code>FE FF</code></td><td>Big-endian UTF-16 code units</td></tr><tr><td>UTF-32LE</td><td><code>FF FE 00 00</code></td><td>Check this longer signature before interpreting only FF FE</td></tr><tr><td>UTF-32BE</td><td><code>00 00 FE FF</code></td><td>Big-endian UTF-32 code units</td></tr></tbody></table></div><p>A prefix check alone does not validate all the bytes or establish the encoding of an arbitrary file. No recognized prefix also does not prove ASCII or UTF-8. Use file metadata, the producer's contract and a strict decoder. The <a href="/guides/utf8-bytes-characters/">UTF-8 vs ASCII guide</a> explains payload characters, byte counts and other byte representations.</p><p class="guide-source">Reference: <a href="https://unicode.org/faq/utf_bom.html">Unicode: UTF-8, UTF-16, UTF-32 and BOM</a>.</p></section>'''
    body += '''<section class="guide-section" id="bom-inspect"><h2>Inspect the original bytes before changing text</h2><p>The complete CSV below contains one header and one record: id is the string 001 and name is 中. CRLF ends each line. Its UTF-8 payload is 18 bytes; adding a BOM makes 21 bytes. The HEX representations preserve the exact line endings and make the otherwise invisible prefix visible.</p><div class="workflow-output-grid">'''
    body += sample('Complete CSV bytes with one leading BOM', 'bom-csv-original', f['csv']['original_hex'], copy, 5)
    body += sample('Complete CSV bytes after removing one prefix', 'bom-csv-clean', f['csv']['without_hex'], copy, 5)
    body += '</div>' + sample('CSV text shown as an escaped JSON string', 'bom-csv-text', json.dumps(f['csv']['text'], ensure_ascii=False), copy, 3)
    body += '''<p>Copy the original HEX into <a href="/hex-to-text/">HEX to text</a>. The original-byte download must still begin EF BB BF, and the UTF-8 inspector preserves U+FEFF. Copy the second HEX value to inspect the version without that prefix. A visible textarea can normalize line endings; compare or download bytes when exact CRLF matters.</p><p>The byte inspector can give the download a generic .bin extension. Rename a copy of this CSV example to .csv, or the JSONL example below to .jsonl, for the corresponding file picker. Renaming a file does not convert its bytes.</p><p>Keep an untouched copy of the file. Decide whether the receiver permits, requires or rejects a leading signature before choosing a changed version. A screenshot of displayed text cannot establish whether the source bytes contained a BOM.</p></section>'''
    body += '''<section class="guide-section" id="bom-remove"><h2>Remove one leading UTF-8 signature when the receiver requires it</h2><p>This complete JavaScript example accepts a Uint8Array, checks all three leading bytes and returns a copy. It removes exactly one matching prefix. It leaves an absent or partial prefix unchanged, preserves every remaining byte and does not decode or normalize the payload.</p>'''
    body += code_example('Check the prefix, keep the original, then decode strictly', REMOVE_CODE)
    body += '''<p>The result retains the two CRLF pairs, the exact ID and the Chinese name. A valid signature does not repair a damaged payload: bytes EF BB BF C3 28 still fail strict UTF-8 decoding after the prefix is removed. Converting UTF-16 or a legacy encoding into UTF-8 requires decoding with the actual source encoding and encoding the resulting text; deleting a prefix does not perform that conversion.</p><p>The example intentionally uses a small in-memory value. It is not a file-size-unlimited or streaming implementation. For an actual file, apply the policy within your application's file and memory limits, preserve the original, then verify the resulting format.</p></section>'''
    body += '''<section class="guide-section" id="bom-cases"><h2>Check the boundaries: absent, repeated and embedded sequences</h2><p>These are complete inputs and expected outputs for the prefix-removal function above. An empty result is an empty byte sequence. The quoted text column preserves any remaining U+FEFF as an explicit escape. On smaller screens, scroll the table horizontally.</p><div class="table-wrap advanced-guide-table"><table><thead><tr><th>Case</th><th>Complete input HEX</th><th>Complete result HEX</th><th>Strict UTF-8 result as JSON</th></tr></thead><tbody>'''
    for c in f['cases']:
        result = html.escape(c['expected_json']) if c['expected_json'] is not None else 'Invalid UTF-8'
        body += '<tr><td>' + html.escape(c['label']) + '</td><td><code>' + c['source_hex'] + '</code></td><td><code>' + (c['expected_hex'] or '(empty bytes)') + '</code></td><td><code>' + result + '</code></td></tr>'
    body += '''</tbody></table></div><p>Two leading EF BB BF sequences leave one after this single removal. Decide with the producer whether the remainder is intentional content or another format error. Repeated stripping can discard real data. The sequence inside A followed by U+FEFF followed by B stays unchanged; replacing every U+FEFF or trimming the whole string changes a different set of characters.</p><p>The UTF-16LE example remains unchanged by this UTF-8-specific function and fails a UTF-8 decoder. Select the documented source encoding rather than using the error as a reason to delete more bytes.</p></section>'''
    body += '''<section class="guide-section" id="bom-decoder"><h2>Why ignoreBOM: true preserves the character in TextDecoder</h2><p>A default UTF-8 TextDecoder consumes a leading signature. With ignoreBOM: true, it retains U+FEFF in the decoded text. Both policies retain U+FEFF inside the payload. This complete example contains a leading signature, A, an embedded U+FEFF and B.</p>'''
    body += code_example('Compare decoder policies on identical original bytes', DECODER_CODE)
    body += '''<p>The diagnostic escaping makes the invisible code point readable; it does not modify either decoded value. If your byte-processing code already removed exactly one prefix, using a decoder that also consumes a remaining leading signature could hide a second sequence. Choose and test both stages explicitly.</p><p class="guide-source">Reference: <a href="https://developer.mozilla.org/en-US/docs/Web/API/TextDecoder/ignoreBOM">MDN: TextDecoder ignoreBOM</a>.</p></section>'''
    body += '''<section class="guide-section" id="bom-data-formats"><h2>CSV, JSON and JSONL can choose different receiver policies</h2><p>CSV software can use a UTF-8 signature as an encoding hint. Support depends on the importer and import settings. ParseCove's CSV converter accepts one leading U+FEFF through its input policy and keeps the example's id as the string 001 when type inference is off. Its generated CSV download has no added BOM. Check the actual receiving application instead of assuming every spreadsheet version behaves the same way.</p><p>For JSON exchanged between systems, RFC 8259 says generators must not add a BOM, while parsers may ignore one for interoperability. JSONL has its own framing requirements. ParseCove's <a href="/jsonl-viewer/">JSONL viewer</a> rejects a leading U+FEFF instead of silently removing it. A local file that succeeds in the CSV converter therefore need not succeed in the JSONL viewer.</p><p>The complete JSONL example below has one record. Its note contains an escaped U+FEFF as part of the value; that character must survive any deliberate removal of the leading file signature.</p><div class="workflow-output-grid">'''
    body += sample('Complete JSONL bytes with a leading signature', 'bom-jsonl-original', f['jsonl']['original_hex'], copy, 6)
    body += sample('Complete JSONL bytes with only the prefix removed', 'bom-jsonl-clean', f['jsonl']['without_hex'], copy, 6)
    body += '</div>' + sample('Complete valid JSONL text after the prefix policy', 'bom-jsonl-text', f['jsonl']['text'], copy, 4)
    body += '''<ol><li>Inspect the original HEX with HEX to text and keep the original-byte download.</li><li>Load that original file in the JSONL viewer: the leading BOM is rejected.</li><li>Inspect the second HEX value and download its exact bytes as a separate file.</li><li>Load that file in JSONL mode: one record is valid, id remains 001, and the note retains its embedded U+FEFF.</li></ol><p>When changing between table and record formats, use the <a href="/guides/csv-json-jsonl/">CSV, JSON and JSONL workflow</a> to review headers, types and physical line boundaries. Signature removal does not repair quoting, invalid JSON or malformed UTF-8.</p><p class="guide-source">References: <a href="https://www.rfc-editor.org/rfc/rfc8259#section-8.1">RFC 8259, section 8.1</a> and <a href="https://jsonlines.org/">JSON Lines requirements</a>.</p></section>'''
    body += '''<section class="guide-section" id="bom-mojibake"><h2>Unexpected ï»¿ can indicate a decoding mismatch</h2><p>A decoder using a different character encoding can display the UTF-8 signature as ï»¿. Start with the file bytes: EF BB BF at offset zero is the UTF-8 signature sequence. If the visible characters ï»¿ were themselves saved as UTF-8 text, their bytes are instead C3 AF C2 BB C2 BF. Those are different inputs and require different investigation.</p><p>The prefix-removal function changes only an actual leading EF BB BF sequence. It leaves the UTF-8 bytes for the visible ï»¿ characters alone. Check the original producer, decoder and any later re-encoding before correcting already transformed text. A global text replacement can remove legitimate content and cannot recover every encoding error.</p><p class="guide-source">Reference: <a href="https://www.w3.org/International/questions/qa-utf8-bom.en.html">W3C: detecting display problems caused by a UTF-8 signature</a>.</p></section>'''
    body += ending([
        ('Is a BOM required for every UTF-8 file?', 'No. UTF-8 has no byte-order ambiguity. Whether a signature is permitted, required or rejected depends on the file format and receiving software.'),
        ('Does removing a BOM change the file?', 'Yes. Removing a UTF-8 signature changes the bytes and byte count by three. The payload bytes remain identical only when the operation removes exactly that prefix and makes no other changes.'),
        ('Can I remove all U+FEFF characters to fix a BOM problem?', 'A BOM is a leading signature. An embedded U+FEFF can be content; replacing every occurrence or trimming text applies a broader transformation. Keep the original and use an explicit prefix policy.'),
        ('Why can a file still fail after the BOM is removed?', 'A prefix check does not validate the payload. Incorrect character encoding, malformed UTF-8, invalid record syntax and unsupported file formats require their own checks.'),
    ], [('hex-to-text', 'Inspect original HEX bytes'), ('csv-to-json', 'Check CSV records'), ('jsonl-viewer', 'Validate JSONL records')], faq)
    return body
