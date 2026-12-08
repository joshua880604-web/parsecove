"""Public feedback drafts use build-time page metadata, never browser input state."""
import html
from urllib.parse import urlencode, urlsplit

ISSUES = 'https://github.com/joshua880604-web/parsecove/issues'
CHOOSER = ISSUES + '/new/choose'
ICON = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5a8.5 8.5 0 0 1-8.5 8.5H4l-3 3V11.5a10 10 0 0 1 20 0Z" transform="translate(1 -1) scale(.9)"/><path d="M8 10h8M8 14h5"/></svg>'
EXTERNAL_ICON = '<svg class="feedback-arrow" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 3h7v7M21 3 10 14M10 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-5"/></svg>'


def feedback_link(location):
    label = ICON + '<span>Feedback</span>' if location == 'header' else 'Feedback'
    return '<a class="feedback-trigger feedback-' + location + '" href="' + CHOOSER + '" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer" data-feedback-open aria-label="Send feedback">' + label + '</a>'


def feedback_draft(kind, title, url):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.netloc != 'parsecove.com' or parsed.query or parsed.fragment:
        raise ValueError('Feedback context must be a public canonical page URL')
    context = '### Page\n' + title + '\n' + url + '\n\n'
    privacy = '<!-- Feedback is public. Use a small made-up example. Do not include private data, tokens or original files. -->\n\n'
    if kind == 'bug':
        body = context + privacy + '### What happened?\n\n\n### What did you expect?\n\n\n### Steps to reproduce\n1. \n\n### Browser and device (optional)\n\n'
        prefix, template = '[Bug] ', 'bug_report.md'
    elif kind == 'feature':
        body = context + privacy + '### What are you trying to do?\n\n\n### What would help?\n\n\n### Example of the desired result (optional)\n\n'
        prefix, template = '[Feature] ', 'feature_request.md'
    else:
        raise ValueError('Unknown feedback kind')
    return ISSUES + '/new?' + urlencode({'template': template, 'title': prefix + title, 'body': body})


def feedback_dialog(title, url):
    def choice(kind, label, note):
        href = html.escape(feedback_draft(kind, title, url), quote=True)
        return '<a class="feedback-choice" data-feedback-kind="' + kind + '" href="' + href + '" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer"><span class="feedback-choice-label">' + label + EXTERNAL_ICON + '</span><span>' + note + '</span><span class="sr-only">Opens a public GitHub draft in a new tab.</span></a>'
    return '''<dialog id="feedback-dialog" class="feedback-dialog" aria-labelledby="feedback-heading" aria-describedby="feedback-notice">
<div class="feedback-head"><div><h2 id="feedback-heading">Help improve ParseCove</h2><p>Found a problem or missing a feature?</p></div><button type="button" id="feedback-close" class="icon-button" aria-label="Close feedback">×</button></div>
<p id="feedback-notice">Feedback opens on GitHub in a new tab. A GitHub account is required, and submissions are public.</p>
<div class="feedback-context"><span>ABOUT THIS PAGE</span><strong>''' + html.escape(title) + '''</strong><code>''' + html.escape(url) + '''</code></div>
<div class="feedback-choices">''' + choice('bug', 'Report a problem', 'Describe what happened and what you expected.') + choice('feature', 'Suggest a feature', 'Tell us about the task you want to complete.') + '''</div>
<p class="feedback-privacy">Only the public page name and URL are prefilled. Tool inputs, results and files are not included. Use a small, made-up example if needed.</p>
<a class="feedback-existing" href="''' + ISSUES + '''" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">View existing feedback ''' + EXTERNAL_ICON + '''<span class="sr-only"> (opens a new tab)</span></a>
</dialog>'''
