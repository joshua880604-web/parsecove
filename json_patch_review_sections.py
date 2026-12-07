"""Visible bounded value review shared by the two explicit patch workspaces."""
def patch_review_section(prefix):
    return f'''<section class="patch-change-review" id="{prefix}-review" aria-labelledby="{prefix}-review-title">
<h3 id="{prefix}-review-title">Review actual value changes</h3>
<p class="hint">Compare the original left document with the final patch result. Intermediate operations and tests are not repeated here. Added or removed subtrees count as one changed path; arrays are reviewed as complete values. Equivalent number spellings, decoded string escapes and object display order do not count as JSON value changes.</p>
<p class="hint">Each listed change includes Before, After and an original-source action. Small screens show the same information as individual change cards.</p>
<p class="hint" data-pr="status" role="status">JavaScript enables local change previews after a successful patch action.</p>
<div class="table-wrap" data-pr="table" role="region" aria-label="Initial-to-final JSON value changes" tabindex="0" hidden><table class="patch-review-table"><thead><tr><th scope="col">Change</th><th scope="col">JSON Pointer</th><th scope="col">Before preview</th><th scope="col">After preview</th><th scope="col">Original source</th></tr></thead><tbody data-pr="rows"></tbody></table></div>
<div class="actions patch-review-pager" data-pr="pager" hidden><button class="button small" type="button" data-pr="prev" disabled>Previous 10</button><span data-pr="page" class="hint" role="status"></span><button class="button small" type="button" data-pr="next" disabled>Next 10</button></div>
<p class="hint" data-pr="selection" role="status"></p>
<div class="actions"><button class="button" type="button" data-pr="download" disabled>Download change preview report</button></div>
<p class="hint">The optional preview report contains paths and value previews from your documents. Up to 200 paths and 500,000 serialized row characters are listed, ten per page; each value preview is limited to 500 code units. Copy path retains a complete pointer up to 4,096 characters. Locate selects the original value, or the original parent for an added member, without changing input. This report contains bounded previews, not an executable patch or complete document. Complete successful result exports remain available separately. Source/rule/patch edits clear this review.</p>
</section>'''
